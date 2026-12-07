import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import { initEvaluationReport } from '../src/evaluation-report.js';

function createMockElement(id = '') {
  const listeners = new Map();
  const children = [];
  return {
    id,
    value: '',
    textContent: '',
    disabled: false,
    hidden: false,
    dataset: {},
    style: {},
    classList: { add() {}, remove() {}, toggle() {} },
    setAttribute() {},
    removeAttribute() {},
    append(...nodes) {
      children.push(...nodes);
      if (id === 'evaluation-scope' && !this.value && nodes[0]?.value) this.value = nodes[0].value;
    },
    addEventListener(type, fn) { listeners.set(type, fn); },
    dispatchEvent(event) { listeners.get(event.type)?.(event); },
    click() {},
    children,
  };
}

test('manifest declares unlimitedStorage so multi-course feedback exports do not hit Chrome 10 MB quota', () => {
  const manifest = JSON.parse(fs.readFileSync(new URL('../manifest.json', import.meta.url), 'utf8'));
  assert.ok(manifest.permissions.includes('storage'));
  assert.ok(manifest.permissions.includes('unlimitedStorage'));
});

test('mid-collection storage quota failure rolls back unsaved in-memory state and reports clear message', async () => {
  const elements = new Map([
    'evaluation-scope', 'evaluation-start', 'evaluation-stop', 'evaluation-refresh',
    'evaluation-export', 'evaluation-package', 'evaluation-status', 'evaluation-age',
  ].map(id => [id, createMockElement(id)]));
  const storage = {};
  let detailCalls = 0;
  let failOnSecondDetail = true;

  const prevDocument = globalThis.document;
  const prevChrome = globalThis.chrome;
  const prevWindow = globalThis.window;
  const prevURL = globalThis.URL;
  const prevSetTimeout = globalThis.setTimeout;
  let lastBlob = null;

  try {
    globalThis.document = {
      querySelector: selector => elements.get(selector.replace(/^#/, '')) || null,
      createElement: () => createMockElement(),
    };
    globalThis.window = { dispatchEvent() {} };
    globalThis.URL = {
      createObjectURL(blob) { lastBlob = blob; return 'blob:test'; },
      revokeObjectURL() {},
    };
    globalThis.setTimeout = () => 0;
    globalThis.chrome = {
      storage: {
        local: {
          async get(k) { return { [k]: structuredClone(storage[k]) }; },
          async set(values) {
            const report = Object.values(values)[0];
            const savedDetails = report?.jobs?.[0]?.rows?.filter(r => r.details).length || 0;
            if (failOnSecondDetail && savedDetails >= 2) {
              throw new Error('QUOTA_BYTES quota exceeded');
            }
            Object.assign(storage, structuredClone(values));
          },
        },
      },
      runtime: {
        async sendMessage(msg) {
          if (!msg.activityId) return { groups: [{ code: 'PM1_121', id: '1' }] };
          if (msg.detailUrl) {
            detailCalls++;
            return { details: [{ feedback: `Feedback completo ${detailCalls}`, kind: 'Feedback específico' }] };
          }
          return {
            complete: true,
            evaluationRows: [
              { userId: '1', name: 'Aluno 1', detailUrl: 'https://ava.example/review?attempt=1', kind: 'Avaliação do questionário', state: 'Leitura completa pendente' },
              { userId: '2', name: 'Aluno 2', detailUrl: 'https://ava.example/review?attempt=2', kind: 'Avaliação do questionário', state: 'Leitura completa pendente' },
            ],
          };
        },
      },
    };

    const course = { courseId: '25', moduleCode: 'PMMFC004', activities: [{ type: 'quiz', activityId: '2317', name: 'Questionário: Unidade 2' }] };
    await initEvaluationReport(course, ['PM1_121']);

    await elements.get('evaluation-start').onclick();

    // Status explains the storage quota error in Portuguese.
    assert.match(elements.get('evaluation-status').textContent, /Armazenamento local cheio/);
    // Persisted storage has detail 1, not detail 2.
    const persistedRows = storage['evaluationExport:25:2317'].jobs[0].rows;
    assert.ok(persistedRows[0].details);
    assert.equal(persistedRows[1].details, undefined);

    // Exporting immediately matches persisted storage (in-memory unsaved detail 2 was rolled back).
    elements.get('evaluation-export').onclick();
    const lastCsv = await lastBlob.text();
    assert.ok(lastCsv.includes('Feedback completo 1'));
    assert.ok(!lastCsv.includes('Feedback completo 2'));

    // Once quota is lifted, resuming retries only the unsaved second detail and completes.
    failOnSecondDetail = false;
    await elements.get('evaluation-start').onclick();
    assert.equal(detailCalls, 3);
    assert.ok(storage['evaluationExport:25:2317'].finished);
    assert.ok(storage['evaluationExport:25:2317'].jobs[0].rows[1].details);
  } finally {
    globalThis.document = prevDocument;
    globalThis.chrome = prevChrome;
    globalThis.window = prevWindow;
    globalThis.URL = prevURL;
    globalThis.setTimeout = prevSetTimeout;
  }
});
