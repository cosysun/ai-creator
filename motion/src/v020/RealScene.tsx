import React from 'react';
import {Sequence, staticFile, useVideoConfig} from 'remotion';

import {RealWebFrame} from '../v019/components';
import {BrandKit} from '../v019/BrandKit';

export type SceneProps = {
  src: string;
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
export const SceneWindow: React.FC<WindowProps> = ({src, muted, fit, theme, framed}) => (
  <RealWebFrame src={staticFile(src)} video muted={muted} fit={fit} theme={theme} fullBleed={!framed}/>
);

export const RealScene: React.FC<SceneProps> = ({startMs, endMs, ...windowProps}) => {
  const {fps} = useVideoConfig();
  const from = Math.round(startMs * fps / 1000);
  const until = Math.round(endMs * fps / 1000);
  return <Sequence from={from} durationInFrames={Math.max(1, until - from)}>
    <SceneWindow {...windowProps} muted />
  </Sequence>;
};
