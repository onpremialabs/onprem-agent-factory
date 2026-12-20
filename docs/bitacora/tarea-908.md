# Tarea #908 — El brief del estudio no ofrece un tipo de estudio para una propuesta de diseño

## 2026-12-20 13:20 — Completada ✅

- **Rama:** `fix/908-brief-por-tipo-paper`
- **PR:** ver PR enlazada al issue → `develop`
- **Spec/ADR:** SPEC-033 (AC1, T21.3/#518), SPEC-046 (tipos de paper)
- **Dependencias:** ninguna

### Dónde estaba el problema
`app/routers/agents.py` (`run`) llamaba a `study_brief.require_for_run` para todo proyecto con
`reporting_guides`, sin mirar el tipo de paper. `design_proposal` y `system_description`
(sin datos empíricos) obligaban a declarar un `study_type`/guía (`observational`/STROBE) que no les
corresponden.

### Qué se hizo y por qué
- `platform/projects/paper_types.py`: nuevo campo `requires_brief` (bool, `true` por defecto) en
  `PaperType`, validado al cargar; el tipo por defecto no puede declararlo (siempre exige ficha).
- `backend/projects/paper-cientifico/template.yaml`: `requires_brief: false` en `design_proposal` y
  `system_description`. El dato vive en el YAML, sin slugs en Python.
- `platform/paper_run.py`: `RunPaper.requires_brief` sale del tipo efectivo; `routers/agents.py` solo
  exige la ficha si `paper.requires_brief`. El 422 `brief_required` conserva su mensaje.
- `platform/study_brief.py` + `routers/articles.py`: `GET /articles/brief/catalog` añade
  `paper_types: [{id, brief_required}]`. `PUT /brief` sigue aceptando una ficha opcional (no se rompe
  a clientes que la envían antes de elegir tipo).
- Docs: `docs/api/endpoints.md`, SPEC-033 (AC1) y SPEC-046 para no contradecir el código.
- Tests: `test_study_brief_api.py` (propuesta y descripción de sistema se lanzan sin ficha; `empirical`
  sigue dando 422; reejecución de un artículo guardado como propuesta; catálogo),
  `test_project_paper_types.py` (carga/validación de `requires_brief`).

### Definition of Done
- [x] Tipos sin datos empíricos no exigen brief, declarado en YAML y validado al cargar.
- [x] Tests: `design_proposal`/`system_description` sin brief; `empirical` exige (422).
- [x] Catálogo coherente con el tipo (`paper_types[].brief_required`).
- [x] Docs/specs actualizados; sin cambios de esquema.

### Verificación
- `python -m pytest -q tests/test_project_paper_types.py tests/test_study_brief_api.py tests/test_paper_type_run.py tests/test_paper_cientifico_template.py` → 161 passed.
- Suite completa (`DEBUG=true SECRET_KEY=ci-secret-not-for-prod`) → 3692 passed, 39 skipped, 2 failed + 7 errors, todos de la lista
  conocida en Windows (test_frontend_gate con node, test_no_tracked_databases, test_language_selector,
  test_traceability_abstention; worktree sin node_modules), ajenos al cambio.
- `python scripts/validate_specs.py` → OK.

### Fuera de alcance / notas
Frontend (paso «Brief» del modal) no se tocó: queda por adaptar para ocultar el paso según
`paper_types[].brief_required` (sin ello el modal sigue pidiendo ficha, aunque el backend ya no).
#914 se resuelve aparte.
