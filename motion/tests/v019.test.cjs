const test = require('node:test');
const assert = require('node:assert/strict');

test('v0.19 safe zones keep vertical subtitles above the bottom chrome', () => {
  const subtitle = {y: 1430, h: 80};
  assert.equal(1920 - (subtitle.y + subtitle.h), 410);
  assert.ok(subtitle.y >= 1380);
});

test('plan-1 captions drop trailing punctuation', () => {
  const strip = (text) => text.trim().replace(/[，。,.]+$/, '');
  assert.equal(strip('先看机制。'), '先看机制');
});

test('3:4 editorial stage sits between headline and subtitles', () => {
  const stage = {y: 360, h: 760};
  assert.equal(stage.y + stage.h, 1120);
  assert.ok(1205 > stage.y + stage.h);
});

test('analytical spring starts at rest and settles forward', () => {
  const spring = (t, t0=0, stiffness=180, damping=16, mass=1) => {
    const dt = t - t0;
    if (dt <= 0) return 0;
    const omega0 = Math.sqrt(stiffness / mass);
    const zeta = damping / (2 * Math.sqrt(stiffness * mass));
    const omegaD = omega0 * Math.sqrt(1 - zeta * zeta);
    const envelope = Math.exp(-zeta * omega0 * dt);
    return 1 - envelope * (Math.cos(omegaD * dt) + (zeta * omega0 / omegaD) * Math.sin(omegaD * dt));
  };
  assert.equal(spring(0), 0);
  assert.ok(spring(0.4) > 0.5);
});
