import React from 'react';
import {AbsoluteFill,OffthreadVideo,interpolate,spring,useCurrentFrame,useVideoConfig} from 'remotion';
import {ACCENT,INK,PAPER,SURFACE} from './tokens';
import {BrandKit,ChapterPill,HostAvatar,MascotBadge,Plan1Subtitle} from './BrandKit';

const card:React.CSSProperties={background:SURFACE,border:'1px solid #E6E0D6',borderRadius:20,boxShadow:'0 10px 30px rgba(28,25,23,.08)',padding:20};

export function PaperStage({children}:{children:React.ReactNode}){
  return <AbsoluteFill style={{background:PAPER,backgroundImage:'linear-gradient(#efeae2 1px,transparent 1px),linear-gradient(90deg,#efeae2 1px,transparent 1px)',backgroundSize:'24px 24px',color:INK,fontFamily:'Noto Sans CJK SC, sans-serif'}}>{children}</AbsoluteFill>;
}

export function SpringCard({children,delay=0}:{children:React.ReactNode;delay?:number}){
  const frame=useCurrentFrame(); const {fps}=useVideoConfig();
  const s=spring({frame:Math.max(0,frame-delay),fps,config:{damping:16,stiffness:180}});
  return <div style={{transform:`translateY(${(1-s)*24}px) scale(${0.96+0.04*s})`,opacity:s}}>{children}</div>;
}

export function DryBrushWipe({progress}:{progress:number}){
  const r=interpolate(progress,[0,1],[0,140]);
  return <AbsoluteFill style={{background:INK,clipPath:`circle(${r}% at 50% 50%)`,opacity:0.92}}/>;
}

export function VectorMap(){
  return <div style={{...card,height:'100%',position:'relative'}}><h3>Vector Map</h3>
    <div style={{position:'absolute',left:'28%',top:'42%',width:16,height:16,borderRadius:8,background:ACCENT}}/>
    <div style={{position:'absolute',left:'62%',top:'58%',width:16,height:16,borderRadius:8,background:ACCENT}}/>
  </div>;
}

export function EntityGrid(){
  return <div style={{...card,height:'100%'}}><h3>Entity Grid</h3><div style={{display:'grid',gridTemplateColumns:'repeat(3,1fr)',gap:12,height:'78%'}}>{Array.from({length:9},(_,i)=><div key={i} style={{background:INK,color:PAPER,borderRadius:14,display:'flex',alignItems:'center',justifyContent:'center'}}>N{i+1}</div>)}</div></div>;
}

export function CoinGavel(){
  const frame=useCurrentFrame();
  const shake=Math.sin(frame*1.7)* (frame>12 && frame<22 ? 4 : 0);
  return <div style={{...card,height:'100%',display:'flex',alignItems:'center',justifyContent:'center',transform:`translateX(${shake}px)`}}><div style={{width:140,height:140,borderRadius:70,border:`8px solid ${ACCENT}`,display:'flex',alignItems:'center',justifyContent:'center',fontSize:42,position:'relative'}}>¥<div style={{position:'absolute',width:150,height:8,background:ACCENT,transform:'rotate(-28deg)'}}/></div></div>;
}

export function CountdownDial({value='07'}:{value?:string}){
  return <div style={{...card,height:'100%',display:'flex',alignItems:'center',justifyContent:'center'}}><div style={{width:280,height:280,borderRadius:140,border:'16px solid #E6E0D6',display:'flex',alignItems:'center',justifyContent:'center',position:'relative'}}><div style={{position:'absolute',inset:18,borderRadius:140,border:`10px solid ${ACCENT}`}}/><div style={{fontSize:84,fontWeight:800}}>{value}</div></div></div>;
}

export function BreakingEkg(){
  return <div style={{height:'100%',display:'flex',flexDirection:'column',gap:16}}><div style={{...card,display:'flex',justifyContent:'space-between'}}><b>Breaking</b><span>now</span></div><div style={{...card,flex:1}}><svg viewBox="0 0 600 160" width="100%" height="160"><polyline fill="none" stroke={ACCENT} strokeWidth="4" points="0,80 40,80 60,20 80,140 110,80 200,80 230,40 250,120 280,80 600,80"/></svg></div></div>;
}

