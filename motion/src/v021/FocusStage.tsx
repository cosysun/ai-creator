import React from 'react';
import {useCurrentFrame, useVideoConfig} from 'remotion';
import {camera, type Cue} from './focus';

type Props = {width: number; height: number; focus: Cue[]; accent?: string; children: React.ReactNode};

export function FocusStage({width, height, focus, accent = '#ffb340', children}: Props) {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const pose = camera(focus, frame * 1000 / fps);
  const ratio = width / height;
  return <div style={{containerType:'size', width:'100%', height:'100%', display:'grid', placeItems:'center'}}>
    <div style={{width:`min(100cqw, ${100 * ratio}cqh)`, aspectRatio:String(ratio), overflow:'hidden'}}>
      <div style={{position:'relative', width:'100%', height:'100%', transformOrigin:'0 0',
        transform:pose ? `translate(${pose.dx}%, ${pose.dy}%) scale(${pose.scale})` : 'none'}}>
        {children}
        {pose && <div style={{position:'absolute', pointerEvents:'none', opacity:pose.strength,
          left:pose.x+'%', top:pose.y+'%', width:pose.w+'%', height:pose.h+'%',
          boxShadow:`0 0 0 200vmax rgba(0,0,0,.48), inset 0 0 0 2px ${accent}`}}/>}
      </div>
    </div>
  </div>;
}
