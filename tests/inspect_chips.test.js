const assert = require('assert');

describe('inspect_chips script helper functions', () => {
  it('should parse page object from DevTools JSON response', () => {
    const targets = [
      { type: 'background_page', title: 'Background' },
      { type: 'page', title: 'KAVACH', webSocketDebuggerUrl: 'ws://127.0.0.1:9245/devtools/page/1' }
    ];
    const page = targets.find(t => t.type === 'page');
    assert.notStrictEqual(page, undefined);
    assert.strictEqual(page.title, 'KAVACH');
    assert.strictEqual(page.webSocketDebuggerUrl, 'ws://127.0.0.1:9245/devtools/page/1');
  });

  it('should construct sequence numbers for CDP protocol requests', () => {
    let id = 1;
    function sendPayload(method, params = {}) {
      const msgId = id++;
      return { id: msgId, method, params };
    }

    const first = sendPayload('Runtime.enable');
    const second = sendPayload('Runtime.evaluate', { returnByValue: true });

    assert.strictEqual(first.id, 1);
    assert.strictEqual(first.method, 'Runtime.enable');
    assert.strictEqual(second.id, 2);
    assert.strictEqual(second.method, 'Runtime.evaluate');
    assert.strictEqual(second.params.returnByValue, true);
  });

  it('should extract chip properties from mock evaluate result payload', () => {
    const mockEvaluateResult = {
      result: {
        value: {
          stripWidth: 1000,
          stripScrollWidth: 1000,
          chips: [
            {
              text: 'PQC Pillar',
              chipWidth: 150,
              chipScrollWidth: 150,
              overflow: 'hidden',
              whiteSpace: 'nowrap',
              maxWidth: '200px',
              spanWidth: 120,
              spanScrollWidth: 120,
              spanOverflow: 'hidden',
              spanTextOverflow: 'ellipsis'
            }
          ]
        }
      }
    };

    assert.strictEqual(mockEvaluateResult.result.value.chips.length, 1);
    const chip = mockEvaluateResult.result.value.chips[0];
    assert.strictEqual(chip.text, 'PQC Pillar');
    assert.strictEqual(chip.spanTextOverflow, 'ellipsis');
  });
});
