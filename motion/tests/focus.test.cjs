const {test} = require('node:test');
const assert = require('node:assert/strict');
const ts = require('typescript');
const source = require('node:fs').readFileSync(require.resolve('../src/v021/focus.ts'), 'utf8');
const api = {};
new Function('exports', ts.transpile(source, {module: ts.ModuleKind.CommonJS}))(api);

const track = [{at:[100,300,600,800], rect:[8000,0,2000,1500], zoom:3}];
test('local timing, hold and smooth return', () => {
  const at = t => api.camera(track,t);
  assert.equal(at(99),null);
  assert.equal(at(100).scale,1);
  assert.equal(at(200).scale,2);
  assert.deepEqual(at(200),at(700));
  assert.equal(at(300).scale,3);
  assert.deepEqual(at(300),at(600));
  assert.equal(at(800),null);
});
test('no exposed edges or clipped focus during motion', () => {
  for (const x of [0,3500,8000]) for (const y of [0,4500,8500]) {
    const cue = {...track[0],rect:[x,y,2000,1500]};
    for (let t=100;t<800;t+=7) {
      const p = api.camera([cue],t);
      for (const [d,start,size] of [[p.dx,p.x,p.w],[p.dy,p.y,p.h]]) {
        assert.ok(d <= 0 && d + 100*p.scale >= 100-1e-8);
        assert.ok(d + start*p.scale >= -1e-8 && d + (start+size)*p.scale <= 100+1e-8);
      }
    }
  }
});
