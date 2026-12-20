# Tarea #911 — El editor de agentes no permite «sin modelo» y reescribe model: null como llama3.2:1b

## 2026-12-20 09:44 — Completada

- **Rama:** `fix/911-modelo-null-editor`
- **PR:** ver enlace en la descripción -> `develop`
- **Spec/ADR:** #909 (modelos recomendados), SPEC-048 fuera de alcance
- **Dependencias:** ninguna

### Dónde estaba el problema
`AgentEditorModal.jsx` convertía `model: null` en `llama3.2:1b` al abrir y al crear. Además la BD no admitía NULL (`agent_profiles.model` NOT NULL, `AgentProfileResponse.model: str`) y la siembra reemplazaba `model: null` de los `.agent.md` por `llama3.2:1b`: el criterio «el backend acepta null» no se cumplía en realidad.

### Qué se hizo y por qué
- Migración `0027_agent_profile_model_nullable` + modelo ORM/DTO: `model` admite NULL («sin modelo propio»; la cascada ya lo trata como sin valor).
- Siembra: conserva `model: null` explícito del `.agent.md`; sin clave sigue en `llama3.2:1b`.
- `POST /claude-defs`: sin modelo -> NULL, en vez de `llama3.2:1b`.
- `GET /agents/models` devuelve `recommended` (`RECOMMENDED_MODELS` en `platform/llm.py`: `qwen3.5:9b` en Ollama; en OpenAI el default del proveedor) para no duplicarlo en el JSX.
- `ModelSelector`: primera opción «Por defecto del proveedor (sin modelo propio)» que guarda `null`; un perfil con `null` la muestra y conserva el valor al guardar. El alta parte del modelo recomendado, salvo que la persona ya haya elegido.
- i18n es/en: `agentEditor.model.providerDefault`; se retira `select` (sin uso).
- Tests en `tests/test_project_isolation.py`: PUT con `null` (dos veces) y `recommended` en `/models`.

### Definition of Done
- [x] Opción «Por defecto del proveedor / sin modelo propio» que guarda `model: null`.
- [x] Un agente con `null` se muestra con esa opción y guardar sin tocarla conserva `null`.
- [x] Valor inicial de un agente nuevo = modelo recomendado (#909) leído del backend.
- [x] Backend acepta `null` en el PUT de perfiles; test lo cubre.
- [x] Cadenas por i18n es/en.

### Verificación
- `python scripts/check_i18n.py` — OK.
- `npm run build` y `npm run build:public` — OK.
- `cd backend && DEBUG=true SECRET_KEY=ci-secret-not-for-prod python -m pytest -q` — resultado en la PR.

### Notas
Instalaciones existentes: la migración solo relaja la restricción; las filas no cambian.

Resultado de la suite completa: 3675 passed, 2 fallos preexistentes y ajenos al cambio, ambos específicos de Windows/entorno: `test_frontend_gate::test_la_logica_del_aviso_de_autoaprobacion_con_node` (falla igual en develop sin mis cambios) y `test_no_tracked_databases::test_a_fresh_dev_database_is_created_and_migrated` (PermissionError al borrar `dev.db` temporal; la migración sí se aplica y `test_migrations.py` pasa).
