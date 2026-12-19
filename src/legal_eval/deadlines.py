"""Deterministic civil-date arithmetic for Chilean legal deadlines."""

from __future__ import annotations

import re
from calendar import monthrange
from collections import defaultdict
from dataclasses import dataclass
from datetime import date, timedelta
from functools import lru_cache
from typing import TYPE_CHECKING, Any

from legal_eval.catalog import DEADLINES_CATALOG, DEADLINES_CATALOG_SHA256, verify_deadlines_catalog

if TYPE_CHECKING:
    from legal_eval.index import LegalCodeIndex

_CATALOG_VERSION = DEADLINES_CATALOG.get("version")
_CORPUS_SHA256 = DEADLINES_CATALOG.get("corpus_sha256")
_RULES = DEADLINES_CATALOG.get("holiday_rules", {})
_DEADLINES = {row["id"]: row for row in DEADLINES_CATALOG.get("deadlines", [])}
_CATALOG_INTEGRITY_REASON = "El catálogo de plazos no coincide con el contenido aprobado por SHA-256."
_DAY_UNITS = {
    "habiles_lunes_sabado": "days",
    # Administrative and tax terms (LEY_19880:25, DL_830:10) also skip Saturdays.
    "habiles_lunes_viernes": "days",
    "corridos": "days",
    "calendario_meses": "months",
    "calendario_anios": "years",
}
_FAMILY_ANSWER = "LEY_19968:58"
_FAMILY_RULE = {
    "uid": _FAMILY_ANSWER,
    "unit": "days",
    "quantity": 5,
    "direction": "backward",
    "trigger_event": "Fecha de la audiencia preparatoria.",
    "verified_excerpt": "con al menos cinco días de anticipación a la fecha de realización de la audiencia preparatoria",
}
_SOLSTICES = {
    int(row["date"][:4]): date.fromisoformat(row["date"])
    for row in _RULES.get("indigenous_peoples", {}).get("dates", [])
}
# Historical date published by Gob.cl and confirmed by the USNO June solstice.
_SOLSTICES[2024] = date(2024, 6, 20)
_ONE_DAY = timedelta(days=1)
_SUNDAY = _RULES.get("weekly", {}).get("weekday_iso")
_SATURDAY = 6
_BUSINESS_DAY_KINDS = frozenset({"habiles_lunes_sabado", "habiles_lunes_viernes"})


@dataclass(frozen=True)
class AdditionalHoliday:
    day: date
    name: str
    source: str
    scope: str


@dataclass(frozen=True)
class DeadlineCalendar:
    version: str = _RULES.get("calendar_id", "sin_verificar")
    scope: str = "Chile nacional recurrente"
    covered_years: frozenset[int] = frozenset(_SOLSTICES)
    additional_holidays: tuple[AdditionalHoliday, ...] = ()


@dataclass(frozen=True)
class DeadlineContext:
    ordinary_case_confirmed: bool = True
    outside_jurisdiction: bool = False
    multiple_parties: bool = False
    procedural_suspension: bool = False
    court_includes_holidays: bool = False
    administrative_claim: bool = False
    prescription_interrupted: bool = False
    prescription_suspended: bool = False
    special_case: bool = False


class CalendarCoverageError(ValueError):
    """The calendar cannot certify a year needed for business-day arithmetic."""


def parse_start_date(value: str | date | None) -> date:
    """Accept a civil date or an exact YYYY-MM-DD string."""
    if type(value) is date:
        return value
    if isinstance(value, str) and re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
        return date.fromisoformat(value)
    raise ValueError("La fecha civil debe tener formato YYYY-MM-DD.")


def _easter_sunday(year: int) -> date:
    """Anonymous Gregorian computus (Meeus/Jones/Butcher)."""
    golden_number = year % 19
    century, year_in_century = divmod(year, 100)
    leap_centuries, century_remainder = divmod(century, 4)
    moon_correction = (century + 8) // 25
    solar_correction = (century - moon_correction + 1) // 3
    epact = (19 * golden_number + century - leap_centuries - solar_correction + 15) % 30
    leap_years, year_remainder = divmod(year_in_century, 4)
    weekday = (32 + 2 * century_remainder + 2 * leap_years - epact - year_remainder) % 7
    adjustment = (golden_number + 11 * epact + 22 * weekday) // 451
    month, day = divmod(epact + weekday - 7 * adjustment + 114, 31)
    return date(year, month, day + 1)


