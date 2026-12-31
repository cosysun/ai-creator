import React from 'react';
import {Composition, registerRoot} from 'remotion';
import {SceneWindow, type SceneProps} from './RealScene';

const Preview: React.FC<SceneProps> = ({src}) => <SceneWindow src={src} muted={false}/>;
registerRoot(() => (
  <Composition id="RealScenePreview" component={Preview}
    defaultProps={{src: 'scene.mp4', startMs: 0, endMs: 1000}}
    width={1280} height={720} fps={30} durationInFrames={30}
    calculateMetadata={({props}) => ({
      durationInFrames: Math.max(1, Math.round((props.endMs - props.startMs) * 30 / 1000)),
    })}/>
));
