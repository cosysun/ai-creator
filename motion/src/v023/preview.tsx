import React from 'react';
import {AbsoluteFill, Composition, Freeze, Sequence, registerRoot, useVideoConfig} from 'remotion';
import sample from '../../../examples/v023/hybrid-16x9.json';
import portrait from '../../../examples/v023/hybrid-3x4.json';
import {HybridShotView} from './shots';
import {CrossDissolve, LightSweep, PushThrough} from './transitions';
import {canvasOf, checkPlan} from './safe';
import type {HybridPlan, HybridShot} from './types';

function framesOf(shot: HybridShot, fps: number) {
  return Math.max(1, Math.round(shot.duration_ms * fps / 1000));
}

const Hybrid: React.FC<{plan: HybridPlan}> = ({plan}) => {
  const {fps} = useVideoConfig();
  const errors = checkPlan(plan);
  if (errors.length) throw new Error(errors.join('\n'));
  let cursor = 0;
  return (
    <AbsoluteFill>
      {plan.shots.map((shot, index) => {
        const duration = framesOf(shot, fps);
        const from = cursor;
        cursor += duration;
        const view = <HybridShotView shot={shot} />;
        const previous = plan.shots[index - 1];
        let body: React.ReactNode = view;
        if (shot.transition === 'light-sweep') body = <LightSweep>{view}</LightSweep>;
        if (shot.transition === 'push-through') body = <PushThrough>{view}</PushThrough>;
        if (previous?.transition === 'cross-dissolve') {
          const still = <Freeze frame={framesOf(previous, fps) - 1}><HybridShotView shot={previous} /></Freeze>;
          body = <CrossDissolve from={still} to={body} />;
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

const Film: typeof Hybrid = ({plan}) => {
  if (plan.shots.some(s => s.kind === 'data-causal' ? s.evidence?.demo : !s.src || s.src.startsWith('mock:'))) {
    throw new Error('Demo data or missing production media');
  }
  return <Hybrid plan={plan} />;
};

function composition(id: string, plan: HybridPlan, production = false) {
  const fps = 30;
  return <Composition id={id} component={production ? Film : Hybrid}
    defaultProps={{plan}} fps={fps}
    calculateMetadata={({props}) => {
      const {width, height} = canvasOf(props.plan.aspect);
      const durationInFrames = props.plan.shots.reduce((sum, s) => sum + framesOf(s, fps), 0);
      return {width, height, durationInFrames};
    }} />;
}

function fixture(plan: HybridPlan) {
  return {...plan, shots: plan.shots.map(s => ({...s, src: undefined}))};
}

registerRoot(() => <>
  {composition('HybridPreview16x9', fixture(sample as HybridPlan))}
  {composition('HybridPreview3x4', fixture(portrait as HybridPlan))}
  {composition('HybridFilm', sample as HybridPlan, true)}
</>);
