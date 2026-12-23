# Tarea #931 — sec: axios 1.7.6–1.20.0 vulnerable (GHSA-6746-99mh-37fc)

## 2026-12-23 08:06 — Completada ✅

- **Rama:** `sec/931-axios-ghsa-6746`
- **PR:** ver PR que cierra #931 → `develop`
- **Spec/ADR:** — (SPEC-020, cadena de suministro)
- **Dependencias:** ninguna

### Dónde estaba el problema
`frontend/package-lock.json` fijaba `axios` 1.20.0, dentro del rango afectado por
GHSA-6746-99mh-37fc (limpieza de señal en el adaptador fetch). Rompía el job
`deps-audit` (`npm audit --omit=dev --audit-level=high`).

### Qué se hizo y por qué
- `frontend/package.json`: `axios` `^1.6.8` → `^1.23.0` (suelo fuera del rango afectado).
- `frontend/package-lock.json`: axios 1.20.0 → 1.23.0; arrastra `follow-redirects ^1.16.2` y
  retira `proxy-from-env` (ya no es dependencia de axios). Sin `--force` ni cambios en otras
  dependencias directas.
- Revisión de uso: solo `src/platform/api/client.js` (`axios.create` + interceptores de
  petición/respuesta) y descargas por axios; no se usa el adaptador fetch ni APIs retiradas.

### Definition of Done
- [x] package.json y lock fijan axios fuera del rango afectado — 1.23.0.
- [x] `npm audit --omit=dev --audit-level=high` sale con 0.
- [x] `npm run build` y `npm run build:public` pasan; cliente HTTP sin cambios de código.
- [x] Bitácora en la misma PR; rama `sec/`.

### Verificación
- `npm audit --omit=dev --audit-level=high` → 0 vulnerabilidades, exit 0
- `npm run build` y `npm run build:public` → OK
- `python scripts/check_async_states.py` → OK
- `pytest tests/test_frontend_layers.py tests/test_i18n_checks.py tests/test_frontend_handlers_defined.py tests/test_frontend_execution_reload.py` → 75 passed

### Fuera de alcance / notas
No hay tests de frontend en navegador; el cliente HTTP no se probó contra un backend vivo.
