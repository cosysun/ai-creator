import {K,W,Y,R,T,B,sin,cos,PI,clamp,ease,pop,many,r,o,p,g,tx,stripe} from './ink.mjs';
const night='#0c1019', mint='#b6ff54', steel='#9faec5', white='#f3f7ff', plum='#802be6', blue='#315af4';
const mono=(x,y,s,d,c=white,a='start')=>tx(x,y,s,d,c,a,700,'monospace');
export const duration=15, beats=[0,2.55,5.05,7.55,10.25,12.75];
export const lines=['给你两秒，选 A 还是 B？','两份周报，像两家公司的。','把它们叠在一起看。','连标题都得挪个位置。','把版式规则写进 Skill。','下周，只换数据试试。'];

function deck(v,t){
 const blueMode=v===0;
 const value=v===2?86:64;
 const grow=ease(t,-.32,.86);
 return r(-271,-150,542,300,blueMode||v===2?white:'#2d124a',9)+
 (v!==1?
   r(-246,-122,8,26,blue)+mono(-228,-101,'WEEK   /   '+(v===2?'25':'24'),20,K)+
   tx(-246,-22,'项目周报',46,night,'start')+mono(-246,52,Math.round(value*grow)+'%',54,blue)+tx(-244,97,'目标完成率',20,K,'start',500)+
   many(5,i=>p(`M16 ${95-i*46} H244`,'none','#d4def4',2))+
   many(6,i=>{let h=(v===2?[56,95,128,91,148,188]:[44,58,82,68,101,140])[i]*grow;
      return r(24+i*37,95-h,25,h,i===5?blue:'#afc1fc',4)}) :
   many(10,i=>o(-123,-14,88+i*5,88+i*4,'none','#643488',1.6))+
   tx(236,-74,'项目周报',46,'#fbccfa','end')+mono(236,-35,'WEEK  /  25',20,white,'end')+
   o(-124,-14,84,84,'#351a55','#693c92',21)+
   `<circle cx="-124" cy="-14" r="84" fill="none" stroke="#fb9afd" stroke-width="21" stroke-dasharray="${454*grow} 600" transform="rotate(-90 -124 -14)"/>`+
   mono(-124,0,Math.round(86*grow)+'%',42,white,'middle')+tx(236,94,'目标完成率',23,white,'end',500));
}
function mouse(x,y,label,flip=1){
 return g(x,y,p('M0 0 L8 43 L19 31 L34 58 L44 51 L28 25 L46 24 Z',mint,night,3)+
 g(flip===1?108:90,78,r(-92,-24,184,48,mint,9)+tx(0,9,label,25,night),0,flip,1,1),0,flip,1,1)
}
export function draw(t){
 const merge=ease(t,5.05,.73), split=ease(t,12,.7);
 const fix=ease(t,10.25,1.35);
 const top=407+184*merge-184*split,bot=781-190*merge+190*split;
 const s=1+.14*(merge-split);
 let out=r(0,0,720,1280,night)+many(18,i=>p(`M${i*44} 0 V1280`,'none','#1a2331',1))+
 many(32,i=>p(`M0 ${i*44} H720`,'none','#1a2331',1));
 out+=g(55,83,o(0,-6,7,7,mint)+mono(22,0,'SLIDE  LAB   /   01',21)+tx(610,0,'模拟对照',22,steel,'end',600))+
 p('M49 118H670','none','#536277',2);
 const h=t<2.55?'哪份是这周的？':t<5.05?'同一个团队？':t<7.55?'叠起来看':t<10.25?'标题跑哪儿了？':t<12.75?'固定版式':'只更新数据';
 out+=tx(46,213,h,60,white,'start')+r(50,235,Math.min(620,620*t/15),4,mint,2);
 const u=t<7.55? .5-.5*cos((t-5.78)*3.55):t<10.25?.5-.5*cos((t-7.55)*3.49):1-fix;
 const cut=360+(u-.5)*552*s;
 const merged=t>5.78&&t<12;
 const card=(i,y,b)=>g(360,y,deck(i,t),0,s,b);
 if(merged){
   out+=`<defs><clipPath id="slice"><rect x="0" y="280" width="${cut}" height="620"/></clipPath></defs>`+
    card(0,591,1)+`<g clip-path="url(#slice)">${card(1,591,1)}</g>`;
   if(t<10.25) out+=p(`M${cut} 370V810`,'none',mint,4)+g(cut,590,o(0,0,28,28,mint)+p('M-9 -8l-8 8 8 8M9 -8l8 8 -8 8','none',night,4));
   if(t>=7.55 && t<10.25){
    out+=r(70,467,260,106,'none',4,R,4)+r(389,440,258,84,'none',4,R,4)+p('M193 456 Q360 293 520 424 M495 423 L520 424 L517 402','none',R,5);
   }
   if(t>=10.25)out+=g(360,364,r(-232,-40,464,80,mint,15)+mono(-205,12,'SKILL.md',30,night)+tx(200,10,'标题靠左  /  蓝色',24,night,'end'),0,pop(t,10.25));
   out+=g(360,905,tx(0,0,t<7.55?'紫色是这周，蓝色是上周':t<10.25?'左边？还是右边？':'复用同一套规则',35,mint),0,pop(t,t<7.55?5.78:t<10.25?7.55:10.25));
 }else{
   let a=merge-split;
   out+=g(-44*(1-ease(t,0,.36)),0,card(0,top,1))+g(44*(1-ease(t,0,.36)),0,card(t<12?1:2,bot,1-a*.55));
   out+=many(2,i=>g(59,i?bot:top,r(-23,-32,46,64,mint,10)+mono(0,10,i?'B':'A',30,night,'middle'),0,1,1-a));
   if(t>2.55&&t<5.05)out+=mouse(566,327+9*sin(6*t),'上周',-1)+mouse(564,708+8*sin(t*4),'这周',-1);
   if(t>12.5)out+=g(360,985,mono(0,7,'64%   →   86%',44,mint,'middle'),0,pop(t,12.65));
 }
 if(t<2.55)out+=g(360,993,mono(0,0,'A  /  B',30,mint,'middle')+r(-245,-12,150*(1-t/2.55),4,mint)+r(95,-12,150*(1-t/2.55),4,mint));
 return out;
}
