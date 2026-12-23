"""Crear desde «Ejecutar pipeline» guarda el tipo y los componentes (#914 / SPEC-046)."""
import uuid
from types import SimpleNamespace

import pytest

from test_paper_type_run import (  # noqa: F401  (fixtures y ayudas de ese módulo)
    BRIEF, COMPONENTES, FLUJO, _cabeceras, _entorno, _leer, _nuevo_cliente, _proyecto, _run, _token,
    _usuario, db, lanzados, rag,
)
from app.core.database import AsyncSessionLocal
from app.models import ArticleModel, ProjectModel, ProjectUseCaseType, UserRole


async def _crear(autora, proyecto, **campos):
    """Lo que manda el diálogo: POST /articles con `project_id` y los campos del tipo."""
    body = {"title": "Un sistema", "project_id": str(proyecto.id), **campos}
    async with _nuevo_cliente() as ac:
        token = await _token(ac, autora.email)
        r = await ac.post("/api/v1/articles", json=body, headers=_cabeceras(token, proyecto.id))
        got = None
        if r.status_code == 201:
            got = await ac.get(f"/api/v1/articles/{r.json()['id']}/components",
                               headers=_cabeceras(token, proyecto.id))
        return r, got


@pytest.mark.asyncio
async def test_crear_con_tipo_y_componentes_los_guarda_y_components_los_devuelve(db):
    autora, proy, _ = await _entorno()
    r, got = await _crear(
        autora, proy, paper_type="system_description", run_description="Un sistema de agentes",
        components=[{"name": " Motor ", "status": "implemented"}, {"name": "Sandbox"}])
    assert r.status_code == 201, r.text
    assert got.status_code == 200, got.text
    cuerpo = got.json()
    assert cuerpo["paper_type"] == "system_description"
    assert cuerpo["uses_components"] is True
    assert cuerpo["components"] == COMPONENTES
    async with AsyncSessionLocal() as s:
        art = await s.get(ArticleModel, uuid.UUID(r.json()["id"]))
    assert art.run_description == "Un sistema de agentes"


@pytest.mark.asyncio
async def test_la_ejecucion_posterior_usa_el_tipo_guardado_al_crear(db, lanzados):
    autora, proy, _ = await _entorno()
    r, _ = await _crear(autora, proy, paper_type="system_description",
                        run_description="Un sistema", components=COMPONENTES)
    assert r.status_code == 201, r.text
    art = await _leer(SimpleNamespace(id=uuid.UUID(r.json()["id"])))
    # Una ejecución rechazada no hace perder lo elegido al crear. No puede rechazarla la falta de
    # ficha: system_description declara `requires_brief: false` (#908), así que se rechaza por
    # mandar la lista de componentes vacía, que ese tipo sí exige (`requires_components`).
    rechazada = await _run(autora, proy, art, paper_type="system_description", components=[])
    assert rechazada.status_code == 422 and lanzados == []
    assert (await _leer(art)).paper_type == "system_description"
    # Reejecutar sin repetir el tipo (como el panel del artículo) no cae a IMRaD.
    resp = await _run(autora, proy, art, paper_type=None)
    assert resp.status_code == 200, resp.text
    k = lanzados[0]
    assert k["paper_type"] == "system_description" and k["components"] == COMPONENTES


@pytest.mark.asyncio
async def test_tipo_que_exige_componentes_sin_ellos_no_se_crea(db):
    autora, proy, _ = await _entorno()
    r, _ = await _crear(autora, proy, paper_type="system_description", run_description="Un sistema")
    assert r.status_code == 422, r.text
    assert r.json()["detail"]["code"] == "components_required"
    async with AsyncSessionLocal() as s:
        from sqlalchemy import select
        titulos = (await s.execute(select(ArticleModel.title))).scalars().all()
    assert "Un sistema" not in titulos


@pytest.mark.asyncio
async def test_tipo_desconocido_o_sin_proyecto_se_rechaza(db):
    autora, proy, _ = await _entorno()
    r, _ = await _crear(autora, proy, paper_type="no_existe")
    assert r.status_code == 422 and r.json()["detail"]["code"] == "unknown_paper_type"
    async with _nuevo_cliente() as ac:
        token = await _token(ac, autora.email)
        sin = await ac.post("/api/v1/articles", json={"title": "T", "paper_type": "system_description"},
                            headers=_cabeceras(token, proy.id))
    assert sin.status_code == 422 and sin.json()["detail"]["code"] == "paper_type_needs_project"


@pytest.mark.asyncio
async def test_crear_sin_tipo_sigue_igual(db):
    autora, proy, _ = await _entorno()
    r, got = await _crear(autora, proy)
    assert r.status_code == 201, r.text
    assert got.json()["paper_type"] is None and got.json()["components"] == []
