#!/usr/bin/env node
'use strict';

const fs = require('fs');
const http = require('http');
const os = require('os');
const path = require('path');
const { execFileSync } = require('child_process');
const zlib = require('zlib');

function parseArgs(argv) {
  const opts = {
    distDir: path.resolve(process.cwd(), 'builds/godot-web'),
    shotsDir: null,
    timeoutMs: 60000,
  };
  for (let i = 0; i < argv.length; i += 1) {
    const arg = argv[i];
    if (arg === '--dist' && i + 1 < argv.length) {
      opts.distDir = path.resolve(argv[++i]);
    } else if (arg === '--shots-dir' && i + 1 < argv.length) {
      opts.shotsDir = path.resolve(argv[++i]);
    } else if (arg === '--timeout-ms' && i + 1 < argv.length) {
      opts.timeoutMs = Number(argv[++i]);
    } else if (arg === '-h' || arg === '--help') {
      console.log('Usage: node tools/verify_godot_web.cjs [--dist DIR] [--shots-dir DIR] [--timeout-ms MS]');
      process.exit(0);
    } else {
      throw new Error(`Unknown argument: ${arg}`);
    }
  }
  return opts;
}

function resolvePlaywright() {
  const candidates = [];
  if (process.env.PLAYWRIGHT_NODE_PATH) {
    candidates.push(process.env.PLAYWRIGHT_NODE_PATH);
  }
  if (process.env.NODE_PATH) {
    for (const p of process.env.NODE_PATH.split(path.delimiter)) {
      if (p) candidates.push(p);
    }
  }
  candidates.push(
    path.resolve(process.cwd(), 'node_modules'),
    '/workspace/follow-me-drone-agent/node_modules',
    '/workspace/uniStemCourseSimulators/frontend/node_modules',
    '/workspace/anagen/node_modules',
  );
  try {
    const globalRoot = execFileSync('npm', ['root', '-g'], { encoding: 'utf8', stdio: ['ignore', 'pipe', 'ignore'] }).trim();
    if (globalRoot) candidates.push(globalRoot);
  } catch (_) {
    // Ignore npm lookup failure
  }

  for (const base of candidates) {
    for (const pkg of ['playwright-core', 'playwright']) {
      const target = base.endsWith(pkg) ? base : path.join(base, pkg);
      if (fs.existsSync(target)) {
        return require(target);
      }
    }
  }
  return require('playwright-core');
}

function resolveChromiumExecutable(pw) {
  const envExec = process.env.PLAYWRIGHT_CHROMIUM_EXECUTABLE_PATH;
  if (envExec && fs.existsSync(envExec)) {
    return envExec;
  }
  if (pw && pw.chromium && typeof pw.chromium.executablePath === 'function') {
    const defaultExec = pw.chromium.executablePath();
    if (defaultExec && fs.existsSync(defaultExec)) {
      return defaultExec;
    }
  }
  const exactFallback = '/home/vscode/.cache/ms-playwright/chromium-1248/chrome-linux64/chrome';
  if (fs.existsSync(exactFallback)) {
    return exactFallback;
  }
  const cacheDir = path.join(os.homedir(), '.cache', 'ms-playwright');
  if (fs.existsSync(cacheDir)) {
    const entries = fs.readdirSync(cacheDir).filter((d) => d.startsWith('chromium-')).sort().reverse();
    for (const entry of entries) {
      const candidate = path.join(cacheDir, entry, 'chrome-linux64', 'chrome');
      if (fs.existsSync(candidate)) {
        return candidate;
      }
    }
  }
  throw new Error('Unable to locate headless Chromium executable for Playwright.');
}

const MIME_TYPES = {
  '.html': 'text/html; charset=utf-8',
  '.js': 'application/javascript; charset=utf-8',
  '.mjs': 'application/javascript; charset=utf-8',
  '.wasm': 'application/wasm',
  '.pck': 'application/octet-stream',
  '.json': 'application/json; charset=utf-8',
  '.png': 'image/png',
  '.svg': 'image/svg+xml',
  '.css': 'text/css; charset=utf-8',
  '.ico': 'image/x-icon',
};

