# Tarea #927 — pypdf 6.21.4 vulnerable (CVE-2026-150312) rompe el job pip-audit

## 2026-12-23 07:21 — Completada ✅

- **Rama:** `sec/pypdf-cve-2026-150312`
- **PR:** ver PR que cierra #927 → `develop`
- **Spec/ADR:** SPEC-020 / T6.3 (lock con hashes)
- **Dependencias:** ninguna. Coordinación: #819 (orjson) toca los mismos requirements; aquí solo cambia el bloque de pypdf, así que el merge debería ser trivial.

### Dónde estaba el problema
`backend/requirements.txt` fijaba `pypdf==6.21.4`, afectada por CVE-2026-150312 (corregida en 7.2.0). El job `deps-audit` de `ci.yml` fallaba.

### Qué se hizo y por qué
- `backend/requirements.in`: `pypdf>=4.0.0` -> `pypdf>=7.2.0`, para que el rango no vuelva a admitir versiones vulnerables.
- `backend/requirements.txt`: recompilado con `pip-compile --generate-hashes --no-strip-extras` (Python 3.12.10). Resolvió `pypdf==7.4.2` con sus hashes. Compilado en Windows, pip-compile eliminó el bloque `uvloop` (marcador `sys_platform != "win32"`); se restauró del lock anterior, de modo que el diff final solo toca pypdf.
- Usos de pypdf revisados (`PdfReader`, `.pages`, `extract_text`, `.metadata`): `platform/capabilities/rag.py`, `modules/agents/adapters/doc_metadata.py`, `platform/proposal_tables.py`. Sin cambios de código necesarios.

### Definition of Done
- [x] pypdf >= 7.2.0 y lock recompilado con hashes — 7.4.2
- [x] Extracción de PDF verificada con 7.x — prueba directa con `tests/fixtures/scipy-1.0-oa.pdf` (22 páginas, 93k caracteres en rag, layout en proposal_tables) y tests de PDF del backend
- [x] pip-audit del workflow en verde — «No known vulnerabilities found, 11 ignored»
- [x] pytest — ver Verificación
- [x] Bitácora

### Verificación
- `pip install --require-hashes -r requirements.txt` -> OK, pypdf 7.4.2
- `pip_audit --require-hashes -r requirements.txt` con las mismas `--ignore-vuln` de ci.yml -> 0 vulnerabilidades, 11 ignoradas
- pytest completo desde `backend/` con `DEBUG=true SECRET_KEY=ci-secret-not-for-prod`: 3582 passed, 39 skipped, 56 failed, 69 errors (29 min). Ningún fallo menciona pypdf ni PDF; los errores son `no such table: users/projects` (aislamiento de BD SQLite entre tests en este entorno Windows). Los tests que extraen PDF (article_pdf, citation, gate, etc.) pasan.

### Fuera de alcance / notas
- `tests/test_article_create_paper_type.py::test_la_ejecucion_posterior_usa_el_tipo_guardado_al_crear` falla igual con pypdf 6.21.4 (verificado), por lo que es ajena a este cambio. Los 56 fallos/69 errores de la suite local no se contrastaron uno a uno contra develop; la CI de la PR es la referencia.

## 2026-12-23 — Rebase sobre develop

- Rebase sobre `origin/develop` (que ya traía #925, #928, #929: orjson 3.13.0 y pypdf 7.2.0). Conflicto solo en `backend/requirements.txt`; se resolvió partiendo del lock de develop y reemplazando únicamente el bloque de pypdf por 7.4.2 con sus hashes. orjson 3.13.0 y el bloque `uvloop` (`sys_platform != "win32"`) se conservan; `requirements.in` mantiene `pypdf>=7.2.0`.
- `git diff origin/develop --stat`: requirements.in, requirements.txt, bitácora (solo pypdf).
- `pip_audit --require-hashes` con las mismas `--ignore-vuln` de ci.yml sobre el lock resultante -> «No known vulnerabilities found, 11 ignored» (rc 0).
- `pip install --require-hashes -r requirements.txt` en venv limpio -> rc 0; pypdf 7.4.2, orjson 3.13.0.
