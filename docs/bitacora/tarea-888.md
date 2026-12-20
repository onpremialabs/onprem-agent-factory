# Tarea #888 — Los títulos de sección salen con la instrucción del prompt pegada y la compuerta bloquea (design_proposal)

## 2026-12-20 11:10 — Completada

- **Rama:** `fix/888-titulos-seccion-limpios`
- **PR:** ver enlace en la descripción -> `develop`
- **Spec/ADR:** SPEC-046 / T34.3 (AC4, AC5, AC20)
- **Dependencias:** ninguna

### Dónde estaba el problema
`_type_block` (`backend/app/modules/agents/adapters/redactor.py`) pedía cada sección como `## Título — <regla del origen>` en la misma línea. Con `qwen3.5:9b` el modelo copiaba la regla al encabezado (`## Resumen — solo resume las demás secciones…`), la compuerta no reconocía los títulos (`imrad_structure` con los apartados `missing`) y bloqueaba; el Revisor puntuó 92/100 sin notarlo. Además escribía la opcional «Evidencia preliminar» con el metacomentario «(Esta sección se omite…)».

### Qué se hizo y por qué
- `redactor.py::_type_block`: el prompt lista primero solo los encabezados `## Título` (con la orden de copiarlos literales) y aparte un bloque «REGLAS DE CADA SECCIÓN» (`- Título: regla`). Las opcionales piden omitirse «sin encabezado ni comentario».
- `platform/paper_type_rules.py`: `normalize_sections` (defensa determinista, no depende del prompt) deja el título que declara la plantilla cuando el encabezado `##` empieza por él seguido de un separador (` — `, ` (`, `:`…) y omite del todo una sección opcional vacía o con metacomentario (en el texto añadido o en el cuerpo corto). `title_issues` lista los encabezados con texto añadido. «Resumen ejecutivo» no se toca.
- `redactor.py::run_redactor`: aplica `normalize_sections` antes de extraer citas, componer tablas y llegar a la compuerta, lo registra en el log y en `citation_check.title_fixes`.
- `adapters/revisor.py`: si el borrador aún trae un título con texto añadido, añade feedback determinista que lo señala (no depende del LLM).
- Tests: `tests/test_section_titles_clean.py` (nuevo), `tests/test_paper_type_behaviour.py` (prompt actualizado a la nueva forma + test de borrador sucio -> títulos exactos y sin `missing` en la compuerta), `tests/test_edd_paper_types.py`.
- EDD: caso `titulos-con-la-regla-pegada` en `evals/agent_behavior/datasets/propuesta-diseno-regressions.jsonl` (handwritten, replay, falla a propósito por `paper_type_conformance`: secciones ajenas y faltantes). No toca los golden ni el gate.

### Definition of Done
- [x] Prompt separa título e instrucción; test comprueba que los títulos del borrador son los de la plantilla — `test_el_prompt_separa_titulo_y_regla`, `test_888_el_borrador_sale_con_los_titulos_exactos_de_la_plantilla`.
- [x] Título con texto añadido se normaliza antes de la compuerta y el Revisor lo señala — `normalize_sections` en el Redactor; feedback determinista en el Revisor.
- [x] Sección opcional sin material se omite sin metacomentario — `test_omite_la_opcional_*`.
- [x] Dataset EDD de regresión con el caso — `titulos-con-la-regla-pegada`.

### Verificación
- `pytest tests/test_section_titles_clean.py tests/test_paper_type_behaviour.py tests/test_edd_paper_types.py` -> 90 passed.
- Ejecución real del Redactor con `qwen3.5:9b` (Ollama local, `design_proposal`): encabezados `Resumen, Problema, Trabajo relacionado y brecha, Diseño propuesto, Plan de validación, Riesgos y limitaciones`, sin la opcional ni metacomentarios (con el prompt nuevo el modelo ya no copió la regla; la normalización no hizo falta en esa ejecución).
- Suite completa de backend (`DEBUG=true SECRET_KEY=ci-secret-not-for-prod python -m pytest -q`) -> 3683 passed, 1 failed y 7 errors ajenos: `test_no_tracked_databases::test_a_fresh_dev_database_is_created_and_migrated` (PermissionError al borrar `dev.db` temporal en Windows), `test_frontend_gate::test_la_logica_del_aviso_de_autoaprobacion_con_node` (falla igual en develop) y 7 tests de navegador (`test_language_selector`, `test_traceability_abstention`) que no arrancan porque el worktree no tiene `node_modules` (vite no carga su config).

### Fuera de alcance / notas
No hay cambios de esquema ni de i18n. La normalización solo cubre encabezados `##` que empiezan por un título de la plantilla; no reordena ni renombra secciones ajenas al tipo.
