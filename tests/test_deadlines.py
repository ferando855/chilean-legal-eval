from datetime import date, datetime
from hashlib import sha256
from pathlib import Path

import pytest

from legal_eval import catalog, deadlines
from legal_eval.catalog import DEADLINES_CATALOG, DEADLINES_CATALOG_SHA256
from legal_eval.deadlines import (
    AdditionalHoliday,
    DeadlineCalendar,
    DeadlineContext,
    calculate_custom_deadline,
    calculate_deadline,
    list_deadlines,
    national_holidays,
)
from legal_eval.index import LegalCodeIndex

_ROOT = Path(__file__).resolve().parents[1]
_BASE_CALENDAR = DeadlineCalendar(additional_holidays=())
_ACCEPTANCE = [
    ("cpc_contestacion_ordinario", "2026-03-30", "2026-04-22"),
    ("cpc_replica_duplica", "2026-12-21", "2026-12-29"),
    ("cpc_oposicion_ejecutivo", "2026-09-14", "2026-09-25"),
    ("cpc_reposicion_ordinaria", "2026-03-30", "2026-04-07"),
    ("cpc_apelacion_sentencia_definitiva", "2026-04-01", "2026-04-15"),
    ("cpc_apelacion_interlocutoria", "2026-07-06", "2026-07-11"),
    ("cpc_casacion_forma_fondo", "2026-10-28", "2026-11-16"),
    ("cpc_abandono_procedimiento", "2026-08-31", "2027-02-28"),
    ("cc_prescripcion_ejecutiva", "2025-05-01", "2028-05-01"),
    ("cc_prescripcion_ordinaria", "2024-02-29", "2029-02-28"),
    ("ley_18101_oposicion_monitorio", "2026-04-23", "2026-05-03"),
    ("ley_18101_restitucion_plazo_fijo", "2026-12-31", "2027-02-28"),
    ("ctrab_caducidad_despido", "2026-01-05", "2026-03-16"),
    ("ctrab_recurso_nulidad", "2026-03-30", "2026-04-13"),
    ("ctrab_reclamacion_monitorio", "2026-03-30", "2026-04-13"),
    ("ltf_informe_factibilidad_monitoreo", "2025-06-16", "2025-06-23"),
    ("ltf_apelacion_sentencia_definitiva", "2026-04-01", "2026-04-15"),
    ("ley_18092_prescripcion_portador", "2025-12-24", "2026-12-24"),
    ("cpp_apelacion", "2026-09-13", "2026-09-21"),
    ("cpp_recurso_nulidad", "2026-12-10", "2026-12-26"),
    ("cpp_cierre_investigacion", "2024-02-29", "2026-02-28"),
    ("cpp_decision_post_cierre", "2026-04-23", "2026-05-04"),
    ("cp_prescripcion_crimen", "2016-03-15", "2026-03-15"),
    ("cp_prescripcion_simple_delito", "2021-08-31", "2026-08-31"),
    ("cp_prescripcion_falta", "2026-08-31", "2027-02-28"),
    ("cpr_reclamacion_nacionalidad", "2026-06-01", "2026-07-01"),
    ("ley_19880_reposicion", "2026-04-29", "2026-05-07"),
    ("ley_19880_jerarquico", "2026-09-14", "2026-09-22"),
    ("ley_19880_invalidacion", "2025-03-10", "2026-03-10"),
    ("ley_19880_duracion_maxima", "2026-03-31", "2026-09-30"),
    ("dl830_revision_ordinaria", "2025-04-30", "2028-04-30"),
    ("dl830_revision_extraordinaria", "2025-04-30", "2031-04-30"),
    ("ley_19496_prescripcion_contravencional", "2025-02-28", "2027-02-28"),
    ("ley_18287_apelacion_jpl", "2026-09-14", "2026-09-22"),
    ("ley_20720_reposicion", "2026-12-23", "2026-12-28"),
    ("ley_20720_apelacion", "2026-04-30", "2026-05-07"),
    ("ley_17322_oposicion_cobranza", "2026-05-18", "2026-05-25"),
    ("ctrab_prescripcion_derechos", "2025-01-31", "2027-01-31"),
    ("ctrab_prescripcion_post_termino", "2026-08-31", "2027-02-28"),
    ("ctrab_nulidad_despido", "2026-03-31", "2026-09-30"),
    ("cc_responsabilidad_extracontractual", "2024-02-29", "2028-02-29"),
    ("cc_honorarios_profesionales", "2025-07-15", "2027-07-15"),
    ("ltf_reposicion", "2026-10-09", "2026-10-14"),
    ("ley_19947_nulidad_articulo_muerte", "2026-01-01", "2027-01-01"),
    ("ley_19947_nulidad_error_fuerza", "2025-11-20", "2028-11-20"),
    ("ley_14908_aviso_cambio_domicilio", "2026-08-20", "2026-09-19"),
]