@lru_cache(maxsize=len(_SOLSTICES))
def _national_holidays(year: int) -> tuple[tuple[date, tuple[str, ...]], ...]:
    if year not in _SOLSTICES:
        raise CalendarCoverageError(f"Sin fecha verificada del solsticio de invierno para {year}.")

    holidays: dict[date, list[str]] = defaultdict(list)
    for row in _RULES["fixed"]:
        holidays[date.fromisoformat(f"{year}-{row['date']}")].append(row["name"])

    easter = _easter_sunday(year)
    for key, name in (("viernes_santo", "Viernes Santo"), ("sabado_santo", "Sábado Santo")):
        offset = _RULES["easter"]["offsets_days"][key]
        holidays[easter + timedelta(days=offset)].append(name)

    movers = _RULES["move_to_monday"]
    for row in movers["dates"]:
        nominal = date.fromisoformat(f"{year}-{row['date']}")
        offset = movers["offsets_by_iso_weekday"][nominal.isoweekday()]
        holidays[nominal + timedelta(days=offset)].append(row["name"])

    churches = _RULES["evangelical_churches"]
    nominal = date.fromisoformat(f"{year}-{churches['date']}")
    offset = churches["offsets_by_iso_weekday"][nominal.isoweekday()]
    holidays[nominal + timedelta(days=offset)].append("Día Nacional de las Iglesias Evangélicas y Protestantes")

    for row in _RULES["additional_days"]:
        if date.fromisoformat(f"{year}-{row['if_date']}").isoweekday() == row["if_iso_weekday"]:
            name = "Año Nuevo" if row["if_date"] == "01-01" else "Fiestas Patrias"
            holidays[date.fromisoformat(f"{year}-{row['add']}")].append(f"Feriado adicional de {name}")

    holidays[_SOLSTICES[year]].append(_RULES["indigenous_peoples"]["name"])
    return tuple((day, tuple(names)) for day, names in sorted(holidays.items()))


def national_holidays(year: int) -> dict[date, tuple[str, ...]]:
    """Return observed national public holidays, with all names on coincident dates."""
    if not _catalog_is_verified():
        raise CalendarCoverageError(_CATALOG_INTEGRITY_REASON)
    return dict(_national_holidays(year))


def _catalog_is_verified() -> bool:
    return (
        verify_deadlines_catalog()
        and _CATALOG_VERSION == "1.0"
        and _CORPUS_SHA256 == DEADLINES_CATALOG.get("corpus_sha256")
        and _RULES == DEADLINES_CATALOG.get("holiday_rules")
        and _DEADLINES == {row["id"]: row for row in DEADLINES_CATALOG.get("deadlines", [])}
    )


def list_deadlines(fuero: str | None = None, code: str | None = None) -> list[dict]:
    """Return copies of applicable entries in catalog order."""
    if not _catalog_is_verified():
        return []
    fuero = fuero.strip().casefold() if fuero is not None else None
    code = code.strip().upper() if code is not None else None
    return [
        row.copy()
        for row in _DEADLINES.values()
        if (fuero is None or row["fuero"] == fuero) and (code is None or row["code"] == code)
    ]


def is_deadline_id(value: str) -> bool:
    return _catalog_is_verified() and (value in _DEADLINES or value == _FAMILY_ANSWER)


def _base_result(
    deadline_id: str | None, row: dict, start: date | None, calendar: DeadlineCalendar,
) -> dict[str, Any]:
    day = start.isoformat() if start is not None else None
    return {
        "status": "ok",
        "deadline_id": deadline_id,
        "trigger_date": day,
        "start_date": day,
        "end_date": None,
        "due_date": None,
        "uid": row.get("uid"),
        "legal_basis_uid": row.get("uid"),
        "counting_basis_uid": row.get("counting_basis_uid"),
        "url_bcn": None,
        "verified_excerpt": row.get("verified_excerpt"),
        "catalog_version": _CATALOG_VERSION,
        "catalog_sha256": DEADLINES_CATALOG_SHA256,
        "corpus_sha256": _CORPUS_SHA256,
        "calendar_version": calendar.version,
        "calendar_scope": calendar.scope,
        "day_type": row.get("day_type"),
        "quantity": row.get("quantity"),
        "unit": row.get("unit"),
        "trigger_event": row.get("trigger_event"),
        "counted_days": 0,
        "skipped_sundays": [],
        "skipped_saturdays": [],
        "skipped_holidays": [],
        "trace": {
            "unit": row.get("unit"),
            "quantity": row.get("quantity"),
            "omitted_dates": [],
            "unadjusted_end_date": None,
        },
        "requires_manual_review": False,
        "caveats": row.get("caveats"),
        "warnings": [],
        "review_reasons": [],
    }


