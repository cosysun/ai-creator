import React from 'react';
import {AbsoluteFill, interpolate, useCurrentFrame, useVideoConfig} from 'remotion';

export function LightSweep({children}: {children: React.ReactNode}) {
  const frame = useCurrentFrame();
  const {durationInFrames, width} = useVideoConfig();
  const x = interpolate(frame, [0, Math.max(1, durationInFrames - 1)], [-width * 0.4, width * 1.1]);
  return (
    <AbsoluteFill>
      {children}
      <AbsoluteFill
        style={{
          background: `linear-gradient(105deg, transparent ${((x / width) * 100) - 8}%, rgba(255,255,255,.28) ${(x / width) * 100}%, transparent ${((x / width) * 100) + 8}%)`,
          mixBlendMode: 'screen',
          pointerEvents: 'none',
        }}
      />
    </AbsoluteFill>
  );
}

export function PushThrough({children}: {children: React.ReactNode}) {
  const frame = useCurrentFrame();
  const {durationInFrames} = useVideoConfig();
  const t = interpolate(frame, [0, Math.max(1, durationInFrames - 1)], [0, 1], {extrapolateRight: 'clamp'});
  const scale = 1 + t * 0.18;
  return (
    <AbsoluteFill style={{transform: `scale(${scale})`, transformOrigin: '50% 50%'}}>
      {children}
    </AbsoluteFill>
  );
}

export function CrossDissolve({
  from,
  to,
}: {
  from: React.ReactNode;
  to: React.ReactNode;
}) {
  const frame = useCurrentFrame();
  const {durationInFrames} = useVideoConfig();
  const t = interpolate(frame, [0, Math.max(1, durationInFrames - 1)], [0, 1], {extrapolateRight: 'clamp'});
  return (
    <AbsoluteFill>
      <AbsoluteFill style={{opacity: 1 - t}}>{from}</AbsoluteFill>
      <AbsoluteFill style={{opacity: t}}>{to}</AbsoluteFill>
    </AbsoluteFill>
  );
}
