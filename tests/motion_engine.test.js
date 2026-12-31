/**
 * Unit tests for KAVACH Motion Graphics Engine (motion_engine.js)
 * Compatible with Jest, Mocha, or standalone Node execution.
 */

const fs = require('fs');
const path = require('path');
const assert = require('assert');

// Provide runner fallbacks for running directly via node
if (typeof describe === 'undefined') {
  global.describe = (name, fn) => {
    fn();
  };
  global.test = (name, fn) => {
    fn();
  };
  global.beforeAll = (fn) => fn();
  global.beforeEach = (fn) => fn();
}

class MockElement {
  constructor(tagName = 'div', id = '', classList = []) {
    this.tagName = tagName.toUpperCase();
    this.id = id;
    this._classList = new Set(classList);
    this.style = {};
    this.children = [];
    this.attributes = {};
    this.textContent = '';
    this.innerHTML = '';
    this.dataset = {};
    this.eventListeners = {};
  }

  get classList() {
    const self = this;
    return {
      add: (...classes) => classes.forEach(c => self._classList.add(c)),
      remove: (...classes) => classes.forEach(c => self._classList.delete(c)),
      toggle: (c) => {
        if (self._classList.has(c)) {
          self._classList.delete(c);
          return false;
        } else {
          self._classList.add(c);
          return true;
        }
      },
      contains: (c) => self._classList.has(c),
      toString: () => Array.from(self._classList).join(' ')
    };
  }

  addEventListener(event, fn) {
    if (!this.eventListeners[event]) {
      this.eventListeners[event] = [];
    }
    this.eventListeners[event].push(fn);
  }

  dispatchEvent(event) {
    const eventType = typeof event === 'string' ? event : event.type;
    const listeners = this.eventListeners[eventType] || [];
    listeners.forEach(fn => fn(event));
  }

  click() {
    this.dispatchEvent({ type: 'click', target: this });
  }

  setAttribute(name, value) {
    this.attributes[name] = String(value);
  }

  getAttribute(name) {
    return this.attributes[name] || null;
  }

  querySelector(selector) {
    return this.querySelectorAll(selector)[0] || null;
  }

  querySelectorAll(selector) {
    const matches = [];
    const search = (node) => {
      for (const child of node.children) {
        if (matchesSelector(child, selector)) {
          matches.push(child);
        }
        search(child);
      }
    };
    search(this);
    return matches;
  }

  appendChild(child) {
    this.children.push(child);
    return child;
  }

  remove() {
    // mock removal
  }
}

function matchesSelector(elem, selector) {
  if (selector.startsWith('.')) {
    return elem.classList.contains(selector.slice(1));
  }
  if (selector.startsWith('#')) {
    return elem.id === selector.slice(1);
  }
  return elem.tagName.toLowerCase() === selector.toLowerCase();
}

function createMockEnvironment() {
  const elementsById = {};
  const root = new MockElement('html');
  const body = new MockElement('body');
  const docElement = new MockElement('html');
  root.appendChild(body);

  const document = {
    documentElement: docElement,
    body: body,
    listeners: {},
    addEventListener: (event, fn) => {
      if (!document.listeners[event]) document.listeners[event] = [];
      document.listeners[event].push(fn);
    },
    dispatchEvent: (event) => {
      const type = typeof event === 'string' ? event : event.type;
      (document.listeners[type] || []).forEach(fn => fn(event));
    },
    getElementById: (id) => elementsById[id] || null,
    querySelector: (sel) => {
      if (sel.startsWith('#')) return elementsById[sel.slice(1)] || null;
      return body.querySelector(sel);
    },
    querySelectorAll: (sel) => {
      const results = [];
      Object.values(elementsById).forEach(el => {
        if (matchesSelector(el, sel)) results.push(el);
      });
      body.querySelectorAll(sel).forEach(el => {
        if (!results.includes(el)) results.push(el);
      });
      return results;
    },
    createElement: (tag) => new MockElement(tag)
  };

  const window = {
    addEventListener: () => {},
    requestAnimationFrame: (cb) => setTimeout(cb, 16),
    document: document,
    navigator: {
      clipboard: {
        writeText: () => Promise.resolve()
      }
    }
  };

  return { document, window, elementsById, body, docElement };
}

