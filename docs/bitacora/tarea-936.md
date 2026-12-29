# Tarea #936 — La vista de maquetación sirve un paper_html obsoleto tras editar el texto

## 2026-12-29 — Completada ✅

- **Rama:** `fix/936-paper-html-stale`
- **PR:** ver PR que cierra #936 → `develop`
- **Spec/ADR:** ninguna (bug)
- **Dependencias:** ninguna

### Dónde estaba el problema
`GET /articles/{id}/paper` (la «Vista de maquetación») sirve `article.paper_html`, que guarda el Publicador, mientras no esté vacío. Solo el pipeline lo vaciaba al reejecutar (`use_cases.py`). Dos rutas cambian el contenido del artículo sin tocarlo:
- `PUT /articles/{id}`: título, cuerpo, formato, autoría, resumen y tema.
- `POST /articles/{id}/format-body`: reescribe el cuerpo con el Formateador.

Tras cualquiera de las dos, la vista enseñaba el texto anterior, mientras `preview.pdf` ya compilaba el nuevo. Se vio el 2026-12-28 al corregir a mano un paper.

### Qué se hizo y por qué
En `backend/app/routers/articles.py`:
- Se declara `_LAYOUT_FIELDS`, los campos que entran en `build_paper_html`. Si el `PUT` trae alguno, se vacía `paper_html`.
- `POST /format-body` también lo vacía.

Se vacía en vez de regenerar, igual que hace el pipeline: `GET /paper` ya rehace la maquetación al vuelo cuando el campo está vacío, así que el `PUT` no paga el coste de maquetar. Un `PUT` sin campos (`{}`) no la toca.

### Definition of Done
- [x] Editar texto, título o resumen deja la vista con lo actual.
- [x] Test que falla sin el arreglo (3 de 4 fallan) y pasa con él.
- [x] Bitácora en la misma PR.

### Verificación
- `pytest tests/test_paper_html_invalidation.py` → 4 passed. Sin el cambio en `articles.py`: 3 failed, 1 passed.
- Suite backend completa: ver la PR.
- Sin cambios de frontend: no se corrieron builds.

### Fuera de alcance / notas
- `POST /format-body` no tiene test propio: llama al Formateador (LLM). El cambio es la misma línea que en el `PUT`.
- Los artículos ya afectados en bases existentes se arreglan con un `PUT` cualquiera o reejecutando el pipeline; no se añadió migración de datos.