function startPlainHttpServer(distDir) {
  const rootReal = fs.realpathSync(distDir);
  return new Promise((resolve, reject) => {
    const server = http.createServer((req, res) => {
      const urlPath = (req.url || '/').split('?')[0];
      const relPath = urlPath === '/' ? 'index.html' : decodeURIComponent(urlPath.replace(/^\/+/, ''));
      const candidate = path.resolve(rootReal, relPath);
      if (candidate !== rootReal && !candidate.startsWith(rootReal + path.sep)) {
        res.writeHead(403, { 'Content-Type': 'text/plain' });
        res.end('Forbidden');
        return;
      }
      if (!fs.existsSync(candidate) || !fs.statSync(candidate).isFile()) {
        if (urlPath === '/favicon.ico') {
          res.writeHead(204, { 'Cache-Control': 'no-cache' });
          res.end();
          return;
        }
        res.writeHead(404, { 'Content-Type': 'text/plain' });
        res.end('Not found');
        return;
      }
      const ext = path.extname(candidate).toLowerCase();
      const stat = fs.statSync(candidate);
      // Deliberately serve plain HTTP WITHOUT Cross-Origin-Opener-Policy or Cross-Origin-Embedder-Policy.
      // Use Cache-Control: no-cache (not no-store) with explicit Content-Length so Chromium does not
      // emit net::ERR_ABORTED when Godot's Preloader clones the streaming index.wasm Response.
      res.writeHead(200, {
        'Content-Type': MIME_TYPES[ext] || 'application/octet-stream',
        'Content-Length': stat.size,
        'Cache-Control': 'no-cache',
      });
      fs.createReadStream(candidate).pipe(res);
    });
    server.on('error', reject);
    server.listen(0, '127.0.0.1', () => {
      const addr = server.address();
      resolve({ server, port: addr.port });
    });
  });
}

function paethPredictor(a, b, c) {
  const p = a + b - c;
  const pa = Math.abs(p - a);
  const pb = Math.abs(p - b);
  const pc = Math.abs(p - c);
  if (pa <= pb && pa <= pc) return a;
  if (pb <= pc) return b;
  return c;
}

function analyzePngBuffer(pngBuf) {
  const sig = Buffer.from([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a]);
  if (pngBuf.length < 32 || !pngBuf.subarray(0, 8).equals(sig)) {
    throw new Error('Buffer is not a valid PNG screenshot');
  }
  let offset = 8;
  let width = 0;
  let height = 0;
  let bitDepth = 0;
  let colorType = 0;
  const idatChunks = [];
  while (offset + 8 <= pngBuf.length) {
    const length = pngBuf.readUInt32BE(offset);
    const type = pngBuf.subarray(offset + 4, offset + 8).toString('ascii');
    const data = pngBuf.subarray(offset + 8, offset + 8 + length);
    if (type === 'IHDR') {
      width = data.readUInt32BE(0);
      height = data.readUInt32BE(4);
      bitDepth = data[8];
      colorType = data[9];
    } else if (type === 'IDAT') {
      idatChunks.push(data);
    } else if (type === 'IEND') {
      break;
    }
    offset += 12 + length;
  }
  if (bitDepth !== 8 || (colorType !== 2 && colorType !== 6)) {
    throw new Error(`Unsupported PNG format: bitDepth=${bitDepth} colorType=${colorType}`);
  }
  const bpp = colorType === 6 ? 4 : 3;
  const stride = width * bpp;
  const raw = zlib.inflateSync(Buffer.concat(idatChunks));
  const decoded = Buffer.alloc(height * stride);
  for (let y = 0; y < height; y += 1) {
    const filter = raw[y * (stride + 1)];
    const rowIn = y * (stride + 1) + 1;
    const rowOut = y * stride;
    for (let x = 0; x < stride; x += 1) {
      const val = raw[rowIn + x];
      const a = x >= bpp ? decoded[rowOut + x - bpp] : 0;
      const b = y > 0 ? decoded[rowOut - stride + x] : 0;
      const c = (x >= bpp && y > 0) ? decoded[rowOut - stride + x - bpp] : 0;
      let recon = val;
      if (filter === 1) recon = (val + a) & 0xff;
      else if (filter === 2) recon = (val + b) & 0xff;
      else if (filter === 3) recon = (val + ((a + b) >> 1)) & 0xff;
      else if (filter === 4) recon = (val + paethPredictor(a, b, c)) & 0xff;
      decoded[rowOut + x] = recon;
    }
  }

  const colors = new Set();
  let minLuma = 255;
  let maxLuma = 0;
  const stepX = Math.max(1, Math.floor(width / 40));
  const stepY = Math.max(1, Math.floor(height / 30));
  for (let y = 0; y < height; y += stepY) {
    for (let x = 0; x < width; x += stepX) {
      const idx = y * stride + x * bpp;
      const r = decoded[idx];
      const g = decoded[idx + 1];
      const b = decoded[idx + 2];
      colors.add(`${r >> 3},${g >> 3},${b >> 3}`);
      const luma = 0.2126 * r + 0.7152 * g + 0.0722 * b;
      if (luma < minLuma) minLuma = luma;
      if (luma > maxLuma) maxLuma = luma;
    }
  }
  return {
    width,
    height,
    distinctBuckets: colors.size,
    lumaSpread: Math.round((maxLuma - minLuma) * 100) / 100,
  };
}

