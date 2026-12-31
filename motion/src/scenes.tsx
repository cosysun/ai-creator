import React from "react";
import type { Scene } from "./types";
import {
  ink,
  paper,
  mint,
  red,
  blue,
  yellow,
  pen,
  ease,
  pop,
  box,
  row,
  center,
  card,
  bold,
  num,
  appear,
  Star,
  Tick,
  Robot,
  Window,
  Pointer,
  Clock,
} from "./art";
type Props = { s: Scene; f: number; beat: (index: number) => number };
function Alarm({ s, f, beat }: Props) {
  const ring = s.mood === "ring",
    shock = ring ? f : beat(1) - 16;
  const c = ring ? mint : red;
  return (
    <>
      <Star x={78} y={110} w={43} f={f} />
      <Star x={405} y={182} w={32} f={f + 12} fill={blue} />
      <div
        style={{
          ...box(108, 4, 324, 294),
          transform:
            "scale(" + (1 + 0.11 * Math.sin(ease(shock, 12) * Math.PI)) + ")",
        }}
      >
        <Clock f={f} shock={shock} ring={ring} />
      </div>
      {shock < 0 && (
        <div
          style={{
            ...box(425, 2),
            fontSize: 36,
            ...bold,
            transform:
              "translateY(" + Math.sin(f * 0.18) * 7 + "px) rotate(12deg)",
          }}
        >
          Z<span style={{ fontSize: 24 }}>z</span>
        </div>
      )}
      <div
        style={{
          ...box(108, 274, 324, 111),
          ...card(paper, 19),
          ...center,
          ...num,
          fontSize: 90,
          transform: "rotate(-2deg)",
        }}
      >
        {s.time}
      </div>
      <div
        style={{
          ...box(288, 383, 199, 55),
          ...card(c, 9),
          ...center,
          ...bold,
          fontSize: 27,
          ...appear(ring ? f - 40 : shock, 7),
        }}
      >
        {s.tag}
      </div>
      {shock >= 0 && (
        <div
          style={{
            ...box(401, -23),
            ...appear(shock, 12),
            fontSize: 58,
            ...bold,
            color: ink,
          }}
        >
          {ring ? "♪" : "?!"}
        </div>
      )}
    </>
  );
}
function Chat({ s, f, beat }: Props) {
  const a = beat(1),
    b = beat(2),
    user = s.user || "",
    reply = s.reply || "";
  return (
    <>
      <Window
        title="AI 助手"
        style={{ ...box(41, 17, 458, 364), transform: "rotate(-1deg)" }}
      >
        <div
          style={{
            ...box(25, 67, 409),
            ...center,
            fontSize: 20,
            color: "#706758",
          }}
        >
          {s.label}
        </div>
        <div
          style={{
            ...box(112, 105, 310, 66),
            ...card(blue, 17),
            ...center,
            fontSize: 29,
            ...bold,
            ...appear(a),
          }}
        >
          {user.slice(0, Math.ceil(user.length * ease(a, 23)))}
          {a < 24 ? "|" : ""}
        </div>
        <div style={{ ...box(22, 191), ...row, gap: 11 }}>
          <Robot f={f} />
          <div
            style={{
              ...card(mint, 15),
              ...center,
              width: b < 0 ? 96 : 322,
              height: 64,
              fontSize: 29,
              ...bold,
              ...appear(f - 6),
            }}
          >
            {b < 0
              ? [0, 1, 2].map((i) => (
                  <span
                    key={i}
                    style={{
                      margin: 4,
                      background: ink,
                      width: 9,
                      height: 9,
                      borderRadius: 12,
                      transform:
                        "translateY(" + 4 * Math.sin(f * 0.25 - i) + "px)",
                    }}
                  />
                ))
              : reply.slice(0, Math.ceil(reply.length * ease(b, 20)))}
          </div>
        </div>
        <div
          style={{
            ...box(20, 289, 409, 49),
            ...row,
            paddingLeft: 16,
            border: "2px solid",
            borderRadius: 26,
            fontSize: 22,
            color: "#7d7769",
          }}
        >
          输入消息
          <div
            style={{
              ...box(366, 4, 37, 37),
              ...center,
              borderRadius: 30,
              background: ink,
              color: paper,
              fontSize: 26,
            }}
          >
            ↑
          </div>
        </div>
      </Window>
      <Star x={24} y={-3} f={f} w={41} />
      <div
        style={{
          ...box(293, 369, 183, 60),
          ...appear(b - 23, -8),
          ...center,
          ...bold,
          fontSize: 34,
          color: "#b5361c",
          background: "#fff1d8",
          border: "4px double",
          borderRadius: 11,
        }}
      >
        {s.tag}
      </div>
      {a < 0 && (
        <div
          style={{
            ...box(122, 111, 296, 81),
            ...center,
            ...card(yellow),
            ...bold,
            fontSize: 38,
            ...appear(f, -5),
          }}
        >
          ◀◀　{s.label.split(" ")[0]}
        </div>
      )}
    </>
  );
}
function Empty({ s, f, beat }: Props) {
  const a = beat(1),
    b = beat(2),
    c = beat(3);
  return (
    <>
      <Window
        title="时钟　/　闹钟"
        style={{ ...box(45, 5, 450, 300), transform: "rotate(.9deg)" }}
      >
        <div style={{ ...box(160, 70, 123, 115), opacity: 0.72 }}>
          <Clock f={f} shock={-1} tiny />
        </div>
        <div
          style={{
            ...box(34, 185, 380, 54),
            ...center,
            fontSize: 37,
            ...bold,
            ...appear(a),
          }}
        >
          {s.tag}
        </div>
        <div
          style={{
            ...box(190, 239, 61, 42),
            ...center,
            ...card(yellow, 22),
            fontSize: 36,
          }}
        >
          +
        </div>
        <svg style={box(94, 168, 264, 93)} viewBox="0 0 264 93">
          <path
            {...pen}
            stroke={red}
            strokeWidth={4}
            d="M228 18C135 -6 23 11 12 48S210 100 247 52Q266 19 188 12"
            strokeDasharray={610}
            strokeDashoffset={610 * (1 - ease(a - 5, 15))}
          />
        </svg>
      </Window>
      <div
        style={{
          ...box(63, 322, 415, 91),
          ...row,
          gap: 18,
          ...appear(b, -2),
          opacity: ease(b, 4) * (1 - ease(c + 3, 5)),
        }}
      >
        <Robot f={f} size={64} />
        <svg width="91" height="67" {...pen}>
          <path d="M1 35H21V26H32V45H21V35M32 30H39M32 40H39M91 35H76V25H64V46H76V35" />
          <path stroke={red} strokeWidth="5" d="M39 10L61 58M61 10L39 58" />
        </svg>
        <div style={{ ...bold, fontSize: 27 }}>{s.note}</div>
      </div>
      <div
        style={{
          ...box(81, 325, 378, 76),
          ...card("#ffbeab", 14),
          ...center,
          ...bold,
          fontSize: 31,
          ...appear(c, 3),
        }}
      >
        一句回复 ≠ 一个闹钟
      </div>
    </>
  );
}
function Tool({ s, f, beat }: Props) {
  const a = beat(1),
    b = beat(2),
    c = beat(3);
  const u = ease(b, 26);
  const v = u * u * (3 - 2 * u);
  return (
    <>
      <Window
        title="模型的请求"
        style={{ ...box(49, 0, 440, 162), transform: "rotate(-1.1deg)" }}
      >
        <div style={{ ...box(18, 68), ...row, gap: 18 }}>
          <Robot f={f} size={66} />
          <div style={{ fontSize: 30, ...bold }}>
            {a < 0 ? "明早七点叫我起床" : s.request}
            <div style={{ fontSize: 22, color: "#695743", ...appear(a) }}>
              {s.when}　<span style={num}>{s.time}</span>
            </div>
          </div>
        </div>
      </Window>
      <svg width={496} height={125} style={box(15, 158)} {...pen}>
        <path
          d="M122 16Q99 54 125 105M106 88L125 106 133 82"
          strokeDasharray="6 7"
          strokeWidth="4"
          opacity=".55"
        />
      </svg>
      <div
        style={{
          ...box(180, 190, 243, 59),
          ...center,
          ...card(yellow, 12),
          ...bold,
          fontSize: 30,
          ...appear(b, -2),
        }}
      >
        调用时钟工具
      </div>
      <div
        style={{
          ...box(48, 279, 443, 120),
          ...card(c >= 0 ? "#ceefdb" : paper),
          ...row,
          padding: "10px 15px",
          gap: 15,
          transform: "rotate(.8deg)",
        }}
      >
        <div style={{ width: 80, height: 80 }}>
          <Clock f={f} shock={c} tiny ring={c >= 0} />
        </div>
        <div style={{ ...bold, fontSize: 30 }}>
          {s.app}
          <div style={{ fontSize: 22, color: "#635c4c" }}>
            {c < 0 ? "等待请求…" : s.time + "　" + s.result}
          </div>
        </div>
        <div style={{ ...box(326, 20), ...appear(c) }}>
          <Tick f={c} x={0} y={0} size={76} />
        </div>
      </div>
      <div
        style={{
          ...box(91 + 10 * v, 104 + 206 * v, 100, 52),
          ...center,
          ...card(blue, 7),
          fontSize: 27,
          ...num,
          opacity: ease(b, 4) * (1 - ease(b - 24, 6)),
          transform: "rotate(" + (-9 + v * 14) + "deg)",
        }}
      >
        {s.time}
      </div>
      {c > 0 && <Star x={425} y={257} w={48} f={c} />}
    </>
  );
}
function Check({ s, f, beat }: Props) {
  const a = beat(1),
    b = beat(2);
  const p = ease(a, 18),
    u = ease(b + 13, 12);
  return (
    <>
      <Window
        title="时钟　/　闹钟"
        style={{ ...box(43, 14, 452, 213), transform: "rotate(-1deg)" }}
      >
        <div style={{ ...box(24, 62), fontSize: 76, ...num }}>{s.time}</div>
        <div style={{ ...box(31, 166), fontSize: 25 }}>{s.day}</div>
        <div
          style={{
            ...box(315, 101, 99, 55),
            ...card(mint, 35),
            boxShadow: "none",
          }}
        >
          <div
            style={{
              ...box(46, 3, 43, 43),
              borderRadius: 50,
              border: "2.5px solid",
              background: paper,
            }}
          />
        </div>
        <svg style={box(3, 49, 432, 133)} {...pen}>
          <path
            stroke={red}
            strokeWidth="4"
            d="M221 28C155 3 7 16 6 71S215 112 237 69Q251 29 174 19"
            strokeDasharray="595"
            strokeDashoffset={595 * (1 - p)}
          />
          <path
            stroke="#258963"
            strokeWidth={4}
            d="M398 33C330 3 268 76 307 103S441 111 425 63Q416 34 380 30"
            strokeDasharray="446"
            strokeDashoffset={446 * (1 - ease(b, 13))}
          />
        </svg>
      </Window>
      <div
        style={{
          ...box(97, 255, 344, 155),
          ...card("#ffe499", 6),
          transform: "rotate(2.3deg)",
          padding: "15px 0",
        }}
      >
        <div
          style={{
            ...box(120, -13, 92, 26),
            background: "#a4d8e8d9",
            transform: "rotate(-5deg)",
          }}
        />
        {s.checks?.map((text, i) => (
          <div
            key={text}
            style={{
              position: "relative",
              height: 62,
              ...row,
              ...bold,
              paddingLeft: 88,
              fontSize: 33,
            }}
          >
            <Tick x={27} y={9} size={45} f={i ? b : a} />
            {text}
          </div>
        ))}
      </div>
      <div style={{ opacity: ease(a + 12, 9) * (1 - ease(b - 21)) }}>
        <Pointer
          x={195 + 211 * u}
          y={164 - 4 * u + 8 * Math.sin(u * Math.PI)}
          tap={b}
        />
      </div>
      <Star x={422} y={360} f={f} w={44} fill={red} />
    </>
  );
}
export const views: Record<string, React.FC<Props>> = {
  checklist: List,
  cards: Cards,
  clock: Alarm,
  chat: Chat,
  empty: Empty,
  tool: Tool,
  check: Check,
};

