const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');

const plan = JSON.parse(fs.readFileSync(path.join(__dirname, '../../examples/v023/hybrid-16x9.json'), 'utf8'));
const portrait = JSON.parse(fs.readFileSync(path.join(__dirname, '../../examples/v023/hybrid-3x4.json'), 'utf8'));

const PRESETS = {
  '16:9': {stage: {x: 80, y: 100, w: 1760, h: 720}},
  '3:4': {stage: {x: 60, y: 360, w: 960, h: 760}},
};

function boxInside(inner, outer) {
  return inner.x >= outer.x && inner.y >= outer.y
    && inner.x + inner.w <= outer.x + outer.w
    && inner.y + inner.h <= outer.y + outer.h;
}

test('hybrid samples keep HUD inside the aspect stage', () => {
  for (const sample of [plan, portrait]) {
    const stage = PRESETS[sample.aspect].stage;
    for (const shot of sample.shots) {
      if (shot.kind === 'stock-hud') {
        assert.equal(boxInside(shot.hud.box, stage), true);
        assert.ok((shot.hud.opacity ?? 0.28) <= 0.45);
      }
      if (shot.kind === 'breath') {
        assert.ok(shot.duration_ms >= 2000 && shot.duration_ms <= 4000);
        assert.equal(shot.overlay_text, undefined);
      }
    }
  }
});

test('director library records query, motion ids and review status', () => {
  assert.ok(plan.library.visual_query);
  assert.ok(plan.library.motion_prompt_ids.includes('027'));
  assert.ok(plan.library.creative_methods.length >= 1);
  assert.equal(plan.library.review_status, '候选');
});

test('four shot kinds are all present and adjacent templates differ', () => {
  const kinds = plan.shots.map((shot) => shot.kind);
  for (const kind of ['stock-hud', 'product-focus', 'data-causal', 'breath']) {
    assert.ok(kinds.includes(kind));
  }
  for (let i = 1; i < kinds.length; i += 1) {
    assert.notEqual(kinds[i], kinds[i - 1]);
  }
});
