// Recarga de la página de ejecución (#921). Funciones puras, sin React, para probarlas con node.
//
// La página se abre con `location.state` (secuencia, ajustes...) cuando alguien pulsa «Ejecutar».
// React Router guarda ese estado en el historial del navegador, así que sobrevive a F5: si el
// montaje lanzara el pipeline cada vez que hay estado, recargar crearía otra ejecución. Por eso el
// estado de lanzamiento se consume una vez (la página lo borra del historial) y, sin él, la
// página es de solo lectura: se reengancha a la ejecución viva o muestra la última terminada.

/** ¿La navegación trae una petición de lanzar el pipeline? */
export const isLaunchRequest = (state) =>
  Array.isArray(state?.flowSequence) && state.flowSequence.length > 0;

/** ¿Alguna ejecución del artículo sigue en curso? */
export const hasLiveRun = (runs) => (runs || []).some((r) => r?.status === 'running');

const STEP_STATUS = { running: 'running', completed: 'completed', failed: 'failed', cancelled: 'failed' };

/**
 * Pasos que se pintan al recargar: el último registro de cada agente, en orden de inicio.
 * `runs` llega con el más reciente primero (GET /agents/{id}/runs).
 */
export function stepsFromRuns(runs) {
  const asc = [...(runs || [])].sort((a, b) => String(a.started_at).localeCompare(String(b.started_at)));
  const byAgent = new Map();
  for (const r of asc) {
    if (!r?.agent_name) continue;
    byAgent.delete(r.agent_name);
    byAgent.set(r.agent_name, {
      id: r.agent_name,
      status: STEP_STATUS[r.status] || 'waiting',
      output: r.output_payload || '',
    });
  }
  return [...byAgent.values()];
}
