import React from 'react';
import {AbsoluteFill, Composition, Sequence, registerRoot, useVideoConfig} from 'remotion';
import {HybridShotView} from './shots';
import {CrossDissolve, LightSweep, PushThrough} from './transitions';
import type {HybridPlan, HybridShot} from './types';

const data: HybridPlan = {
  schema_version: 1,
  title: 'How a retrieval pipeline actually answers',
  aspect: '16:9',
  library: {
    visual_query: '推近 对照 呼吸',
    motion_prompt_ids: ['027', '044', '175', '007'],
    creative_methods: ['controlled-context-contrast'],
    review_status: '候选',
  },
  shots: [
    {
      id: 'open-air',
      kind: 'stock-hud',
      duration_ms: 4200,
      transition: 'light-sweep',
      hud: {label: 'Local index', metric: '128 ms', opacity: 0.28, box: {x: 80, y: 120, w: 420, h: 140}},
    },
    {
      id: 'demo-focus',
      kind: 'product-focus',
      duration_ms: 5600,
      source: 'playwright',
      transition: 'push-through',
      focus: {crop: [2500, 1800, 4200, 3600], highlight: true},
    },
    {
      id: 'cause',
      kind: 'data-causal',
      duration_ms: 4800,
      component: 'scale-bar-chart',
      caption: '同一查询，只换是否先检索',
      transition: 'cross-dissolve',
    },
    {
      id: 'rest',
      kind: 'breath',
      duration_ms: 2800,
      transition: 'cut',
    },
  ],
};

function framesOf(shot: HybridShot, fps: number) {
  return Math.max(1, Math.round(shot.duration_ms * fps / 1000));
}

const HybridPreview: React.FC = () => {
  const {fps} = useVideoConfig();
  let cursor = 0;
  return (
    <AbsoluteFill>
      {data.shots.map((shot, index) => {
        const duration = framesOf(shot, fps);
        const from = cursor;
        cursor += duration;
        const view = <HybridShotView shot={shot} />;
        const next = data.shots[index + 1];
        let body: React.ReactNode = view;
        if (shot.transition === 'light-sweep') body = <LightSweep>{view}</LightSweep>;
        if (shot.transition === 'push-through') body = <PushThrough>{view}</PushThrough>;
        if (shot.transition === 'cross-dissolve' && next) {
          body = <CrossDissolve from={view} to={<HybridShotView shot={next} />} />;
        }
        return (
          <Sequence key={shot.id} from={from} durationInFrames={duration}>
            {body}
          </Sequence>
        );
      })}
    </AbsoluteFill>
  );
};

const fps = 30;
const durationInFrames = data.shots.reduce((sum, shot) => sum + framesOf(shot, fps), 0);

registerRoot(() => (
  <Composition
    id="HybridPreview16x9"
    component={HybridPreview}
    durationInFrames={durationInFrames}
    fps={fps}
    width={1920}
    height={1080}
  />
));