@pytest.mark.parametrize(("deadline_id", "start", "expected"), _ACCEPTANCE, ids=[row[0] for row in _ACCEPTANCE])
def test_spec_acceptance(deadline_id, start, expected):
    result = calculate_deadline(deadline_id, start, calendar=_BASE_CALENDAR)
    assert result["status"] == "ok"
    assert result["requires_manual_review"] is False
    assert result["end_date"] == result["due_date"] == expected
    assert result["start_date"] == result["trigger_date"] == start
    assert result["catalog_version"] == "1.0"
    assert result["calendar_version"] == "cl_nacional_recurrente_v1"


def test_monday_to_friday_business_days_skip_saturdays():
    result = calculate_custom_deadline("2026-04-29", quantity=5, day_type="habiles_lunes_viernes")
    assert result["status"] == "ok" and result["due_date"] == "2026-05-07"
    assert result["skipped_saturdays"] == ["2026-05-02"]
    assert result["skipped_sundays"] == ["2026-05-03"]
    assert [row["date"] for row in result["skipped_holidays"]] == ["2026-05-01"]


def test_penal_days_extend_past_holidays_only_at_the_end():
    result = calculate_deadline("cpp_apelacion", "2026-09-13", calendar=_BASE_CALENDAR)
    assert result["trace"]["unadjusted_end_date"] == "2026-09-18"
    assert result["due_date"] == "2026-09-21"


def test_packaged_catalog_matches_source_byte_for_byte():
    source = (_ROOT / "configs/deadlines_catalog.yaml").read_bytes()
    assert (_ROOT / "src/legal_eval/data/deadlines_catalog.yaml").read_bytes() == source
    assert DEADLINES_CATALOG_SHA256 == sha256(source).hexdigest()
    assert catalog.APPROVED_DEADLINES_CATALOG_SHA256 == DEADLINES_CATALOG_SHA256


@pytest.mark.parametrize("tamper_target", ["entry", "entry_index", "loaded_bytes"])
def test_deadline_refuses_unapproved_catalog(monkeypatch, tamper_target):
    deadline_id = "cpc_contestacion_ordinario"
    if tamper_target == "entry":
        entry = next(row for row in DEADLINES_CATALOG["deadlines"] if row["id"] == deadline_id)
        assert entry["quantity"] == 18
        monkeypatch.setitem(entry, "quantity", 1)
    elif tamper_target == "entry_index":
        entry = deadlines._DEADLINES[deadline_id]
        monkeypatch.setitem(deadlines._DEADLINES, deadline_id, {**entry, "quantity": 1})
    else:
        current = catalog._DEADLINES_BYTES
        changed = current.replace(b"quantity: 18\n", b"quantity: 1\n", 1)
        assert changed != current
        monkeypatch.setattr(catalog, "_DEADLINES_BYTES", changed)

    result = calculate_deadline(deadline_id, "2026-03-30")
    assert result["status"] == "needs_review"
    assert result["due_date"] is result["end_date"] is None
    assert any("SHA-256" in reason and "catálogo" in reason for reason in result["review_reasons"])


