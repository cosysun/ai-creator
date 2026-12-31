import React from 'react';
import {AbsoluteFill, OffthreadVideo, Sequence, staticFile, useVideoConfig} from 'remotion';

export type SceneProps = {
  src: string;
  startMs: number;
  endMs: number;
};

// A prepared clip already includes the voice segment. In an episode keep
// the uninterrupted master voice and mute the clip.
export const SceneWindow: React.FC<{src: string; muted: boolean}> = ({src, muted}) => (
  <AbsoluteFill style={{backgroundColor: '#111827', overflow: 'hidden'}}>
    <OffthreadVideo src={staticFile(src)} muted={muted}
      style={{width: '100%', height: '100%', objectFit: 'contain'}} />
  </AbsoluteFill>
);

export const RealScene: React.FC<SceneProps> = ({src, startMs, endMs}) => {
  const {fps} = useVideoConfig();
  const from = Math.round(startMs * fps / 1000);
  const until = Math.round(endMs * fps / 1000);
  return <Sequence from={from} durationInFrames={Math.max(1, until - from)}>
    <SceneWindow src={src} muted />
  </Sequence>;
};
