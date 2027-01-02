import {validEvidence} from './evidence';
import React from 'react';
import {AbsoluteFill, OffthreadVideo, interpolate, staticFile, useCurrentFrame, useVideoConfig} from 'remotion';
import {RealWebFrame} from '../v019/components';
import {ACCENT, INK, PAPER} from '../v019/tokens';
import type {HybridShot} from './types';

function videoSrc(src?: string) {
  if (!src) return undefined;
  return src.startsWith('http') ? src : staticFile(src);
}

export function StockHudShot({shot}: {shot: HybridShot}) {
  const src = videoSrc(shot.src);
  const hud = shot.hud;
  return (
    <AbsoluteFill style={{background: '#0f172a'}}>
      {src ? (
        <OffthreadVideo src={src} muted style={{width: '100%', height: '100%', objectFit: 'cover'}} />
      ) : (
        <AbsoluteFill style={{background: 'linear-gradient(160deg,#1e293b,#0f172a)'}} />
      )}
      {hud ? (
        <div
          style={{
            position: 'absolute',
            left: hud.box.x,
            top: hud.box.y,
            width: hud.box.w,
            minHeight: hud.box.h,
            padding: '14px 18px',
            borderRadius: 16,
            background: `rgba(250,248,244,${hud.opacity ?? 0.28})`,
            backdropFilter: 'blur(14px)',
            color: INK,
            border: '1px solid rgba(255,255,255,.28)',
          }}
        >
          <div style={{fontSize: 22, opacity: 0.8}}>{hud.label}</div>
          {hud.metric ? <div style={{fontSize: 42, fontWeight: 700, color: ACCENT}}>{hud.metric}</div> : null}
        </div>
      ) : null}
    </AbsoluteFill>
  );
}

export function ProductFocusShot({shot}: {shot: HybridShot}) {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const src = videoSrc(shot.src);
  const crop = shot.focus?.crop ?? [2500, 1500, 5000, 5000];
  const t = interpolate(frame, [0, Math.round(fps * 0.8)], [0, 1], {extrapolateRight: 'clamp'});
  const scale = 1 + t * 0.22;
  const left = `${crop[0] / 100}%`;
  const top = `${crop[1] / 100}%`;
  return (
    <AbsoluteFill style={{background: PAPER}}>
      <AbsoluteFill style={{transform: `scale(${scale})`, transformOrigin: `${crop[0] / 100 + crop[2] / 200}% ${crop[1] / 100 + crop[3] / 200}%`}}>
        {src ? (
          <RealWebFrame src={src} video muted fit="cover" fullBleed theme="editorial-minimal" />
        ) : (
          <AbsoluteFill style={{background: '#111827'}} />
        )}
        {shot.focus?.highlight !== false ? (
          <div
            style={{
              position: 'absolute',
              boxSizing: "border-box",
              left,
              top,
              width: `${crop[2] / 100}%`,
              height: `${crop[3] / 100}%`,
              border: `4px solid ${ACCENT}`,
              boxShadow: '0 0 0 999px rgba(28,25,23,.22)',
              borderRadius: 12,
            }}
          />
        ) : null}
      </AbsoluteFill>
    </AbsoluteFill>
  );
}

export function DataCausalShot({shot}: {shot: HybridShot}) {
  if (!validEvidence(shot)) throw new Error('Invalid evidence for ' + shot.id);
  const e = shot.evidence!;
  const bars = e.bars ?? [];
  const max = Math.max(...bars.map(b => b.value)) || 1;
  return (
    <AbsoluteFill style={{background: INK, color: PAPER, justifyContent: 'center', padding: '9%', gap: 28}}>
      <div style={{fontSize: 44}}>{shot.caption}</div>
      {shot.component === 'scale-bar-chart' ? bars.map(({label, value}, i) => (
        <div key={i} style={{fontSize: 36}}>
          {label}　{value} {e.unit}
          <div style={{height: 24, marginTop: 10, background: ACCENT, width: (100 * value / max) + '%'}} />
        </div>
      )) : e.edges!.map(([from, to], i) => (
        <div key={i} style={{fontSize: 42}}>{from}<span style={{color: ACCENT}}> → </span>{to}</div>
      ))}
      <div style={{fontSize: 24, opacity: 0.8}}>{e.demo ? '示例数据 · ' : '来源 · '}{e.source}</div>
    </AbsoluteFill>
  );
}

export function BreathShot({shot}: {shot: HybridShot}) {
  const src = videoSrc(shot.src);
  return (
    <AbsoluteFill style={{background: '#0b1220'}}>
      {src ? (
        <OffthreadVideo src={src} muted style={{width: '100%', height: '100%', objectFit: 'cover'}} />
      ) : (
        <AbsoluteFill style={{background: 'linear-gradient(180deg,#1f2937,#0b1220)'}} />
      )}
    </AbsoluteFill>
  );
}

export function HybridShotView({shot}: {shot: HybridShot}) {
  if (shot.kind === 'stock-hud') return <StockHudShot shot={shot} />;
  if (shot.kind === 'product-focus') return <ProductFocusShot shot={shot} />;
  if (shot.kind === 'data-causal') return <DataCausalShot shot={shot} />;
  return <BreathShot shot={shot} />;
}