@pytest.fixture(scope="module")
def index():
    return LegalCodeIndex(_ROOT / "data/codes")


def test_catalog_uids_and_excerpts_match_verified_corpus(index):
    assert DEADLINES_CATALOG["corpus_sha256"] == index._corpus_sha256
    rules = DEADLINES_CATALOG["holiday_rules"]
    rows = [*list_deadlines(), *rules["fixed"], *rules["additional_days"]]
    for row in rows:
        for key in ("uid", "counting_basis_uid"):
            if key in row:
                record = index.get_by_uid(row[key])
                assert record is not None and record.status != "derogado", row[key]
        if excerpt := row.get("verified_excerpt"):
            article = index.get_by_uid(row["uid"])
            assert " ".join(excerpt.split()) in " ".join(article.text.split())


def test_list_deadlines_filters_by_both_fields_without_mutating_catalog():
    rows = list_deadlines(fuero=" FAMILIA ", code="cpc")
    only, = rows
    assert only["id"] == "ltf_apelacion_sentencia_definitiva"
    only["id"] = "changed"
    assert list_deadlines(fuero="familia", code="CPC")[0]["id"] != "changed"
    assert list_deadlines(fuero="desconocido") == []
    assert {row["id"] for row in list_deadlines()} == {row[0] for row in _ACCEPTANCE}


@pytest.mark.parametrize(
    ("year", "friday", "saturday"),
    [(2025, "2025-04-18", "2025-04-19"), (2026, "2026-04-03", "2026-04-04"), (2027, "2027-03-26", "2027-03-27")],
)
def test_easter_holidays(year, friday, saturday):
    holidays = national_holidays(year)
    assert holidays[date.fromisoformat(friday)] == ("Viernes Santo",)
    assert holidays[date.fromisoformat(saturday)] == ("Sábado Santo",)


@pytest.mark.parametrize(
    ("nominal", "observed", "name"),
    [
        ("2026-06-29", "2026-06-29", "San Pedro y San Pablo"),
        ("2027-06-29", "2027-06-28", "San Pedro y San Pablo"),
        ("2028-06-29", "2028-06-26", "San Pedro y San Pablo"),
        ("2029-06-29", "2029-07-02", "San Pedro y San Pablo"),
        ("2030-06-29", "2030-06-29", "San Pedro y San Pablo"),
        ("2025-10-12", "2025-10-12", "Encuentro de Dos Mundos"),
        ("2027-10-12", "2027-10-11", "Encuentro de Dos Mundos"),
        ("2028-10-12", "2028-10-09", "Encuentro de Dos Mundos"),
        ("2029-10-12", "2029-10-15", "Encuentro de Dos Mundos"),
        ("2028-10-31", "2028-10-27", "Día Nacional de las Iglesias Evangélicas y Protestantes"),
        ("2029-10-31", "2029-11-02", "Día Nacional de las Iglesias Evangélicas y Protestantes"),
    ],
)
def test_moved_and_unmoved_holidays(nominal, observed, name):
    nominal_day = date.fromisoformat(nominal)
    observed_day = date.fromisoformat(observed)
    holidays = national_holidays(nominal_day.year)
    assert name in holidays[observed_day]
    if nominal_day != observed_day:
        assert nominal_day not in holidays


@pytest.mark.parametrize("day", ["2024-09-20", "2027-09-17", "2029-09-17"])
def test_independence_additional_holidays(day):
    observed = date.fromisoformat(day)
    assert national_holidays(observed.year)[observed] == ("Feriado adicional de Fiestas Patrias",)


def test_no_new_year_extension_when_january_first_is_saturday():
    assert date(2028, 1, 3) not in national_holidays(2028)
    result = calculate_custom_deadline(date(2027, 12, 31), quantity=1, day_type="habiles_lunes_sabado")
    assert result["due_date"] == "2028-01-03"


