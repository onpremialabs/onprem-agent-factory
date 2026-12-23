# Tarea #926 — CI roto en develop: el test de #914 supone que system_description exige ficha

## 2026-12-23 07:30 — Completada ✅

- **Rama:** `fix/test-914-brief-system-description`
- **PR:** ver la PR que cierra #926 → `develop`
- **Spec/ADR:** SPEC-033 (`requires_brief`), SPEC-046 (tipos de paper); #908 y #914
- **Dependencias:** ninguna

### Dónde estaba el problema
`backend/tests/test_article_create_paper_type.py::test_la_ejecucion_posterior_usa_el_tipo_guardado_al_crear`
esperaba un 422 al ejecutar `system_description` sin `study_brief`. #908 hizo que ese tipo (y
`design_proposal`) declaren `requires_brief: false` en `projects/paper-cientifico/template.yaml`, así que
`paper_run.resolve` ya no exige ficha y respondía 200. El código es correcto (es lo que dice #908); el
defecto estaba en el test de #914, escrito con esa suposición, y rompió «Backend · pytest» en develop (039373f).

### Qué se hizo y por qué
Se cambió el motivo del rechazo del test: ahora se manda `components=[]`, que ese tipo sí rechaza
(`components_required`, `requires_components: true`). Se mantiene la intención del test (una ejecución
rechazada no pierde el tipo guardado al crear) y se elimina el paso que fijaba la ficha, que ya no pinta nada.

### Definition of Done
- [x] Causa real determinada (test, no código) — #908 vs. supuesto del test de #914.
- [x] Test en verde — 5 passed en el archivo.
- [x] Suite completa del backend ejecutada y fallos preexistentes reportados — ver PR.

### Verificación
- `DEBUG=true SECRET_KEY=ci-secret-not-for-prod python -m pytest -q tests/test_article_create_paper_type.py` → antes 1 failed/4 passed; después 5 passed.

### Fuera de alcance / notas
Suite completa local (Windows): 44 failed, 26 errors, 3644 passed. Casi todo es `no such table: users` en
ficheros que esta PR no toca (p. ej. `test_approval.py` falla igual ejecutado solo, sin importar nada del
archivo modificado), por lo que no se atribuyen a este cambio; no se investigaron más (probable problema de
entorno local con la base SQLite temporal por proceso). La CI de la PR es el árbitro.
