// Exports a level of the web game as triangles for tools/world_build.py.
// Usage (from n64/): node tools/export/export_world.js [level] > data/<level>.json
// Serves the repository's web game straight from disk, adds a hook that lets this
// script reach the game's variables, lets the scene settle, then collects every
// mesh that did not move (see collect.js).
const { chromium } = require('playwright');
const fs = require('fs');
const path = require('path');
const ROOT = path.resolve(__dirname, '../../..');
const TYPES = { '.html': 'text/html', '.js': 'text/javascript', '.json': 'application/json',
  '.png': 'image/png', '.glb': 'model/gltf-binary', '.webmanifest': 'application/json', '.svg': 'image/svg+xml' };

(async () => {
  const level = process.argv[2] || 'farm';
  const browser = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
  const page = await browser.newPage({ viewport: { width: 800, height: 450 } });
  page.on('pageerror', e => console.error('page error:', e.message));
  await page.route('http://game.local/**', route => {
    let rel = decodeURIComponent(new URL(route.request().url()).pathname);
    if (rel === '/') rel = '/index.html';
    const file = path.join(ROOT, rel);
    if (!file.startsWith(ROOT) || !fs.existsSync(file)) return route.fulfill({ status: 404, body: '' });
    let body = fs.readFileSync(file);
    if (rel === '/index.html') {
      // The game's code lives in one block; open a door into it just before it closes.
      const s = body.toString();
      const at = s.indexOf('requestAnimationFrame(frame);\n}');
      if (at < 0) throw new Error('could not find the end of the game block');
      const cut = at + 'requestAnimationFrame(frame);\n'.length;
      body = s.slice(0, cut) + 'window.__eval = s => eval(s);\n' + s.slice(cut);
    }
    route.fulfill({ status: 200, body, contentType: TYPES[path.extname(file)] || 'application/octet-stream' });
  });
  await page.goto('http://game.local/?rec&level=' + level);
  await page.waitForFunction(() => !document.getElementById('start').disabled, null, { timeout: 60000 });
  const run = s => page.evaluate(s => window.__eval(s), s);
  await run(fs.readFileSync(path.join(__dirname, 'collect.js'), 'utf8'));
  await run('window.__before = __snap()');
  await page.waitForTimeout(2500);
  const out = await run('__export(window.__before)');
  process.stdout.write(out);
  const j = JSON.parse(out);
  console.error(level, JSON.stringify(j.stats), 'targets', j.targets.length);
  await browser.close();
})();