@pytest.mark.parametrize(
    "day", ["2024-06-20", "2025-06-20", "2026-06-21", "2027-06-21", "2028-06-20", "2029-06-20", "2030-06-21"],
)
def test_verified_indigenous_peoples_holidays(day):
    observed = date.fromisoformat(day)
    holidays = national_holidays(observed.year)
    recorded = [key for key, names in holidays.items() if "Día Nacional de los Pueblos Indígenas" in names]
    assert recorded == [observed]


def test_trace_skips_sundays_and_non_sunday_holidays_once():
    result = calculate_deadline("cpc_reposicion_ordinaria", trigger_date="2026-03-30")
    assert result["counted_days"] == 5
    assert result["skipped_sundays"] == ["2026-04-05"]
    assert result["skipped_holidays"] == [
        {"date": "2026-04-03", "name": "Viernes Santo"},
        {"date": "2026-04-04", "name": "Sábado Santo"},
    ]
    assert [row["reason"] for row in result["trace"]["omitted_dates"]] == ["feriado", "feriado", "domingo"]

    overlapping = calculate_custom_deadline("2026-06-20", quantity=1, day_type="habiles_lunes_sabado")
    assert overlapping["due_date"] == "2026-06-22"
    assert overlapping["trace"]["omitted_dates"] == [{
        "date": "2026-06-21",
        "reason": "domingo",
        "holiday_names": ["Día Nacional de los Pueblos Indígenas"],
    }]


def test_territorial_holidays_are_counted_once_and_trace_retains_their_sources():
    ayear = frozenset({2026})
    weekend = AdditionalHoliday(date(2026, 4, 4), "Feriado territorial", "Ley de prueba", "Sede de prueba")
    extra = AdditionalHoliday(date(2026, 4, 6), "Feriado extraordinario", "Ley de prueba", "Sede de prueba")
    test_calendar = DeadlineCalendar("prueba-v1", "Sede de prueba", ayear, (weekend, extra))
    result = calculate_deadline("cpc_reposicion_ordinaria", "2026-03-30", calendar=test_calendar)
    assert result["due_date"] == "2026-04-08"
    assert result["calendar_version"] == "prueba-v1"
    trace = result["trace"]["omitted_dates"]
    assert [row["date"] for row in trace] == ["2026-04-03", "2026-04-04", "2026-04-05", "2026-04-06"]
    assert trace[1]["holiday_names"] == ["Sábado Santo", "Feriado territorial"]
    assert trace[1]["additional_holidays"][0]["source"] == "Ley de prueba"


@pytest.mark.parametrize(
    ("deadline_id", "context", "reason"),
    [
        ("cpc_contestacion_ordinario", DeadlineContext(outside_jurisdiction=True), "tabla"),
        ("cpc_oposicion_ejecutivo", DeadlineContext(outside_jurisdiction=True), "territorio"),
        ("cpc_contestacion_ordinario", DeadlineContext(multiple_parties=True), "CPC:260"),
        ("cpc_reposicion_ordinaria", DeadlineContext(procedural_suspension=True), "CPC:64"),
        ("cpc_reposicion_ordinaria", DeadlineContext(court_includes_holidays=True), "CPC:66"),
        ("ctrab_caducidad_despido", DeadlineContext(administrative_claim=True), "90 días hábiles"),
        ("cc_prescripcion_ordinaria", DeadlineContext(prescription_interrupted=True), "prescripción"),
        ("cc_prescripcion_ejecutiva", DeadlineContext(prescription_suspended=True), "prescripción"),
        ("cpc_reposicion_ordinaria", DeadlineContext(ordinary_case_confirmed=False), "hecho decisivo"),
        ("cpc_casacion_forma_fondo", DeadlineContext(special_case=True), "caso especial"),
        ("LEY_19968:58", DeadlineContext(), "cómputo inverso"),
    ],
)
def test_unsupported_contexts_return_review_with_no_end_date(deadline_id, context, reason):
    result = calculate_deadline(deadline_id, "2026-03-30", context=context)
    assert result["status"] == "needs_review"
    assert result["requires_manual_review"] is True
    assert result["end_date"] is result["due_date"] is None
    assert any(reason in value for value in result["review_reasons"])
    assert set(result["review_reasons"]).issubset(result["warnings"])


