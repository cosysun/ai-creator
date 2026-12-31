import React from 'react';
import {AbsoluteFill,Sequence} from 'remotion';
import type {ScenePart} from './scene';
export function SceneSequence({parts,frames}:{parts:ScenePart[];frames:number}){
 let cursor=0;
 const ids=new Set<string>();
 for(const part of parts){
   if(!part.id||ids.has(part.id)||part.from!==cursor||!Number.isInteger(part.duration)||part.duration<=0)throw Error('Invalid or discontinuous scene sequence: '+part.id);
   ids.add(part.id);cursor+=part.duration;
 }
 if(cursor!==frames)throw Error('Scene sequence does not cover the recording');
 return <AbsoluteFill>{parts.map(part=><Sequence key={part.id} name={part.id} from={part.from} durationInFrames={part.duration}>{part.content}</Sequence>)}</AbsoluteFill>;
}
