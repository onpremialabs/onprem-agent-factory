"""#938 — una cita debe apuntar al trabajo que describe la frase, no a otra fuente que lo menciona.

Sin red ni LLM: el criterio es determinista (`publication_gate/attribution.py`) y el juez y el
Revisor se prueban con dobles.
"""
import asyncio
from datetime import datetime

import pytest

from app.platform.publication_gate import citation_judge
from app.platform.publication_gate.attribution import AttributionIndex, work_names
from app.platform.publication_gate.citation_support import check_citation_support
from app.platform.publication_gate.types import CriterionStatus

NIAN = {"doc_id": "nian", "title": "Auditable Agents: Accountability Records for Autonomous LLM Agents",
        "authors": "Nian, Wei; Li, Xin", "year": 2026}
ZHAN = {"doc_id": "zhan", "authors": ["Qiusi Zhan", "Zhixiang Liang"], "year": 2024,
        "title": "InjecAgent: Benchmarking Indirect Prompt Injections in Tool-Integrated Large Language Model Agents"}
EVTIMOV = {"doc_id": "evt", "title": "WASP: A Benchmark for Web Agent Security Against Prompt Injection Attacks",
           "authors": "Ivan Evtimov; Arman Zharmagambetov", "year": 2025}
BEURER = {"doc_id": "bk", "title": "Design Patterns for Securing LLM Agents against Prompt Injections",
          "authors": "Luca Beurer-Kellner; Florian Tramèr", "year": 2025}
FUENTES = [NIAN, ZHAN, EVTIMOV, BEURER]

FRASE_MAL = "Benchmarks such as InjecAgent and WASP measure indirect prompt injection in tool-using agents."
EXTRACTO = ("Benchmarks such as InjecAgent and WASP measure indirect prompt injection in tool-using agents, "
            "but none records who authorised each action.")


# ── Nombres de un trabajo ──────────────────────────────────────────────────

def test_nombres_del_titulo_y_del_primer_autor():
    assert work_names(ZHAN) == {"titles": {"InjecAgent"}, "authors": {"Zhan"}}
    assert work_names(EVTIMOV) == {"titles": {"WASP"}, "authors": {"Evtimov"}}
    assert work_names(NIAN) == {"titles": set(), "authors": {"Nian"}}   # LLM es genérica
    assert work_names(BEURER)["authors"] == {"Beurer-Kellner"}


def test_un_titulo_en_mayusculas_no_aporta_siglas():
    assert work_names({"title": "DEEP LEARNING FOR AGENTS", "authors": "Ana Perez"})["titles"] == set()


# ── Detección ──────────────────────────────────────────────────────────────

def test_frase_que_describe_otras_referencias_y_cita_a_la_que_las_menciona():
    otras = AttributionIndex(FUENTES).misattributed(FRASE_MAL, "nian")
    assert {o["doc_id"] for o in otras} == {"zhan", "evt"}
    assert sorted(n for o in otras for n in o["names"]) == ["InjecAgent", "WASP"]


@pytest.mark.parametrize("frase", [
    "Beurer-Kellner et al. propose design patterns that constrain what an agent can do.",
    "Design patterns against prompt injection were proposed by Beurer-Kellner (2025).",
])
def test_el_primer_autor_de_otra_referencia_tambien_cuenta(frase):
    assert [o["doc_id"] for o in AttributionIndex(FUENTES).misattributed(frase, "nian")] == ["bk"]


@pytest.mark.parametrize("frase,citada", [
    ("Unlike InjecAgent, Nian et al. focus on accountability records.", "nian"),  # nombra la citada
    ("InjecAgent benchmarks indirect prompt injection in tool-using agents.", "zhan"),  # es la citada
    ("Auditable agents need tamper-evident records of each action.", "nian"),  # no nombra a nadie
    ("Wasp colonies are a common metaphor for swarms.", "nian"),  # no es la sigla
])
def test_sin_falsos_positivos(frase, citada):
    assert AttributionIndex(FUENTES).misattributed(frase, citada) == []


def test_un_nombre_compartido_no_identifica_a_ninguna_referencia():
    otra_wasp = {"doc_id": "evt2", "title": "WASP Revisited: Stronger Attacks", "authors": "Kim, Lee"}
    assert AttributionIndex(FUENTES + [otra_wasp]).misattributed(
        "WASP measures prompt injection against web agents.", "nian") == []


def test_sin_fuentes_o_con_fuente_desconocida_no_objeta():
    assert AttributionIndex(None).misattributed(FRASE_MAL, "nian") == []
    assert AttributionIndex(FUENTES).misattributed(FRASE_MAL, "otra") == []