def _invalid(result: dict, field: str, message: str) -> dict:
    result.update(status="invalid_input", invalid_fields=[field], warnings=[message])
    return result


def _review(result: dict, reasons: list[str]) -> dict:
    result.update(
        status="needs_review", requires_manual_review=True, review_reasons=reasons,
        warnings=result["warnings"] + reasons,
    )
    return result


def _review_reasons(row: dict, context: DeadlineContext) -> list[str]:
    uid = row["uid"]
    checks = (
        (row["direction"] != "forward",
         "LEY_19968:58 requiere revisar el cómputo inverso desde la audiencia preparatoria."),
        (not context.ordinary_case_confirmed, "Falta confirmar un hecho decisivo del caso base."),
        (context.outside_jurisdiction and uid in {"CPC:258", "CPC:459"},
         "Un hito fuera del territorio requiere revisar la tabla de emplazamiento u otra regla territorial."),
        (context.multiple_parties,
         "La pluralidad de partes requiere verificar el hito común y si aplica CPC:260."),
        (context.procedural_suspension, "La suspensión procesal puede modificar el cómputo (CPC:64)."),
        (context.court_includes_holidays, "Existe una orden judicial que habilita feriados (CPC:66)."),
        (context.administrative_claim and uid == "C_TRAB:168",
         "El reclamo administrativo exige revisar la suspensión y el límite de 90 días hábiles (C_TRAB:168)."),
        (context.prescription_interrupted or context.prescription_suspended,
         "La interrupción o suspensión de la prescripción exige revisar el hito y el período aplicable."),
        (context.special_case, "El caso especial requiere una regla distinta de la ficha ordinaria."),
    )
    return [message for needed, message in checks if needed]


def _add_months(start: date, months: int) -> date:
    year, month_index = divmod(start.year * 12 + start.month - 1 + months, 12)
    month = month_index + 1
    return date(year, month, min(start.day, monthrange(year, month)[1]))


def _calculate(
    result: dict, start: date, calendar: DeadlineCalendar, *, prorrogable: bool,
) -> dict:
    holidays_by_year: dict[int, dict[date, tuple[str, ...]]] = {}
    additional_by_date: dict[date, list[AdditionalHoliday]] = defaultdict(list)
    for holiday in calendar.additional_holidays:
        additional_by_date[holiday.day].append(holiday)
    omitted = []
    kind, quantity = result["day_type"], result["quantity"]
    saturday_off = kind == "habiles_lunes_viernes"

    def is_nonworking(day: date) -> bool:
        if day.year not in holidays_by_year:
            holidays_by_year[day.year] = national_holidays(day.year)
            if day.year not in calendar.covered_years:
                raise CalendarCoverageError(f"El calendario territorial no acredita cobertura para {day.year}.")

        additional = additional_by_date.get(day, ())
        names = holidays_by_year[day.year].get(day, ())
        sunday = day.isoweekday() == _SUNDAY
        saturday = saturday_off and day.isoweekday() == _SATURDAY
        if not (sunday or saturday or names or additional):
            return False

        entry = {
            "date": day.isoformat(),
            "reason": "domingo" if sunday else "sabado" if saturday and not (names or additional) else "feriado",
            "holiday_names": list(dict.fromkeys((*names, *(holiday.name for holiday in additional)))),
        }
        if additional:
            entry["additional_holidays"] = [
                {"name": holiday.name, "source": holiday.source, "scope": holiday.scope}
                for holiday in additional
            ]
        omitted.append(entry)
        return True

    try:
        if kind in _BUSINESS_DAY_KINDS:
            current = start
            counted = 0
            while counted < quantity:
                current += _ONE_DAY
                if not is_nonworking(current):
                    counted += 1
        elif kind == "corridos":
            current = start + timedelta(days=quantity)
            counted = quantity
        else:
            months = quantity * 12 if kind == "calendario_anios" else quantity
            current = _add_months(start, months)
            counted = (current - start).days

        unadjusted = current
        if prorrogable and kind not in _BUSINESS_DAY_KINDS:
            while is_nonworking(current):
                current += _ONE_DAY
    except CalendarCoverageError as exc:
        return _review(result, [str(exc)])
    except (OverflowError, ValueError):
        return _invalid(result, "start_date", "El vencimiento excede el intervalo de fechas civiles.")

    result.update(
        end_date=current.isoformat(),
        due_date=current.isoformat(),
        counted_days=counted,
        skipped_sundays=[row["date"] for row in omitted if row["reason"] == "domingo"],
        skipped_saturdays=[row["date"] for row in omitted if row["reason"] == "sabado"],
        skipped_holidays=[
            {"date": row["date"], "name": " / ".join(row["holiday_names"])}
            for row in omitted if row["reason"] == "feriado"
        ],
    )
    result["trace"].update(omitted_dates=omitted, unadjusted_end_date=unadjusted.isoformat())
    if calendar.version == _RULES["calendar_id"] and (kind in _BUSINESS_DAY_KINDS or prorrogable):
        result["warnings"].append(
            "Calendario nacional recurrente. Confirma los feriados extraordinarios y territoriales aplicables."
        )
    return result