def test_crossing_missing_national_or_territorial_coverage_requires_review():
    result = calculate_deadline("cpc_reposicion_ordinaria", "2030-12-31")
    assert result["requires_manual_review"] and result["due_date"] is None
    assert "solsticio" in result["warnings"][0] and "2031" in result["warnings"][0]

    test_calendar = DeadlineCalendar("prueba-v1", "Sede de prueba", frozenset({2026}))
    result = calculate_deadline("cpc_reposicion_ordinaria", "2026-12-28", calendar=test_calendar)
    assert result["requires_manual_review"] and result["due_date"] is None
    assert "territorial" in result["warnings"][0] and "2027" in result["warnings"][0]


@pytest.mark.parametrize(
    ("deadline_id", "start", "expected"),
    [
        ("ley_18101_oposicion_monitorio", "2031-12-31", "2032-01-10"),
        ("cpc_abandono_procedimiento", "2031-08-31", "2032-02-29"),
        ("cc_prescripcion_ordinaria", "2028-02-29", "2033-02-28"),
    ],
)
def test_non_business_terms_need_no_holiday_coverage(deadline_id, start, expected):
    assert calculate_deadline(deadline_id, start)["due_date"] == expected


def test_custom_extension_moves_from_nonworking_day_without_counting_it_twice():
    result = calculate_custom_deadline(
        "2026-04-01", quantity=2, day_type="corridos", prorrogable_si_vence_inhabil=True,
    )
    assert result["due_date"] == "2026-04-06"
    assert result["trace"]["unadjusted_end_date"] == "2026-04-03"
    assert result["counted_days"] == 2
    same_basis = calculate_custom_deadline(
        "2026-04-01", quantity=2, day_type="habiles_lunes_sabado",
        prorrogable_si_vence_inhabil=True,
    )
    assert same_basis["due_date"] == same_basis["trace"]["unadjusted_end_date"] == "2026-04-06"


@pytest.mark.parametrize("start", ["2026-02-30", "20260203", "2026-2-03", "2026-02-03T10:00:00", datetime(2026, 2, 3)])
def test_invalid_start_dates_return_invalid_input(start):
    result = calculate_deadline("cpc_reposicion_ordinaria", start)
    assert result["status"] == "invalid_input"
    assert result["end_date"] is result["due_date"] is None
    assert result["invalid_fields"] == ["start_date"]


def test_unknown_id_and_overflow_are_invalid():
    unknown = calculate_deadline("unknown", "2026-01-05")
    assert unknown["status"] == "invalid_input" and unknown["invalid_fields"] == ["deadline_id"]
    result = calculate_custom_deadline("9999-12-31", quantity=1, day_type="calendario_meses")
    assert result["status"] == "invalid_input" and result["due_date"] is None


@pytest.mark.parametrize(("quantity", "day_type", "field"), [(0, "corridos", "quantity"), (True, "corridos", "quantity"), (1, "otro", "day_type")])
def test_invalid_custom_options(quantity, day_type, field):
    result = calculate_custom_deadline("2026-01-05", quantity=quantity, day_type=day_type)
    assert result["status"] == "invalid_input" and result["invalid_fields"] == [field]


def test_stale_catalog_corpus_pair_requires_manual_review(index, monkeypatch):
    monkeypatch.setattr(index, "_corpus_sha256", "0" * 64)
    result = calculate_deadline("cpc_reposicion_ordinaria", "2026-03-30", index=index)
    assert result["status"] == "needs_review"
    assert result["url_bcn"] is result["due_date"] is None
    assert "SHA-256" in result["warnings"][0]
