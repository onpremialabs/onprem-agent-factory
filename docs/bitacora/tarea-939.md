# Bitácora — #939 Paper científico no declara la exportación PDF: paper.pdf devuelve 404

- **Fecha:** 2026-12-29
- **Rama:** `fix/939-pdf-export-blocked`
- **Tipo:** fix (bug, `area/backend`, `sev/low`)

## Problema

`backend/projects/paper-cientifico/template.yaml` declara `output.formats: [html, latex]`,
sin `pdf`, así que `GET /articles/{id}/paper.pdf` devuelve 404. El issue dejaba abierta
la decisión: activar `pdf` o mantenerlo bloqueado hasta verificar el aislamiento del
motor TeX (#708).

## Decisión

**Se mantiene bloqueado.** Lo decidió la persona usuaria el 2026-12-29, al plantearle
las opciones. Activarlo compilaría con TeX un contenido que escribe la persona usuaria,
y nadie ha comprobado que el sandbox resista `.tex` hostiles (`\input` de ficheros
ajenos, `\write18`). #708 se cerró como not planned sin hacer esa verificación.

Lo que faltaba era explicarlo. El menú Exportar ya no ofrecía PDF en este proyecto,
pero callaba el porqué: `/exports` no traía el campo `pdf`. Y la guía de usuario
mandaba a descargar el PDF desde la Vista previa, que en este proyecto también da 404
salvo con la opción de desarrollo `PDF_PREVIEW_ENABLED`.

## Qué se hizo

- `backend/app/routers/articles.py`:
  - `GET /exports`: con `latex` y sin `pdf` declarado, devuelve
    `pdf: {available: false, declared: false, reason}`.
  - `paper.pdf`: el 404 dice qué hacer («descarga paper.zip o paper.tex para
    compilarlo»).
- `backend/projects/paper-cientifico/template.yaml`: un comentario sobre `output`
  explica por qué no se declara `pdf` (#939, #708) y cómo activarlo en un despliegue.
- Frontend (Publicaciones):
  - `pdfNoteKey(info)` en `exportMenu.js` distingue «el proyecto no lo ofrece» de
    «falta el motor TeX»;
  - `ExportMenu.jsx` pinta ese aviso;
  - clave nueva `detail.exportPdfNotDeclared` en es/en.
- `docs/guide/paper-cientifico.md`: §7 Descarga y la tabla de problemas reflejan que el
  PDF no se ofrece y que hay que compilar el `.zip` fuera.

## Verificación

- `tests/test_article_pdf_api.py` (y `test_article_latex_export_api.py`, ajustado) cubre:
  - el 404 con su motivo;
  - `/exports` sin `pdf` declarado, con `declared: false` aunque haya motor;
  - un test que falla si alguien añade `pdf` a Paper científico sin pasar por esta
    decisión.
- `exportMenu.test.mjs` (`node --test`) cubre los tres casos de `pdfNoteKey`.
- Resultados:
  - Los archivos de exportación (`test_article_pdf_api`, `test_frontend_export_menu`,
    `test_export_template_catalog`, `test_export_draft_rule`) dan 194 passed y
    1 skipped.
  - `node --test`: 11/11.
  - `scripts/check_i18n.py`: OK.
  - `npm run build` y `npm run build:public`: OK.
  - Suite completa: la primera pasada dio 1 fallo, `test_exports_lists_formats_of_the_project`,
    que esperaba `/exports` sin el campo `pdf`. Se ajustó a la respuesta nueva y los archivos
    de exportación quedan en 203 passed y 1 skipped. Resto de la suite: 3768 passed.

## Pendiente

Activar `pdf` exige antes la verificación del sandbox que describía #708: imagen Docker
con TeX Live y `.tex` hostiles. Se sigue en #942.
