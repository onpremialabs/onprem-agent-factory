"""¿La cita apunta al trabajo del que habla la frase? (#938).

Determinista y sin LLM. Caso que lo motiva: el Redactor describe InjecAgent y cita a otra
fuente que solo **menciona** InjecAgent, aunque InjecAgent tiene su propia entrada en las
referencias. El solape léxico lo da por bueno (la fuente citada nombra el trabajo) y el juez,
que solo ve el fragmento, también.

Regla: si la afirmación nombra un trabajo que es **otra** referencia del manuscrito, y no
nombra la fuente que cita, la cita probablemente va a la fuente equivocada. Se devuelve a
revisión humana (no se rechaza): «Frente a InjecAgent, X propone…» con cita a X es legítimo
si la frase nombra a X, y el autor puede confirmar los demás casos.

Cómo se nombra un trabajo (`work_names`):

* el **nombre propio del título**: sus palabras con mayúsculas internas o siglas
  («InjecAgent», «AgentDojo», «WASP»), salvo siglas genéricas del campo (LLM, RAG…);
* el **primer autor** seguido de «et al.», «and», «y», «&» o del año («Zhan et al.»,
  «Zhan (2024)»).

Un nombre que comparten dos referencias no identifica a ninguna y se ignora.
"""
from __future__ import annotations

import re
import unicodedata
from typing import Any, Iterable, Mapping, Optional

#: Siglas y palabras comunes del campo que no identifican un trabajo concreto.
_GENERIC = frozenset(
    "AI ML NLP LLM LLMS GPT RAG API APIS HTTP HTML PDF JSON SQL GPU CPU URL USA UK EU "
    "IEEE ACM NIST ISO OWASP MCP RL DL CNN RNN QA KG IR UI UX OS IT IOT SDK CLI".split()
)
_WORD = re.compile(r"[A-Za-z][A-Za-z0-9\-]*[A-Za-z0-9]|[A-Za-z]")
_INNER_CAPS = re.compile(r"^[A-Z]?[a-z0-9]+(?:[A-Z][a-z0-9]*)+$|^[A-Z][a-z]+[A-Z][A-Za-z0-9]*$")
_ACRONYM = re.compile(r"^[A-Z][A-Z0-9\-]{2,}$")
_AUTHOR_TAIL = r"(?:\s+et\s+al\b|\s+and\s|\s+y\s|\s*&|\s*\(\s*\d{4}|,\s*\d{4})"


def _fold(text: str) -> str:
    return unicodedata.normalize("NFKD", text or "").encode("ascii", "ignore").decode()


def _get(obj: Any, name: str) -> Any:
    return obj.get(name) if isinstance(obj, Mapping) else getattr(obj, name, None)


def _first_author_surname(authors: Any) -> str:
    if isinstance(authors, (list, tuple)):
        primero = str(authors[0]) if authors else ""
    else:
        primero = re.split(r";|\band\b|\n", str(authors or ""))[0]
    primero = primero.strip()
    if not primero:
        return ""
    if "," in primero:  # «Zhan, Qiusi»
        return primero.split(",")[0].strip()
    partes = primero.split()
    return partes[-1].strip(".") if partes else ""


def work_names(source: Any) -> dict[str, set[str]]:
    """`{"titles": {...}, "authors": {...}}`: cómo puede nombrarse este trabajo en una frase."""
    titulo = _fold(str(_get(source, "title") or _get(source, "doc_title") or "")).strip()
    titulos: set[str] = set()
    palabras = _WORD.findall(titulo)
    # Un título todo en mayúsculas no distingue siglas de palabras: no aporta nombres.
    en_mayusculas = sum(p.isupper() for p in palabras) > len(palabras) / 2
    for palabra in palabras:
        if palabra.upper() in _GENERIC:
            continue
        if _INNER_CAPS.match(palabra) or (_ACRONYM.match(palabra) and not en_mayusculas):
            titulos.add(palabra)
    autor = _fold(_first_author_surname(_get(source, "authors") or _get(source, "doc_authors")))
    return {"titles": titulos, "authors": {autor} if len(autor) >= 2 else set()}


