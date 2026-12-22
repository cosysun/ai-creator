import React from "react";
import {
  AbsoluteFill,
  Audio,
  Composition,
  registerRoot,
  getInputProps,
  staticFile,
  useCurrentFrame,
  delayRender,
  continueRender,
  cancelRender,
} from "remotion";
import type { Scene } from "./types";
import { views } from "./scenes";
import {
  ink,
  yellow,
  paper,
  red,
  pen,
  box,
  row,
  center,
  card,
  bold,
  num,
  Dots,
  ease,
} from "./art";
const data = getInputProps() as {
  series: string;
  issue: string;
  frames: number;
  fps: number;
  scenes: Scene[];
  credit: string;
  fonts?: string[];
};
const fonts = delayRender("Episode fonts");
Promise.all(
  (data.fonts ?? []).map(async (name) => {
    const face = new FontFace(
      name,
      'url("' + staticFile(name.toLowerCase() + ".ttf") + '")',
    );
    document.fonts.add(await face.load());
  }),
)
  .then(() => continueRender(fonts))
  .catch(cancelRender);
const Film = () => {
  const frame = useCurrentFrame();
  const s = data.scenes.find((item) => frame < item.stop)!;
  const f = frame - s.start;
  const beat = (i: number) => frame - (s.lines[i]?.at ?? 1e6);
  const line = s.lines.find((line) => line.at <= frame && frame < line.end);
  const View = views[s.view];
  const enter = s.start === 0 ? 1 : ease(f + 1, 7);
  const x = frame - s.start;
  const angle = Math.sin(f * 0.067) * 0.38;
  return (
    <AbsoluteFill style={{ background: "#f8f0dd", overflow: "hidden" }}>
      <Audio src={staticFile("audio.wav")} />
      <div
        style={{
          ...box(0, 0, 540, 960),
          zoom: 2,
          fontFamily: "Ink, PingFang SC, Noto Sans CJK SC, sans-serif",
          color: ink,
          whiteSpace: "nowrap",
          background:
            "radial-gradient(circle, #c7bba37a 1px,transparent 1.2px) 0 0 / 16px 16px,radial-gradient(ellipse at 50% 40%,#fffaee,#f5ebd6)",
        }}
      >
        <div
          style={{
            ...box(37, 67, 466, 48),
            ...row,
            justifyContent: "space-between",
          }}
        >
          <div
            style={{
              ...row,
              ...card(paper, 10),
              boxShadow: "2.5px 3px",
              gap: 12,
              padding: "6px 11px",
              fontSize: 21,
              ...bold,
            }}
          >
            <Dots />
            {data.series}
            <span
              style={{
                ...num,
                background: yellow,
                border: "1.8px solid",
                fontSize: 16,
                borderRadius: 24,
                padding: "0 9px",
              }}
            >
              EP. {data.issue}
            </span>
          </div>
          <div style={{ ...row, gap: 6, fontSize: 21, ...bold }}>
            <svg
              width="24"
              height="24"
              viewBox="0 0 30 30"
              {...pen}
              strokeWidth={2.5}
            >
              <circle cx="15" cy="15" r="12" fill={paper} />
              <path d="M15 7V15L21 18" />
            </svg>
            {s.label}
          </div>
        </div>
        <div
          style={{
            ...box(0, 148, 540, 572),
            opacity: Math.min(1, enter * 2.5),
            transform:
              "translateX(" +
              (1 - enter) ** 3 * (s.view === "chat" ? -310 : 278) +
              "px)",
          }}
        >
          <div
            style={{
              ...box(0, 0, 540, 94),
              ...center,
              fontSize: Math.min(57, 465 / s.title.length),
              WebkitTextStroke: "1.8px currentColor",
              transform: "rotate(-1.6deg)",
            }}
          >
            <svg style={box(93, 53, 361, 45)} viewBox="0 0 361 45">
              <path
                d="M14 24Q174 6 348 17L327 31Q188 17 9 36Z"
                fill={s.view === "empty" ? "#ffae8a" : yellow}
                style={{
                  transformOrigin: "left",
                  transform: "scaleX(" + ease(x + 4, 13) + ")",
                }}
              />
            </svg>
            <div style={{ position: "relative" }}>{s.title}</div>
          </div>
          <div
            style={{
              ...box(0, 118, 540, 434),
              transform: "rotate(" + angle + "deg)",
            }}
          >
            <View s={s} f={f} beat={beat} />
          </div>
        </div>
        <div
          style={{
            ...box(13, 724, 514, 94),
            whiteSpace: "normal",
            textAlign: "center",
            textWrap: "balance",
            lineHeight: 1.28,
            overflowWrap: "anywhere",
            ...center,
            ...bold,
            fontSize:
              (line?.text.length ?? 0) > 14
                ? 28
                : Math.min(36, 480 / (line?.text.length || 1)),
            textShadow: "2px 2px #fff",
            transform:
              "translateY(" +
              (1 - ease(frame - (line?.at ?? 0), 5)) * 4 +
              "px)",
          }}
        >
          {line?.text}
        </div>
        <div
          style={{
            ...box(89, 828, 362, 5),
            borderRadius: 3,
            background: "#dacfb7",
          }}
        >
          <div
            style={{
              height: 5,
              borderRadius: 3,
              background: ink,
              width: ((frame + 1) * 362) / data.frames,
            }}
          />
          <div
            style={{
              ...box(((frame + 1) * 362) / data.frames - 6, -4, 13, 13),
              borderRadius: 15,
              background: red,
              border: "2px solid",
            }}
          />
        </div>
        <div
          style={{
            ...box(0, 852, 540, 30),
            ...center,
            fontSize: 17,
            color: "#796f5c",
            letterSpacing: 2,
          }}
        >
          {data.credit}
        </div>
      </div>
    </AbsoluteFill>
  );
};
const Root = () => (
  <>
    <Composition
      id="Sketch"
      component={Film}
      durationInFrames={data.frames}
      width={1080}
      height={1920}
      fps={data.fps}
    />
  </>
);
registerRoot(Root);
