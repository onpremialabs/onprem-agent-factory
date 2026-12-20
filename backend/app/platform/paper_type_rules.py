"""Lo que el tipo de paper cambia en una ejecución (SPEC-046 / T34.3).

El Investigador, el Redactor, el Revisor, la composición del manuscrito y la compuerta leen
de aquí. Nada nombra un tipo ni una sección concretos: todo sale de `paper_types` en
`template.yaml`. El tipo por defecto (y un proyecto sin tipos) es `None`: cada quien hace
lo de siempre (AC3).
"""
from __future__ import annotations

import re
from typing import Any, List, Mapping, Optional

from app.platform.projects.paper_types import ORIGIN_LITERATURE, PaperSection, PaperType

ORIGIN_AUTHOR = "author"
ORIGIN_SUMMARY = "summary"
ORIGIN_BIBLIOGRAPHY = "bibliography"

#: Rótulo de la cabecera que declara el tipo en el manuscrito (AC6).
_DECLARATION_LABELS = {"es": "Tipo de paper", "en": "Paper type"}
_DECLARATION = re.compile(r"^\s*[*_]{0,2}(?:Tipo de paper|Paper type)\s*:", re.IGNORECASE)
_SECTION_HEADING = re.compile(r"^ {0,3}#{2,6}\s")
_TITLE_HEADING = re.compile(r"^ {0,3}#\s")


def full_type(package: Any, type_id: Optional[str]) -> Optional[PaperType]:
    """El tipo que cambia el comportamiento, o `None` si es el de por defecto o no hay tipos.

    `KeyError` si `type_id` no está declarado.
    """
    types = getattr(package, "paper_types", None)
    if types is None or type_id is None or type_id == types.default:
        return None
    return types.get(type_id)


def type_of_state(state: Mapping[str, Any]) -> Optional[PaperType]:
    """El tipo de la ejecución (`AgentState.paper_type`), resuelto contra su plantilla."""
    if not state.get("paper_type"):
        return None
    from app.modules.agents.domain import pipeline_templates  # perezoso: evita un ciclo de imports
    from app.platform.projects.resolution import slug_from_state

    return full_type(pipeline_templates.package(slug_from_state(state)), state["paper_type"])


def title(section: PaperSection, language: str) -> str:
    """Título con el que se escribe la sección en ese idioma."""
    return (section.titles.get(language) or section.titles["es"])[0]


def written_sections(paper_type: PaperType) -> List[PaperSection]:
    """Las que escribe el Redactor: todas menos la bibliografía, que añade el sistema."""
    return [s for s in paper_type.sections if s.origin != ORIGIN_BIBLIOGRAPHY]


def literature_sections(paper_type: PaperType) -> List[PaperSection]:
    return [s for s in paper_type.sections if s.origin == ORIGIN_LITERATURE]


def declaration_line(paper_type: PaperType, language: str = "es") -> str:
    label = _DECLARATION_LABELS.get(language, _DECLARATION_LABELS["es"])
    return f"**{label}:** {paper_type.name}"


def _header_end(lines: List[str]) -> int:
    """Primera línea de sección (`##`): lo anterior es la cabecera del manuscrito."""
    return next((i for i, l in enumerate(lines) if _SECTION_HEADING.match(l)), len(lines))


def declares_type(text: str, paper_type: PaperType) -> bool:
    lines = (text or "").split("\n")
    accepted = {declaration_line(paper_type, lang).replace("*", "").strip().lower()
                for lang in _DECLARATION_LABELS}
    return any(l.replace("*", "").strip().lower() in accepted for l in lines[:_header_end(lines)])


def declare_type(text: str, paper_type: PaperType, language: str = "es") -> str:
    """Pone la declaración del tipo en la cabecera, tras el título si lo hay. Idempotente.

    Sustituye cualquier declaración que hubiera en la cabecera: la pone el sistema, no el modelo.
    """
    lines = (text or "").split("\n")
    end = _header_end(lines)
    head = [l for l in lines[:end] if not _DECLARATION.match(l)]
    rest = head + lines[end:]
    at = next((i + 1 for i, l in enumerate(head) if _TITLE_HEADING.match(l)), 0)
    before, after = rest[:at], rest[at:]
    while after and not after[0].strip():
        after = after[1:]
    while before and not before[-1].strip():
        before = before[:-1]
    block = (before + [""] if before else []) + [declaration_line(paper_type, language), ""]
    return "\n".join(block + after)


def output_language(state: Mapping[str, Any]) -> str:
    """El idioma en que escribe el Redactor (#803)."""
    config = (state.get("agent_settings") or {}).get("redactor") or {}
    return (config.get("output_language") or "es").lower()


