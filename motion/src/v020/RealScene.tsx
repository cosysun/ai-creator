import React from 'react';
import {Sequence, staticFile, useVideoConfig} from 'remotion';

import {FocusStage} from '../v021/FocusStage';
import type {Cue} from '../v021/focus';
import {RealWebFrame} from '../v019/components';
import {BrandKit} from '../v019/BrandKit';

export type SceneProps = {
  src: string;
  focus?: Cue[];
  accent?: string;
  startMs: number;
  endMs: number;
  fps?: number;
  width?: number;
  height?: number;
  fit?: 'contain' | 'cover';
  theme?: typeof BrandKit.theme;
  framed?: boolean;
};

// A prepared clip already includes the voice segment. In an episode keep
// the uninterrupted master voice and mute the clip.
type WindowProps = Omit<SceneProps, 'startMs' | 'endMs'> & {muted: boolean};
export const SceneWindow: React.FC<WindowProps> = ({src, muted, fit, theme, framed, width, height, focus, accent}) => {
  const video = (
    <RealWebFrame src={staticFile(src)} video muted={muted} fit={fit} theme={theme} fullBleed={!framed}/>
  );
  if (!focus?.length) return video;
  if (!width || !height || framed || fit === 'cover') {
    throw new Error('Focus requires prepared dimensions and an unframed contain video');
  }
  return <FocusStage {...{width, height, focus, accent}}>{video}</FocusStage>;
};

export const RealScene: React.FC<SceneProps> = ({startMs, endMs, ...windowProps}) => {
  const {fps} = useVideoConfig();
  const from = Math.round(startMs * fps / 1000);
  const until = Math.round(endMs * fps / 1000);
  return <Sequence from={from} durationInFrames={Math.max(1, until - from)}>
    <SceneWindow {...windowProps} muted />
  </Sequence>;
};
