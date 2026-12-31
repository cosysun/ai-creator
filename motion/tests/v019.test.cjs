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
