# Tarea #909 — Modelos recomendados por defecto para cada agente como configuración inicial

## 2026-12-17 22:00 — Completada ✅

- **Rama:** `feat/909-modelos-recomendados`
- **PR:** ver enlace en la descripción → `develop`
- **Spec/ADR:** ADR-0009 (tabla de modelos Claude, actualizada); SPEC-035/AC3 (juez independiente); SPEC-048 fuera de alcance
- **Dependencias:** ninguna

### Dónde estaba el problema
`backend/projects/{paper-cientifico,publicaciones}/agents/*.agent.md` declaraban modelos de 1B-3B distintos por agente (`gemma2:2b`, `llama3.2:3b`, `llama3.2:1b`), que obligaban a descargar varios modelos y no producen un paper utilizable.

### Qué se hizo y por qué
- `.agent.md` de investigador, redactor, revisor y formateador (ambos proyectos): `model` y `models.ollama` = `qwen3.5:9b`; un único modelo evita descargas y recargas de VRAM. Anthropic: redactor/revisor `claude-sonnet-5-5`, investigador/formateador `claude-haiku-4-5`. Temperaturas intactas.
- `citation_judge.agent.md`: anthropic `claude-haiku-4-5`. **Desviación del issue**: en Ollama conserva `qwen2.5:7b-instruct`, porque con `qwen3.5:9b` coincidiría con el redactor y `check_citation_support` lanza `JudgeConfigError` (SPEC-035/AC3, no se juzga). Su ausencia solo avisa.
- **Desviación**: el issue propone `claude-haiku-5-5`; ese ID no aparece en el repo ni se pudo verificar, mientras `claude-haiku-4-5` ya se usa y está probado. Se usa este. `claude-sonnet-5-5` es un ID real.
- Preflight (`model_preflight.py`) sin cambios de código: ya agrupa por modelo y su mensaje ya trae `ollama pull`; al compartir modelo, el formateador no añade ninguno.
- Siembra (`agents_seed.py`) sin cambios: `seed_agents_for_project` no actúa si el proyecto ya tiene perfiles, y la siembra lee `model` del `.agent.md`; las instalaciones existentes no se pisan.
- Docs: tabla única en `docs/guide/installation.md` (sección «Modelos recomendados por agente»), `README.md` (ollama pull), `docs/guide/pipeline.md`, ADR-0009.
- Tests: nuevo `tests/test_recommended_models.py` (perfil = tabla, tabla = doc, siembra, juez != redactor); `test_model_preflight.py` y `test_llm_agent_model_resolution.py` actualizados.

### Definition of Done
- [x] `.agent.md` de paper-cientifico y publicaciones declaran modelos para ollama y anthropic.
- [x] Siembra deja esos modelos en BD (test sobre `_agents_from_template`).
- [x] Preflight pide solo `qwen3.5:9b` y su mensaje trae `ollama pull qwen3.5:9b` (test).
- [x] Tabla única en `docs/guide/installation.md`; README (instalación/dev-local) con los `ollama pull`.
- [x] Test de perfiles contra la tabla.
- [x] Perfiles existentes no se pisan (siembra solo en proyectos sin perfiles).

### Verificación
- `cd backend && DEBUG=true SECRET_KEY=ci-secret-not-for-prod python -m pytest -q` — resultado en la PR.

### Notas
Una instalación existente conserva sus modelos; para adoptar los nuevos se edita el perfil en Agentes.
