"""Texto completo de una ficha de biblioteca: PDF de acceso abierto o subido a mano (SPEC-034 / T22.10 / AC11).

Al **aceptar** un candidato cuya base informa una URL de acceso abierto, se intenta
descargar el PDF y se indexa; la ficha queda `text_status=full_text`. Si no hay URL o algo
falla (red, destino bloqueado, no es un PDF, es demasiado grande, no tiene texto, el índice
no responde), la ficha se acepta igualmente como `abstract_only` («solo resumen»): la
aceptación **nunca** falla por esto. Subir el PDF después la pasa a `full_text`.

Una ficha que se queda en «solo resumen» indexa su **resumen y metadatos** como un documento
corto (#937): sin vectores en Qdrant el Investigador, que recupera por RAG, no la veía nunca y
no se citaba aunque estuviera aceptada o marcada «imprescindible». El texto indexado empieza
por `ABSTRACT_ONLY_MARK` para que el Redactor no le atribuya detalles que no están.

Reglas que no se negocian:

* La descarga sale **solo** por `egress.safe_get` (`quien="literature_discovery"`): IP
  resuelta, redirecciones revalidadas. Sin cliente HTTP propio.
* **Solo** se usa `open_access_url`, la que informa la base. No se prueba ninguna otra URL
  (la del registro, `doi.org`, espejos) ni se elude un paywall: si la URL de acceso abierto
  devuelve una página en vez de un PDF, es un fallo y la ficha queda en «solo resumen».
* El contenido se valida como una subida manual (`uploads.validate_upload`: extensión y
  *magic bytes*), más tipo de contenido y tamaño.
"""
from __future__ import annotations

import logging
import uuid
from typing import Any, Dict, Optional, Tuple
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.library_document import LibraryDocumentModel, TextStatus
from app.platform import egress, library
from app.platform.project_context import ProjectContext

logger = logging.getLogger(__name__)

QUIEN = "literature_discovery"
#: Mismo tope que la subida manual.
MAX_PDF_BYTES = 10 * 1024 * 1024
_PDF_CONTENT_TYPES = {"application/pdf", "application/x-pdf", "application/octet-stream",
                      "binary/octet-stream"}

#: Resultados de `accept_with_fulltext` (`fulltext`).
FULL_TEXT = "full_text"
NO_OPEN_ACCESS_URL = "no_open_access_url"
ALREADY_FULL_TEXT = "already_full_text"
FAILED = "download_failed"

#: Cabecera del documento que se indexa con el resumen (#937). Viaja con el fragmento hasta el
#: material del Redactor.
ABSTRACT_ONLY_MARK = (
    "[Solo resumen: no hay texto completo de esta fuente; no le atribuyas nada que no esté aquí]"
)


class FulltextError(Exception):
    """No se pudo obtener o indexar el texto completo; el mensaje es el motivo legible."""


async def fetch_open_access_pdf(url: str) -> bytes:
    """Descarga el PDF de acceso abierto por `safe_get` y lo valida. Levanta `FulltextError`."""
    try:
        resp = await egress.safe_get(url, quien=QUIEN, timeout=30.0,
                                     headers={"Accept": "application/pdf"})
    except Exception as error:  # egreso bloqueado, red, redirecciones de más…
        raise FulltextError(f"descarga fallida: {type(error).__name__}") from error
    if getattr(resp, "status_code", 0) != 200:
        raise FulltextError(f"la URL respondió {getattr(resp, 'status_code', '?')}")
    headers = getattr(resp, "headers", None) or {}
    tipo = str(headers.get("content-type", "")).split(";")[0].strip().lower()
    if tipo and tipo not in _PDF_CONTENT_TYPES:
        raise FulltextError(f"la URL no sirve un PDF (tipo {tipo})")
    declarado = str(headers.get("content-length", "")).strip()
    if declarado.isdigit() and int(declarado) > MAX_PDF_BYTES:
        raise FulltextError("el PDF supera el tamaño máximo")
    raw = getattr(resp, "content", b"") or b""
    if len(raw) > MAX_PDF_BYTES:
        raise FulltextError("el PDF supera el tamaño máximo")
    from fastapi import HTTPException

    from app.platform.uploads import validate_upload
    try:
        validate_upload("open-access.pdf", raw, {".pdf"})
    except HTTPException as error:
        raise FulltextError("el contenido descargado no es un PDF válido") from error
    return raw


