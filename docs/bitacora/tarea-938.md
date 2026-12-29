# Bitácora — #938 El Revisor no detecta citas atribuidas a la fuente equivocada

- **Fecha:** 2026-12-29
- **Rama:** `fix/938-misattributed-citations`
- **Tipo:** fix (bug, `area/evaluation`, `sev/medium`)

## Problema

En el paper de OPAAS (2026-12-28), el Redactor citó a Nian et al. (2026) para describir
InjecAgent, WASP y los design patterns contra prompt injection. Esos tres trabajos
tienen su propia entrada en las referencias: Zhan 2024, Evtimov 2025 y
Beurer-Kellner 2025. Nadie lo detectó:

- El Revisor puntuó 85.
- La compuerta lo dejó pasar. El criterio de soporte compara las palabras de la frase
  con el fragmento citado, y el fragmento de Nian **nombra** InjecAgent y WASP, así que
  el solape era alto.
- El juez de citas solo veía la afirmación y el fragmento. No sabía qué trabajo era la
  fuente citada.

Es la misma familia de errores que #842 (cerrada como not planned), con un caso
concreto.

## Qué se hizo

Un criterio determinista y sin LLM, que reutilizan la compuerta, el juez, el Redactor,
el Revisor y el harness de EDD:

- **`backend/app/platform/publication_gate/attribution.py`** (nuevo). Para cada
  referencia del manuscrito saca sus nombres:
  - del título, las palabras con mayúsculas internas o las siglas («InjecAgent»,
    «AgentDojo», «WASP»), salvo siglas genéricas como LLM o RAG;
  - del primer autor, su apellido seguido de «et al.», «and», «y», «&» o del año.

  Un nombre que comparten dos referencias no identifica a ninguna y se ignora. Si una
  frase nombra **otra** referencia y no nombra la fuente que cita, se marca. Si nombra
  también la citada («Frente a InjecAgent, Nian et al. …») no se marca, porque es una
  comparación.
- **Compuerta** (`citation_support.py`, `gate.py`): `check_citation_support` recibe las
  referencias (`sources`). Si una cita está mal atribuida, se marca con el motivo nuevo
  `misattributed`, `needs_human_review` y `should_cite`, la referencia a la que debería
  apuntar. Como `low_overlap`, va a revisión humana y no se rechaza. La confirmación del
  autor la desbloquea.
- **Juez de citas** (`citation_judge.py`, `service.py`):
  - el prompt incluye la FUENTE CITADA (título, primer autor y año);
  - el prompt de sistema le pide `unsupported` cuando la afirmación describe otro trabajo
    que el fragmento solo menciona, o presenta como propio del manuscrito lo que aporta
    la fuente. Este segundo punto cubre el «we define five dimensions» del issue.

  Sin referencias, el prompt no cambia.
- **Redactor** (`redactor.py`): calcula la comprobación sobre sus citas leídas, la deja en
  `citation_check["misattributed_citations"]` y la escribe en el log.
- **Revisor** (`revisor.py`):
  - recibe esas citas en el prompt, como un aviso de error de fundamentación;
  - añade un comentario determinista por cita, igual que el aviso de «sin citas».

  No cambia la puntuación: si el modelo lo pasa por alto, la compuerta lo devuelve igual a
  revisión humana. Los perfiles `revisor.agent.md` de los dos proyectos lo recogen en su
  dominio.
- **Frontend** (`gate.js`, catálogos es/en de Publicaciones): el motivo `misattributed`
  se muestra con el título de la referencia que debería citarse.
- **EDD**:
  - la métrica `citation_support` pasa las referencias del corpus a
    `check_citation_support`;
  - caso nuevo `cita-a-la-fuente-que-solo-menciona` en
    `redactor-citation-support-regressions`. El solape pasa y lo que falla es la
    atribución.
- **Docs**: `docs/governance/publication-gate-rollout.md` lista el motivo nuevo.

## Por qué así

Que una frase hable de otro trabajo con nombre propio se puede comprobar sin interpretar:
basta con cruzar los nombres que aparecen en la frase con la bibliografía. Hacerlo
determinista cubre el caso aunque el Revisor y el juez usen modelos pequeños, que es
cuando fallan. El juez recibe la regla para los casos que la heurística no alcanza, por
ejemplo un trabajo sin nombre propio distintivo.

## Verificación

- `backend/tests/test_citation_misattribution.py` (nuevo) cubre:
  - los nombres que se sacan de cada trabajo;
  - la detección con el caso de OPAAS;
  - el primer autor de otra referencia;
  - que no haya falsos positivos: nombrar la citada, citar la propia, no nombrar a nadie y
    «Wasp» como palabra;
  - nombres compartidos;
  - el motivo `misattributed` en la compuerta y el desbloqueo con la confirmación;
  - el prompt del juez con y sin referencias;
  - el aviso y el comentario del Revisor;
  - el cableado del Redactor.
- `tests/test_edd_citation_support.py` cubre el caso nuevo de regresión.
- Resultados:
  - Esos dos archivos dan 25 passed.
  - Sin el cableado fallan 7: compuerta, juez, Revisor, Redactor y EDD.
  - `python -m evals.agent_behavior.gate`: todo en verde.
  - `scripts/check_i18n.py`: OK.
  - `npm run build` y `npm run build:public`: OK.
  - Suite completa: ver la PR.

## Límites

- Solo detecta trabajos que tienen un nombre distintivo en el título o que se nombran por
  su primer autor. «Un estudio previo demostró…» con la cita equivocada no se ve; para eso
  queda el juez con la nueva regla.
- No se ha medido con modelos reales si el Revisor baja la puntuación con el aviso. Los
  tests usan dobles del LLM.