def test_check_citations_agrupa_por_frase_y_marcador():
    citas = [{"cite_id": "F1", "claim": FRASE_MAL, "doc_id": "nian"}] * 2
    out = AttributionIndex(FUENTES).check_citations(citas)
    assert len(out) == 1 and out[0]["cite_id"] == "F1"
    assert {o["doc_id"] for o in out[0]["should_cite"]} == {"zhan", "evt"}


# ── Compuerta ──────────────────────────────────────────────────────────────

def _enlace(**extra):
    return {"citation_key": "F1", "claim_index": 0, "claim": FRASE_MAL, "doc_id": "nian",
            "excerpt": EXTRACTO, **extra}


def test_la_compuerta_devuelve_la_cita_a_revision_humana():
    texto = f"{FRASE_MAL} [F1]"
    r = check_citation_support(texto, [_enlace()], sources=FUENTES)
    assert r.status == CriterionStatus.NOT_VERIFIED
    (e,) = r.evidence
    assert e["reason"] == "misattributed" and e["needs_human_review"] is True
    assert {s["doc_id"] for s in e["should_cite"]} == {"zhan", "evt"}
    # Sin las referencias el solape la daba por buena: es el fallo de #938.
    assert check_citation_support(texto, [_enlace()]).status == CriterionStatus.PASSED


def test_la_confirmacion_del_autor_la_rescata():
    r = check_citation_support(f"{FRASE_MAL} [F1]", [_enlace(confirmed_at=datetime(2026, 12, 29))],
                               sources=FUENTES)
    assert r.status == CriterionStatus.PASSED


def test_la_compuerta_recibe_las_referencias():
    from pathlib import Path

    from app.platform.publication_gate import gate
    assert "sources=sources" in Path(gate.__file__).read_text(encoding="utf-8")


# ── Juez ───────────────────────────────────────────────────────────────────

def test_el_juez_sabe_que_fuente_se_cita(monkeypatch):
    monkeypatch.setattr(citation_judge, "resolve_judge",
                        lambda _s=None: citation_judge.JudgeSetup("juez", 0.0, "redactor"))
    prompts = []

    async def llamada(prompt, **kw):
        prompts.append((prompt, kw["system_prompt"]))
        return '{"verdict": "unsupported", "rationale": "describe InjecAgent, no a Nian"}'

    enlace = _enlace()
    n = asyncio.run(citation_judge.judge_links([enlace], 0.25, call=llamada, sources=FUENTES))
    assert n == 1 and enlace["status"] == "unsupported"
    prompt, sistema = prompts[0]
    assert "<<FUENTE CITADA>>" in prompt and "Auditable Agents" in prompt and "Nian et al., 2026" in prompt
    assert "solo menciona" in sistema


def test_sin_referencias_el_prompt_del_juez_no_cambia():
    assert "FUENTE CITADA" not in citation_judge._build_prompt("a", "b")


# ── Revisor ────────────────────────────────────────────────────────────────

def test_el_revisor_recibe_el_aviso_y_lo_deja_en_el_feedback(monkeypatch):
    import app.modules.agents.adapters.revisor as revisor

    prompts = []

    async def llm(prompt, **kw):
        prompts.append(prompt)
        return '{"approval_score": 85, "coherent": true, "feedback": ["Bien."]}'

    monkeypatch.setattr(revisor, "call_llm", llm)
    mal = AttributionIndex(FUENTES).check_citations(
        [{"cite_id": "F1", "claim": FRASE_MAL, "doc_id": "nian"}])
    out = asyncio.run(revisor.run_revisor({
        "draft_text": f"{FRASE_MAL} [F1]", "loop_count": 0, "agent_settings": {},
        "citation_check": {"misattributed_citations": mal},
    }))
    assert "has its own reference" in prompts[0] and "InjecAgent" in prompts[0]
    extra = [f for f in out["feedback"] if "propia referencia" in f]
    assert len(extra) == 1 and "[F1]" in extra[0] and "InjecAgent" in extra[0]


def test_el_redactor_deja_la_comprobacion_para_el_revisor():
    # El Redactor la calcula sobre sus citas leídas y la pasa en `citation_check`, que es lo
    # que lee el Revisor; el comportamiento se prueba arriba con `check_citations`.
    from pathlib import Path

    import app.modules.agents.adapters.redactor as redactor
    fuente = Path(redactor.__file__).read_text(encoding="utf-8")
    assert 'comprobacion["misattributed_citations"]' in fuente
    assert "check_citations(leidas[\"citations\"])" in fuente
