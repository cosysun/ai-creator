import React from 'react';
import {ACCENT,INK,PAPER,type Expression} from './tokens';

export const BrandKit = {
  topRightMark: 'TechBrief',
  headlineFontFamily: 'WenQuanYi Micro Hei, Noto Sans CJK SC, sans-serif',
  theme: 'editorial' as 'editorial' | 'editorial-minimal',
};

export function ChapterPill({index,title}:{index:number;title:string}){
  return <div style={{display:'inline-flex',alignItems:'center',height:48,padding:'0 16px',borderRadius:999,background:'#fff',border:'1px solid #E6E0D6',fontWeight:700,color:INK}}>{String(index).padStart(2,'0')} / {title}</div>;
}

export function TopRightMark({label=BrandKit.topRightMark}:{label?:string}){
  return <div style={{fontWeight:800,fontSize:24,color:INK}}>{label}</div>;
}

export function HostAvatar({expression='calm',size=72}:{expression?:Expression;size?:number}){
  const mouth = expression==='surprised' ? 'M60 66a4 5 0 1 0 8 0a4 5 0 1 0 -8 0' : expression==='thinking' ? 'M56 66h16' : 'M54 64c4 5 16 5 20 0';
  return <svg width={size} height={size} viewBox="0 0 128 128" aria-label="HostAvatar">
    <circle cx="64" cy="64" r="62" fill={PAPER} stroke={INK} strokeWidth="3"/>
    <circle cx="64" cy="54" r="22" fill="#F3D2B3"/>
    <path d="M30 112c6-24 22-34 34-34s28 10 34 34" fill="#2F5D50"/>
    <circle cx="56" cy="52" r="3" fill={INK}/><circle cx="72" cy="52" r="3" fill={INK}/>
    <path d={mouth} fill="none" stroke={INK} strokeWidth="2.4" strokeLinecap="round"/>
  </svg>;
}

export function MascotBadge({size=40}:{size?:number}){
  return <div style={{width:size,height:size,borderRadius:12,background:ACCENT}} aria-label="Mascot"/>;
}

export function Plan1Subtitle({text,keyword}:{text:string;keyword?:string}){
  const clean = text.trim().replace(/[，。,.]+$/,'');
  const key = keyword && clean.includes(keyword) ? keyword : '';
  const [before, after] = key ? clean.split(key) : [clean, ''];
  return <div style={{color:INK,fontWeight:750,fontSize:36,textAlign:'center',textShadow:'0 1px 8px rgba(28,25,23,0.18)'}}>{before}{key ? <span style={{color:ACCENT}}>{key}</span> : null}{after}</div>;
}
