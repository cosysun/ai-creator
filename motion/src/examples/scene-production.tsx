import React from 'react';
import {Composition,registerRoot,useCurrentFrame} from 'remotion';
import {z} from 'zod';
import {boxSchema,designSchema,box,defaultDesign,LayeredScene,progress,type Layer} from '../production/scene';
const schema=z.object({label:boxSchema,diagram:boxSchema,design:designSchema,debug:z.boolean()});
type Props=z.infer<typeof schema>;
const defaults={design:defaultDesign,label:box(72,130,576,170),diagram:box(72,400,576,500),debug:true};
function Demo(p:Props){
 const f=useCurrentFrame(),d=p.design,step=Math.min(3,Math.floor(f/25)+1);
 const layers:Layer[]=[
 {id:'label',kind:'annotation',box:p.label,content:<div style={{fontSize:55,fontWeight:800}}>任务逐步完成</div>},
 {id:'diagram',kind:'subject',box:p.diagram,content:<div style={{height:'100%',display:'flex',flexDirection:'column',gap:25,justifyContent:'center'}}>{[1,2,3].map((i)=><div key={i} style={{fontSize:35,fontWeight:650,background:step>=i?d.accent:d.surface,color:step>=i?'white':d.ink,padding:25,borderRadius:12,transform:`translateY(${step>=i?8*(1-progress(f,(i-1)*25,12)):0}px)`}}>步骤 {i} {step>=i?'✓':''}</div>)}</div>}
 ];
 return <LayeredScene design={d} layers={layers} debug={p.debug}/>;
}
registerRoot(()=> <Composition id="SceneProductionDemo" component={Demo} defaultProps={defaults} schema={schema} width={720} height={1280} fps={30} durationInFrames={100}/>);
