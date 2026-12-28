# Tarea #933 — CI roto en develop: test_frontend_paper_run lee ExecutionPage.jsx

## 2026-12-28 06:27 — Completada ✅

- **Rama:** `fix/933-test-paper-run-execution`
- **PR:** ver PR que cierra #933 → `develop`
- **Spec/ADR:** SPEC-046 / T34.5 (tipo de paper y componentes en la ejecución); #921
- **Dependencias:** ninguna

### Dónde estaba el problema
`backend/tests/test_frontend_paper_run.py::test_la_ejecucion_manda_el_tipo_y_los_componentes` exigía el literal `paperRunFields(location.state)` en ExecutionPage.jsx. La PR #925 (#921) cambió la página para tomar una instantánea `launch = useState(() => location.state)` al montar (así F5 no relanza el pipeline) y ahora llama `paperRunFields(launch)`.

### Qué se hizo y por qué
Reproducido en develop limpio. **La página no tiene el bug**: sigue calculando `paperFields` y lo expande (`...paperFields`) en el payload de `agentsApi.run`/`resume`. Solo cambió la forma, así que se actualizó el test: cada página se comprueba con su llamada real (`paperRunFields(launch)` en Execution, `paperRunFields(location.state)` en Traceability) y se añade la aserción de que `launch` es la instantánea de `location.state`, de modo que no se debilita (sigue exigiendo `...paperFields` y `runErrorCode(`).

### Definition of Done
- [x] Se determina si el defecto está en test o página — en el test; la página sigue mandando `paper_type`/`components`.
- [x] Test actualizado sin debilitarlo — comprueba la forma nueva y su origen.
- [x] Suite relevante en verde — ver verificación.
- [x] Bitácora en la misma PR.

### Verificación
- `pytest tests/test_frontend_paper_run.py` → 8 passed (antes 1 failed)
- `test_frontend_execution_reload` 2, `test_frontend_layers` 11, `test_i18n_checks` 14, `test_frontend_handlers_defined` 48 → todos passed
- Sin cambios de frontend: no se corrieron builds.

### Fuera de alcance / notas
Ninguna.
