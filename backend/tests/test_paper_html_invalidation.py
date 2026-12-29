"""#936 — editar el artículo invalida la maquetación guardada por el Publicador.

`GET /articles/{id}/paper` sirve `paper_html` mientras no esté vacío. Antes de #936
un `PUT` del texto no lo tocaba, y la «Vista de maquetación» enseñaba el texto
anterior a la edición mientras el PDF ya salía con el nuevo.
"""
import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select

from test_project_isolation import (  # noqa: F401  (fixtures y ayudas de ese módulo)
    _cabeceras, _proyecto, _token, _usuario, client, db,
)
from app.core.database import AsyncSessionLocal
from app.models import ArticleModel, ArticleStatus, UserRole

VIEJO = "<html><body><p>MAQUETACION-ANTERIOR</p></body></html>"


async def _escenario():
    autora = await _usuario("autora936@ejemplo.com", UserRole.REDACTOR)
    proyecto = await _proyecto("P936", owner_id=autora.id)
    async with AsyncSessionLocal() as s:
        art = ArticleModel(
            title="Título", body="## Intro\nTexto anterior.", author_id=autora.id,
            project_id=proyecto.id, status=ArticleStatus.IN_REVIEW, paper_html=VIEJO,
        )
        s.add(art)
        await s.commit()
        await s.refresh(art)
    return autora, proyecto, art


async def _paper_html(art_id) -> str:
    async with AsyncSessionLocal() as s:
        a = (await s.execute(select(ArticleModel).where(ArticleModel.id == art_id))).scalars().first()
        return a.paper_html


async def _put(usuario, proyecto, art, payload):
    from app.main import app

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        token = await _token(ac, usuario.email)
        h = _cabeceras(token, proyecto.id)
        r = await ac.put(f"/api/v1/articles/{art.id}", json=payload, headers=h)
        paper = await ac.get(f"/api/v1/articles/{art.id}/paper", headers=h)
        return r, paper


@pytest.mark.asyncio
@pytest.mark.parametrize("payload", [
    {"body": "## Intro\nTexto NUEVO."},
    {"title": "Otro título"},
    {"abstract": "Resumen nuevo."},
])
async def test_editar_un_campo_de_la_maquetacion_la_invalida(db, client, payload):
    autora, proyecto, art = await _escenario()
    r, paper = await _put(autora, proyecto, art, payload)
    assert r.status_code == 200, r.text
    assert await _paper_html(art.id) == ""
    # La vista se rehace al vuelo con lo actual, no con la maquetación guardada.
    assert paper.status_code == 200
    assert "MAQUETACION-ANTERIOR" not in paper.text
    nuevo = next(iter(payload.values()))
    assert nuevo.split("\n")[-1] in paper.text


@pytest.mark.asyncio
async def test_un_put_vacio_no_tira_la_maquetacion(db, client):
    autora, proyecto, art = await _escenario()
    r, paper = await _put(autora, proyecto, art, {})
    assert r.status_code == 200, r.text
    assert await _paper_html(art.id) == VIEJO
    assert "MAQUETACION-ANTERIOR" in paper.text