describe("Motion Engine Unit Tests", () => {
  let env;
  let scriptContent;

  beforeAll(() => {
    const jsPath = path.resolve(__dirname, '../PRJ-IV &AgenticAi Final Work/kavach_platform/motion_graphics/motion_engine.js');
    scriptContent = fs.readFileSync(jsPath, 'utf8');
  });

  beforeEach(() => {
    env = createMockEnvironment();
  });

  test("EMBED_SNIPPETS contains required graphics presets", () => {
    const vm = require('vm');
    const context = vm.createContext({ document: env.document, window: env.window, console, setTimeout, setInterval, parseFloat, Math });
    vm.runInContext(scriptContent, context);

    assert.ok(scriptContent.includes('radar'));
    assert.ok(scriptContent.includes('highway'));
    assert.ok(scriptContent.includes('interceptor'));
    assert.ok(scriptContent.includes('fuzzer'));
    assert.ok(scriptContent.includes('merkle'));
    assert.ok(scriptContent.includes('ablation'));
    assert.ok(scriptContent.includes('multisig'));
  });

  test("initControls updates speed factor and state classes", () => {
    const speedBtn = new MockElement('button', 'speed1', ['speed-btn']);
    speedBtn.dataset.speed = "1.5";
    env.elementsById['speed1'] = speedBtn;

    const stateAttackBtn = new MockElement('button', 'btnAttack', ['state-btn']);
    stateAttackBtn.dataset.state = "attack";
    env.elementsById['btnAttack'] = stateAttackBtn;

    const themeBtn = new MockElement('button', 'themeToggle', []);
    env.elementsById['themeToggle'] = themeBtn;

    const vm = require('vm');
    const context = vm.createContext({ document: env.document, window: env.window, console, setTimeout, setInterval, parseFloat, Math });
    vm.runInContext(scriptContent, context);

    env.document.dispatchEvent('DOMContentLoaded');

    speedBtn.click();
    assert.strictEqual(env.docElement.style["--anim-speed-factor"], 1.5);

    stateAttackBtn.click();
    assert.strictEqual(env.body.classList.contains("state-attack"), true);

    themeBtn.click();
    assert.strictEqual(env.body.classList.contains("theme-light"), true);
  });

  test("initAblationInteractivity calculates F1 score correctly", () => {
    const toggleProx = new MockElement('button', 'toggleProximity', ['active']);
    const toggleEnt = new MockElement('button', 'toggleEntropy', ['active']);
    const toggleObf = new MockElement('button', 'toggleObfuscation', ['active']);
    const f1Text = new MockElement('span', 'ablationF1Score', []);
    const barFill = new MockElement('div', 'ablationBarFill', []);

    env.elementsById['toggleProximity'] = toggleProx;
    env.elementsById['toggleEntropy'] = toggleEnt;
    env.elementsById['toggleObfuscation'] = toggleObf;
    env.elementsById['ablationF1Score'] = f1Text;
    env.elementsById['ablationBarFill'] = barFill;

    const vm = require('vm');
    const context = vm.createContext({ document: env.document, window: env.window, console, setTimeout, setInterval, parseFloat, Math });
    vm.runInContext(scriptContent, context);

    env.document.dispatchEvent('DOMContentLoaded');

    assert.ok(f1Text.textContent.includes("0.982"));

    toggleObf.click();
    assert.ok(f1Text.textContent.includes("0.764"));
  });

  test("initMerkleTreeInteractivity toggles tamper state", () => {
    const tamperBtn = new MockElement('button', 'tamperSimBtn', []);
    const leaf2 = new MockElement('circle', 'merkleLeaf2', []);
    const rootCircle = new MockElement('circle', 'merkleRootCircle', []);
    const rootText = new MockElement('text', 'merkleRootText', []);
    const hudText = new MockElement('div', 'merkleStatusText', []);

    env.elementsById['tamperSimBtn'] = tamperBtn;
    env.elementsById['merkleLeaf2'] = leaf2;
    env.elementsById['merkleRootCircle'] = rootCircle;
    env.elementsById['merkleRootText'] = rootText;
    env.elementsById['merkleStatusText'] = hudText;

    const vm = require('vm');
    const context = vm.createContext({ document: env.document, window: env.window, console, setTimeout, setInterval, parseFloat, Math });
    vm.runInContext(scriptContent, context);

    env.document.dispatchEvent('DOMContentLoaded');

    tamperBtn.click();
    assert.strictEqual(rootText.textContent, "FAIL");
    assert.ok(hudText.innerHTML.includes("TAMPER DETECTED"));

    tamperBtn.click();
    assert.strictEqual(rootText.textContent, "ROOT");
    assert.ok(hudText.innerHTML.includes("SLSA L3 VERIFIED"));
  });

  test("initMultisigInteractivity updates HSM vault status", () => {
    const btnDual = new MockElement('button', 'btnDualSigned', []);
    const btnRogue = new MockElement('button', 'btnRogueBlocked', []);
    const statusBadge = new MockElement('div', 'hsmStatusBadge', []);
    const lock = new MockElement('div', 'hsmVaultLock', []);

    env.elementsById['btnDualSigned'] = btnDual;
    env.elementsById['btnRogueBlocked'] = btnRogue;
    env.elementsById['hsmStatusBadge'] = statusBadge;
    env.elementsById['hsmVaultLock'] = lock;

    const vm = require('vm');
    const context = vm.createContext({ document: env.document, window: env.window, console, setTimeout, setInterval, parseFloat, Math });
    vm.runInContext(scriptContent, context);

    env.document.dispatchEvent('DOMContentLoaded');

    btnDual.click();
    assert.ok(statusBadge.textContent.includes("2-of-2 SIGNED"));

    btnRogue.click();
    assert.ok(statusBadge.textContent.includes("BLOCKED"));
  });
});
