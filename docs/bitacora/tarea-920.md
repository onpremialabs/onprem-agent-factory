# Tarea #920 (y #877) — Trazabilidad: «Asignar revisor» sin manejador, página en blanco

## 2026-12-23 06:28 — Completada

- **Rama:** `fix/920-877-trazabilidad-handle-assign-reviewer`
- **PR:** ver enlace en los issues (#920, #877) -> `develop`
- **Spec/ADR:** ninguno. Mismo bug en #877 y #920; ver también `tarea-877.md`.
- **Dependencias:** ninguna.

### Qué se hizo y por qué
`TraceabilityPage` pintaba «Asignar revisor» (`done && !hasPublicador && !abstained`) con `handleAssignReviewer`,
que solo existía en `ExecutionPage`: ReferenceError y página en blanco al terminar un flujo sin Publicador.
- Nuevo hook `frontend/src/projects/publicaciones/pages/useAssignReviewer.js` (estado + manejador), usado por las dos páginas; sin lógica duplicada.
- `ExecutionPage.jsx` y `TraceabilityPage.jsx` lo consumen. `platform/` no se toca.
- `backend/tests/test_frontend_handlers_defined.py`: falla si un `handleX` usado en un handler JSX no está definido/importado en su archivo (todos los .jsx), y comprueba que ambas páginas usan el hook.

### Definition of Done
- [x] Manejador disponible en TraceabilityPage, reutilizando el de ExecutionPage vía hook compartido.
- [x] Test de render con `done` sin Publicador — **parcial**: no hay entorno de render (jsdom/vitest) en el repo; se cubre con el lint estático, que detecta exactamente el ReferenceError.
- [x] Test/lint que falla si un handler del JSX no está definido.
- [x] Builds y tests relevantes en verde.

### Verificación
- `DEBUG=true SECRET_KEY=ci-secret-not-for-prod python -m pytest -q tests/test_frontend_handlers_defined.py tests/test_frontend_layers.py tests/test_i18n_checks.py tests/test_frontend_paper_run.py` -> 81 passed.
- `npm run build` -> OK. `npm run build:public` -> OK.
