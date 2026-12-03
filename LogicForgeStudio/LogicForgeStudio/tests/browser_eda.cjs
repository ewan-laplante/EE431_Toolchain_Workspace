// Run against a local LogicForge instance with a Playwright Chromium installation.
const assert = require('node:assert/strict');
const path = require('node:path');
const { chromium } = require(process.env.LOGICFORGE_PLAYWRIGHT_PATH || 'playwright');

const base = process.env.LOGICFORGE_BROWSER_URL || 'http://127.0.0.1:8765';
const upload = (name, contents) => ({ name, mimeType: 'text/plain', buffer: Buffer.from(contents) });

async function main() {
  const browser = await chromium.launch();
  try {
    const page = await browser.newPage({ baseURL: base, viewport: { width: 1350, height: 960 } });
    const pageErrors = [];
    page.on('pageerror', error => pageErrors.push(error.message));
    const element = id => page.locator('#' + id);
    const visible = id => element(id).waitFor({ state: 'visible' });
    const hidden = id => element(id).waitFor({ state: 'hidden' });
    const requests = [];
    let finished = false;
    const summary = {
      name: 'inverter_demo', instances: 1, ports: 4, internal_nets: 0, ready: true, simulation_ready: true,
      power_nets: { power: 'VDD', ground: 'GND' },
      ports_detail: [{ name: 'A', net: 'external_input', direction: 'input' }, { name: 'Y', net: 'Y', direction: 'output' }],
      mappings: [{ subcircuit: 'MY_INV', cell: 'inverter', pins: { REQUEST: 'A', RESULT: 'Y', HIGH: 'VDD', LOW: 'GND' } }],
    };
    for (const endpoint of ['preview', 'generate', 'run', 'libraries']) {
      await page.route('/api/eda/' + endpoint, async route => {
        const body = route.request().method() === 'POST' ? route.request().postDataJSON() : null;
        requests.push({ endpoint, body });
        if (endpoint === 'libraries') return route.fulfill({ json: { ok: true, processes: { sky130A: ['sky130_fd_sc_hd'] } } });
        if (endpoint === 'preview' && body.source === 'xschem' && !body.dependencies.length) {
          return route.fulfill({ status: 400, json: { ok: false, error: 'Missing Xschem symbol MY_INV.sym' } });
        }
        if (endpoint === 'preview' && body.source === 'xschem' && !body.cells.length) {
          return route.fulfill({ json: { ok: true, summary: { ...summary, ready: false, mappings: [], errors: ['Upload inverter.mag'] } } });
        }
        if (endpoint === 'preview') return route.fulfill({ json: { ok: true, summary } });
        if (endpoint === 'generate') return route.fulfill({ json: { ok: true, summary, workspace: '/generated/inverter_demo' } });
        return route.fulfill({ json: { ok: true, job_id: 'eda-browser-regression', status: 'RUNNING', stage: body.stage } });
      });
    }
    await page.route('/api/job/eda-browser-regression', route => route.fulfill({ json: {
      ok: true, status: finished ? 'CANCELLED' : 'RUNNING', stage: 'all', elapsed_seconds: 1,
      log_file: '/generated/inverter_demo/logs/job.log', log_tail: 'Magic progress output',
      results: { routing: { status: 'PASS' }, drc: { status: 'FAIL', violations: 2 } },
    } }));
    await page.route('/api/job-stop', route => {
      requests.push({ endpoint: 'stop', body: route.request().postDataJSON() });
      finished = true;
      return route.fulfill({ json: { ok: true, status: 'CANCELLED' } });
    });

    await page.goto(base);
    assert.equal(await element('circuit-source').inputValue(), 'xschem');
    assert(await element('eda-generate').isDisabled());
    await hidden('eda-source-csv');
    await hidden('legacy-setup');
    await element('eda-preview').click();
    await visible('eda-error');
    assert.match(await element('eda-error').textContent(), /primary Xschem schematic/);

    await element('eda-schematic').setInputFiles(upload('inverter_demo.sch', 'xschem schematic'));
    await element('eda-preview').click();
    await visible('eda-error');
    assert.match(await element('eda-error').textContent(), /Missing Xschem symbol MY_INV.sym/);
    await element('eda-dependencies').setInputFiles([upload('MY_INV.sym', 'symbol'), upload('MY_INV.sch', 'gate schematic')]);
    await element('eda-preview').click();
    await visible('eda-preview-issues');
    assert.match(await element('eda-preview-issues').textContent(), /Upload inverter\.mag/);
    assert.match(await element('eda-readiness').textContent(), /Review required/);
    assert(await element('eda-generate').isDisabled());
    await element('eda-cells').setInputFiles(upload('inverter.mag', 'Magic layout'));
    await element('eda-map-details').locator('summary').click();
    const mapping = { MY_INV: { cell: 'inverter', pins: summary.mappings[0].pins, kind: 'NotGate' } };
    await element('eda-mapping').fill(JSON.stringify(mapping));
    await element('eda-routing').locator('summary').click();
    await element('eda-columns').fill('3');
    await element('eda-pitch').fill('36.5');
    await element('eda-vectors').setInputFiles(upload('expected.csv', 'A,Y\n0,1\n1,0\n'));
    await element('eda-preview').click();
    await visible('eda-preview-result');
    assert.match(await element('eda-readiness').textContent(), /Ready for placement and routing/);
    assert.match(await element('eda-mappings').textContent(), /REQUEST → A/);
    assert.match(await element('eda-metrics').textContent(), /External ports4/);
    await element('eda-port-list').locator('summary').click();
    assert.match(await element('eda-port-bindings').textContent(), /Aexternal_input · input/);
    await element('eda-port-list').locator('summary').click();
    assert.deepEqual(requests.at(-1).body.mapping, mapping);
    assert.deepEqual(requests.at(-1).body.routing, { columns: 3, pitch_um: 36.5 });
    assert.equal(requests.at(-1).body.csv, null);
    assert.equal(requests.at(-1).body.schematic.name, 'inverter_demo.sch');
    assert.equal(Buffer.from(requests.at(-1).body.dependencies[0].data, 'base64').toString(), 'symbol');

    await element('eda-name').fill('inverter_review');
    await hidden('eda-preview-result');
    assert(await element('eda-generate').isDisabled());
    await element('eda-preview').click();
    await visible('eda-preview-result');
    await element('eda-generate').click();
    await visible('eda-workspace-result');
    assert.match(await element('eda-job-status').textContent(), /Workspace generated/);
    assert.equal(await element('eda-workspace-path').textContent(), '/generated/inverter_demo');
    assert.equal(requests.at(-1).body.name, 'inverter_review');

    await element('eda-run').click();
    await visible('eda-job-log');
    await visible('eda-stop');
    assert.match(await element('eda-job-status').textContent(), /RUNNING/);
    assert.match(await element('eda-stage-results').textContent(), /Magic DRCFAIL.*2 violations/);
    await element('eda-stop').click();
    await hidden('eda-stop');
    assert.match(await element('eda-job-status').textContent(), /CANCELLED/);
    assert.deepEqual(requests.at(-1).body, { job_id: 'eda-browser-regression' });
    if (process.env.LOGICFORGE_BROWSER_EVIDENCE) {
      await page.screenshot({ path: path.join(process.env.LOGICFORGE_BROWSER_EVIDENCE, 'workspace-preview-and-stage-results.png'), fullPage: true });
    }

    await element('circuit-source').selectOption('csv');
    await hidden('eda-source-schematic');
    await element('eda-csv').setInputFiles(upload('gates.csv', 'source connectivity'));
    await element('physical-workflow').selectOption('import');
    await element('eda-cell-source').selectOption('standard');
    await page.waitForFunction(() => !document.getElementById('eda-library').disabled);
    await visible('eda-custom-cells');
    await element('eda-layout').setInputFiles(upload('top.mag', 'Magic top-level layout'));
    await element('eda-preview').click();
    await visible('eda-preview-result');
    assert.match(await element('eda-readiness').textContent(), /Ready for layout verification/);
    assert.equal(requests.at(-1).body.source, 'csv');
    assert.equal(requests.at(-1).body.schematic, null);
    assert.equal(requests.at(-1).body.layout.name, 'top.mag');
    assert.equal(requests.at(-1).body.library, 'sky130_fd_sc_hd');
    await element('eda-generate').click();
    await page.waitForFunction(() => document.getElementById('eda-stage').value === 'verify');
    assert(await element('eda-stage').locator('option[value=route]').isDisabled());

    await element('circuit-source').selectOption('cv');
    await hidden('physical-setup');
    await visible('legacy-setup');
    await element('cv-input').setInputFiles(path.join(__dirname, '..', 'examples', 'cv', 'generated_xor.cv'));
    await element('inspect').click();
    await visible('inspection');
    assert.match(await element('inspection').textContent(), /gates.*IN.*OUT/);

    await element('circuit-source').selectOption('xschem');
    await page.setViewportSize({ width: 390, height: 844 });
    assert(await page.evaluate(() => document.documentElement.scrollWidth === innerWidth), 'layout spills outside mobile viewport');
    assert.deepEqual(pageErrors, []);
    console.log('PASS Chromium EDA UI: Xschem uploads, errors, mapping and preview invalidation, workspace, stage tracking/cancellation, CSV/standard import, legacy inspection, and mobile layout.');
  } finally {
    await browser.close();
  }
}

main().catch(error => {
  console.error(error);
  process.exitCode = 1;
});
