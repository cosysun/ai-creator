import React from "react";
import {AbsoluteFill, interpolate, useCurrentFrame, registerRoot} from "remotion";
import {ComparisonBars} from "@/remotion/primitives/comparison-bars";
import {ConnectorLines} from "@/remotion/primitives/connector-lines";
import {knowledgeRoot, KnowledgeProps} from "../knowledge-entry";

// A deliberately short educational example, not a reusable scene layout.
const Demo: React.FC<KnowledgeProps> = ({width,frames}) => {
  const f=useCurrentFrame(); const scale=width/1080;
  const half=Math.floor(frames/2);
  const color="#efbe79";
  const progress=interpolate(f,[half,frames-1],[0,1],{extrapolateLeft:"clamp",extrapolateRight:"clamp"});
  return <AbsoluteFill style={{background:"#13263a",color:"#fff0d1"}}>
    <div style={{position:"absolute",width:1080,height:1920,transformOrigin:"top left",transform:`scale(${scale})`,background:"radial-gradient(ellipse at 45% 40%,#293e50,#13263a 70%)"}}>
      <div style={{position:"absolute",left:84,top:140,fontSize:44,color}}>AI 科普 · 假设案例</div>
      <div style={{position:"absolute",left:84,top:260,fontSize:74,fontWeight:700}}>{f<half?"每条省多少时间？":"第几条视频回本？"}</div>
      {f<half?<div style={{position:"absolute",left:60,top:660}}>
        <ComparisonBars rows={[{label:"字幕",before:120,after:15}]} width={830} rowHeight={138} labelWidth={140}
          seriesLabels={["手动","AI 辅助"]} beforeColor="#8194a5" afterColor={color} labelColor="#fff0d1" barInkColor="#13263a" showDelta={false}
          durationInFrames={24} pairOffsetInFrames={20} valueFormatter={v=>v+" 分钟"}/>
        <div style={{fontSize:67,textAlign:"center",marginTop:100,opacity:interpolate(f,[35,55],[0,1],{extrapolateLeft:"clamp",extrapolateRight:"clamp"})}}>120 − 15 = 105 分钟</div>
      </div>:<div style={{position:"absolute",left:84,top:580,width:840}}>
        <div style={{fontSize:38,marginBottom:60}}>初始学习成本：600 分钟</div>
        <ConnectorLines width={840} height={100} anchors={[{id:"a",x:.04,y:.5},{id:"b",x:.96,y:.5}]} edges={[{from:"a",to:"b",shape:"straight"}]} stroke={color} strokeWidth={5}/>
        <div style={{display:"flex",gap:0,position:"relative",height:108}}>
          {Array.from({length:6},(_,i)=><div key={i} style={{width:140,borderRight:"2px solid #13263a",boxSizing:"border-box",background:i<Math.min(6,Math.floor(progress*7)+1)?color:"#31475a",color:"#13263a",fontSize:36,fontWeight:700,textAlign:"center",paddingTop:30}}>{i+1}</div>)}
          <div style={{position:"absolute",left:840*600/630,top:-30,height:168,borderLeft:"6px solid white"}}/>
        </div>
        <div style={{fontSize:52,marginTop:100}}>累计 {Math.min(6,Math.floor(progress*7)+1)*105} 分钟</div>
        <div style={{fontSize:42,color,marginTop:25}}>{progress>=5/7?"越过回本线，多省 30 分钟":"还没有回本"}</div>
      </div>}
    </div>
  </AbsoluteFill>;
};
registerRoot(knowledgeRoot(Demo));
