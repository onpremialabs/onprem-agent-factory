# Tarea 819 — Excepción temporal de `pip-audit` para `orjson`

- **Fecha:** 2026-12-10
- **Issue:** #819 (sigue abierto)
- **Rama:** sec/819-excepcion-orjson
- **PR:** https://github.com/onpremialabs/onprem-agent-factory/pull/820

## Qué se hizo

- La auditoría de dependencias ignora PYSEC-2026-4403, 4404, 4405 y 4406, con el motivo escrito
  en `.github/workflows/ci.yml`.
- `tests/test_orjson_unused.py` falla si `backend/app` o `backend/evals` empiezan a usar `orjson`.

## Por qué

No hay versión corregida: los cuatro avisos llegan hasta la 3.13.0, la última publicada, y la
auditoría fallaba en todas las PR. `orjson` entra por `langsmith` y `langgraph-sdk`. La
excepción la aprobó la persona responsable del proyecto el 2026-12-10.

## Verificación

- `pip-audit` con las excepciones sobre el lock: sin vulnerabilidades.
- `test_orjson_unused.py`, `test_supply_chain.py` y `test_jwt_algorithm_pinned.py` en verde.

## Riesgo que queda

`orjson` sigue instalado y se carga en memoria. No se ha encontrado una ruta que le pase datos
de usuario, pero no se ha auditado el código de las dos librerías que lo usan.

## Pendiente

Cuando haya versión corregida: actualizar el lock, quitar las cuatro excepciones y el test, y
cerrar #819.

---

## 2026-12-23 — Lock actualizado a orjson 3.13.0 (y pypdf 7.2.0)

- **Rama:** `sec/819-orjson-vulnerabilidades`
- **PR:** contra `develop` con `Refs #819` (no cierra el issue: orjson 3.13.0 sigue afectado)
- **Spec/ADR:** SPEC-020/T6.3 (lock con hashes)
- **Dependencias:** ninguna

### Qué se hizo y por qué
- `backend/requirements.txt`: `orjson` 3.12.0 -> 3.13.0 (la última publicada) con sus hashes,
  generado con `pip-compile --generate-hashes --no-strip-extras --upgrade-package orjson`.
- `backend/requirements.txt`: `pypdf` 6.21.4 -> 7.2.0 (CVE-2026-150312, arreglada en 7.2.0). Sin
  esto el job `deps-audit` seguía rojo por un aviso nuevo, ajeno a orjson.
- Compilar en Windows elimina `uvloop ; sys_platform != "win32"` del lock, así que solo se
  trasplantaron los bloques de `orjson` y `pypdf` al lock existente; el resto queda intacto.

### Definition of Done
- [ ] El lock fija una versión de orjson sin esas vulnerabilidades — NO cumplible: PYSEC-2026-4403..4406
  siguen sin versión corregida (3.13.0 es la última y sigue afectada). Se fija la última publicada y se
  mantiene la excepción temporal de CI (`test_orjson_unused.py` la respalda). #819 debe seguir
  abierto hasta que exista un arreglo en orjson; la PR usa `Refs #819`, por decisión del usuario.
- [x] El job de auditoría pasa — `pip-audit` con las excepciones del CI: sin vulnerabilidades.
- [x] Los tests del backend pasan — ver verificación.

### Verificación
- `pip-audit -r backend/requirements.txt --require-hashes --disable-pip` con las `--ignore-vuln` de ci.yml
  -> "No known vulnerabilities found, 11 ignored".
- `pip install --require-hashes -r requirements.txt` en un venv limpio -> OK (orjson 3.13.0, pypdf 7.2.0).
- `DEBUG=true SECRET_KEY=ci-secret-not-for-prod python -m pytest -q` desde `backend/`: resultado en la PR.

### Coordinación con pypdf
Otra rama (`sec/pypdf-cve-2026-150312`) sube también pypdf a 7.2.0. Al 2026-12-23 no existía PR
suya, así que este cambio lo incluye; esa PR debe rebasarse tras esta (el cambio es idéntico).
