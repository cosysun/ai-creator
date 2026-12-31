import React from 'react';
import {Composition, registerRoot} from 'remotion';
import {PRESETS} from './tokens';
import {HeaderBar, PaperStage, Plan1Subtitle, VectorMap} from './components';

function Demo(){
  const spec = PRESETS['9:16'];
  return <PaperStage>
    <div style={{position:'absolute', left:48, top:48, right:48}}><HeaderBar index={1} title="Map"/></div>
    <div style={{position:'absolute', left:spec.stage.x, top:spec.stage.y, width:spec.stage.w, height:spec.stage.h}}><VectorMap/></div>
    <div style={{position:'absolute', left:spec.subtitle.x, top:spec.subtitle.y, width:spec.subtitle.w, height:spec.subtitle.h, display:'flex', alignItems:'center', justifyContent:'center'}}>
      <Plan1Subtitle text="节点位置对应真实来源" keyword="来源"/>
    </div>
  </PaperStage>;
}

registerRoot(() => (
  <Composition id="V019Demo" component={Demo} durationInFrames={90} fps={30} width={1080} height={1920}/>
));