// General purpose view. Each line turns its corresponding checkbox on.
function List({ s, f, beat }: Props) {
  return (
    <>
      <Window
        title={s.tag || "待办清单"}
        style={{ ...box(40, 27, 460, 360), transform: "rotate(-1deg)" }}
      >
        {s.lines.map((line, i) => (
          <div
            key={line.at}
            style={{
              ...box(24, 70 + 68 * i, 397, 60),
              ...row,
              paddingLeft: 64,
              ...bold,
              fontSize: Math.min(30, 324 / (s.checks?.[i] || line.text).length),
            }}
          >
            <Tick f={beat(i) - 6} size={42} x={0} y={10} />
            {s.checks?.[i] || line.text}
          </div>
        ))}
      </Window>
      <Star x={428} y={342} w={56} fill={yellow} f={f} />
    </>
  );
}

// The fallback board follows speech beats, with no episode-specific assets.
function Cards({ s, f, beat }: Props) {
  const step = s.lines.length === 4 ? 98 : 116;
  return (
    <>
      {s.lines.map((line, i) => {
        const label = s.checks?.[i] ?? line.text;
        const active =
          beat(i) >= 0 && (i === s.lines.length - 1 || beat(i + 1) < 0);
        return (
          <div
            key={line.at}
            style={{
              ...box(
                50,
                (420 - step * s.lines.length) / 2 + i * step,
                436,
                step - 16,
              ),
              ...row,
              ...card(active ? [yellow, blue, mint, "#ffbeab"][i] : paper),
              ...appear(beat(i) + 3, i % 2 ? 1.6 : -1.6),
              padding: "0 18px",
              gap: 17,
            }}
          >
            <span style={{ ...num, fontSize: 27 }}>0{i + 1}</span>
            <div
              style={{
                whiteSpace: "normal",
                overflowWrap: "anywhere",
                lineHeight: 1.2,
                fontSize: label.length > 24 ? 19 : label.length > 12 ? 24 : 29,
                ...bold,
              }}
            >
              {label}
            </div>
          </div>
        );
      })}
      <Star x={427} y={-4} w={44} f={f} />
    </>
  );
}
