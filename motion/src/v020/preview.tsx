import React from 'react';
import {Composition, registerRoot} from 'remotion';
import {SceneWindow, type SceneProps} from './RealScene';

const Preview: React.FC<SceneProps> = (props) => <SceneWindow {...props} muted={false}/>;
const fallbackFps = 30;
registerRoot(() => (
  <Composition id="RealScenePreview" component={Preview}
    defaultProps={{src: 'scene.mp4', startMs: 0, endMs: 1000}}
    width={1280} height={720} fps={fallbackFps} durationInFrames={fallbackFps}
    calculateMetadata={({props}: {props: SceneProps}) => ({
      width: props.width ?? 1280,
      height: props.height ?? 720,
      fps: props.fps ?? fallbackFps,
      durationInFrames: Math.max(1, Math.round((props.endMs - props.startMs) * (props.fps ?? fallbackFps) / 1000)),
    })}/>
));
