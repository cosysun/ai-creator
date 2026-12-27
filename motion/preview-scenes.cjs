// Scene-level candidate preview, not the formal studio.py release path.
// Usage: node preview-scenes.cjs ENTRY MANIFEST AUDIO OUTPUT [CHROMIUM]
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto');
const {spawnSync}=require('node:child_process');
const {bundle}=require('@remotion/bundler');
const {selectComposition,renderMedia,openBrowser}=require('@remotion/renderer');
const {validateCues}=require('./src/production/layout.cjs');
const hash=p=>crypto.createHash('sha256').update(fs.readFileSync(p)).digest('hex');
function run(cmd,args){const r=spawnSync(cmd,args,{encoding:'utf8',stdio:['ignore','pipe','pipe']});if(r.status!==0)throw Error(cmd+': '+r.stderr);return r.stdout;}
async function main(){
 const [entry,manifest,audio,out,browserExecutable]=process.argv.slice(2);
 if(!entry||!manifest||!audio||!out)throw Error('ENTRY MANIFEST AUDIO OUTPUT [CHROMIUM]');
 const scenes=JSON.parse(fs.readFileSync(manifest));if(!Array.isArray(scenes)||!scenes.length)throw Error('Missing scenes');
 const ids=new Set();
 for(const s of scenes){
  if(!/^[A-Za-z0-9_-]+$/.test(s.id)||ids.has(s.id))throw Error('Invalid composition id: '+s.id);
  ids.add(s.id);
  const {sourceStart,sourceEnd,props}=s;
  if(!Number.isInteger(sourceStart)||sourceStart<0||!Number.isInteger(sourceEnd)||sourceEnd-sourceStart!==props.frames)throw Error('Invalid source range');
  validateCues(props.cues,props.frames);
 }
 fs.mkdirSync(out,{recursive:false});fs.copyFileSync(manifest,path.join(out,'scene-props.json'));
 const audioHash=hash(audio),entryHash=hash(entry),serveUrl=await bundle({entryPoint:path.resolve(entry)});
 const browser=await openBrowser('chrome',browserExecutable?{browserExecutable}:{});
 const results=[];
 try{
 for(const s of scenes){
   const inputProps={...s.props,debug:true};
   const comp=await selectComposition({serveUrl,id:s.id,inputProps,puppeteerInstance:browser});
   if(comp.durationInFrames!==s.props.frames||comp.fps!==30)throw Error('Composition timeline differs from manifest');
   const checks=new Set(),issues=new Set();
   const raw=path.resolve(out,s.id+'-silent.mp4'),film=path.resolve(out,s.id+'.mp4');
   await renderMedia({serveUrl,composition:comp,inputProps,codec:'h264',outputLocation:raw,puppeteerInstance:browser,concurrency:4,crf:20,muted:true,logLevel:'warn',
    onBrowserLog:log=>{const m=log.text.match(/LAYOUT_CHECKED\s+(\d+)/);if(m)checks.add(Number(m[1]));if(/LAYOUT(?:_OVERFLOW)?\s+\d+/.test(log.text))issues.add(log.text);}});
   const duration=comp.durationInFrames/comp.fps;
   const start=s.sourceStart/comp.fps;
   run('ffmpeg',['-v','error','-i',raw,'-ss',start.toFixed(6),'-i',path.resolve(audio),'-map','0:v:0','-map','1:a:0','-t',duration.toFixed(6),'-c:v','copy','-c:a','aac','-b:a','128k','-movflags','+faststart',film]);
   const checkedFrames=[...checks].filter(f=>f>=0&&f<comp.durationInFrames).length;
   const report={id:s.id,sourceStart:s.sourceStart,sourceEnd:s.sourceEnd,frames:comp.durationInFrames,fps:comp.fps,checkedFrames,issues:[...issues],sha256:hash(film),status:issues.size?'revise':checkedFrames===comp.durationInFrames?'geometry-pass':'coverage-incomplete'};
   results.push(report);fs.writeFileSync(path.join(out,'layout-report.json'),JSON.stringify({audioHash,entryHash,manifestHash:hash(manifest),results,visualReview:'pending'},null,2));
   console.log(JSON.stringify(report));
 }
 }finally{await browser.close({silent:true});}
 if(results.some(r=>r.status!=='geometry-pass'))process.exitCode=2;
}
main().catch(e=>{console.error(e);process.exitCode=1});
