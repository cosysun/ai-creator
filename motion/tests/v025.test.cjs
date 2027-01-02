const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const {transformSync} = require('esbuild');
const React = require('react');
const {renderToStaticMarkup} = require('react-dom/server');
const mod = (name, config = {}) => {
  const source = fs.readFileSync(path.resolve(__dirname, '../src/v025', name), 'utf8');
  const code = transformSync(source, {loader:'tsx', jsx:'automatic', format:'cjs'}).code;
  const dep = id => id === 'remotion' ? {...require('remotion'), useCurrentFrame:()=>0,
    useVideoConfig:()=>config, staticFile:x=>x, AbsoluteFill:'div', Img:'img'} : require(id);
  const module = {exports:{}};
  new Function('module', 'require', code)(module, dep);
  return module.exports;
};
for (const [width,height] of [[1920,1080],[1080,1440],[1080,1920]]) {
  test('PageCam centres flat and tilted views at '+width+'x'+height,()=>{
    const {PageCam} = mod('PageCam.tsx',{width,height});
    const render = keys => renderToStaticMarkup(React.createElement(PageCam,{keys,src:'page.png',pageH:height}));
    const key = {cx:100,cy:80,zoom:2,frame:0};
    assert.ok(render([key]).includes('translate('+(width/2-200)+'px, '+(height/2-160)+'px)'));
    const html = render([{...key, rotY:20}]);
    assert.ok(html.includes('perspective-origin:50% 50%'));
    assert.ok(html.includes('translate('+(width/4-100)+'px, '+(height/4-80)+'px)'));
    assert.throws(()=>render([key,key]));
  });
}
test('workbench rejects invalid time ranges and duplicate ids',()=>{
  const {makeWorkbench} = mod('workbench.ts');
  const shot = {id:'a',from:0,duration:48};
  const film = {width:1080,height:1440,fps:24,total:48,shots:[shot]};
  assert.equal(makeWorkbench(film).total,48);
  assert.throws(()=>makeWorkbench({...film,total:47}));
  assert.throws(()=>makeWorkbench({...film,shots:[shot,shot]}));
});