async def index_pdf(
    project: ProjectContext, raw: bytes, filename: str, *, title: str = "", authors: Any = "",
    collection: Optional[str] = None,
) -> Tuple[str, int]:
    """Extrae, trocea e indexa un PDF en la biblioteca del proyecto. Devuelve `(doc_id, chunks)`.

    Levanta `FulltextError` si no hay texto extraíble o el índice no lo acepta.
    """
    from app.core.config import settings
    from app.platform.capabilities import rag

    texto = rag.extract_text(filename, raw)
    if not texto.strip():
        raise FulltextError("no se pudo extraer texto del PDF")
    col = project.collection(collection or settings.QDRANT_COLLECTION)
    doc_id = str(uuid.uuid4())
    chunks, sections = rag.chunk_text_sections(texto, chunk_size=getattr(settings, "RAG_CHUNK_SIZE", 500), overlap=50)
    autores = authors if isinstance(authors, str) else "; ".join(authors or [])
    try:
        await rag.ensure_collection(settings.QDRANT_URL, col, rag.embed_vector_size(),
                                    settings.QDRANT_API_KEY)
        n = await rag.upsert_chunks(
            qdrant_url=settings.QDRANT_URL, collection=col, doc_id=doc_id,
            agent_name="__library__", filename=filename, chunks=chunks,
            ollama_base_url=settings.OLLAMA_BASE_URL, embedding_model=settings.OLLAMA_EMBED_MODEL,
            vector_size=rag.embed_vector_size(), api_key=settings.QDRANT_API_KEY,
            doc_title=title, doc_authors=autores, sections=sections,
        )
    except Exception as error:
        raise FulltextError(f"no se pudo indexar el PDF: {type(error).__name__}") from error
    if n <= 0:
        raise FulltextError("no se pudo indexar el PDF")
    return doc_id, n


def _filename(doc: LibraryDocumentModel, ext: str = "pdf") -> str:
    base = (doc.doi or doc.source_id or str(doc.id)).replace("/", "_").replace(":", "_")
    return f"{base}.{ext}"


def abstract_document(doc: LibraryDocumentModel) -> str:
    """Texto que se indexa para una ficha «solo resumen»: marca, metadatos rotulados y resumen.

    Los rótulos («Autores:», «Año:») son los que lee `labeled_metadata` si a la ficha le
    faltan. Vacío si no hay resumen: un título suelto no es evidencia.
    """
    resumen = (doc.abstract or "").strip()
    if not resumen:
        return ""
    autores = doc.authors if isinstance(doc.authors, str) else "; ".join(doc.authors or [])
    lineas = [ABSTRACT_ONLY_MARK, f"Título: {doc.title}"]
    if autores:
        lineas.append(f"Autores: {autores}")
    if doc.year:
        lineas.append(f"Año: {doc.year}")
    if (doc.journal or "").strip():
        lineas.append(f"Revista: {doc.journal.strip()}")
    lineas.append(f"Resumen: {resumen}")
    return "\n".join(lineas)


async def index_abstract(
    project: ProjectContext, doc: LibraryDocumentModel, *, collection: Optional[str] = None,
) -> Tuple[str, int]:
    """Indexa el resumen de la ficha como un fragmento de la biblioteca. Devuelve `(doc_id, n)`.

    Un solo fragmento: un resumen cabe entero y así cuenta como uno, que es lo que la
    evidencia le reconoce a un `abstract_only` (AC16). Levanta `FulltextError` si falla.
    """
    from app.core.config import settings
    from app.platform.capabilities import rag
    from app.platform.capabilities.sections import OTHER

    texto = abstract_document(doc)
    if not texto:
        raise FulltextError("la ficha no tiene resumen")
    col = project.collection(collection or settings.QDRANT_COLLECTION)
    doc_id = str(uuid.uuid4())
    autores = doc.authors if isinstance(doc.authors, str) else "; ".join(doc.authors or [])
    try:
        await rag.ensure_collection(settings.QDRANT_URL, col, rag.embed_vector_size(),
                                    settings.QDRANT_API_KEY)
        n = await rag.upsert_chunks(
            qdrant_url=settings.QDRANT_URL, collection=col, doc_id=doc_id,
            agent_name="__library__", filename=_filename(doc, "txt"), chunks=[texto],
            ollama_base_url=settings.OLLAMA_BASE_URL, embedding_model=settings.OLLAMA_EMBED_MODEL,
            vector_size=rag.embed_vector_size(), api_key=settings.QDRANT_API_KEY,
            doc_title=doc.title, doc_authors=autores, sections=[OTHER],
        )
    except Exception as error:
        raise FulltextError(f"no se pudo indexar el resumen: {type(error).__name__}") from error
    if n <= 0:
        raise FulltextError("no se pudo indexar el resumen")
    return doc_id, n


