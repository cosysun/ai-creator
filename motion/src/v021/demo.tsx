import React from 'react';
import {Composition, registerRoot, useCurrentFrame, useVideoConfig} from 'remotion';
import {FocusStage} from './FocusStage';

const focus = [{at:[800, 1450, 3050, 3700], rect:[800, 4400, 8400, 1200], zoom:1.16}];
const Paper = ({gray}: {gray:boolean}) => {
  const time = useCurrentFrame() / useVideoConfig().fps;
  const fixed = time >= 2.25;
  const accent = gray ? '#444' : '#b64324';
  const ink = gray ? '#222' : '#153c39';
  return <FocusStage width={720} height={960} focus={focus} accent={accent}>
    <div style={{width:'100%',height:'100%',background:gray?'#eee':'#fbf5e7',color:ink,
      fontFamily:'Noto Sans CJK SC, sans-serif',fontSize:36}}>
      <div style={{position:'absolute',left:'10%',top:'10%',fontSize:25}}>01　/　模拟账单</div>
      <b style={{position:'absolute',left:'10%',top:'16%',fontSize:54}}>新增订单有几笔？</b>
      {['新订单','退货单','新订单'].map((label,i) => {
        const excluded = fixed && i === 1;
        return <div key={i} style={{position:'absolute',left:'10%',width:'80%',height:'10%',
          top:33+i*12+'%',display:'flex',alignItems:'center',justifyContent:'space-between',
          borderTop:'2px solid currentColor',color:i===1?accent:ink}}>
          <span>0{i+1}　　 {label}</span><b>{excluded?'排除':'计入'}</b>
        </div>;
      })}
      <div style={{position:'absolute',top:'74%',left:'10%',width:'80%',borderTop:'5px solid',
        paddingTop:24,display:'flex',justifyContent:'space-between'}}>
        <span>{fixed?'只计新订单':'按单据总数'}</span><b>{fixed?2:3} 笔</b>
      </div>
    </div>
  </FocusStage>;
};
registerRoot(() => <>
  {['Gray','Paper'].map(id => <Composition key={id} id={id} component={Paper}
    defaultProps={{gray:id==='Gray'}} width={720} height={960} fps={30} durationInFrames={150}/>)}
</>);
