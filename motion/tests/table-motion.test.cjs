const assert = require('node:assert/strict');
const {test} = require('node:test');
const {ease, seg, drop, respond, LAG, cameraTiming, chain} = require('../src/vendor/table-video/motion-kit.cjs');
test('camera and process respect explicit timing boundaries', () => {
  for(const e of Object.values(ease)) {
    assert.equal(seg(-1,0,2,e),0);
    assert.equal(seg(3,0,2,e),1);
    assert.ok(Number.isFinite(seg(1,0,2,e)));
  }
  assert.equal(cameraTiming(2,4)(2), 0);
  assert.equal(cameraTiming(2,4)(4), 1);
});
test('cause never reacts before contact; frame evaluation is repeatable', () => {
  assert.equal(drop(1.99,1,2,100).contact,false);
  assert.equal(drop(2,1,2,100).contact,true);
  const response = t => respond(t,[{t:2}],dt=>dt,{lag:LAG.near});
  assert.equal(response(2),0);
  assert.ok(response(2.2)>0);
  const at = drop(2.1,1,2,100);
  drop(5,1,2,100);
  assert.deepEqual(drop(2.1,1,2,100),at);
});
test('timing chain reveals intentional pauses for director review', () => {
  const {gaps}=chain([{id:'one',at:1,dur:.5},{id:'two',at:3,dur:.5}]);
  assert.equal(gaps.length,1);
  assert.ok(gaps[0].duration>1);
});
