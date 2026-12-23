import test from 'node:test';
import assert from 'node:assert/strict';
import { isLaunchRequest, hasLiveRun, stepsFromRuns } from './executionReload.js';

test('solo una navegación con secuencia pide lanzar; sin estado no se lanza nada', () => {
  assert.equal(isLaunchRequest({ flowSequence: ['investigador'] }), true);
  assert.equal(isLaunchRequest(null), false);
  assert.equal(isLaunchRequest({}), false);
  assert.equal(isLaunchRequest({ flowSequence: [] }), false);
});

test('se detecta una ejecución viva', () => {
  assert.equal(hasLiveRun([{ status: 'completed' }, { status: 'running' }]), true);
  assert.equal(hasLiveRun([{ status: 'completed' }]), false);
  assert.equal(hasLiveRun(undefined), false);
});

test('los pasos salen del último registro de cada agente, en orden de inicio', () => {
  const runs = [
    { agent_name: 'redactor', status: 'running', started_at: '2026-01-02T10:00:00' },
    { agent_name: 'investigador', status: 'failed', started_at: '2026-01-01T10:00:00' },
    { agent_name: 'investigador', status: 'completed', started_at: '2026-01-02T09:00:00' },
  ];
  assert.deepEqual(stepsFromRuns(runs).map((s) => [s.id, s.status]),
    [['investigador', 'completed'], ['redactor', 'running']]);
});