def calculate_deadline(
    deadline_id: str,
    start_date: str | date | None = None,
    *,
    trigger_date: str | date | None = None,
    index: LegalCodeIndex | None = None,
    calendar: DeadlineCalendar | None = None,
    context: DeadlineContext | None = None,
) -> dict:
    """Calculate a catalog deadline or return structured input/review reasons."""
    calendar = calendar if calendar is not None else DeadlineCalendar()
    try:
        start = parse_start_date(start_date if trigger_date is None else trigger_date)
    except ValueError:
        start = None
    if not _catalog_is_verified():
        return _review(_base_result(None, {}, start, calendar), [_CATALOG_INTEGRITY_REASON])

    row = _FAMILY_RULE if deadline_id == _FAMILY_ANSWER else _DEADLINES.get(deadline_id)
    result = _base_result(deadline_id if row else None, row or {}, start, calendar)
    if row is None:
        return _invalid(result, "deadline_id", "El identificador de plazo es desconocido.")
    if start is None or (start_date is not None and trigger_date is not None):
        return _invalid(result, "start_date", "Indica una única fecha civil válida con formato YYYY-MM-DD.")

    reasons = _review_reasons(row, context if context is not None else DeadlineContext())
    if index is not None:
        # LegalCodeIndex has already verified this hash against the loaded corpus bytes.
        if index._corpus_sha256 != _CORPUS_SHA256:
            reasons.append("El SHA-256 del corpus activo difiere del verificado por el catálogo de plazos.")
        else:
            article = index.get_by_uid(row["uid"])
            if article is None or article.status == "derogado":
                reasons.append("El fundamento del plazo no está vigente en el corpus activo.")
            else:
                result["url_bcn"] = article.url_bcn or None
    if reasons:
        return _review(result, reasons)
    return _calculate(result, start, calendar, prorrogable=row["prorrogable_si_vence_inhabil"])


def calculate_custom_deadline(
    start_date: str | date,
    *,
    quantity: int,
    day_type: str,
    prorrogable_si_vence_inhabil: bool = False,
    calendar: DeadlineCalendar | None = None,
) -> dict:
    """Apply a counting convention to a caller-defined forward term."""
    calendar = calendar if calendar is not None else DeadlineCalendar()
    unit = _DAY_UNITS.get(day_type)
    try:
        start = parse_start_date(start_date)
    except ValueError:
        start = None
    result = _base_result(None, {"quantity": quantity, "unit": unit, "day_type": day_type}, start, calendar)
    if not _catalog_is_verified():
        return _review(result, [_CATALOG_INTEGRITY_REASON])
    if start is None:
        return _invalid(result, "start_date", "Indica una fecha civil válida con formato YYYY-MM-DD.")
    if unit is None:
        return _invalid(result, "day_type", "La convención de cómputo es desconocida.")
    if type(quantity) is not int or quantity < 1:
        return _invalid(result, "quantity", "La cantidad debe ser un entero positivo.")
    if type(prorrogable_si_vence_inhabil) is not bool:
        return _invalid(result, "prorrogable_si_vence_inhabil", "La prórroga debe indicarse con un booleano.")
    return _calculate(result, start, calendar, prorrogable=prorrogable_si_vence_inhabil)
