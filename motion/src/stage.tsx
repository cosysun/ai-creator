import React from "react";
import {
  AbsoluteFill, Audio, Composition, getInputProps, Img,
  registerRoot, staticFile, useCurrentFrame,
} from "remotion";

const props = getInputProps() as {
  width: number;
  frames: number;
  fps: number;
  audio: boolean;
};

function Stage() {
  const frame = useCurrentFrame();
  return (
    <AbsoluteFill>
      {props.audio && <Audio src={staticFile("audio.wav")} />}
      <Img src={staticFile(`stage/${frame}.svg`)} style={{width:"100%",height:"100%"}} />
    </AbsoluteFill>
  );
}

registerRoot(() => (
  <Composition id="Stage" component={Stage} width={props.width}
    height={props.width * 16 / 9} fps={props.fps} durationInFrames={props.frames} />
));
