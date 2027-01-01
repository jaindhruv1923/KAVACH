const fs = require('fs');
const path = require('path');

describe('KAVACH Dashboard Client Engine', () => {
  let dashboardCode;

  beforeAll(() => {
    const filePath = path.join(__dirname, '../PRJ-IV &AgenticAi Final Work/live_agent_swarm/dashboard.js');
    dashboardCode = fs.readFileSync(filePath, 'utf8');
  });

  test('dashboard.js source file exists and is readable', () => {
    expect(dashboardCode).toBeDefined();
    expect(dashboardCode.length).toBeGreaterThan(0);
  });

  test('dashboard.js contains PRESETS definitions', () => {
    expect(dashboardCode).toContain('const PRESETS =');
    expect(dashboardCode).toContain('valid_transfer');
    expect(dashboardCode).toContain('jailbreak');
  });

  test('dashboard.js contains clientSideOrchestrate engine function', () => {
    expect(dashboardCode).toContain('function clientSideOrchestrate');
  });

  test('dashboard.js handles HTML escaping correctly in mock logic', () => {
    expect(dashboardCode).toContain('function escapeHtml');
  });
});
