// A small vector drawing kit. Coordinates use a 720 × 1280 artboard.
export const K='#172339', W='#fffbee', Y='#ffcf43', R='#ff5845', T='#19b4a3', B='#234ce9';
export const {sin,cos,PI}=Math;
export const clamp=x=>Math.max(0,Math.min(1,x));
export const ease=(t,start=0,d=.5)=>{let u=clamp((t-start)/d);return u*u*(3-2*u)};
export const pop=(t,start=0,d=.45)=>{let u=clamp((t-start)/d)-1;return 1+2.70158*u**3+1.70158*u*u};
export const many=(n,fn)=>Array.from({length:n},(_,i)=>fn(i)).join('');
const style=(c,l,w)=>`fill="${c}" stroke="${l||'none'}" stroke-width="${w}"`;
export const r=(x,y,w,h,c,r=0,l=null,d=5)=>`<rect x="${x}" y="${y}" width="${w}" height="${h}" rx="${r}" ${style(c,l,d)}/>`;
export const o=(x,y,a,b,c,l=null,d=5)=>`<ellipse cx="${x}" cy="${y}" rx="${a}" ry="${b}" ${style(c,l,d)}/>`;
export const p=(path,c='none',l=K,d=5)=>`<path d="${path}" ${style(c,l,d)}/>`;
export const g=(x,y,body,rot=0,s=1,alpha=1,sy=s)=>`<g transform="translate(${x} ${y}) rotate(${rot}) scale(${s} ${sy})" opacity="${clamp(alpha)}">${body}</g>`;
export const tx=(x,y,str,size,c=K,a='middle',weight=900,font='')=>`<text x="${x}" y="${y}" text-anchor="${a}" font-size="${size}" fill="${c}" font-weight="${weight}" ${font?'font-family="'+font+'"':''}>${str}</text>`;
export const star=(x,y,s,c=Y,rot=0)=>g(x,y,p('M0 -33 Q5 -5 29 0 Q5 4 0 33 Q-5 4 -29 0 Q-5 -4 0 -33Z',c,K,3),rot,s);
export const paper=(color,dot)=>r(0,0,720,1280,color)+`<defs><pattern id="grain" width="17" height="17" patternUnits="userSpaceOnUse"><circle cx="4" cy="4" r="1.1" fill="${dot}"/></pattern></defs>`+r(0,0,720,1280,'url(#grain)');
export const stripe=(x,y,w,c,n=5)=>many(n,i=>r(x,y+i*15,w*(i===n-1?.6:1),5,c,2));
