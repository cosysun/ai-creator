// The caller explicitly selects a trusted local program. A board cannot run code.
import {writeFileSync, readFileSync, mkdirSync} from 'node:fs';
import {pathToFileURL} from 'node:url';
import {join, resolve} from 'node:path';

const [source, output, config] = process.argv.slice(2);
const {lines, beats, duration, draw} = await import(pathToFileURL(resolve(source)).href);
const {width, fps, cues, frames, credit} = JSON.parse(readFileSync(config, 'utf8'));
if (!Array.isArray(lines) || !lines.length || !Array.isArray(beats) ||
    lines.length !== beats.length || beats[0] !== 0 ||
    !Number.isFinite(duration) || duration <= 0 ||
    beats.some((t,i) => !Number.isFinite(t) || t >= duration || (i && t <= beats[i-1])) ||
    lines.some(x=> typeof x !== 'string' || !x.trim() || x.length>32) ||
    typeof draw !== 'function') throw Error('请检查分镜文字、节拍与总时长');
if (cues && (lines.length !== cues.length || lines.some((s,i)=>s !== cues[i].text)))
    throw Error('分镜与口播不一致，请对照 script.md 的拆句结果更新 lines 和 beats');
if (!cues && duration > 60) throw Error('无口播试片限 60 秒');
const total = frames ?? Math.round(duration*fps);
const marks = cues ?? lines.map((text,i)=>({text,at:Math.round(beats[i]*fps),
    end:Math.round((beats[i+1]??duration)*fps)}));
const anchors = [...marks.map(c=>c.at), total];
const times = [...beats,duration];
const esc = s => s.replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;');
const caption = (s,y,size,fill,weight=700) =>
    `<text x="360" y="${y}" text-anchor="middle" font-size="${size}" font-weight="${weight}" fill="${fill}">${esc(s)}</text>`;
mkdirSync(join(output,'stage'));
for(let frame=0;frame<total;frame++){
    let i=0;
    while(i+1<marks.length && frame>=anchors[i+1]) i++;
    const p=Math.max(0,(frame-anchors[i])/Math.max(1,anchors[i+1]-anchors[i]));
    const t=times[i]+(times[i+1]-times[i])*p;
    const body=draw(t,{frame,fps,index:i,progress:p,cues:marks});
    if(typeof body!=='string' || /\b(?:NaN|Infinity)\b/.test(body)) throw Error('画面数据异常 '+frame);
    const line=marks[i], s=frame>=line.at && frame<line.end ? line.text : '';
    const rows=(()=>{if(s.length<=17)return [s];
      const middle=s.length/2;
      const candidates=Array.from({length:s.length-1},(_,j)=>j+1).filter(j=>j>=7&&j<=s.length-6 &&
        !(/[A-Za-z0-9]/.test(s[j-1])&&/[A-Za-z0-9]/.test(s[j])) &&
        !/^[，。！？；：、）”’\s]/.test(s.slice(j)) && !/[（“‘]$/.test(s.slice(0,j)));
      const cost=j=>Math.abs(j-middle)+( /[，、；：！？。\s]/.test(s[j-1])? -2:0);
      const split=candidates.sort((a,b)=>cost(a)-cost(b))[0]??Math.ceil(middle);
      return [s.slice(0,split).trim(),s.slice(split).trim()];})();
    const sub=s ? `<rect x="${360-Math.max(...rows.map(x=>x.length))*16-22}" y="${rows.length>1?1038:1070}" width="${Math.max(...rows.map(x=>x.length))*32+44}" height="${rows.length>1?108:68}" rx="17" fill="#101320" opacity=".93"/>`+
        rows.map((r,j)=>caption(r,(rows.length>1?1081:1115)+j*43,32,'white')).join('') : '';
    const svg=`<svg xmlns="http://www.w3.org/2000/svg" width="${width}" height="${width*16/9}" viewBox="0 0 720 1280" stroke-linecap="round" stroke-linejoin="round" font-family="Noto Sans CJK SC, PingFang SC, Microsoft YaHei, sans-serif">${body}${sub}<rect x="190" y="1180" width="340" height="38" rx="19" fill="#111629" opacity=".76"/>${caption(credit,1206,18,'#fff',500)}</svg>`;
    writeFileSync(join(output,'stage',frame+'.svg'),svg);
}
writeFileSync(join(output,'stage.json'),JSON.stringify({cues:marks,frames:total,fps,beats,duration,credit}));
