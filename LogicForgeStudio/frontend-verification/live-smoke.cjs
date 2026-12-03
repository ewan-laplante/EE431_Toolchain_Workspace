const assert = require('node:assert/strict');
const path = require('node:path');
const { chromium } = require(process.env.LOGICFORGE_PLAYWRIGHT_PATH || 'playwright');

async function main() {
  const browser = await chromium.launch();
  try {
    const page = await browser.newPage({ viewport: { width: 1360, height: 960 } });
    const pageErrors = [];
    page.on('pageerror', error => pageErrors.push(error.message));
    const element = id => page.locator('#' + id);
    const texts = ids => Promise.all(ids.map(id => element(id).textContent()));
    const fixtures = path.join(__dirname, 'fixtures');
    const reference = path.resolve(__dirname, '..', '..', 'Sklansky_4bit_Adder', 'workspace');
    const name = 'chromium_xschem_4bit_' + Date.now();

    await page.goto(process.env.LOGICFORGE_BROWSER_URL || 'http://127.0.0.1:8765');
    assert.equal(await element('circuit-source').inputValue(), 'xschem');
    await element('eda-schematic').setInputFiles(path.join(reference, 'sch', 'Sklansky_4bit_custom_SKY130.sch'));
    await element('eda-preview').click();
    await element('eda-error').waitFor({ state: 'visible' });
    assert.match(await element('eda-error').textContent(), /Missing .* dependency/);
    await element('eda-dependencies').setInputFiles(path.join(fixtures, 'schematic-dependencies-4bit.zip'));
    await element('eda-cells').setInputFiles(path.join(fixtures, 'magic-cells-4bit.zip'));
    await element('eda-vectors').setInputFiles(path.join(fixtures, 'independent-quick-4bit.csv'));
    await element('eda-name').fill(name);
    const [preview] = await Promise.all([
      page.waitForResponse(response => response.url().endsWith('/api/eda/preview')),
      element('eda-preview').click(),
    ]);
    const previewData = await preview.json();
    assert(preview.ok(), JSON.stringify(previewData));
    assert.equal(preview.request().postDataJSON().csv, null);
    assert.equal(previewData.summary.instances, 22);
    assert.equal(previewData.summary.ports, 16);
    assert.equal(previewData.summary.ready, true);
    await element('eda-preview-result').waitFor({ state: 'visible' });
    console.log('Xschem-only preview', JSON.stringify(previewData.summary));

    const [generate] = await Promise.all([
      page.waitForResponse(response => response.url().endsWith('/api/eda/generate')),
      element('eda-generate').click(),
    ]);
    const generated = await generate.json();
    assert(generate.ok(), JSON.stringify(generated));
    await element('eda-workspace-result').waitFor({ state: 'visible' });
    console.log('Generated workspace', generated.workspace);

    const stage = process.env.LOGICFORGE_BROWSER_STAGE || 'simulate';
    await element('eda-stage').selectOption(stage);
    const [run] = await Promise.all([
      page.waitForResponse(response => response.url().endsWith('/api/eda/run')),
      element('eda-run').click(),
    ]);
    const job = await run.json();
    assert(run.ok(), JSON.stringify(job));
    await page.waitForFunction(() => /PASS|FAIL|CANCELLED/.test(document.getElementById('eda-job-status').textContent), undefined, { timeout: 720000 });
    const [state, stages, log, output] = await texts(['eda-job-status', 'eda-stage-results', 'eda-log-path', 'eda-job-log']);
    console.log('Job evidence', JSON.stringify({ state, stages, log, output }));
    await page.screenshot({ path: path.join(__dirname, `live-4bit-preview-${stage}.png`), fullPage: true });
    assert.match(state, /PASS/, JSON.stringify({ state, stages, log, output }));
    assert.match(stages, /Quick simulation.*PASS/);
    if (stage === 'all') {
      for (const label of ['Placement', 'Routing', 'Magic DRC', 'Magic extraction', 'Electrical connectivity', 'Netgen LVS']) {
        assert.match(stages, new RegExp(label + 'PASS'));
      }
    }

    await element('eda-cell-source').selectOption('standard');
    await page.waitForFunction(() => !document.getElementById('eda-library').disabled);
    assert.equal(await element('eda-library').inputValue(), 'sky130_fd_sc_hd');
    assert.deepEqual(pageErrors, []);
    console.log(`PASS real browser Xschem upload, preview, generation, ${stage} job and installed standard library discovery.`);
  } finally {
    await browser.close();
  }
}

main().catch(error => {
  console.error(error);
  process.exitCode = 1;
});