export function ToggleGroup(){
  return <div>{[['Model A',true],['Model B',false]].map(([name,on])=><div key={String(name)} style={{...card,display:'flex',justifyContent:'space-between',marginBottom:12}}><b>{name}</b><div style={{width:64,height:34,borderRadius:99,background:on?'#16a34a':'#dc2626'}}/></div>)}<div style={{display:'inline-flex',padding:'6px 12px',borderRadius:99,background:'#fee2e2',color:'#991b1b'}}>Warning</div></div>;
}

export function LabGate(){
  return <div style={{...card,height:'100%',display:'grid',gridTemplateColumns:'1.2fr .8fr',gap:16}}><div><h3>Frontier Lab</h3><div style={{height:'60%',background:'#111827',borderRadius:12}}/></div><div style={{display:'flex',alignItems:'center',justifyContent:'center',fontWeight:800,color:ACCENT}}>FREEZE</div></div>;
}

export function CompareCards(){
  return <div style={{height:'100%',display:'grid',gridTemplateColumns:'1fr auto 1fr',gap:16,alignItems:'center'}}><div style={{...card,height:'70%'}}>Plan A</div><div>VS</div><div style={{...card,height:'70%',position:'relative',opacity:.7}}>Plan B<div style={{position:'absolute',inset:0,display:'flex',alignItems:'center',justifyContent:'center',fontSize:96,color:ACCENT}}>×</div></div></div>;
}

export function NodeTopology(){
  return <div style={{...card,height:'100%'}}><svg viewBox="0 0 640 360" width="100%" height="80%"><circle cx="120" cy="180" r="36" fill="#fff" stroke={INK} strokeWidth="3"/><circle cx="320" cy="80" r="36" fill="#fff" stroke={INK} strokeWidth="3"/><circle cx="520" cy="180" r="36" fill="#fff" stroke={ACCENT} strokeWidth="3"/><path d="M156 180H284M356 80H484" stroke={INK} strokeDasharray="8 8" fill="none"/></svg></div>;
}

export function SandboxFlow(){
  return <div style={{...card,height:'100%'}}><h3>Sandbox</h3><div style={{display:'flex',gap:12}}><span>Path A</span><span style={{opacity:.4,textDecoration:'line-through'}}>Path B</span><span style={{color:ACCENT}}>Locked C</span></div></div>;
}

export function ChatSim(){
  return <div style={{height:'100%',display:'flex',flexDirection:'column',gap:12}}><div style={{...card,alignSelf:'flex-start'}}>这一步为什么失败？</div><div style={{...card,alignSelf:'flex-end'}}>先核对输入。<span style={{marginLeft:8}}>420ms</span></div></div>;
}

export function SubagentBars(){
  return <div style={{...card,height:'100%'}}>{[['Retrieve',80],['Reason',55],['Write',30]].map(([n,p])=><div key={String(n)} style={{marginBottom:14}}><div>{n} {p}%</div><div style={{height:14,background:'#efeae2',borderRadius:99}}><div style={{width:`${p}%`,height:'100%',background:ACCENT,borderRadius:99}}/></div></div>)}</div>;
}

export function ResourceGauge({value=72}:{value?:number}){
  return <div style={{...card,height:'100%',display:'flex',alignItems:'center',justifyContent:'center'}}><div style={{width:240,height:240,borderRadius:120,background:`conic-gradient(${ACCENT} ${value}%, #efeae2 0)`,display:'flex',alignItems:'center',justifyContent:'center'}}><div style={{width:160,height:160,borderRadius:80,background:PAPER,display:'flex',alignItems:'center',justifyContent:'center',fontSize:42,fontWeight:800}}>{value}%</div></div></div>;
}

