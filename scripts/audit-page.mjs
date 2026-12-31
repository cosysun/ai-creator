#!/usr/bin/env node
/** Phone-readability audit: computed font sizes, overflow, clipping, console errors. */
import {createRequire} from 'node:module';
import fs from 'node:fs';
import path from 'node:path';
import {pathToFileURL} from 'node:url';

const require = createRequire(import.meta.url);

function arg(name, fallback) {
  const i = process.argv.indexOf(name);
  return i >= 0 ? process.argv[i + 1] : fallback;
}

function loadPlaywright() {
  for (const name of ['playwright', path.resolve('motion/node_modules/playwright'), path.resolve('node_modules/playwright')]) {
    try { return require(name); } catch { /* next */ }
  }
  return null;
}

function chromeBin() {
  for (const name of ['google-chrome', 'chromium', 'google-chrome-stable']) {
    for (const dir of (process.env.PATH || '').split(path.delimiter)) {
      const full = path.join(dir, name);
      if (fs.existsSync(full)) return full;
    }
  }
  return null;
}

async function main() {
  const file = path.resolve(arg('--file'));
  const width = Number(arg('--width') || 1080);
  const height = Number(arg('--height') || 1440);
  const badgeMin = Number(arg('--badge-min') || 24);
  const bodyMin = Number(arg('--body-min') || 32);
  const pw = loadPlaywright();
  if (!pw) {
    process.stdout.write(JSON.stringify({ok: true, skipped: true, reason: 'playwright-missing'}) + '\n');
    return;
  }
  const browser = await pw.chromium.launch({
    headless: true,
    executablePath: chromeBin() || undefined,
    args: ['--no-sandbox'],
  });
  const page = await browser.newPage({viewport: {width, height}});
  const errors = [];
  page.on('pageerror', (err) => errors.push(String(err)));
  page.on('console', (msg) => { if (msg.type() === 'error') errors.push(msg.text()); });
  await page.goto(pathToFileURL(file).href, {waitUntil: 'load'});
  const report = await page.evaluate(({badgeMin, bodyMin}) => {
    const issues = [];
    const px = (el) => parseFloat(getComputedStyle(el).fontSize || '0');
    document.querySelectorAll('.pill, [data-badge="1"]').forEach((el) => {
      if (px(el) + 0.1 < badgeMin) issues.push(`badge font ${px(el)} < ${badgeMin}`);
    });
    document.querySelectorAll('.card').forEach((el) => {
      if (px(el) + 0.1 < bodyMin) issues.push(`body font ${px(el)} < ${bodyMin}`);
    });
    const headline = document.querySelector('[data-role="headline"]');
    if (headline && (headline.scrollWidth > headline.clientWidth + 2 || headline.scrollHeight > headline.clientHeight + 2)) {
      issues.push('headline overflow');
    }
    const stage = document.querySelector('[data-role="component"], [data-role="evidence"]');
    if (stage && (stage.scrollWidth > stage.clientWidth + 12 || stage.scrollHeight > stage.clientHeight + 12)) {
      issues.push('stage clipping');
    }
    return issues;
  }, {badgeMin, bodyMin});
  await browser.close();
  const issues = [...report, ...errors.map((e) => 'console: ' + e)];
  process.stdout.write(JSON.stringify({ok: issues.length === 0, issues}) + '\n');
  process.exit(issues.length ? 1 : 0);
}

main().catch((err) => {
  console.error(err.message || err);
  process.exit(1);
});
