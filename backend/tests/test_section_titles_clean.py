"""#888: los títulos de sección son los de la plantilla, sin la regla del origen pegada."""
import re

import pytest

from app.modules.agents.adapters import redactor
from app.modules.agents.domain import pipeline_templates
from app.platform import paper_type_rules

SUCIO = """# Título

## Resumen — solo resume las demás secciones: no añadas nada que no esté en ellas
Texto del resumen.

## Problema — de las fuentes: apóyate en los fragmentos citables y cítalos con [F#]
El problema [F1].

## Trabajo relacionado y brecha (de las fuentes)
Lo existente [F2].

## Evidencia preliminar — solo del material del autor (NO la escribas: el autor no aportó mediciones)
(Esta sección se omite según las instrucciones.)

## Diseño propuesto — solo del material del autor: no añadas hechos
El diseño.

## Plan de validación
El plan.

## Riesgos y limitaciones
Los riesgos.
"""


@pytest.fixture(scope="module")
def tipo():
    return pipeline_templates.package("paper-cientifico").paper_types.get("design_proposal")


@pytest.mark.parametrize("language", ["es", "en"])
@pytest.mark.parametrize("medidas", [None, True, False])
def test_el_prompt_separa_titulo_y_regla(tipo, language, medidas):
    bloque = redactor._type_block(tipo, language, medidas)
    titulos = [paper_type_rules.title(s, language) for s in paper_type_rules.written_sections(tipo)]
    encabezados = [l for l in bloque.split("\n") if l.startswith("## ")]
    assert encabezados == [f"## {t}" for t in titulos]  # solo el título, nada pegado
    assert not any("—" in l for l in encabezados)
    assert all(f"- {t}:" in bloque for t in titulos)  # la regla va aparte


def test_normaliza_titulos_con_la_regla_pegada(tipo):
    texto, rep = paper_type_rules.normalize_sections(SUCIO, tipo, "es")
    titulos = re.findall(r"^## (.+)$", texto, re.MULTILINE)
    assert titulos == ["Resumen", "Problema", "Trabajo relacionado y brecha", "Diseño propuesto",
                       "Plan de validación", "Riesgos y limitaciones"]
    assert len(rep["renamed"]) == 4
    assert "Texto del resumen." in texto and "El diseño." in texto


def test_omite_la_opcional_con_metacomentario(tipo):
    texto, rep = paper_type_rules.normalize_sections(SUCIO, tipo, "es")
    assert rep["omitted"] == ["Evidencia preliminar"]
    assert "Evidencia preliminar" not in texto and "se omite" not in texto


def test_omite_la_opcional_solo_con_metacomentario_en_el_cuerpo(tipo):
    t = "## Problema\nX [F1].\n\n## Evidencia preliminar\nNo se aportaron mediciones, se omite.\n\n## Diseño propuesto\nD.\n"
    texto, rep = paper_type_rules.normalize_sections(t, tipo, "es")
    assert rep["omitted"] == ["Evidencia preliminar"] and "mediciones" not in texto


def test_no_toca_una_opcional_con_contenido_ni_un_titulo_limpio(tipo):
    t = ("## Resumen\nR.\n\n## Evidencia preliminar\n" + "Se midió la latencia del sistema. " * 5 +
         "\n\n## Resumen ejecutivo\nX.\n")
    texto, rep = paper_type_rules.normalize_sections(t, tipo, "es")
    assert texto == t and rep == {"renamed": [], "omitted": []}


def test_respeta_el_idioma_y_el_alias(tipo):
    texto, _ = paper_type_rules.normalize_sections(
        "## Abstract — only summarise the rest\nA.\n\n## Related work (from sources)\nB.\n", tipo, "en")
    assert re.findall(r"^## (.+)$", texto, re.MULTILINE) == ["Abstract", "Related work"]


def test_title_issues_para_el_revisor(tipo):
    assert paper_type_rules.title_issues(SUCIO, tipo)
    limpio, _ = paper_type_rules.normalize_sections(SUCIO, tipo, "es")
    assert paper_type_rules.title_issues(limpio, tipo) == []
