import React from "react";
import {AbsoluteFill, registerRoot, useCurrentFrame} from "remotion";
import {knowledgeRoot, KnowledgeProps} from "../knowledge-entry";
import {seg, ease, cameraTiming, respond} from "../vendor/table-video/motion-kit.cjs";

// Original, intentionally isolated mechanism study. Cue indices correspond to
// the example's five beats (compare, repeat, savings, six, payback). Not a layout template.
const ink="#172F37", mint="#8DD8BB", green="#237B69", paper="#F3F0E7", scarlet="#E16545";
const TimeDemo:React.FC<KnowledgeProps> = ({fps,frames,cues}) => {
  const time=useCurrentFrame()/fps, dur=frames/fps;
  const cue=(i:number,fallback:number)=>cues[i]?.at!=null?cues[i].at/fps:dur*fallback;
  const splitStart=cue(0,0)+(cue(1,.24)-cue(0,0))*.46, splitEnd=cue(1,.24)-.12;
  const depositStart=cue(2,.42)+.1, depositEnd=cue(3,.60)-.12;
  const stackStart=cue(3,.60), target=cue(4,.75)+.38;
  const camera=cameraTiming(depositStart,depositEnd)(time);
  const split=seg(time,splitStart,Math.max(splitStart+.2,splitEnd),ease.process);
  const deposit=seg(time,depositStart,Math.max(depositStart+.2,depositEnd),ease.travel);
  const rackX=80, rackWidth=560, piece=rackWidth/6, threshold=rackX+rackWidth*600/630;
  const copies=Array.from({length:6},(_,i)=> i===0?[depositStart,depositEnd]:[
    stackStart+(i-1)*Math.max(.20,(target-stackStart)/5),
    stackStart+i*Math.max(.20,(target-stackStart)/5)]);
  const motions=copies.map(([a,b],i)=>i===0?deposit:seg(time,a,b,ease.travel));
  const completed=motions.filter(p=>p>=1).length;
  const settled=respond(time,copies.map(([,t])=>({t})),dt=>Math.sin(dt*24)*Math.exp(-dt*12),{lag:0});
  const label=(x:number,y:number,v:React.ReactNode,size=32,color=ink,anchor:"start"|"middle"|"end"="start",weight=600)=>
    <text x={x} y={y} fontSize={size} fontWeight={weight} textAnchor={anchor} fill={color}>{v}</text>;
  return <AbsoluteFill style={{background:paper}}>
    <svg viewBox="0 0 720 1280" width="100%" height="100%" style={{fontFamily:"Noto Sans CJK SC, sans-serif"}}>
      <defs><pattern id="grid" width="32" height="32" patternUnits="userSpaceOnUse"><path d="M0 32V0H32" stroke={ink} opacity=".055" fill="none"/></pattern><clipPath id="view"><rect x="0" y="140" width="720" height="920"/></clipPath></defs>
      <rect width="720" height="1280" fill={paper}/>
      <rect width="720" height="1280" fill="url(#grid)"/>
      <path d="M80 132H640" stroke={ink} strokeWidth="2" opacity=".35"/>
      {label(80,108,"学习成本 / 时间收益",24,green)}
      <g clipPath="url(#view)"><g transform={`translate(0 ${-camera*50})`}>
        {label(80,260,"一条视频",58)}
        {label(80,318,"原本 120 分钟",33,ink)}
        <g>
          <rect x="80" y="362" width="560" height="100" rx="6" fill={ink} opacity=".10"/>
          {Array.from({length:8},(_,i)=><path key={i} d={`M${80+i*70} 470v18`} stroke={ink} strokeWidth="2" opacity=".45"/>)}
          <rect x="80" y="362" width={70} height="100" rx="6" fill={ink}/>
          {split>.5&&label(115,423,"15",32,paper,"middle")}
          <g opacity={deposit>0?0:1}>
            <rect x={150+split*7} y="362" width={490-split*7} height="100" rx="6" fill={split>.12?mint:ink}/>
            {split>0.24&&label(395,425,"105 分钟",43,green,"middle")}
          </g>
          {deposit>=1 && <rect x="157" y="362" width="483" height="100" rx="6" stroke={green} strokeWidth="2" strokeDasharray="7 7" fill="none"/>}
          {split>.8 && label(80,536,"人工校对",26,ink)}
          {split>.8 && label(208,536,"AI 节省的时间",26,green)}
        </g>
        <g transform={`translate(0 ${settled*3})`}>
          {label(80,978,"累计节省",36)}
          {label(640,978,`${completed*105} 分钟`,39,green,"end",700)}
          <path d={`M${rackX} 850H${rackX+rackWidth}`} stroke={ink} strokeWidth="3" opacity=".45"/>
          {Array.from({length:6},(_,i)=><g key={i}>
            <rect x={rackX+i*piece} y="730" width={piece-3} height="98" rx="3" fill={ink} opacity=".07"/>
            {label(rackX+(i+.5)*piece,894,i+1,24,ink,"middle")}
          </g>)}
          {label(80,922,"完成视频（条）",23,ink)}
          <path d={`M${threshold} 700V858`} stroke={scarlet} strokeWidth="4" strokeDasharray="7 6"/>
          {label(threshold-7,711,"600 分钟回本线",26,scarlet,"end")}
        </g>
        {motions.map((p,i)=>{
          if(p<=0)return null;
          const x=157+(rackX+i*piece-157)*p, y=362+(730-362)*p;
          const w=483+(piece-3-483)*p;
          return <g key={i}>
            <rect x={x} y={y} width={w} height={100-2*p} rx="4" fill={mint} stroke={green} strokeWidth="1"/>
            {p<.6&&label(x+w/2,y+59,"105",32,green,"middle")}
          </g>
        })}
        {completed===6 && <g>
          <rect x={threshold} y="730" width={rackX+rackWidth-3-threshold} height="98" fill={scarlet}/>
          {label(80,1034,"已回本，还多省 30 分钟",35,green)}
        </g>}
      </g></g>
    </svg>
  </AbsoluteFill>;
};
registerRoot(knowledgeRoot(TimeDemo));