export function EvidenceScreencast(){
  return <div style={{height:'100%',display:'flex',gap:16}}><div style={{flex:1.4,background:'#1f2933',borderRadius:18}}/><div style={{...card,flex:.7}}>Callout rail</div></div>;
}
export function EvidenceWindow(){
  return <div style={{height:'100%',display:'flex',alignItems:'center',justifyContent:'center'}}><div style={{...card,width:'86%',height:'78%',position:'relative'}}><div style={{position:'absolute',top:16,right:16,background:ACCENT,color:'#fff',borderRadius:99,padding:'4px 10px'}}>Live Screen</div><h3>Software window</h3></div></div>;
}
export function EvidenceBrowser(){
  return <div style={{height:'100%',display:'flex',gap:16}}><div style={{...card,flex:1.3}}>https://example.test/news <span style={{background:'#fde68a'}}>highlight</span></div><div style={{...card,flex:.8}}>Extract card</div></div>;
}

export function HeaderBar({index,title,showHost=true}:{index:number;title:string;showHost?:boolean}){
  return <div style={{display:'flex',justifyContent:'space-between',alignItems:'center'}}><ChapterPill index={index} title={title}/><div style={{display:'flex',gap:8,alignItems:'center'}}>{showHost?<HostAvatar expression="presenting"/>:null}<MascotBadge/></div></div>;
}

export function CtaOutro(){
  return <div style={{...card,height:'100%',display:'flex',flexDirection:'column',alignItems:'center',justifyContent:'center',gap:16}}><HostAvatar expression="smile" size={120}/><h2>See the mechanism, then decide</h2><div style={{background:ACCENT,color:'#fff',borderRadius:99,padding:'10px 18px'}}>Follow / Save</div></div>;
}

export function ChoiceOutro(){
  return <div style={{height:'100%',display:'flex',flexDirection:'column',gap:16}}><div style={card}><div>One-sentence takeaway</div><h2>先看机制，再下结论。</h2></div><div style={{display:'flex',gap:12,flex:1}}>{['A','B','C'].map(id=><div key={id} style={{...card,flex:1,textAlign:'center'}}>{id}</div>)}</div><Plan1Subtitle text="Comment A / B / C"/></div>;
}

export function SplitCompareCard({left='Keep source', right='Skip guess'}:{left?:string;right?:string}){
  return <div style={{height:'100%',display:'grid',gridTemplateColumns:'1fr 1fr'}}><div style={{...card,borderRadius:0}}>{left}</div><div style={{...card,borderRadius:0,background:INK,color:PAPER}}>{right}</div></div>;
}

export function IconGrid2x2(){
  return <div style={{height:'100%',display:'grid',gridTemplateColumns:'1fr 1fr',gap:16}}>{['Search','Rank','Cite','Answer'].map((name,i)=><div key={name} style={{...card,display:'flex',flexDirection:'column',alignItems:'center',justifyContent:'center'}}><div style={{width:84,height:84,borderRadius:42,border:`8px solid ${i<2?ACCENT:'#E6E0D6'}`}}/><b>{name}</b></div>)}</div>;
}

export function DarkStudioTimeline(){
  return <div style={{height:'100%',background:'#111827',color:'#F8FAFC',borderRadius:20,padding:20}}><div style={{height:'58%',background:'#0b1220',borderRadius:12,display:'flex',alignItems:'center',justifyContent:'center'}}>NLE Monitor</div><div style={{marginTop:16,height:18,background:ACCENT,borderRadius:6,width:'72%'}}/></div>;
}

export function ScaleBarChart(){
  return <div style={{...card,height:'100%'}}>{[['Baseline',42],['Demo Studio',78],['TechBrief',63]].map(([n,v])=><div key={String(n)} style={{marginBottom:18}}><div style={{display:'flex',justifyContent:'space-between'}}><b>{n}</b><span>{v}</span></div><div style={{height:22,background:'#efeae2'}}><div style={{width:`${v}%`,height:'100%',background:ACCENT}}/></div></div>)}</div>;
}

export function FullBleedAlertScene({title='GATE CLOSED'}:{title?:string}){
  return <div style={{height:'100%',background:'#7f1d1d',color:PAPER,display:'flex',alignItems:'center',justifyContent:'center',fontSize:64,fontWeight:800}}>{title}</div>;
}

