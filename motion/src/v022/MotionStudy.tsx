import React, {useLayoutEffect, useRef} from 'react';
import {useCurrentFrame, useVideoConfig} from 'remotion';

// Adapted from Motion Prompt references/porting.md, MIT © 2026 Shohei Ohtaki.
// License and notices: external/motion-prompt/{LICENSE,THIRD-PARTY-NOTICES.md}.
export type Study = {
  width: number;
  height: number;
  cycle: number;
  draw: (ctx: CanvasRenderingContext2D, w: number, h: number, seconds: number) => void;
};

export function MotionStudy({study, hold}: {study: Study; hold?: number}) {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const ref = useRef<HTMLCanvasElement>(null);
  const {width, height, cycle, draw} = study;
  if (hold !== undefined && (!Number.isFinite(hold) || hold < 0 || hold >= cycle)) {
    throw new Error('hold must be in seconds within the first cycle');
  }
  const t = hold === undefined ? (frame / fps) % cycle : Math.min(frame / fps, hold);
  useLayoutEffect(() => {
    const ctx = ref.current!.getContext('2d')!;
    ctx.clearRect(0, 0, width, height);
    ctx.save();
    try { draw(ctx, width, height, t); } finally { ctx.restore(); }
  }, [draw, t, width, height]);
  return <canvas ref={ref} width={width} height={height}
    style={{display:'block', width:'100%', background:'#0F1A3D'}}/>;
}
