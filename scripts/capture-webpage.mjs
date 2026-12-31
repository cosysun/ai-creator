#!/usr/bin/env node
/**
 * Capture a public URL or local HTML fixture into a PNG (optional short scroll frames).
 * Discovers Playwright from PLAYWRIGHT_PATH, --playwright-path, NODE_PATH, and common
 * global npm/pnpm locations before falling back to system Chrome.
 * Never writes secrets. Output paths stay caller-controlled.
 */
import {createRequire} from 'node:module';
import {spawn, execSync} from 'node:child_process';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import {pathToFileURL} from 'node:url';

const require = createRequire(import.meta.url);

function arg(name, fallback = undefined) {
  const i = process.argv.indexOf(name);
  return i >= 0 ? process.argv[i + 1] : fallback;
}

function has(name) {
  return process.argv.includes(name);
}

function toTarget(input) {
  if (!input) throw new Error('需要 --url 或 --file');
  if (/^https?:\/\//i.test(input) || input.startsWith('file:')) return input;
  return pathToFileURL(path.resolve(input)).href;
}

function tryRequire(candidate) {
  if (!candidate) return null;
  try {
    return require(candidate);
  } catch {
    return null;
  }
}

function globalPlaywrightCandidates() {
  const home = os.homedir();
  const found = [
    'playwright',
    path.resolve('motion/node_modules/playwright'),
    path.resolve('node_modules/playwright'),
    '/usr/lib/node_modules/playwright',
    '/usr/local/lib/node_modules/playwright',
    path.join(home, '.npm-global/lib/node_modules/playwright'),
    path.join(home, '.local/lib/node_modules/playwright'),
  ];
  for (const root of (process.env.NODE_PATH || '').split(path.delimiter).filter(Boolean)) {
    found.push(path.join(root, 'playwright'));
    found.push(root);
  }
  try {
    const npmRoot = execSync('npm root -g', {encoding: 'utf8', stdio: ['ignore', 'pipe', 'ignore']}).trim();
    if (npmRoot) found.push(path.join(npmRoot, 'playwright'));
  } catch {
    /* optional */
  }
  const pnpmHome = process.env.PNPM_HOME || path.join(home, '.local/share/pnpm');
  found.push(path.join(pnpmHome, 'global/5/node_modules/playwright'));
  try {
    if (fs.existsSync(path.join(pnpmHome, 'global'))) {
      for (const entry of fs.readdirSync(path.join(pnpmHome, 'global'))) {
        found.push(path.join(pnpmHome, 'global', entry, 'node_modules/playwright'));
      }
    }
  } catch {
    /* optional */
  }
  return found;
}

function loadPlaywright() {
  const explicit = arg('--playwright-path') || process.env.PLAYWRIGHT_PATH;
  const ordered = explicit ? [explicit, ...globalPlaywrightCandidates()] : globalPlaywrightCandidates();
  for (const candidate of ordered) {
    const loaded = tryRequire(candidate);
    if (loaded) return loaded;
  }
  return null;
}

function chromeBin() {
  for (const name of ['google-chrome', 'chromium', 'google-chrome-stable', 'chromium-browser']) {
    const found = spawnSyncWhich(name);
    if (found) return found;
  }
  throw new Error('未找到 Chrome，且未安装 Playwright');
}

function spawnSyncWhich(name) {
  const paths = (process.env.PATH || '').split(path.delimiter);
  for (const dir of paths) {
    const full = path.join(dir, name);
    if (fs.existsSync(full)) return full;
  }
  return null;
}

function cleanupDir(dir) {
  if (!dir) return;
  try {
    fs.rmSync(dir, {recursive: true, force: true});
  } catch {
    /* best-effort */
  }
}

async function captureChrome(url, out, width, height, timeoutMs) {
  fs.mkdirSync(path.dirname(out), {recursive: true});
  const profile = fs.mkdtempSync(path.join(os.tmpdir(), 'v019-cap-'));
  const bin = chromeBin();
  const child = spawn(
    bin,
    [
      '--headless=new',
      '--disable-gpu',
      '--hide-scrollbars',
      '--no-sandbox',
      '--no-first-run',
      '--disable-dev-shm-usage',
      `--virtual-time-budget=${timeoutMs}`,
      `--user-data-dir=${profile}`,
      `--window-size=${width},${height}`,
      `--screenshot=${out}`,
      url,
    ],
    {stdio: 'ignore', detached: true},
  );
  try {
    await new Promise((resolve, reject) => {
      const started = Date.now();
      const timer = setInterval(() => {
        if (fs.existsSync(out) && fs.statSync(out).size > 0) {
          clearInterval(timer);
          try {
            process.kill(-child.pid, 'SIGTERM');
          } catch {
            child.kill('SIGTERM');
          }
          resolve();
        } else if (Date.now() - started > timeoutMs) {
          clearInterval(timer);
          try {
            process.kill(-child.pid, 'SIGKILL');
          } catch {
            child.kill('SIGKILL');
          }
          reject(new Error('Chrome 截图超时'));
        }
      }, 120);
    });
  } finally {
    cleanupDir(profile);
  }
}

async function main() {
  const url = toTarget(arg('--url') || arg('--file'));
  const out = path.resolve(arg('--out') || 'capture.png');
  const width = Number(arg('--width') || 1280);
  const height = Number(arg('--height') || 720);
  const timeoutMs = Number(arg('--timeout-ms') || 8000);
  const scroll = has('--scroll');
  const pw = loadPlaywright();
  if (pw) {
    const browser = await pw.chromium.launch({
      headless: true,
      executablePath: chromeBin(),
      args: ['--no-sandbox', '--disable-dev-shm-usage'],
    });
    const page = await browser.newPage({viewport: {width, height}});
    const errors = [];
    page.on('pageerror', (err) => errors.push(String(err)));
    page.on('console', (msg) => {
      if (msg.type() === 'error') errors.push(msg.text());
    });
    await page.goto(url, {waitUntil: 'networkidle', timeout: Math.max(timeoutMs, 8000)});
    fs.mkdirSync(path.dirname(out), {recursive: true});
    await page.screenshot({path: out, fullPage: false});
    if (scroll) {
      await page.evaluate(() => window.scrollTo(0, Math.min(document.body.scrollHeight, window.innerHeight)));
      await page.screenshot({path: out.replace(/\.png$/i, '-scroll.png'), fullPage: false});
    }
    await browser.close();
    if (errors.length) {
      console.error(JSON.stringify({ok: false, errors}));
      process.exit(1);
    }
  } else {
    await captureChrome(url, out, width, height, timeoutMs);
  }
  process.stdout.write(JSON.stringify({ok: true, out, engine: pw ? 'playwright' : 'chrome'}) + '\n');
}

main().catch((err) => {
  console.error(err.message || err);
  process.exit(1);
});
