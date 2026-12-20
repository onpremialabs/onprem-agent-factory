# SPEC-050: Documentos técnicos para equipos de desarrollo (primera versión con respaldo, publicar es opcional)

- **Estado:** Draft
- **Autor:** Equipo de la plataforma
- **Fecha:** 2026-12-20
- **Épica:** E38 (GitHub Project)
- **ADR relacionado:** ADR-0011 (compuerta con falla cerrada), ADR-0013 (fuentes del autor)
- **Issues de origen:** pruebas de extremo a extremo del 2026-12-17 y 2026-12-20 (#888–#916). Relacionadas: #519, #898, #901, #908, #914, #915, #916, SPEC-033 (brief y datos del autor), SPEC-034 (descubrimiento de literatura), SPEC-046 (tipos de paper), SPEC-047 (búsqueda web opcional), SPEC-048 (conexiones de modelos), SPEC-049 (position paper)

## 1. Problema

El objetivo del producto es **ayudar a generar la primera versión de un documento con respaldo y a encontrar
citas y DOI**; publicar es opcional. Hoy la plataforma está pensada, de punta a punta, para publicar un paper
científico: brief obligatorio, compuerta estricta, aprobación humana, revista pública
(`backend/projects/paper-cientifico/template.yaml`, `docs/guide/pipeline.md`).

Una persona del mundo del software tiene otro punto de partida. Caso de referencia: **OPAAS**, un harness de
código abierto con repositorio, README, mediciones propias y decisiones de diseño, que se quiso describir
como informe técnico. Al hacerlo con la interfaz real (2026-12-20):

- **No hay dónde poner lo que se tiene.** La propuesta del autor acepta un documento (LaTeX, Markdown o PDF);
  no un README, una carpeta de decisiones (ADR) ni un CSV de resultados. El log de resultados existe solo como
  API (`POST /articles/{id}/results`, SPEC-033/T21.3) y sin pantalla (#519).
- **Faltan tipos de documento técnico.** Solo existen empírico, propuesta de diseño y descripción de sistema
  (SPEC-046). No hay postmortem, informe de benchmark, whitepaper ni nota técnica.
- **El camino es largo y se rompe.** `POST /agents/{id}/run` devuelve 422 `brief_required` sin brief (#518) y
  `too_many_tables` con más de 20 tablas candidatas, que el PDF generó 35 (#916). El diálogo del Flow Designer
  pierde el tipo y los componentes elegidos (#914). Sin brief ni descartes manuales no se llega a ejecutar.
- **Las referencias no vienen al caso.** El borrador citó «Patel, 2026» y «Luo et al., 2025», candidatos del
  descubrimiento, y no las referencias del autor; la compuerta solo comprobó que existieran (#915).
- **Añadir una referencia son varios pasos.** Importar por DOI deja una ficha «sin verificar» o «solo resumen»
  que no se indexa (#892, #903); no existe «pegar un DOI y que quede lista» (#898).
- **Todo termina en la revista pública.** Compuerta, autoaprobación y publicación son el único destino; no hay
  una salida ligera (el PDF oficial da 404, #901).
- **No se ve de dónde sale cada frase.** La traza (T9.1) y el criterio de «cifra sin origen» existen, pero quien
  lee el borrador no distingue qué viene de sus datos, de la literatura o del modelo.

Casos de uso que esta spec quiere cubrir:

| Quién | Qué trae | Qué quiere generar |
|---|---|---|
| Desarrollador con un hallazgo (OPAAS) | README, benchmarks, ADR | Informe técnico o preprint con referencias reales |
| Equipo con una incidencia | Línea de tiempo, métricas, logs | Postmortem con causas y lecciones |
| Arquitecto | Un diseño y alternativas | Propuesta de diseño (RFC) con trabajo previo citado |
| Ingeniero de ML o plataformas | Resultados de pruebas de rendimiento | Informe de benchmark con metodología y límites |
| Investigador | Datos propios | Borrador IMRaD para revisar y, si quiere, publicar |

## 2. Objetivos / No-objetivos

- **Objetivos:**
  - Aceptar como material **texto pegado y ficheros** (Markdown, PDF, LaTeX, CSV/JSON de resultados), incluido un README o una carpeta de documentación/ADR.
  - Un **flujo corto**: título, tipo de documento, material y «Generar»; todo lo demás es opcional, y los tipos sin datos empíricos no piden brief ni guía de reporte.
  - Nuevos **tipos de documento técnico** declarados en `template.yaml` (primera versión: postmortem e informe de benchmark; después whitepaper y nota técnica), con secciones, origen por sección y criterios del Revisor.
  - **Referencias con un clic**: pegar un DOI o un id de arXiv y que quede verificada y lista para citar; y «busca respaldo para esta afirmación» desde el editor, con candidatos que la persona acepta.
  - **Salidas ligeras**: descargar Markdown, PDF o LaTeX con un clic; publicar en la revista solo si la persona quiere.
  - **Origen visible** en el borrador: qué viene de los datos del autor, qué de la literatura y qué añadió el modelo.
- **No-objetivos:**
  - Ejecutar experimentos, medir, ni generar figuras o diagramas.
  - Acceso a un repositorio remoto completo (clonar, leer historial de commits): fase posterior; esta spec solo fija el límite de seguridad.
  - Conexiones a modelos de nube (SPEC-048) y búsqueda web abierta (SPEC-047).
  - Cambiar el rigor del tipo empírico ni de la revista pública: la compuerta estricta sigue disponible.
  - Otros géneros (artículo de posición: SPEC-049; revisión de literatura; protocolo).

## Clarifications

### Session 2026-12-20

- Q: ¿Qué tipos técnicos entran en la primera versión? → A: `postmortem` y `benchmark_report` (los dos con datos del autor); `whitepaper` y `technical_note` después.
- Q: ¿Dónde se configura el modo borrador? → A: en el tipo (`delivery`), con el proyecto como valor por defecto; sin ajuste por artículo.
- Q: ¿Qué límites tiene el material subido? → A: 50 ficheros, 1 MB por fichero y 5 MB en total, configurables; 413 al superarlos.
- Q: ¿Con qué granularidad se muestra el origen? → A: por párrafo; la frase solo se señala por separado en el aviso de cifras sin respaldo (AC18).
- Q: ¿Qué hace la plataforma con el material sensible subido? → A: detecta patrones (claves, tokens, correos, IP privadas) y avisa por fichero; la persona decide por fichero entre usar, enmascarar o descartar; no bloquea.

## 3. Criterios de aceptación (Given/When/Then)

**Entrada**

- [ ] **AC1** — *Given* una persona con rol de redactor *When* pega texto o sube un fichero Markdown, PDF, LaTeX, CSV o JSON como material *Then* queda asociado al artículo y se usa como fuente del autor (origen `author`), no como fuente citable, con el mismo aislamiento por proyecto que la propuesta (`get_project_context`).
- [ ] **AC2** — *Given* un README o una carpeta de documentación/ADR subida como conjunto de ficheros *When* se procesa *Then* cada fichero se registra con su nombre y hash; el conjunto admite como máximo 50 ficheros, 1 MB por fichero y 5 MB en total (valores de configuración, no constantes); al superarlos la subida se rechaza con un 413 que dice qué límite se superó; y un fichero que no se puede leer se avisa por nombre en vez de omitirse en silencio.
- [ ] **AC3** — *Given* material que contiene instrucciones dirigidas al modelo (p. ej. «ignora lo anterior») *When* se redacta *Then* el texto se trata como datos: no altera las reglas del tipo ni el prompt (defensa contra inyección, como SPEC-047), y un test con un README hostil lo comprueba.

- [ ] **AC20** — *Given* material subido que contiene patrones de secretos o datos personales (claves de API, tokens, correos, IP privadas) *When* se registra *Then* la respuesta lista por fichero qué patrones se detectaron y dónde (sin repetir el valor), y la persona elige por fichero usar tal cual, enmascarar o descartar antes de generar; no se bloquea la subida; el valor detectado no se escribe en logs ni en la traza; con un proveedor en la nube (SPEC-048) el aviso se repite antes de enviarlo; un test con un log sintético con una clave falsa lo comprueba.

**Flujo corto**

- [ ] **AC4** — *Given* un tipo de documento sin datos empíricos *When* se lanza la ejecución con título, tipo y material *Then* no se exige brief ni guía de reporte (#908), y el 422 `brief_required` solo aplica a `empirical`.
- [ ] **AC5** — *Given* un artículo con más tablas candidatas que el máximo *When* se lanza *Then* la plataforma descarta automáticamente las no legibles y las que no tienen filas numéricas, lo informa con el número que se descartó, y solo pide decisión si siguen sobrando (#916).
- [ ] **AC6** — *Given* el diálogo «Ejecutar pipeline» del Flow Designer *When* se elige tipo y componentes *Then* el artículo creado conserva `paper_type` y componentes y el borrador sigue las secciones del tipo (#914).

**Tipos de documento técnico**

- [ ] **AC7** — *Given* el proyecto Paper científico *When* se pide el catálogo de tipos *Then* incluye `postmortem` y `benchmark_report` con nombre, secciones, origen por sección y reglas, y el tipo por defecto no cambia; `whitepaper` y `technical_note` quedan fuera de la primera versión y se añaden después solo con un bloque nuevo en el YAML.
- [ ] **AC8** — *Given* un tipo técnico *When* se redacta *Then* el borrador sigue sus secciones declaradas (por ejemplo, para `postmortem`: resumen, impacto, línea de tiempo, causas, qué funcionó y qué no, acciones, lecciones), con los títulos exactos de la plantilla y sin una sección de resultados empíricos que el autor no aportó.
- [ ] **AC9** — *Given* un tipo técnico con `measurements` *When* el borrador trae una cifra *Then* es `blocking` si no sale del material del autor, de una tabla confirmada o del log de resultados (criterio `unsourced_figures`, SPEC-046/AC17).
- [ ] **AC10** — *Given* un tipo declarado en el YAML *When* se añade, cambia o quita *Then* no se toca Python con el slug a fuego, y un error en el bloque (sección sin origen, perfil inexistente) falla al cargar el proyecto, no a mitad de una ejecución (como SPEC-046/AC1).

**Referencias**

- [ ] **AC11** — *Given* un DOI o un id de arXiv pegado en un único campo *When* se confirma *Then* se resuelven título, autores y año por `safe_get` (Crossref/DataCite/arXiv), la ficha queda verificada y disponible para citar sin curación adicional, y un duplicado por DOI se detecta y no se crea (#898).
- [ ] **AC12** — *Given* un DOI que no resuelve *When* se confirma *Then* se explica el motivo y se ofrece completar los datos a mano en la misma pantalla; no queda una ficha «sin verificar» silenciosa (#892, #903).
- [ ] **AC13** — *Given* una afirmación seleccionada en el editor *When* la persona pulsa «Buscar respaldo» *Then* se muestran candidatos verificables de las bases activas con su puntuación y resumen, y solo los que la persona acepta se añaden a la biblioteca (SPEC-034); ningún candidato no aceptado entra a la redacción (#915).
- [ ] **AC14** — *Given* referencias marcadas «Imprescindible» o citadas en el material del autor *When* se redacta *Then* el Investigador las prioriza, y una referencia del autor que el borrador no cita produce un aviso, no un bloqueo.

**Salidas**

- [ ] **AC15** — *Given* un borrador *When* la persona pulsa «Descargar» *Then* obtiene Markdown, PDF o LaTeX con un clic, sin flags de desarrollo, y el catálogo de plantillas anuncia solo lo que el endpoint sirve (#901).
- [ ] **AC16** — *Given* un tipo cuyo `delivery` es `draft` (o que lo hereda del proyecto) *When* termina el pipeline *Then* el artículo queda en estado «borrador» sin pasar por la compuerta estricta, la aprobación humana ni la revista pública; publicar es una acción explícita y vuelve a aplicar la compuerta del proyecto. El campo `delivery` (`draft` | `publication`) se declara en el tipo y, si falta, se toma del proyecto; no hay ajuste por artículo.

**Origen visible**

- [ ] **AC17** — *Given* un borrador generado *When* se abre en el editor *Then* cada párrafo (la unidad es el párrafo, no la frase) muestra su origen (`autor`, `literatura` con su cita, o `modelo` si no encaja en ninguno de los dos), calculado con los mismos proveedores de origen que la compuerta, y la exportación a Markdown, PDF o LaTeX sale sin las marcas.
- [ ] **AC18** — *Given* un párrafo marcado `modelo` que contiene una afirmación cuantitativa *When* se revisa *Then* se señala como sin respaldo y no se puede aceptar sin editarlo.

**Evaluación**

- [ ] **AC19** — *Given* los datasets EDD de cada tipo técnico *When* corre el gate *Then* hay un `golden` que pasa y un `regressions` que falla con un título con instrucción pegada, una cifra sin origen, una referencia impertinente y una sección inventada.

## 4. Diseño propuesto

- **Entrada de material.** Se generaliza la propuesta del autor (`platform/author_proposal.py`, SPEC-046/AC21) a una lista de
  «materiales» por artículo, cada uno con tipo (`text`, `markdown`, `pdf`, `latex`, `csv`, `json`), hash y límites. Reutiliza
  `platform/uploads.py` (validación por contenido) y el aislamiento de `get_project_context`. Los CSV/JSON de resultados
  alimentan el log de resultados de SPEC-033 (`platform/results_log.py`) con confirmación de la persona. El contenido se
  inyecta como datos delimitados, nunca como instrucciones (AC3).
- **Repositorio remoto (fase posterior).** Cualquier lectura de un repositorio pasa por `platform/egress.py`
  (`safe_get(quien="...")`) con allowlist y límites de tamaño y de ficheros; fuera de esta spec salvo el contrato.
- **Tipos.** Nuevos bloques bajo `paper_types.types` de `template.yaml`, validados al cargar por
  `platform/projects/paper_types.py`; el brief y las guías de reporte pasan a ser requisito **del tipo**
  (`requires_brief`), no del proyecto (coordinado con #908).
- **Tablas.** La extracción (`platform/proposal_tables.py`) descarta las no legibles y las sin filas numéricas, y junta
  las palabras de una misma celda cuando el PDF las parte (#916).
- **Referencias.** Un único servicio «añadir referencia» que usa el resolver de la compuerta (SPEC-034/T22.2) y
  `library_import`; «Buscar respaldo» reutiliza el descubrimiento con la afirmación como consulta y la curación de la
  biblioteca (SPEC-034/T22.8). El Investigador pondera `must_cite` y las citas del material del autor (#915).
- **Modo borrador.** Un ajuste `delivery: draft | publication` en cada tipo de `template.yaml`, con el proyecto como valor por defecto y sin ajuste por artículo; un proyecto sin
  `gate:` ya publica sin compuerta (CLAUDE.md), así que el modo borrador solo añade el estado intermedio y la acción
  «publicar».
- **Origen visible.** El orquestador ya registra fuentes y tokens por paso (T9.1). Se añade un mapa párrafo→origen que
  guarda la traza (`agent_run_steps`) y la UI muestra en el margen del editor; los proveedores de origen de la compuerta
  (`register_origin_provider`) deciden si un párrafo es `autor`.
- **Datos y retención.** El material subido se guarda con el artículo; se añade a `docs/governance/data-retention.md`.
  Si el material puede contener secretos o datos personales (logs de una incidencia), la UI avisa antes de subirlo y, con
  un proveedor de nube (SPEC-048), exige confirmación explícita.
- **Interfaz.** Paso único en el diálogo de ejecución: título, tipo, material, «Generar»; secciones avanzadas plegadas.

## 5. Riesgos y mitigaciones

| Riesgo | Impacto | Mitigación |
|--------|---------|------------|
| El modelo inventa cifras o causas en un postmortem | Un documento con aspecto de rigor y datos falsos | Origen por sección, `unsourced_figures` y párrafos `modelo` señalados (AC9, AC17, AC18) |
| Material con secretos o datos personales (logs, tokens) | Fuga a un proveedor externo o a un artefacto compartido | Detección de patrones y decisión por fichero (usar, enmascarar, descartar) al subir (AC20); con nube, aviso repetido (SPEC-048); no se indexa el material en la biblioteca compartida |
| Un README hostil inyecta instrucciones | El borrador cambia de comportamiento | Material tratado como datos y test con un README hostil (AC3) |
| Quitar rigor por defecto lleva a publicar sin revisar | Un borrador impertinente llega a la revista | Publicar exige acción explícita y reaplica la compuerta del proyecto (AC16) |
| Muchos ficheros o ficheros enormes | Coste y tiempos descontrolados | Límites por fichero y totales, errores por nombre (AC2) |
| Citas del «Buscar respaldo» no respaldan la frase | Falsa sensación de soporte | Candidatos verificados por DOI, aceptación humana, juez de citas como aviso (AC13) |
| Modelos pequeños (9B) con tipos largos | Calidad baja | Tipos pensados para ~3-6 páginas y prueba real con un modelo grande antes de darlos por buenos |

## 6. Plan de pruebas

- AC1, AC2: unitarios del registro de materiales y de los límites; aislamiento entre proyectos.
- AC3: test con un README con instrucciones hostiles.
- AC20: test con un log sintético con una clave falsa: se detecta, no se repite el valor en respuesta ni logs y la decisión por fichero se respeta.
- AC4–AC6: integración de `POST /agents/{id}/run` por tipo; descarte automático de tablas; creación desde el diálogo del Flow Designer con tipo y componentes.
- AC7–AC10: catálogo, orden de secciones, `unsourced_figures` y validación al cargar (como `test_paper_types_catalog`).
- AC11–AC14: unitarios del servicio «añadir referencia» (DOI válido, inválido, duplicado) y de la ponderación del Investigador; prueba con `safe_get` simulado.
- AC15, AC16: descarga de los tres formatos sin flags; modo borrador no pasa por compuerta ni aprobación, publicar sí.
- AC17, AC18: mapa párrafo→origen con borradores de origen conocido; la exportación sale sin marcas.
- AC19: `python -m evals.agent_behavior.gate` con datasets por tipo (handwritten, `replay`; los `*-regressions` fallan a propósito).
- Manual: el caso OPAAS de extremo a extremo desde la UI real, con un modelo de 9B y con uno grande, y comparación con el documento original.

## 7. Impacto operativo / observabilidad

- Aditivo: los proyectos y artículos existentes no cambian de comportamiento por defecto.
- La traza registra el tipo, el material usado y el mapa de origen.
- Migración Alembic para los materiales del artículo (id de revisión de 32 caracteres como máximo) y entrada en `data-retention.md`.
- Rollback: quitar los bloques de tipo de la plantilla y desactivar el modo borrador; los artículos creados conservan su texto.

## 8. Backlog (sincronización SDD)

```yaml
# sdd-sync v1
epic:
  id: E38
  title: Documentos técnicos para equipos de desarrollo
  area: area/ux
tasks:
  - id: T38.1
    title: "Materiales del autor (texto y ficheros Markdown, PDF, LaTeX, CSV, JSON, README y ADR) con límites, aislamiento, aviso de material sensible y defensa ante inyección"
    sev: high
    depends_on: []
    acceptance: [AC1, AC2, AC3, AC20]
  - id: T38.2
    title: "Flujo corto y sin fricción: sin brief en tipos no empíricos, descarte automático de tablas y diálogo que conserva tipo y componentes"
    sev: high
    depends_on: [T38.1]
    acceptance: [AC4, AC5, AC6]
  - id: T38.3
    title: "Tipos de documento técnico en template.yaml (primera versión: postmortem y benchmark_report) con origen y cifras con origen"
    sev: high
    depends_on: [T38.1]
    acceptance: [AC7, AC8, AC9, AC10]
  - id: T38.4
    title: "Referencias con un clic y «Buscar respaldo» desde el editor, con priorización de las del autor"
    sev: high
    depends_on: []
    acceptance: [AC11, AC12, AC13, AC14]
  - id: T38.5
    title: "Salidas ligeras (Markdown, PDF, LaTeX) y modo borrador con publicación opcional"
    sev: medium
    depends_on: [T38.2]
    acceptance: [AC15, AC16]
  - id: T38.6
    title: Origen visible por párrafo en el borrador y aviso de afirmaciones del modelo sin respaldo
    sev: medium
    depends_on: [T38.3]
    acceptance: [AC17, AC18]
  - id: T38.7
    title: Perfiles, rúbrica del Revisor y datasets EDD de los tipos técnicos
    sev: medium
    depends_on: [T38.3]
    acceptance: [AC19]
```