function assert(cond, msg) {
  if (!cond) {
    throw new Error(`Assertion failed: ${msg}`);
  }
}

async function waitFrames(page, ms = 450) {
  await page.evaluate(
    () => new Promise((resolve) => requestAnimationFrame(() => requestAnimationFrame(resolve)))
  );
  if (ms > 0) {
    await page.waitForTimeout(ms);
  }
}

async function captureAndVerify(page, shotsDir, filename) {
  const buf = await page.screenshot({ type: 'png' });
  const stats = analyzePngBuffer(buf);
  assert(stats.distinctBuckets >= 12, `${filename} looks blank/uniform (${stats.distinctBuckets} color buckets)`);
  assert(stats.lumaSpread >= 25, `${filename} has low contrast spread (${stats.lumaSpread})`);
  if (shotsDir) {
    fs.mkdirSync(shotsDir, { recursive: true });
    fs.writeFileSync(path.join(shotsDir, filename), buf);
  }
  return { buf, stats };
}

async function main() {
  const opts = parseArgs(process.argv.slice(2));
  assert(fs.existsSync(path.join(opts.distDir, 'index.html')), `Missing ${path.join(opts.distDir, 'index.html')}`);

  const pw = resolvePlaywright();
  const executablePath = resolveChromiumExecutable(pw);
  const { server, port } = await startPlainHttpServer(opts.distDir);
  const baseUrl = `http://127.0.0.1:${port}/index.html`;

  let browser;
  const errors = [];
  const externalRequests = [];

  try {
    browser = await pw.chromium.launch({
      headless: true,
      executablePath,
      args: [
        '--no-sandbox',
        '--disable-setuid-sandbox',
        '--disable-dev-shm-usage',
        '--use-gl=angle',
        '--use-angle=swiftshader',
        '--enable-unsafe-swiftshader',
        '--enable-webgl',
        '--ignore-gpu-blocklist',
      ],
    });
    const context = await browser.newContext({ viewport: { width: 1280, height: 720 } });
    const page = await context.newPage();

    page.on('pageerror', (err) => errors.push(`pageerror: ${err.message}`));
    page.on('console', (msg) => {
      if (msg.type() === 'error') {
        errors.push(`console.error: ${msg.text()}`);
      }
    });
    page.on('requestfailed', (req) => {
      errors.push(`requestfailed: ${req.url()} (${req.failure()?.errorText || 'unknown'})`);
    });
    page.on('response', (res) => {
      if (res.status() >= 400) {
        errors.push(`http_${res.status()}: ${res.url()}`);
      }
    });

    await page.route('**/*', (route) => {
      const url = route.request().url();
      if (
        url.startsWith(`http://127.0.0.1:${port}/`) ||
        url.startsWith('data:') ||
        url.startsWith('blob:')
      ) {
        return route.continue();
      }
      externalRequests.push(url);
      return route.abort();
    });

    await page.goto(baseUrl, { waitUntil: 'domcontentloaded', timeout: opts.timeoutMs });

    // Confirm plain HTTP response has no COOP/COEP headers
    const headerCheck = await page.evaluate(async (url) => {
      const resp = await fetch(url);
      return {
        coop: resp.headers.get('cross-origin-opener-policy'),
        coep: resp.headers.get('cross-origin-embedder-policy'),
      };
    }, baseUrl);
    assert(headerCheck.coop === null && headerCheck.coep === null, 'Server must not emit COOP/COEP headers');

    await page.waitForFunction(
      () => Boolean(window.__HABITAT_WALKTHROUGH__ && window.__HABITAT_WALKTHROUGH__.ready === true),
      null,
      { timeout: opts.timeoutMs }
    );

    const canvasBox = await page.locator('canvas').boundingBox();
    assert(canvasBox && canvasBox.width >= 800 && canvasBox.height >= 500, `Unexpected canvas box: ${JSON.stringify(canvasBox)}`);

    const initialState = await page.evaluate(() => ({ ...window.__HABITAT_WALKTHROUGH__ }));
    assert(initialState.siteCount === 7, `Expected siteCount=7, got ${initialState.siteCount}`);
    assert(initialState.zoneCount === 10, `Expected zoneCount=10, got ${initialState.zoneCount}`);
    assert(Array.isArray(initialState.deferredSites) && initialState.deferredSites.includes('deep-space-ship'), 'Missing deferred deep-space-ship');
    assert(initialState.sustainability === 'not_assessed', `Expected sustainability=not_assessed, got ${initialState.sustainability}`);
    assert(initialState.bunkerGatesResolved === 0 && initialState.bunkerGatesUnresolved === 15, 'Expected 0/15 resolved/unresolved gates');
    assert(initialState.activeSite === 'earth-subsurface', `Expected initial site earth-subsurface, got ${initialState.activeSite}`);
    assert(initialState.cameraMode === 'orbit', `Expected initial cameraMode=orbit, got ${initialState.cameraMode}`);

    await waitFrames(page, 500);
    const earthShot = await captureAndVerify(page, opts.shotsDir, '01-earth-subsurface.png');

    // Switch to mars-subsurface
    await page.evaluate(() => window.__HABITAT_WALKTHROUGH__.selectSite('mars-subsurface'));
    await page.waitForFunction(() => window.__HABITAT_WALKTHROUGH__.activeSite === 'mars-subsurface', null, { timeout: 10000 });
    await waitFrames(page, 400);
    const marsShot = await captureAndVerify(page, opts.shotsDir, '02-mars-subsurface.png');
    assert(!earthShot.buf.equals(marsShot.buf), 'Mars screenshot must visually differ from Earth screenshot');

    // Switch to orbital-station
    await page.evaluate(() => window.__HABITAT_WALKTHROUGH__.selectSite('orbital-station'));
    await page.waitForFunction(() => window.__HABITAT_WALKTHROUGH__.activeSite === 'orbital-station', null, { timeout: 10000 });
    await waitFrames(page, 400);
    const orbitalShot = await captureAndVerify(page, opts.shotsDir, '03-orbital-station.png');
    assert(!marsShot.buf.equals(orbitalShot.buf), 'Orbital screenshot must visually differ from Mars screenshot');

    // Return to earth-subsurface via keyboard '1' and select fabrication-yard
    await page.locator('canvas').click({ position: { x: 640, y: 360 } });
    await page.keyboard.press('Digit1');
    await page.waitForFunction(() => window.__HABITAT_WALKTHROUGH__.activeSite === 'earth-subsurface', null, { timeout: 10000 });
    await page.evaluate(() => window.__HABITAT_WALKTHROUGH__.selectZone('fabrication-yard'));
    await page.waitForFunction(() => window.__HABITAT_WALKTHROUGH__.selectedZone === 'fabrication-yard', null, { timeout: 10000 });
    const fabState = await page.evaluate(() => ({ ...window.__HABITAT_WALKTHROUGH__ }));
    assert(fabState.selectedZoneVisualStatus === 'deficit_or_limited', `Expected fabrication-yard deficit_or_limited, got ${fabState.selectedZoneVisualStatus}`);
    await waitFrames(page, 400);
    await captureAndVerify(page, opts.shotsDir, '04-fabrication-yard.png');

    // Toggle Walk mode with Tab and move forward
    await page.keyboard.press('Tab');
    await page.waitForFunction(() => window.__HABITAT_WALKTHROUGH__.cameraMode === 'walk', null, { timeout: 10000 });
    await page.keyboard.down('KeyW');
    await page.waitForTimeout(200);
    await page.keyboard.up('KeyW');
    await waitFrames(page, 350);
    await captureAndVerify(page, opts.shotsDir, '05-walk-mode.png');

    // Reset back to Orbit and open Bunker Core Metadata popover with M
    await page.keyboard.press('Tab');
    await page.keyboard.press('KeyR');
    await page.keyboard.press('KeyM');
    await page.waitForFunction(() => window.__HABITAT_WALKTHROUGH__.metadataOpen === true, null, { timeout: 10000 });
    await waitFrames(page, 350);
    await captureAndVerify(page, opts.shotsDir, '06-bunker-metadata.png');
    await page.keyboard.press('KeyM');
    await page.waitForFunction(() => window.__HABITAT_WALKTHROUGH__.metadataOpen === false, null, { timeout: 10000 });

    assert(externalRequests.length === 0, `External network requests blocked: ${externalRequests.join(', ')}`);
    assert(errors.length === 0, `Browser errors recorded:\n${errors.join('\n')}`);

    console.log(JSON.stringify({
      status: 'ok',
      plainHttpNoCoopCoep: true,
      canvasBox,
      initialState,
      earthStats: earthShot.stats,
      marsStats: marsShot.stats,
      orbitalStats: orbitalShot.stats,
      fabZoneStatus: fabState.selectedZoneVisualStatus,
      shotsDir: opts.shotsDir,
    }, null, 2));
  } finally {
    if (browser) {
      await browser.close();
    }
    await new Promise((resolve) => server.close(resolve));
  }
}

main().catch((err) => {
  console.error(`ERROR: ${err.stack || err.message}`);
  process.exit(1);
});
