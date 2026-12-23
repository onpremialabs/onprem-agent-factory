"""#920/#877: un manejador usado en el JSX debe estar definido o importado en el mismo archivo.

TraceabilityPage usaba `handleAssignReviewer` sin definirlo: ReferenceError al terminar un flujo sin
Publicador y página en blanco. No hay entorno de render en CI, así que se vigila de forma estática.
"""
import re
from pathlib import Path

import pytest

SRC = Path(__file__).resolve().parents[2] / "frontend" / "src"
PAGES = SRC / "projects" / "publicaciones" / "pages"
ARCHIVOS = sorted(SRC.rglob("*.jsx"))

_USO = re.compile(r"\b(on[A-Z]\w*|onKeyDown)\s*=\s*\{[^{}]*?\b(handle[A-Z]\w*)\b")
_LLAMADA = re.compile(r"\b(handle[A-Z]\w*)\b")


def _sin_comentarios(texto: str) -> str:
    texto = re.sub(r"/\*.*?\*/", "", texto, flags=re.S)
    return re.sub(r"(?m)^\s*//.*$", "", texto)


def _definidos(texto: str, nombre: str) -> bool:
    patrones = [
        rf"\b(?:const|let|var|function)\s+{nombre}\b",
        rf"\b(?:const|let|var)\s*\{{[^}}]*\b{nombre}\b[^}}]*\}}\s*=",   # desestructurado
        rf"\bimport\s+[^;]*\b{nombre}\b[^;]*from",
        rf"\(\s*\{{[^)]*\b{nombre}\b[^)]*\}}\s*\)",                    # prop recibida
    ]
    return any(re.search(p, texto) for p in patrones)


@pytest.mark.parametrize("ruta", ARCHIVOS, ids=lambda p: str(p.relative_to(SRC)))
def test_todo_manejador_usado_en_el_jsx_esta_definido(ruta: Path):
    texto = _sin_comentarios(ruta.read_text(encoding="utf-8"))
    usados = {m.group(2) for m in _USO.finditer(texto)}
    faltan = sorted(n for n in usados if not _definidos(texto, n))
    assert not faltan, f"{ruta.name} usa {faltan} sin definirlos ni importarlos"


def test_trazabilidad_y_ejecucion_comparten_el_manejador_de_revisor():
    for nombre in ("TraceabilityPage.jsx", "ExecutionPage.jsx"):
        texto = (PAGES / nombre).read_text(encoding="utf-8")
        assert "useAssignReviewer(articleId, t)" in texto, nombre
        assert "handleAssignReviewer" in texto
    assert (PAGES / "useAssignReviewer.js").exists()


def test_el_detector_atrapa_el_bug_original():
    roto = "const [assigning] = useState(false);\n<button onClick={handleAssignReviewer}/>"
    assert not _definidos(roto, "handleAssignReviewer")
