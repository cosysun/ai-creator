import {K,W,Y,R,T,B,sin,cos,PI,clamp,ease,pop,many,r,o,p,g,tx,stripe} from './ink.mjs';
const ink='#162154', cobalt='#273de1', orange='#fe5b2c', beige='#fff5da';
export const duration=15, beats=[0,2.6,4.7,7.25,9.7,12.4];
export const lines=['一份好周报，最值得留下什么？','上周的数字？','数字会过期。','留下的，是怎么挑重点。','怎么把变化画清楚。','这份手册，就能做成 Skill。'];
function chart(t,old){
 let u=ease(t,9.65,.85);
 return many(5,i=>{const v=[61,109,80,146,178][i]*u;return r(-161+67*i,87-v,48,v,i===4?orange:cobalt,4)})+
 p('M-178 93 H174','none',ink,5)+g(0,0,p('M-150 -6 L-73 -75 L-4 -34 L86 -126 L143 -149 M116 -155 L143 -149 L132 -124','none',orange,8),0,ease(t,10.43,.47));
}
function sheet(t){
 const highlighted=t>=7.25;
 let s=r(-207,-273,414,546,beige,11,ink,4)+r(-207,-273,22,546,'#e7dabe',4)+
  tx(-148,-190,'项目周报',47,ink,'start')+r(-146,-160,306,4,ink)+tx(-146,-110,highlighted?'01   先挑最大的变化':'06  /  第 24 周',25,ink,'start');
 if(!highlighted){
   s+=stripe(-147,-65,272,'#cac8bd',3)+stripe(-147,126,266,'#cac8bd',4);
 }else if(t<9.7){
   const u=pop(t,7.85,.44);
   s+=many(3,i=>g(-142,-14+80*i,
     (i===1?g(135,-15,p('M-146 -21 L150 -29 L153 18 L-143 25Z',Y,null),0,u,1,1):'')+
     tx(0,0,['访问','咨询','下单'][i],32,ink,'start')+
     tx(273,0,['+ 3%','+ 46%','+ 5%'][i],39,i===1?orange:ink,'end')));
 }else s+=g(0,38,chart(t),0,.87)+tx(6,202,'02   画出咨询量趋势',27,ink);
 return s;
}
function cover(){
 return r(-207,-273,414,546,orange,11,ink,4)+r(-162,-230,329,444,'none',5,beige,3)+
  tx(0,-159,'SKILL.md',53,beige)+p('M-162 -117 H167','none',beige,3)+
  many(3,i=>g(-71+60*i,39-27*i,p('M-44 24 L-44 -34 L16 -34 L44 -8 V48 H-44Z',i===2?Y:beige,ink,5)+p('M16 -34 V-8 H44 M-23 12 H22 M-23 26 H8','none',ink,4),-13+i*12))+
  tx(0,165,'周报制作手册',41,beige);
}
export function draw(t){
 const opening=ease(t,0,.93), close=ease(t,11.86,.97);
 let s=r(0,0,720,1280,cobalt)+many(13,i=>o(360,610,350+24*i+8*sin(t*2),350+35*i,'none','#4154eb',1.6));
 const title=t<2.6?'留下什么？':t<4.7?'这组数字？':t<7.25?'过期了！':t<9.7?'选重点':t<12.4?'看趋势':'留下做法';
 const stamp=t<7.25?'WEEKLY REPORT':t<12.4?'HOW TO':'AGENT SKILLS';
 s+=g(360,109,tx(0,0,stamp,25,Y)+p('M-269 -10 H-160 M160 -10 H269','none',Y,4))+
  g(360,243,tx(5,7,title,84,ink)+tx(0,0,title,84,beige),-4+2*sin(2*t),.94+.06*pop(t,beats.filter(b=>b<=t).at(-1)));
 const bob=sin(t*2.5)*10, z=1.04+.13*ease(t,7.2,.6)-.12*close;
 let book=o(12,255,233,43,ink);
 book+=many(6,i=>r(-206+2*(6-i),-270+5*(6-i),414,546,i%2?beige:orange,12,ink,3));
 book+=g(213,-126,r(-23,-36,58,101,Y,12,ink,4)+tx(11,25,'1',27,ink))+
   g(213,-13,r(-23,-36,58,101,T,12,ink,4)+tx(11,25,'2',27,ink))+
   g(213,100,r(-23,-36,58,101,orange,12,ink,4)+tx(11,25,'3',27,ink));
 book+=sheet(t);
 const fly=pop(t,2.6,.49), fall=ease(t,5.72,1.05);
 if(t<7.25){
  let ticket=r(-151,-56,302,112,Y,8,ink,4)+tx(0,29,'64%',80,ink);
  if(t>4.7)ticket+=g(75,27,r(-91,-40,182,80,beige,5,orange,8)+tx(0,20,'已过期',45,orange),-21,pop(t,4.7,.36));
  book+=g(6+520*fall,52-23*fly+420*fall,ticket,4-11*fly+98*fall,1+.38*fly,1-fall);
 }
 const turn=cos(PI*(opening-close));
 if(turn>0) book+=g(-207,0,g(207,0,cover()),0,turn,1,1);
 else if(t<1||t>11.85)book+=g(-207,0,r(0,-271,413,540,orange,13,ink),0,turn,1+turn,1);
 book+=many(10,i=>g(-201,-233+i*51,o(10,0,9,10,ink)+r(-36,-7,52,14,beige,7,ink,4)));
 s+=g(362,637+bob,book,7*cos(t*.92)-4,z);
 s+=many(3,i=>g([84,630,96][i],[392,780,924][i]+sin(t*4+i)*8,
    p('M0 -25 L0 25 M-25 0 H25 M-16 -16L16 16 M16 -16L-16 16','none',i===0?Y:beige,7),t*34+i*15,.75+.25*cos(t*4+i)));
 return s;
}
