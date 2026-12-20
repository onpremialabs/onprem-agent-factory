"""#909 — modelos recomendados por defecto: perfil, siembra y tabla documentada coinciden."""
import re
from pathlib import Path

import pytest
import yaml

RAIZ = Path(__file__).resolve().parents[2]
PROYECTOS = RAIZ / "backend" / "projects"

# Única tabla agente -> modelo recomendado; docs/guide/installation.md la repite.
RECOMENDADOS = {
    "investigador": {"ollama": "qwen3.5:9b", "anthropic": "claude-haiku-4-5"},
    "redactor": {"ollama": "qwen3.5:9b", "anthropic": "claude-sonnet-5-5"},
    "revisor": {"ollama": "qwen3.5:9b", "anthropic": "claude-sonnet-5-5"},
    "formateador": {"ollama": "qwen3.5:9b", "anthropic": "claude-haiku-4-5"},
    "citation_judge": {"ollama": "qwen2.5:7b-instruct", "anthropic": "claude-haiku-4-5"},
}


def _cabecera(ruta):
    return yaml.safe_load(ruta.read_text(encoding="utf-8").split("---", 2)[1])


def _perfiles():
    return [(p, _cabecera(p)) for p in sorted(PROYECTOS.glob("*/agents/*.agent.md"))
            if p.stem.removesuffix(".agent") in RECOMENDADOS]


def test_hay_perfiles_recomendados():
    assert {p.name.split(".")[0] for p, _ in _perfiles()} == set(RECOMENDADOS)


@pytest.mark.parametrize("ruta,cab", _perfiles(), ids=lambda v: getattr(v, "parent", None) and f"{v.parent.parent.name}/{v.name}" or "")
def test_perfil_declara_el_modelo_de_la_tabla(ruta, cab):
    esperado = RECOMENDADOS[ruta.name.split(".")[0]]
    assert (cab.get("models") or {}) .get("ollama") == esperado["ollama"], ruta
    assert (cab.get("models") or {}).get("anthropic") == esperado["anthropic"], ruta
    assert cab.get("model") == esperado["ollama"], ruta


def test_el_juez_difiere_del_redactor_en_cada_proveedor():
    for proveedor in ("ollama", "anthropic"):
        assert RECOMENDADOS["citation_judge"][proveedor] != RECOMENDADOS["redactor"][proveedor]


def test_la_documentacion_lleva_la_misma_tabla():
    doc = (RAIZ / "docs" / "guide" / "installation.md").read_text(encoding="utf-8")
    for agente, modelos in RECOMENDADOS.items():
        nombre = "juez de citas" if agente == "citation_judge" else agente
        fila = next((l for l in doc.splitlines() if l.startswith(f"| {nombre} |")), None)
        assert fila, agente
        assert f"`{modelos['ollama']}`" in fila and f"`{modelos['anthropic']}`" in fila, fila


@pytest.mark.asyncio
async def test_sembrar_un_proyecto_nuevo_deja_los_modelos_recomendados():
    from app.shared.agents_seed import _agents_from_template

    for slug in ("paper-cientifico", "publicaciones"):
        for agente in _agents_from_template(slug):
            if agente["slug"] in RECOMENDADOS:
                assert agente["model"] == RECOMENDADOS[agente["slug"]]["ollama"], (slug, agente["slug"])
