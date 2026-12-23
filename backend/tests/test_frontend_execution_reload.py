"""#921: recargar la página de ejecución no relanza el pipeline."""
import shutil
import subprocess
from pathlib import Path

import pytest

PROYECTO = Path(__file__).resolve().parents[2] / "frontend" / "src" / "projects" / "publicaciones"


@pytest.mark.skipif(not shutil.which("node"), reason="requiere node")
def test_recarga_con_node():
    r = subprocess.run(["node", "--test", str(PROYECTO / "executionReload.test.mjs")],
                       capture_output=True, text=True, timeout=120)
    assert r.returncode == 0, r.stdout + r.stderr


def test_la_pagina_consume_el_estado_de_lanzamiento():
    """El estado de navegación sobrevive a F5: si no se borra del historial, recargar relanza."""
    f = (PROYECTO / "pages" / "ExecutionPage.jsx").read_text(encoding="utf-8")
    assert "isLaunchRequest(" in f
    assert "replace: true" in f and "state: null" in f
    assert "agentsApi.getRuns(" in f
