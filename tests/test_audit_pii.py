"""Tests for the deterministic PII scanner and dataset audit helpers."""

from __future__ import annotations

from pathlib import Path

from legal_eval.audit import near_duplicates, shingles, taxonomy_digit_leaks
from legal_eval.pii import find_pii, is_valid_rut, redact, residual_pii, rut_check_digit

ROOT = Path(__file__).resolve().parents[1]


def test_rut_check_digit():
    assert rut_check_digit("11111111") == "1"
    assert rut_check_digit("76086428") == "5"
    assert is_valid_rut("11.111.111-1") and is_valid_rut("76086428-5")
    assert not is_valid_rut("11.111.111-2")


def test_redaction_removes_identifiers_and_named_parties():
    text = (
        "Comparece don Juan Andrés Pérez Soto, RUT 11.111.111-1, domiciliado en calle Los Aromos N° 1234, "
        "correo jperez@example.cl, teléfono +56 9 8765 4321, contra BANCO DEL ESTADO DE CHILE. "
        "Causa caratulada PÉREZ con FISCO DE CHILE."
    )
    redacted, counts = redact(text)
    for leaked in ("11.111.111-1", "jperez@", "8765", "Los Aromos", "Juan Andrés", "PÉREZ"):
        assert leaked not in redacted
    assert "FISCO DE CHILE" in redacted and "BANCO DEL ESTADO" in redacted
    assert counts["rut"] == counts["email"] == counts["phone"] == 1
    assert residual_pii(redacted) == []


def test_capitalised_honorifics_are_redacted():
    redacted, counts = redact("Sr. Juan Pérez González solicita. Doña María Soto Díaz y DON PEDRO ROJAS comparecen.")
    for leaked in ("Juan", "María", "PEDRO"):
        assert leaked not in redacted
    assert counts["person"] == 3
    redacted, _ = redact("sumarios contra las docentes Rosa Tapia Muñoz y Elena Vera Lagos. Señala")
    assert "Rosa" not in redacted and "Lagos" not in redacted
    redacted, _ = redact("comité paritario en la empresa Luis Alberto Mena Rivas (Agro Mena), con faenas")
    assert "Mena Rivas" not in redacted
    assert "Viña Concha y Toro" in redact("la empresa Viña Concha y Toro informa")[0]


def test_known_names_are_redacted_everywhere():
    redacted, counts = redact("La recurrente MARÍA LÓPEZ alega. Luego, María López insiste.", known_names=("María López",))
    assert "López" not in redacted and counts["person"] >= 2


def test_institutions_are_not_people():
    assert not [m for m in find_pii("recurrido Servicio de Impuestos Internos") if m.kind == "person"]


def test_near_duplicate_detection_uses_shingles():
    base = "el demandado no pagó las rentas de arrendamiento de los meses de marzo abril y mayo del año en curso"
    items = [("a", "1", base), ("b", "2", base + " según consta"), ("b", "3", "texto completamente distinto sobre otra materia procesal civil")]
    pairs = near_duplicates(items, threshold=0.8)
    assert [(p[1], p[3]) for p in pairs] == [("1", "2")]
    assert len(shingles("uno dos")) == 1


def test_shipped_taxonomies_have_no_digit_leaks():
    for name in ("taxonomy.yaml", "taxonomy_v2.yaml"):
        assert taxonomy_digit_leaks(ROOT / "configs" / name) == []
