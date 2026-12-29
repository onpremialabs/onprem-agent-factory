# Bitácora — #937 Las fuentes aceptadas que solo tienen resumen nunca llegan al RAG

- **Fecha:** 2026-12-29
- **Rama:** `fix/937-abstract-only-sources`
- **Tipo:** fix (bug, `area/backend`, `sev/medium`)

## Problema

Una ficha de la biblioteca aceptada en curación sin texto completo (sin PDF de acceso
abierto, o con una descarga fallida) quedaba `text_status=abstract_only` **sin `doc_id`
ni vectores en Qdrant**. El Investigador recupera por RAG y cruza los `doc_id`
recuperados con la biblioteca (`library.documents_by_rag_id`), así que esas fichas no
aparecían nunca: no se citaban aunque estuvieran aceptadas o marcadas «imprescindible».
En la prueba del 2026-12-28, 9 de 16 fuentes aceptadas eran solo resumen y ninguna
llegó al borrador.

El resto del sistema ya contaba con fichas «solo resumen» indexadas: la evidencia les
reconoce un fragmento sustantivo como máximo (AC16), y la comprobación previa al
lanzamiento las lee por `doc_id`. Faltaba indexar el resumen.

## Qué se hizo

- `backend/app/platform/library_fulltext.py`:
  - `abstract_document(doc)` compone el texto que se indexa. Empieza por la marca
    `ABSTRACT_ONLY_MARK` («Solo resumen: … no le atribuyas nada que no esté aquí»), sigue
    con los metadatos rotulados (título, autores, año, revista) y termina con el resumen.
    Sin resumen devuelve vacío: un título suelto no es evidencia.
  - `index_abstract(project, doc)` lo indexa como **un** fragmento en la biblioteca
    (`__library__`) del proyecto, en la colección derivada por `ProjectContext`.
  - `accept_with_fulltext`: en todos los caminos en que la ficha se queda «solo resumen»
    (no hay URL de acceso abierto, la descarga o la indexación fallan, o se vuelve a
    aceptar una ficha ya aceptada), si no tiene `doc_id` y sí tiene resumen, se indexa el
    resumen y se guarda su `doc_id`. Un fallo nunca rompe la aceptación. El resultado
    lleva `abstract_indexed`, y cuando no se pudo indexar `detail` avisa de que no se
    podrá citar.
  - **Fichas aceptadas antes del arreglo**: basta con volver a aceptarlas en la UI de
    curación para que se indexen. No hace falta una migración de datos.
- `backend/app/routers/agents.py`:
  - La curación devuelve `abstract_indexed`.
  - Al subir el PDF de una ficha «solo resumen», se borran los vectores del resumen
    indexado. Si quedaran, su `doc_id` ya no tendría ficha y volverían como contexto
    duplicado. Si el borrado falla, la subida sigue.
- `backend/app/modules/agents/adapters/investigador.py`: en la lista «FUENTES CITABLES»
  que recibe el Redactor, las fuentes `abstract_only` llevan «SOLO RESUMEN: cítala solo
  por lo que dice su resumen». Sus fragmentos llevan además la marca del propio texto
  indexado.
- Docs: AC11 de `SPEC-034` y `docs/guide/paper-cientifico.md` describen el nuevo comportamiento.
- Frontend (`LibraryRecordsPanel.jsx` + catálogos es/en): al aceptar una ficha que se
  queda «solo resumen» sin indexar (no tiene resumen, o el índice falló), sale un aviso
  de que aún no se puede citar y de que hay que subir el PDF.

## Por qué así

El issue proponía indexar el resumen como un documento corto con una marca, o como
mínimo avisar en la UI. Se hacen las dos cosas: la primera arregla el fallo y la segunda
cubre el caso que la primera no puede resolver (fichas sin resumen). Se usa un solo
fragmento porque un resumen cabe entero, y la evidencia le reconoce a un `abstract_only`
un fragmento como máximo.

## Verificación

- Tests nuevos en `backend/tests/test_library_fulltext.py`:
  - se indexa el resumen al aceptar sin URL abierta y cuando falla la descarga;
  - con texto completo no se indexa el resumen;
  - si falla el índice del resumen, se acepta igualmente y se avisa;
  - sin resumen no se indexa y se avisa;
  - volver a aceptar no reindexa, pero recupera las fichas aceptadas antes del arreglo;
  - subir el PDF borra el resumen indexado;
  - contenido del documento indexado;
  - `index_abstract` escribe en la colección del proyecto, con un fragmento.
- Test nuevo en `backend/tests/test_investigador_substantive_fragments.py`: las fuentes
  «solo resumen» llegan marcadas al Redactor y las de texto completo no.
- Resultados:
  - Los dos archivos dan 41 passed.
  - Sin el arreglo, 10 de los 11 tests nuevos fallan. El que pasa igual es el que
    comprueba que con texto completo no se indexa el resumen.
  - `scripts/check_i18n.py`: OK.
  - `npm run build`: OK.
  - Suite completa: ver la PR.

## Notas

- No hay cambio de esquema: `doc_id` ya existía y era nulo mientras no había texto
  indexado.
- No se ha comprobado de extremo a extremo con Qdrant y un LLM reales. Los tests usan
  dobles del índice, como el resto de `test_library_fulltext.py`.