async def _con_resumen_indexado(
    session: AsyncSession, project: ProjectContext, res: Dict[str, Any], abstract_indexer: Any,
) -> Dict[str, Any]:
    """Si la ficha aceptada se queda sin texto indexado, indexa su resumen (#937).

    Nunca rompe la aceptación. `abstract_indexed` dice si la ficha tiene vectores con los que
    el Investigador pueda recuperarla; sin ellos, `detail` explica que no se podrá citar.
    """
    doc = res["document"]
    if doc.doc_id:
        return {**res, "abstract_indexed": doc.text_status == TextStatus.ABSTRACT_ONLY.value}
    sin_cita = "no se podrá citar hasta que tenga texto: sube el PDF"
    if not (doc.abstract or "").strip():
        return {**res, "abstract_indexed": False,
                "detail": "; ".join(filter(None, [res["detail"], "la ficha no tiene resumen", sin_cita]))}
    try:
        doc_id, _ = await (abstract_indexer or index_abstract)(project, doc)
    except Exception as error:  # FulltextError o lo que sea: la aceptación ya está hecha
        logger.info("library_fulltext: no se indexó el resumen de %s: %s", doc.id, error)
        return {**res, "abstract_indexed": False,
                "detail": "; ".join(filter(None, [res["detail"], str(error), sin_cita]))}
    doc = await library.set_text_status(session, project.project_id, doc.id,
                                        TextStatus.ABSTRACT_ONLY, doc_id=doc_id)
    return {**res, "document": doc, "abstract_indexed": True}


async def accept_with_fulltext(
    session: AsyncSession, project: ProjectContext, document_id: UUID, *, must_cite: bool = False,
    fetch_pdf: Any = None, indexer: Any = None, abstract_indexer: Any = None,
) -> Optional[Dict[str, Any]]:
    """Acepta un candidato e intenta dejarlo en `full_text`. `None` si la ficha no existe.

    Devuelve `{"document", "fulltext": <resultado>, "detail": <motivo>}`. Aceptar se confirma
    **antes** de intentar la descarga: si ésta o la indexación fallan, la ficha ya está
    aceptada y `abstract_only`. Solo se intenta al pasar a aceptado (marcar «imprescindible»
    sobre una ficha ya aceptada no vuelve a descargar).

    Si se queda en «solo resumen» sin vectores, se indexa el resumen (#937); volver a aceptar
    una ficha aceptada antes de este cambio lo hace también. `abstract_indexed` lo informa.
    """
    previa = await library.get_document(session, project.project_id, document_id)
    if previa is None:
        return None
    ya_aceptada = previa.curation_status == "accepted"
    doc = await library.set_curation(session, project.project_id, document_id, "accepted",
                                     must_cite=must_cite)
    if doc.text_status == TextStatus.FULL_TEXT.value:
        return {"document": doc, "fulltext": ALREADY_FULL_TEXT, "detail": ""}
    async def solo_resumen(resultado: str, detalle: str) -> Dict[str, Any]:
        return await _con_resumen_indexado(
            session, project, {"document": doc, "fulltext": resultado, "detail": detalle},
            abstract_indexer)

    if not doc.open_access_url:
        return await solo_resumen(
            NO_OPEN_ACCESS_URL,
            "la base no informa un PDF de acceso abierto; sube el PDF para tener el texto")
    if ya_aceptada:
        return await solo_resumen(FAILED, "sin reintento: sube el PDF")
    try:
        raw = await (fetch_pdf or fetch_open_access_pdf)(doc.open_access_url)
        doc_id, _ = await (indexer or index_pdf)(
            project, raw, _filename(doc), title=doc.title, authors=list(doc.authors or []))
    except FulltextError as error:
        logger.info("library_fulltext: %s queda en solo resumen: %s", doc.id, error)
        return await solo_resumen(FAILED, str(error))
    except Exception as error:  # nada de esto puede romper la aceptación
        logger.exception("library_fulltext: error inesperado con %s", doc.id)
        return await solo_resumen(FAILED, type(error).__name__)
    doc = await library.set_text_status(session, project.project_id, doc.id,
                                        TextStatus.FULL_TEXT, doc_id=doc_id)
    return {"document": doc, "fulltext": FULL_TEXT, "detail": ""}
