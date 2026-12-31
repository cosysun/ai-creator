import React from 'react';
import {AbsoluteFill,useCurrentFrame} from 'remotion';
import {z} from 'zod';
import {auditLayout,type Element,type Exception,type Rect} from './layout.cjs';

export const boxSchema=z.object({x:z.number(),y:z.number(),w:z.number().positive(),h:z.number().positive(),scale:z.number().positive(),rotation:z.number()});
export const cueSchema=z.object({at:z.number().int().nonnegative(),end:z.number().int().positive(),text:z.string().min(1)});
export type Box=z.infer<typeof boxSchema>;
export type Cue=z.infer<typeof cueSchema>;
export const box=(x:number,y:number,w:number,h:number):Box=>({x,y,w,h,scale:1,rotation:0});
export type Design={paper:string;ink:string;muted:string;accent:string;warm:string;line:string;surface:string;font:string};
export const defaultDesign:Design={paper:'#F6F2E9',ink:'#243439',muted:'#626D69',accent:'#087E73',warm:'#D96A43',line:'#D1D5C9',surface:'#FFFCF4',font:'Noto Sans CJK SC, sans-serif'};
export const designSchema=z.object({paper:z.string(),ink:z.string(),muted:z.string(),accent:z.string(),warm:z.string(),line:z.string(),surface:z.string(),font:z.string()});
export const safe:Rect={x:46,y:76,w:628,h:1040}; // 720x1280 working reference; tune against real target UI.
export type Layer={id:string;kind:'backdrop'|'subject'|'annotation'|'caption';box:Box;visible?:boolean;content:React.ReactNode};
export const ease=(t:number)=>1-Math.pow(1-Math.max(0,Math.min(1,t)),3);
export const progress=(frame:number,start:number,duration:number)=>ease((frame-start)/Math.max(1,duration));
export function wrapCaption(s:string,max=18):string[]{
  const text=s.trim().replace(/[，。！？；：]$/,'');
  if(text.length<=max)return [text];
  const candidates=Array.from({length:text.length-1},(_,i)=>i+1).filter(i=>i>=text.length-max && i<=max && !(/[A-Za-z0-9]/.test(text[i-1])&&/[A-Za-z0-9]/.test(text[i]))&&!/^[，。！？；：、）”’\s]/.test(text.slice(i))&&!/[（“‘]$/.test(text.slice(0,i)));
  if(!candidates.length)return [text]; // long fallback wraps naturally, scanner flags overflow if needed
  const mid=text.length/2;
  const split=candidates.sort((a,b)=>Math.abs(a-mid)-Math.abs(b-mid))[0];
  return [text.slice(0,split).trim(),text.slice(split).trim()];
}
export function Caption({text,design}:{text:string;design:Design}){
  return <div style={{fontSize:32,fontWeight:650,lineHeight:1.34,textAlign:'center',width:'100%',height:'100%',display:'flex',alignItems:'center',justifyContent:'center',whiteSpace:'pre-line',color:design.ink}}>{wrapCaption(text).join('\n')}</div>;
}
export function captionLayer(frame:number,cues:Cue[],design:Design,placement:Box):Layer{
  const cue=cues.find(c=>frame>=c.at&&frame<c.end);
  return {id:'caption',kind:'caption',box:placement,visible:!!cue,content:<Caption text={cue?.text??''} design={design}/>};
}
export function getIssues(layers:Layer[],area:Rect=safe,exceptions:Exception[]=[]){
  return auditLayout(layers.filter(l=>l.kind!=='backdrop').map(l=>({id:l.id,...l.box,visible:l.visible}) as Element),area,exceptions);
}
export function LayeredScene({design,layers,debug=false,area=safe,exceptions=[]}:{design:Design;layers:Layer[];debug?:boolean;area?:Rect;exceptions?:Exception[]}){
  const frame=useCurrentFrame();
  const issues=getIssues(layers,area,exceptions);
  const root=React.useRef<HTMLDivElement>(null);
  React.useLayoutEffect(()=>{
    if(!debug||!root.current)return;
    const overflow=Array.from(root.current.querySelectorAll<HTMLElement>('[data-scene-object]')).filter(el=>el.scrollWidth>el.clientWidth+2||el.scrollHeight>el.clientHeight+2).map(el=>el.dataset.sceneObject);
    if(overflow.length) console.warn('LAYOUT_OVERFLOW',frame,JSON.stringify(overflow));
    console.log('LAYOUT_CHECKED',frame);
  },[debug,frame,layers]);
  if(debug&&issues.length)console.warn('LAYOUT',frame,JSON.stringify(issues));
  return <AbsoluteFill ref={root} style={{background:design.paper,fontFamily:design.font,color:design.ink}}>
    {layers.filter(l=>l.visible!==false).sort((a,b)=>['backdrop','subject','annotation','caption'].indexOf(a.kind)-['backdrop','subject','annotation','caption'].indexOf(b.kind)).map(l=>
      <div key={l.id} data-scene-object={l.id} style={{position:'absolute',left:l.box.x,top:l.box.y,width:l.box.w,height:l.box.h,transform:`scale(${l.box.scale}) rotate(${l.box.rotation}deg)`,transformOrigin:'center',outline:debug&&issues.some(i=>i.ids.includes(l.id))?'3px solid #DC2626':undefined}}>{l.content}</div>
    )}
  </AbsoluteFill>;
}

// A master timeline may use different component types and layouts.
// This deliberately does not prescribe how scenes look or animate.
export type ScenePart={id:string;from:number;duration:number;content:React.ReactNode};