export function BorderlessKineticPoster({title='READ THE GATE'}:{title?:string}){
  return <div style={{height:'100%',display:'flex',alignItems:'center',justifyContent:'center',fontSize:84,fontWeight:800,textAlign:'center'}}>{title}</div>;
}

export function FinancialAreaChart({ticker='128.4'}:{ticker?:string}){
  return <div style={{...card,height:'100%'}}><div style={{fontSize:72,fontWeight:800}}>{ticker}</div><svg viewBox="0 0 640 280" width="100%" height="62%"><path d="M0 220 L80 200 L160 210 L240 160 L320 170 L400 110 L480 120 L560 70 L640 50 L640 280 L0 280 Z" fill="rgba(217,78,42,.18)"/><polyline fill="none" stroke={ACCENT} strokeWidth="5" points="0,220 80,200 160,210 240,160 320,170 400,110 480,120 560,70 640,50"/></svg></div>;
}

export function VerticalTimelineLadder(){
  return <div style={{height:'100%'}}>{['Ask','Retrieve','Check','Answer'].map((step,i)=><div key={step} style={{display:'flex',gap:16,alignItems:'center',minHeight:90}}><div style={{width:18,height:18,borderRadius:9,background:i<2?ACCENT:'#E6E0D6'}}/><div style={{...card,flex:1}}>{step}</div></div>)}</div>;
}

export function RealWebFrame({
  src, hideChips=false, fullBleed=false, video=false, muted=true, fit='contain', theme=BrandKit.theme,
}: {
  src?:string; hideChips?:boolean; fullBleed?:boolean; video?:boolean; muted?:boolean;
  fit?: 'contain' | 'cover'; theme?: typeof BrandKit.theme;
}){
  const minimal = theme === 'editorial-minimal';
  const flat = fullBleed || (video && minimal);
  return <div style={{...card,height:'100%',padding:0,overflow:'hidden',boxSizing:'border-box',background:minimal?'#F7F8FA':'#fff',border:flat?'none':'1px solid #E5E7EB',borderRadius:flat?0:20,boxShadow:flat?'none':'0 8px 24px rgba(15,23,42,.06)'}}>{flat?null:<div style={{height:44,background:'#f8fafc',display:'flex',alignItems:'center',padding:'0 14px',gap:8,borderBottom:'1px solid #E5E7EB'}}>{hideChips?null:<><span style={{width:12,height:12,borderRadius:6,background:'#f87171'}}/><span style={{width:12,height:12,borderRadius:6,background:'#fbbf24'}}/><span style={{width:12,height:12,borderRadius:6,background:'#34d399'}}/></>}<span>{video?'操作演示':'https://example.test/docs'}</span></div>}<div style={{position:'relative',height:flat?'100%':'calc(100% - 44px)'}}> {src && video ? (
    <OffthreadVideo src={src} muted={muted} style={{width:'100%',height:'100%',objectFit:fit}}/>
  ) : src?<img src={src} alt="Captured page" style={{width:'100%',height:'100%',objectFit:'cover',objectPosition:'top'}}/>:<div style={{height:'100%',background:'#e5e7eb'}}/>}{flat||video?null:<div style={{position:'absolute',left:'12%',top:'28%',width:'46%',height:'22%',border:`4px solid ${ACCENT}`,boxShadow:'0 0 0 999px rgba(28,25,23,.28)'}}/>}</div></div>;
}

export function DualHeadline({line1, line2, keyword}:{line1:string;line2?:string;keyword?:string}){
  const paint=(text:string)=> {
    if(!keyword || !text.includes(keyword)) return text;
    const [a,b]=text.split(keyword);
    return <>{a}<span style={{color:ACCENT}}>{keyword}</span>{b}</>;
  };
  return <div style={{fontSize:57,fontWeight:800,lineHeight:1.15}}><div>{paint(line1)}</div>{line2?<div>{paint(line2)}</div>:null}</div>;
}

export {Plan1Subtitle};
