import React from "react";
import {AbsoluteFill, Audio, Composition, getInputProps, staticFile, useCurrentFrame, delayRender, continueRender, cancelRender} from "remotion";

export type KnowledgeProps = {
  width: number; frames: number; fps: number; audio: boolean;
  cues: {at: number; end: number; text: string}[];
  credit: string;
  fonts?: string[];
};

// Each episode defines its own React scene; this helper preserves the recording clock.
export function knowledgeRoot(Scene: React.FC<KnowledgeProps>) {
  const data = getInputProps() as KnowledgeProps;
  function Film() {
    const frame = useCurrentFrame();
    const cue = data.cues.find((c) => c.at <= frame && frame < c.end);
    return <AbsoluteFill style={{fontFamily: "Ink, Noto Sans CJK SC, PingFang SC, sans-serif"}}>
      {data.audio && <Audio src={staticFile("audio.wav")}/>}
      <Scene {...data}/>
      {cue && <div style={{position:"absolute",bottom:"12%",left:"8%",right:"17%",textAlign:"center",fontSize:data.width*0.047,lineHeight:1.35,fontWeight:600,whiteSpace:"pre-line",color:"#fff",background:"#10141de0",padding:"0.3em 0.5em",borderRadius:12}}>{cue.text}</div>}
      <div style={{position:"absolute",bottom:"6%",left:"8%",fontSize:data.width*0.025,color:"white",background:"#10141de0",padding:"0.15em 0.5em"}}>{data.credit}</div>
    </AbsoluteFill>;
  }
  const gate = delayRender("本地字体");
  Promise.all((data.fonts??[]).map(async(name)=>{
    const f = new FontFace(name,'url("'+staticFile(name.toLowerCase()+".ttf")+'")');
    document.fonts.add(await f.load());
  })).then(()=>continueRender(gate)).catch(cancelRender);
  return ()=><Composition id="Knowledge" component={Film} width={data.width} height={data.width*16/9} fps={data.fps} durationInFrames={data.frames}/>;
}