def _mentions(claim: str, names: Mapping[str, set[str]]) -> set[str]:
    texto = _fold(claim or "")
    hallados = set()
    for nombre in names.get("titles", ()):
        if re.search(rf"(?<![A-Za-z0-9]){re.escape(nombre)}(?![A-Za-z0-9])", texto):
            hallados.add(nombre)
    for apellido in names.get("authors", ()):
        if re.search(rf"\b{re.escape(apellido)}{_AUTHOR_TAIL}", texto):
            hallados.add(apellido)
    return hallados


def _unique_names(sources: list) -> dict[str, dict[str, set[str]]]:
    """Nombres de cada referencia por `doc_id`, sin los que comparte con otra."""
    por_doc = {str(_get(s, "doc_id")): work_names(s) for s in sources if _get(s, "doc_id")}
    cuenta: dict[str, int] = {}
    for nombres in por_doc.values():
        for n in nombres["titles"] | nombres["authors"]:
            cuenta[n] = cuenta.get(n, 0) + 1
    return {
        doc: {k: {n for n in v if cuenta[n] == 1} for k, v in nombres.items()}
        for doc, nombres in por_doc.items()
    }


class AttributionIndex:
    """Nombres de las referencias del manuscrito, para comprobar muchas citas."""

    def __init__(self, sources: Optional[Iterable[Any]]):
        self._sources = {str(_get(s, "doc_id")): s for s in (sources or []) if _get(s, "doc_id")}
        self._names = _unique_names(list(self._sources.values()))

    def misattributed(self, claim: Optional[str], cited_doc_id: Optional[str]) -> list[dict]:
        """Otras referencias que la frase nombra sin nombrar a la citada. Vacío si no hay.

        Cada elemento: `{"doc_id", "title", "names"}` de la referencia que debería citarse.
        """
        citado = str(cited_doc_id or "")
        if not claim or citado not in self._names:
            return []
        if _mentions(claim, self._names[citado]):
            return []  # nombra la fuente citada: probablemente compara, no atribuye mal
        otras = []
        for doc, nombres in self._names.items():
            if doc == citado:
                continue
            hallados = _mentions(claim, nombres)
            if hallados:
                otras.append({"doc_id": doc, "title": str(_get(self._sources[doc], "title")
                                                         or _get(self._sources[doc], "doc_title") or ""),
                              "names": sorted(hallados)})
        return otras

    def check_citations(self, citations: Iterable[Mapping[str, Any]]) -> list[dict]:
        """Citas leídas del borrador (`cite_id`, `claim`, `doc_id`) que van a otra fuente.

        Cada elemento: `{"cite_id", "claim", "doc_id", "should_cite": [{"doc_id", "title"}],
        "names"}`. Una misma frase y marcador se informa una vez.
        """
        out, vistos = [], set()
        for c in citations or []:
            clave = (c.get("cite_id"), c.get("claim"))
            if clave in vistos:
                continue
            vistos.add(clave)
            otras = self.misattributed(c.get("claim"), c.get("doc_id"))
            if otras:
                out.append({
                    "cite_id": c.get("cite_id"), "claim": str(c.get("claim") or "")[:300],
                    "doc_id": c.get("doc_id"),
                    "should_cite": [{"doc_id": o["doc_id"], "title": o["title"]} for o in otras],
                    "names": sorted({n for o in otras for n in o["names"]}),
                })
        return out

    def label(self, doc_id: Optional[str]) -> str:
        """«Título (Autor)» de la fuente, para el juez. Vacío si no está."""
        s = self._sources.get(str(doc_id or ""))
        if s is None:
            return ""
        titulo = str(_get(s, "title") or _get(s, "doc_title") or "").strip()
        autor = _first_author_surname(_get(s, "authors") or _get(s, "doc_authors"))
        anio = str(_get(s, "year") or "").strip()
        extra = ", ".join(p for p in (autor and f"{autor} et al.", anio) if p)
        return f"{titulo} ({extra})" if extra else titulo