def review_frame(paper_type: PaperType) -> str:
    """Lo que se le dice al Revisor del tipo: estructura, criterios propios y que no puntúa resultados.

    Los criterios salen de `review_criteria` de la plantilla (SPEC-046/AC19): en un tipo sin
    resultados se juzga lo que el tipo declara y nada de lo que un estudio empírico exigiría.
    """
    sections = ", ".join(
        title(s, "es") + (" (optional)" if s.optional else "") for s in paper_type.sections
    )
    forbidden = ", ".join(title(f, "es") for f in paper_type.forbidden_sections)
    text = f"Paper type: {paper_type.name}. Sections, in this order: {sections}."
    if forbidden:
        text += f" It must NOT have these sections, so do not ask for them: {forbidden}."
    if paper_type.review_criteria:
        text += (
            " Judge the draft on these criteria for this type: "
            + " ".join(f"({i}) {c.strip()}" for i, c in enumerate(paper_type.review_criteria, 1))
        )
    if paper_type.forbidden_sections:
        text += (
            " This type reports no results: do not score results, do not penalise their absence "
            "and do not ask for experiments, measurements or statistics that the author did not give."
        )
    return text


# ── Títulos exactos (#888) ────────────────────────────────────────────────────
# Un modelo pequeño copia la regla de la sección al encabezado («## Resumen — solo resume…») o
# escribe una sección opcional sin material con un metacomentario. El prompt ya separa título y
# regla, pero no se depende de él: esto lo corrige de forma determinista antes de la compuerta.

_H2 = re.compile(r"^ {0,3}##(?!#)\s+(.*?)\s*#*\s*$")
_ANY_H1_H2 = re.compile(r"^ {0,3}#{1,2}(?!#)\s")
_ADDED = re.compile(r"^\s*(?:[—–:;,.(\[]|-(?:\s|-))")
_META = re.compile(
    r"no la escribas|do not write|do not include|se omite|omitid|omitted|\bomit|omítela|"
    r"no se (?:escribe|incluye|aplica)|seg[uú]n las instrucciones|as per (?:the )?instructions|"
    r"per the instructions|not written|no aport|did not (?:provide|give)|no data", re.IGNORECASE)
_META_MAX_WORDS = 80


def _bare(text: str) -> str:
    return " ".join(text.replace("*", "").replace("_", " ").split()).rstrip(":").casefold()


def _aliases(paper_type: PaperType):
    """(alias normalizado, alias tal como se declara, sección), del más largo al más corto."""
    found = [(_bare(t), t, s) for s in paper_type.sections for ts in s.titles.values() for t in ts]
    return sorted(found, key=lambda a: -len(a[0]))


def _match_heading(heading: str, aliases):
    """`(sección, alias, texto_añadido)`; `texto_añadido` vacío si el título es exacto. `None` si no es del tipo."""
    clean = " ".join(heading.replace("**", "").split())
    low = clean.casefold()
    for norm, original, section in aliases:
        if _bare(clean) == norm:
            return section, original, ""
        if low.startswith(norm) and _ADDED.match(clean[len(norm):]):
            return section, original, clean[len(norm):].strip()
    return None


def title_issues(text: str, paper_type: PaperType) -> List[str]:
    """Encabezados que empiezan por un título del tipo pero llevan texto añadido."""
    aliases = _aliases(paper_type)
    issues = []
    for line in (text or "").split("\n"):
        m = _H2.match(line)
        if m:
            hit = _match_heading(m.group(1), aliases)
            if hit and hit[2]:
                issues.append(m.group(1).strip())
    return issues


def normalize_sections(text: str, paper_type: PaperType, language: str = "es"):
    """Deja los títulos como los declara la plantilla y quita las opcionales sin material.

    Devuelve `(texto, {"renamed": [(antes, después)], "omitted": [título]})`. Solo toca encabezados
    `##` que *empiezan* por el título de una sección del tipo seguido de un separador (« — …»,
    « (…)», «: …»): «Resumen ejecutivo» no se toca.
    """
    aliases = _aliases(paper_type)
    lines = (text or "").split("\n")
    renamed: List[Any] = []
    omitted: List[str] = []
    out: List[str] = []
    i = 0
    while i < len(lines):
        m = _H2.match(lines[i])
        hit = _match_heading(m.group(1), aliases) if m else None
        if not hit:
            out.append(lines[i])
            i += 1
            continue
        section, alias, added = hit
        end = next((j for j in range(i + 1, len(lines)) if _ANY_H1_H2.match(lines[j])), len(lines))
        body = "\n".join(lines[i + 1:end]).strip()
        if section.optional and (
                (added and _META.search(added))
                or not body
                or (len(body.split()) <= _META_MAX_WORDS and _META.search(body))):
            omitted.append(title(section, language))
            i = end
            continue
        if added:
            declared = [t for t in section.titles.get(language, ()) if _bare(t) == _bare(alias)]
            name = declared[0] if declared else title(section, language)
            renamed.append((m.group(1).strip(), name))
            out.append(f"## {name}")
        else:
            out.append(lines[i])
        i += 1
    return "\n".join(out), {"renamed": renamed, "omitted": omitted}
