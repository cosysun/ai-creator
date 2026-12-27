// Logical pixels. Axis-aligned bounds conservatively include rotation.
// Deliberate visual overlap must be described as part of a single group.
const transformedBounds = ({x,y,w,h,scale=1,rotation=0}) => {
  if (![x,y,w,h,scale,rotation].every(Number.isFinite)||w<=0||h<=0||scale<=0) throw Error('Invalid element geometry');
  const angle=rotation*Math.PI/180, c=Math.abs(Math.cos(angle)), s=Math.abs(Math.sin(angle));
  const width=scale*(w*c+h*s), height=scale*(w*s+h*c);
  return {x:x+(w-width)/2,y:y+(h-height)/2,w:width,h:height};
};
const overlap = (a,b) => Math.min(a.x+a.w,b.x+b.w)-Math.max(a.x,b.x)>0.5 &&
 Math.min(a.y+a.h,b.y+b.h)-Math.max(a.y,b.y)>0.5;
function auditLayout(elements,safe,allowed=[]){
  const issues=[], seen=new Set(), active=[];
  for(const e of elements){
    if(!e.id||seen.has(e.id)) throw Error('Duplicate or empty element ID: '+e.id);
    seen.add(e.id);
    if(e.visible===false) continue;
    const b=transformedBounds(e);
    active.push({...b,id:e.id});
    if(b.x<safe.x-.5||b.y<safe.y-.5||b.x+b.w>safe.x+safe.w+.5||b.y+b.h>safe.y+safe.h+.5)
      issues.push({kind:'safe-area',ids:[e.id],bounds:b});
  }
  for(let i=0;i<active.length;i++) for(let j=i+1;j<active.length;j++){
    const a=active[i],b=active[j];
    if(overlap(a,b)&&!allowed.some(p=>p.ids.length===2&&p.ids.includes(a.id)&&p.ids.includes(b.id)&&p.reason.trim()))
      issues.push({kind:'overlap',ids:[a.id,b.id]});
  }
  return issues;
}
const validateCues = (cues,frames) => {
  if(!Number.isInteger(frames)||frames<=0||!Array.isArray(cues)||!cues.length)throw Error('Missing scene timeline');
  let end=0;
  for(const cue of cues){
    if(!Number.isInteger(cue.at)||!Number.isInteger(cue.end)||cue.at<end||cue.end<=cue.at||cue.end>frames||typeof cue.text!=='string'||!cue.text.trim())
      throw Error('Invalid or overlapping cue: '+JSON.stringify(cue));
    end=cue.end;
  }
};
module.exports={transformedBounds,auditLayout,validateCues};
