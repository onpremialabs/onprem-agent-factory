# Tarea #921 — Recargar la página de ejecución relanza el pipeline

## 2026-12-23 07:00 — Completada ✅

- **Rama:** `fix/921-recargar-ejecucion-no-relanza`
- **PR:** ver enlace en el issue (#921) → `develop`
- **Spec/ADR:** sin spec propia (bug de UX); relacionado con SPEC-046 (el estado de lanzamiento lleva tipo y componentes)
- **Dependencias:** ninguna

### Causa
`ExecutionPage` lee la secuencia y los ajustes de `location.state` y un `useEffect` de montaje llama a
`agentsApi.run` si hay secuencia. React Router guarda `location.state` en el historial del navegador, así que
sobrevive a F5: cada recarga volvía a montar con el mismo estado y lanzaba otra ejecución (`agent_runs` nuevos,
gasto de modelo, trazas mezcladas).

### Qué se hizo y por qué
- `frontend/src/projects/publicaciones/executionReload.js` (nuevo, funciones puras): `isLaunchRequest`,
  `hasLiveRun`, `stepsFromRuns`.
- `ExecutionPage.jsx`:
  - Instantánea del estado de navegación al montar y, justo al lanzar, `navigate(..., { replace: true, state: null })`:
    el lanzamiento se consume una vez; tras F5 no hay petición de lanzar.
  - Sin petición de lanzamiento la página es de solo lectura: `GET /agents/{id}/runs`; si hay una ejecución
    `running` abre el stream SSE (reengancha), si no marca terminada, pinta los pasos del último registro por agente
    y trae el cuerpo del artículo. Nunca llama a `run`.
  - El stream solo se abre si esta visita lanzó algo o hay ejecución viva (antes, uno terminado quedaba colgado).
  - «Reejecutar»/«Reanudar» sin datos de lanzamiento llevan al artículo, donde está «Ejecutar»; `hasPublicador` se
    deriva de los pasos.
- Sin cambios de backend: el endpoint `/stream` ya se suscribe al bus sin lanzar nada.

### Definition of Done
- [x] Recargar no crea `agent_runs` nuevos — el estado de lanzamiento se borra del historial y la recarga no llama a
  `run`; cubierto por `executionReload.test.mjs` (`isLaunchRequest` falso sin estado) y el test estructural
  `test_frontend_execution_reload.py` (consumo con `replace`/`state: null`, uso de `getRuns`). No hay test de
  componente (el repo no tiene harness React); queda como limitación.
- [x] Si hay una ejecución viva la página se reengancha — `hasLiveRun` → se abre el SSE.

### Verificación
- `cd backend && DEBUG=true SECRET_KEY=ci-secret-not-for-prod python -m pytest -q tests/test_frontend_execution_reload.py tests/test_frontend_layers.py tests/test_i18n_checks.py` → 27 passed.
- `cd frontend && npm run build` → OK; `npm run build:public` → OK.
- Suite completa backend: no concluyente en este entorno. Tests de BD (p. ej. `tests/test_abstention_state.py`) fallan con `sqlite3.OperationalError: no such table: users` en el worktree; esta PR no toca backend, así que no es regresión suya (el CI es el árbitro).

### Notas
- No se verificó en navegador real; la lógica de reenganche descansa en `/runs` (status `running`).

## 2026-12-23 — Ajuste de la PR: conflicto con develop y check de estados asíncronos

- Se mergeó `origin/develop` (traía #924: `handleAssignReviewer` movido al hook `useAssignReviewer`). En
  `ExecutionPage.jsx` se conservaron ambos cambios: el hook de #924 (sin el estado local de revisor) y la lógica de
  no relanzar al recargar (`hasPublicador` derivado de los pasos).
- `scripts/check_async_states.py` fallaba por dos errores tragados en el código nuevo: se les añadió el comentario
  «mejor-esfuerzo: <razón>» (el historial y el cuerpo del artículo al recargar son ignorables: la vista queda con lo que hay).
- Verificación: `python scripts/check_async_states.py` OK; `npm run build` y `npm run build:public` OK;
  `pytest tests/test_frontend_execution_reload.py test_frontend_layers.py test_i18n_checks.py test_frontend_handlers_defined.py` → 75 passed.
