const {test}=require('node:test');
const assert=require('node:assert/strict');
const {auditLayout,transformedBounds,validateCues}=require('../src/production/layout.cjs');
const region={x:20,y:20,w:680,h:1120};
const A={id:'a',x:40,y:40,w:100,h:100};
test('normal layout, caption collision and bounds',()=>{
 assert.deepEqual(auditLayout([A,{id:'caption',x:40,y:900,w:600,h:100}],region),[]);
 assert.equal(auditLayout([A,{id:'caption',x:50,y:90,w:600,h:100}],region)[0].kind,'overlap');
 assert.equal(auditLayout([{...A,x:0}],region)[0].kind,'safe-area');
});
test('rotation and scale use conservative transformed bounds',()=>{
 const b=transformedBounds({...A,w:200,h:100,rotation:90,scale:2});
 assert.ok(Math.abs(b.w-200)<.001&&Math.abs(b.h-400)<.001);
 assert.equal(auditLayout([{...A,scale:2}],region)[0].kind,'safe-area');
});
test('explicit overlap only with reason; hidden elements omitted; duplicate ids fail',()=>{
 const B={...A,id:'b'};
 assert.equal(auditLayout([A,B],region).length,1);
 assert.equal(auditLayout([A,B],region,[{ids:['a','b'],reason:'Intentional compositing'}]).length,0);
 assert.equal(auditLayout([A,{...B,visible:false}],region).length,0);
 assert.throws(()=>auditLayout([A,A],region),/Duplicate/);
});
test('timeline rejects overlap and illegal ranges',()=>{
 const c={at:0,end:10,text:'sample'};
 validateCues([c,{at:10,end:20,text:'next'}],20);
 assert.throws(()=>validateCues([c,{at:9,end:20,text:'next'}],20));
 assert.throws(()=>validateCues([c],9));
});
