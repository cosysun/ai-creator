import React from 'react';
import {spring, useCurrentFrame, useVideoConfig} from 'remotion';

// Shotcraft scanline-annotate-focus. Target coordinates are local to the scanned area.
export const ScanFocus: React.FC<{
  width: number; height: number; frames: number; box: [number, number, number, number];
  color: string; label?: string;
}> = ({width, height, frames, box, color, label}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const [x, y, w, h] = box;
  if (!(width > 0 && height > 0 && frames > 0 && w > 0 && h > 0 &&
      x >= 0 && y >= 0 && x+w <= width && y+h <= height)) throw Error('Invalid scan bounds');
  const hit = Math.ceil(frames * (y+h) / height);
  const gap = 30 * (1-spring({fps, frame: frame-hit, config:{damping:14, stiffness:220}}));
  const len = Math.min(w,h)*0.24;
  return <div style={{position:'relative',width,height,color}}>
    {frame <= frames && <div style={{position:'absolute', inset:0, overflow:'hidden'}}>
      <div style={{position:'absolute', width, height:height/3, bottom:height*(1-frame/frames),
        borderBottom:'4px solid', background:'linear-gradient(transparent, currentColor)',opacity:0.75}}/>
    </div>}
    {frame >= hit && [0,1,2,3].map(i => <div key={i} style={{
      position:'absolute', width:len, height:len, boxSizing:'border-box',
      left:i%2 ? x+w-len+gap : x-gap, top:i>1 ? y+h-len+gap : y-gap,
      borderLeft:'5px solid',borderTop:'5px solid',
      transform:'scale('+(i%2?-1:1)+','+(i>1?-1:1)+')',
    }}/>)}
    {label && frame>hit && <div style={{position:'absolute', bottom:height-y+12, left:x,
      background:color, color:'white', padding:'6px 16px', borderRadius:10,
      whiteSpace:'nowrap'}}>{Array.from(label).slice(0,frame-hit).join('')}</div>}
  </div>;
};
