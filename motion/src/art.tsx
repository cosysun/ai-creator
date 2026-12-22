import React from "react";
import { spring } from "remotion";
export const ink = "#26241f",
  paper = "#fffdf4",
  red = "#f76846",
  mint = "#8ad8b0",
  blue = "#a9d6fa",
  yellow = "#ffcc58";
export const pen = {
  stroke: ink,
  strokeWidth: 3.4,
  strokeLinecap: "round",
  strokeLinejoin: "round",
  fill: "none",
} as const;
export const ease = (n: number, d = 10) => Math.max(0, Math.min(1, n / d));
export const pop = (n: number) =>
  spring({
    frame: Math.max(0, n),
    fps: 30,
    config: { stiffness: 270, damping: 17, mass: 0.73 },
  });
type CSS = React.CSSProperties;
export const box = (
  left: number,
  top: number,
  width?: number,
  height?: number,
): CSS => ({ position: "absolute", left, top, width, height });
export const row: CSS = { display: "flex", alignItems: "center" };
export const center: CSS = { ...row, justifyContent: "center" };
export const card = (background = paper, r = 14): CSS => ({
  background,
  border: "2.8px solid " + ink,
  borderRadius: r,
  boxShadow: "4px 5px 0 " + ink,
});
export const bold: CSS = { WebkitTextStroke: ".8px currentColor" };
export const num: CSS = {
  fontFamily: "Space,Ink",
  letterSpacing: "-.045em",
  fontVariantNumeric: "tabular-nums",
};
export const appear = (f: number, angle = 0): CSS => ({
  opacity: ease(f, 4),
  transform:
    "translateY(" +
    (1 - pop(f)) * 18 +
    "px) rotate(" +
    angle +
    "deg) scale(" +
    (0.83 + 0.17 * pop(f)) +
    ")",
});
export function Star({
  x,
  y,
  w = 33,
  fill = yellow,
  f = 0,
}: {
  x: number;
  y: number;
  w?: number;
  fill?: string;
  f?: number;
}) {
  return (
    <svg
      style={{
        ...box(x, y, w, w),
        transform:
          "rotate(" +
          Math.sin(f * 0.085) * 10 +
          "deg) scale(" +
          (1 + 0.1 * Math.sin(f * 0.15)) +
          ")",
      }}
      viewBox="0 0 48 48"
    >
      <path
        {...pen}
        fill={fill}
        d="M24 2Q26 21 46 24Q27 26 24 46Q20 27 2 24Q21 21 24 2Z"
      />
    </svg>
  );
}
export function Dots() {
  return (
    <div style={{ ...row, gap: 6 }}>
      {[red, yellow, mint].map((c) => (
        <i
          key={c}
          style={{
            background: c,
            width: 12,
            height: 12,
            border: "1.8px solid " + ink,
            borderRadius: "50%",
          }}
        />
      ))}
    </div>
  );
}
export function Window({
  title,
  children,
  style,
  shade = paper,
}: {
  title: string;
  children: React.ReactNode;
  style: CSS;
  shade?: string;
}) {
  return (
    <div style={{ ...card(shade), ...style }}>
      <div
        style={{
          ...row,
          height: 52,
          padding: "0 18px",
          gap: 16,
          borderBottom: "2.5px solid " + ink,
          fontSize: 23,
          ...bold,
        }}
      >
        <Dots />
        {title}
        <div
          style={{
            marginLeft: "auto",
            width: 21,
            borderTop: "2.5px solid",
            borderBottom: "2.5px solid",
            height: 9,
          }}
        />
      </div>
      {children}
    </div>
  );
}
export function Tick({
  x,
  y,
  f,
  size = 36,
}: {
  x: number;
  y: number;
  f: number;
  size?: number;
}) {
  return (
    <svg viewBox="0 0 40 40" style={box(x, y, size, size)}>
      <path
        {...pen}
        fill={f > 0 ? mint : paper}
        strokeWidth={2.5}
        d="M5 5 L35 4 L36 35 L4 36 Z"
      />
      <path
        {...pen}
        strokeWidth={4}
        d="M10 19L18 27 37 7"
        strokeDasharray="46"
        strokeDashoffset={46 * (1 - ease(f, 7))}
      />
    </svg>
  );
}
export function Pointer({ x, y, tap }: { x: number; y: number; tap: number }) {
  return (
    <svg
      viewBox="0 0 50 60"
      style={{
        ...box(x, y, 45, 54),
        transform: "scale(" + (1 - 0.23 * Math.exp((-tap * tap) / 6)) + ")",
        transformOrigin: "3px 3px",
      }}
    >
      <path
        {...pen}
        fill="white"
        d="M4 3 L42 29 26 32 35 49 24 55 16 36 4 47Z"
      />
    </svg>
  );
}
export function Robot({ f, size = 56 }: { f: number; size?: number }) {
  return (
    <svg viewBox="0 0 64 64" width={size} height={size} {...pen}>
      <path d="M32 20V7" />
      <circle fill={red} cx="32" cy="7" r="4" />
      <rect x="3" y="16" width="58" height="41" rx="16" fill={yellow} />
      <rect x="11" y="24" width="42" height="25" rx="10" fill={ink} />
      {[24, 40].map((x) => (
        <rect
          key={x}
          stroke="none"
          x={x - 2.7}
          y={f % 76 < 5 ? 36 : 31}
          width="5.4"
          height={f % 76 < 5 ? 2 : 11}
          rx="2.7"
          fill={paper}
        />
      ))}
    </svg>
  );
}
export function Clock({
  f,
  shock,
  ring = false,
  tiny = false,
}: {
  f: number;
  shock: number;
  ring?: boolean;
  tiny?: boolean;
}) {
  const shake = ring
    ? Math.sin(f * 1.77) * Math.max(0.25, 1 - (f % 31) / 30)
    : Math.sin(shock * 1.2) * ease(shock, 3) * (1 - ease(shock, 22));
  const awake = shock >= 0 || ring,
    blink = f % 71 >= 67;
  const body = ring ? mint : red;
  return (
    <svg
      viewBox="0 0 320 290"
      width="100%"
      height="100%"
      {...pen}
      strokeWidth="4.1"
    >
      <ellipse
        cx="161"
        cy="267"
        rx="107"
        ry="11"
        stroke="none"
        fill="#39241e"
        opacity=".14"
      />
      <g
        transform={
          "translate(0 " +
          -Math.abs(shake) * 13 +
          ") rotate(" +
          (shake * 7 + Math.sin(f * 0.088) * 1.6) +
          " 160 188)"
        }
      >
        <path
          d="M96 224L77 258Q75 268 92 266L119 237M220 225L243 257Q244 267 227 265L200 238"
          fill={ink}
        />
        <path d="M160 57V29M145 29H175" strokeWidth="7" />
        {[false, true].map((b) => (
          <g
            key={String(b)}
            transform={b ? "translate(320 0) scale(-1 1)" : ""}
          >
            <path d="M95 86L65 44M57 35L49 24" strokeWidth="6" />
            <path d="M27 86C-3 31 69 -9 99 32L31 90Z" fill={body} />
            <path d="M31 60Q33 36 58 30" stroke={paper} strokeWidth="5" />
            <path d="M25 90L103 32" strokeWidth="6" />
          </g>
        ))}
        <circle cx="161" cy="149" r="108" fill={body} />
        <circle cx="157" cy="146" r="90" fill={paper} />
        <path d="M84 79Q112 48 150 49" stroke={paper} strokeWidth="4.2" />
        {Array.from({ length: 12 }, (_, i) => (
          <path
            key={i}
            transform={"rotate(" + i * 30 + " 157 146)"}
            d={i % 3 ? "M157 65V72" : "M157 65V77"}
            strokeWidth={i % 3 ? 3 : 5}
          />
        ))}
        <path
          d={ring ? "M157 95V146L134 186" : "M157 95V146H117"}
          strokeWidth="6"
        />
        <circle cx="157" cy="146" r="6" fill={red} />
        {!tiny && (
          <g>
            {[122, 192].map((x) => (
              <g key={x}>
                <ellipse
                  cx={x}
                  cy="174"
                  rx="12"
                  ry="6"
                  fill="#ffab90"
                  stroke="none"
                />
                {awake && !blink ? (
                  <ellipse
                    cx={x}
                    cy="159"
                    rx={ring ? 5 : 7}
                    ry={ring ? 8 : 10}
                    fill={ink}
                  />
                ) : (
                  <path d={"M" + (x - 10) + " 157q10 12 20 0"} />
                )}
              </g>
            ))}
            {awake ? (
              ring ? (
                <path d="M155 170q8 13 17 0" fill={red} />
              ) : (
                <ellipse cx="157" cy="180" rx="8" ry="11" fill={ink} />
              )
            ) : (
              <path d="M151 178q7 -5 13 0" />
            )}
          </g>
        )}
      </g>
      {awake && (
        <g opacity={0.65 + 0.35 * Math.cos(f * 0.5)}>
          <path d="M29 122L7 115M36 102L21 92M285 104L304 90M291 123L313 119" />
        </g>
      )}
    </svg>
  );
}
