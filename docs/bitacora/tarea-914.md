# Tarea #914 — «Ejecutar pipeline» desde el Flow Designer no guarda el tipo de paper ni los componentes

## 2026-12-20 12:55 — Completada ✅

- **Rama:** `fix/914-flow-designer-tipo-componentes`
- **PR:** ver enlace en el issue (#914) → `develop`
- **Spec/ADR:** SPEC-046 (tipos de paper y componentes); relacionados #853, #859
- **Dependencias:** ninguna (#905 y #908 siguen abiertos y no se tocan)

### Dónde estaba el problema
El diálogo creaba el artículo con solo el título (`RUN_TARGET.create` → `createArticle` → `POST /articles`) y
mandaba el tipo y los componentes únicamente en el `POST /agents/{id}/run` posterior. El servidor los guarda
en `paper_run.apply_to`, que se ejecuta **después** de las comprobaciones de la ejecución (p. ej. la ficha del
estudio, `study_brief.require_for_run`). Si la ejecución se rechaza ahí, el artículo queda sin `paper_type` ni
componentes (`GET /components` → `null`, `[]`); al volver a ejecutar desde el panel del artículo, sin tipo en la
petición, el Redactor usa el tipo por defecto (IMRaD). `CreateArticleDTO` no aceptaba esos campos.

### Qué se hizo y por qué
- `backend/app/models/article.py`: `CreateArticleDTO` acepta `paper_type`, `components` y `run_description` (opcionales).
- `backend/app/platform/paper_run.py`: `for_creation` reutiliza `resolve` para validar al crear con las mismas
  reglas que la ejecución (tipo declarado, lista exigida, descripción exigida).
- `backend/app/routers/articles.py` (`create_article`): si llegan esos campos, valida y los guarda con `apply_to`;
  422 `components_required`/`unknown_paper_type`/`description_required`, o `paper_type_needs_project` sin
  `project_id`. No cambia la resolución del proyecto (#905).
- Frontend: `paperCreateFields` (`platform/paperRun.js`), `FlowDesignerPage` los pasa a `target.create(title, extra)`;
  el registro `RUN_TARGET` (`catalog.jsx`) y `createArticle` (`articleStore.js`) los reenvían. `platform/` no importa
  de `projects/`. El error 422 con `detail` objeto ahora muestra su `message`.
- `docs/api/endpoints.md`: campos nuevos de `POST /articles`.

### Definition of Done
- [x] El artículo creado desde el diálogo guarda `paper_type` y componentes, y el pipeline usa las reglas del tipo —
  se guardan al crear; la reejecución sin tipo en la petición usa el guardado.
- [x] Test extremo a extremo — `backend/tests/test_article_create_paper_type.py` (POST como el diálogo con
  `system_description`, `GET /components`, ejecución rechazada que no pierde el tipo, reejecución con el tipo guardado)
  y `paperRun.test.mjs` (`paperCreateFields`).
- [x] Si el tipo exige componentes y no se guardan, no arranca: 422 `components_required` al crear (y ya al ejecutar).

### Verificación
- `pytest tests/test_article_create_paper_type.py tests/test_paper_type_run.py tests/test_frontend_paper_run.py` → 39 passed.
- Suite completa backend (`DEBUG=true SECRET_KEY=ci-secret-not-for-prod`) → 3695 passed, 39 skipped, 2 failed:
  `test_frontend_gate::…con_node` y `test_no_tracked_databases::…` (conocidos de Windows; fallan igual sin los cambios).
- `node --test src/platform/paperRun.test.mjs` → 10 pass; `python scripts/check_i18n.py` → OK.
- `npm run build` y `npm run build:public` → OK.

### Fuera de alcance / notas
- Verificación con la UI real y un LLM no realizada (la secuencia se cubre con tests de API).
- #905 (POST /articles ignora X-Project-Id) y #908 (brief) sin tocar.
