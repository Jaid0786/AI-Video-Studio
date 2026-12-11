import {
  AbsoluteFill,
  Audio,
  Composition,
  Easing,
  Img,
  Sequence,
  interpolate,
  random,
  spring,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";
import script from "./script.json";

type Props = {
  durations: number[]; // scene lengths in frames, matched to the voiceover
  voice: { src: string; from: number }[];
  captions: { text: string; from: number; to: number }[];
  music: string | null;
  logos: Record<string, string>;
};

const FPS = script.fps;
const FONT = "'Noto Sans', 'Noto Sans Devanagari', sans-serif";
const CYAN = "#35e0ff";
const VIOLET = "#a78bfa";
const AMBER = "#ffb547";

const DURATIONS = script.scenes.map((s) => Math.round(s.seconds * FPS));
const TOTAL = DURATIONS.reduce((a, b) => a + b, 0);

const getScenes = (durations: number[]) =>
  script.scenes.map((s, i) => ({
    ...s,
    from: durations.slice(0, i).reduce((a, b) => a + b, 0),
    length: durations[i],
  }));

// Estimated subtitle timing for Studio preview. The render workflow replaces it
// with the real word timings from the voiceover.
const DEFAULT_PROPS: Props = {
  durations: DURATIONS,
  voice: [],
  music: null,
  logos: {},
  captions: getScenes(DURATIONS).flatMap((s) =>
    s.captions.map((text, i) => ({
      text,
      from: s.from + Math.round((s.length / s.captions.length) * i),
      to: s.from + Math.round((s.length / s.captions.length) * (i + 1)),
    })),
  ),
};

const clamp = {
  extrapolateLeft: "clamp" as const,
  extrapolateRight: "clamp" as const,
};

const ramp = (frame: number, from: number, length = 18) =>
  interpolate(frame, [from, from + length], [0, 1], {
    ...clamp,
    easing: Easing.bezier(0.16, 1, 0.3, 1),
  });

const usePop = (delay: number) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  return spring({ frame: frame - delay, fps, config: { damping: 14 } });
};

const rise = (p: number, distance = 70): React.CSSProperties => ({
  opacity: Math.min(1, p),
  translate: `0px ${(1 - p) * distance}px`,
});

const Background: React.FC<{ durations: number[] }> = ({ durations }) => {
  const frame = useCurrentFrame();
  const accent = [CYAN, CYAN, VIOLET, AMBER, CYAN];
  const index = getScenes(durations).findIndex(
    (s) => frame < s.from + s.length,
  );
  const color = accent[Math.max(0, index)];
  return (
    <AbsoluteFill style={{ background: "#05060f", overflow: "hidden" }}>
      {[
        { c: color, x: -300, y: 100, s: 1000 },
        { c: "#5b3df5", x: 380, y: 1050, s: 1100 },
      ].map((o, i) => (
        <div
          key={i}
          style={{
            position: "absolute",
            left: o.x + Math.sin(frame / 55 + i * 3) * 110,
            top: o.y + Math.cos(frame / 70 + i) * 130,
            width: o.s,
            height: o.s,
            background: `radial-gradient(circle, ${o.c}55 0%, ${o.c}00 68%)`,
          }}
        />
      ))}
      <div
        style={{
          position: "absolute",
          left: -700,
          right: -700,
          bottom: -120,
          height: 900,
          backgroundImage:
            "linear-gradient(#7c8cff33 2px, transparent 2px), linear-gradient(90deg, #7c8cff33 2px, transparent 2px)",
          backgroundSize: "120px 120px",
          backgroundPosition: `0px ${(frame * 3) % 120}px`,
          transform: "perspective(700px) rotateX(62deg)",
          maskImage: "linear-gradient(transparent, black 70%)",
        }}
      />
      {new Array(46).fill(0).map((_, i) => {
        const speed = 0.6 + random(`s${i}`) * 1.8;
        const size = 3 + random(`r${i}`) * 5;
        return (
          <div
            key={i}
            style={{
              position: "absolute",
              left: random(`x${i}`) * 1080,
              top: (random(`y${i}`) * 1920 - frame * speed + 3840) % 1920,
              width: size,
              height: size,
              borderRadius: size,
              background: "#cfe8ff",
              opacity: 0.15 + random(`o${i}`) * 0.4,
            }}
          />
        );
      })}
    </AbsoluteFill>
  );
};

// Original generic icons (not the companies' trademarks).
const Icon: React.FC<{ id: string; size: number }> = ({ id, size }) => (
  <svg
    width={size}
    height={size}
    viewBox="0 0 100 100"
    fill="none"
    stroke="white"
    strokeWidth={7}
    strokeLinecap="round"
    strokeLinejoin="round"
  >
    {id === "perplexity" && (
      <>
        <circle cx="43" cy="43" r="26" />
        <path d="M63 63 L84 84" />
        <path d="M43 30 L47 39 L56 43 L47 47 L43 56 L39 47 L30 43 L39 39 Z" />
      </>
    )}
    {id === "notebook" && (
      <>
        <rect x="22" y="14" width="58" height="72" rx="10" />
        <path d="M36 14 V86 M48 34 H66 M48 50 H66 M48 66 H58" />
      </>
    )}
    {id === "canva" && (
      <>
        <rect x="14" y="14" width="46" height="46" rx="10" />
        <circle cx="64" cy="64" r="23" />
        <path d="M28 38 L36 46 L48 28" />
      </>
    )}
  </svg>
);

const Logo: React.FC<{
  id: string;
  color: string;
  size: number;
  logos: Record<string, string>;
}> = ({ id, color, size, logos }) => {
  const frame = useCurrentFrame();
  return (
    <div style={{ position: "relative", width: size, height: size }}>
      <div
        style={{
          position: "absolute",
          inset: -size * 0.16,
          borderRadius: "50%",
          border: `3px solid ${color}22`,
          borderTopColor: color,
          rotate: `${frame * 3}deg`,
        }}
      />
      <div
        style={{
          width: size,
          height: size,
          borderRadius: size * 0.28,
          background: logos[id]
            ? "white"
            : `linear-gradient(145deg, ${color}, #2a1f7a)`,
          boxShadow: `0 0 ${50 + Math.sin(frame / 10) * 18}px ${color}99`,
          display: "flex",
          alignItems: "center",
          justifyContent: "center",
        }}
      >
        {logos[id] ? (
          <Img
            src={staticFile(logos[id])}
            style={{ width: "70%", height: "70%", objectFit: "contain" }}
          />
        ) : (
          <Icon id={id} size={size * 0.62} />
        )}
      </div>
    </div>
  );
};

const glass: React.CSSProperties = {
  background: "linear-gradient(160deg, #ffffff1c, #ffffff08)",
  border: "2px solid #ffffff2b",
  borderRadius: 44,
  boxShadow: "0 40px 90px #000a",
};

const Hook: React.FC<{ logos: Record<string, string> }> = ({ logos }) => {
  const frame = useCurrentFrame();
  const big = usePop(0);
  const title = usePop(8);
  const sub = usePop(24);
  return (
    <AbsoluteFill style={{ alignItems: "center", paddingTop: 230 }}>
      <div
        style={{
          fontSize: 520,
          lineHeight: 1,
          fontWeight: 900,
          background: `linear-gradient(180deg, white 20%, ${CYAN} 60%, #7a4dff)`,
          backgroundClip: "text",
          color: "transparent",
          filter: `drop-shadow(0 0 60px ${CYAN}88)`,
          scale: String(0.7 + big * 0.3),
        }}
      >
        3
      </div>
      <div
        style={{
          fontSize: 132,
          fontWeight: 900,
          lineHeight: 1.08,
          textAlign: "center",
          ...rise(title),
        }}
      >
        FREE
        <br />
        AI TOOLS
      </div>
      <div
        style={{
          marginTop: 30,
          fontSize: 56,
          fontWeight: 700,
          color: CYAN,
          ...rise(sub),
        }}
      >
        जो सबको पता होने चाहिए
      </div>
      <div style={{ display: "flex", gap: 110, marginTop: 100 }}>
        {[
          ["perplexity", CYAN],
          ["notebook", VIOLET],
          ["canva", AMBER],
        ].map(([id, color], i) => (
          <div
            key={id}
            style={{
              scale: String(ramp(frame, 36 + i * 7)),
              translate: `0px ${Math.sin(frame / 12 + i * 2) * 12}px`,
            }}
          >
            <Logo id={id} color={color} size={170} logos={logos} />
          </div>
        ))}
      </div>
    </AbsoluteFill>
  );
};

const SearchUI: React.FC = () => {
  const frame = useCurrentFrame();
  const query = "आसमान नीला क्यों दिखता है?";
  const letters = Array.from(query);
  const typed = Math.floor(
    interpolate(frame, [24, 66], [0, letters.length], clamp),
  );
  return (
    <>
      <div
        style={{
          ...glass,
          borderRadius: 60,
          padding: "24px 40px",
          fontSize: 42,
          lineHeight: "70px",
          whiteSpace: "nowrap",
        }}
      >
        {letters.slice(0, typed).join("")}
        <span style={{ color: CYAN, opacity: frame % 20 < 10 ? 1 : 0 }}>|</span>
      </div>
      <div style={{ marginTop: 36, fontSize: 34, color: CYAN }}>Answer</div>
      {[100, 92, 96, 64].map((w, i) => (
        <div
          key={i}
          style={{
            marginTop: 22,
            height: 24,
            borderRadius: 12,
            width: `${w * ramp(frame, 74 + i * 9, 24)}%`,
            background: "linear-gradient(90deg, #ffffffaa, #ffffff33)",
          }}
        />
      ))}
      <div style={{ display: "flex", gap: 20, marginTop: 38 }}>
        {[1, 2, 3].map((n) => (
          <div
            key={n}
            style={{
              flex: 1,
              textAlign: "center",
              padding: "18px 0",
              borderRadius: 24,
              border: `2px solid ${CYAN}`,
              background: `${CYAN}1f`,
              fontSize: 34,
              fontWeight: 700,
              ...rise(ramp(frame, 112 + n * 10), 40),
            }}
          >
            Source {n}
          </div>
        ))}
      </div>
    </>
  );
};

const NotebookUI: React.FC = () => {
  const frame = useCurrentFrame();
  return (
    <>
      {["Chapter-1.pdf", "Class notes"].map((name, i) => (
        <div
          key={name}
          style={{
            ...glass,
            borderRadius: 30,
            padding: "20px 34px",
            marginBottom: 20,
            fontSize: 40,
            display: "flex",
            justifyContent: "space-between",
            ...rise(ramp(frame, 40 + i * 14), -60),
          }}
        >
          <span>{name}</span>
          <span style={{ color: VIOLET }}>
            {frame > 70 + i * 14 ? "✓ Added" : "…"}
          </span>
        </div>
      ))}
      <div style={{ marginTop: 18, fontSize: 34, color: VIOLET }}>Summary</div>
      {["मुख्य बातें", "आसान भाषा में समझ", "सवाल-जवाब"].map((t, i) => (
        <div
          key={t}
          style={{
            marginTop: 18,
            fontSize: 42,
            display: "flex",
            alignItems: "center",
            gap: 24,
            ...rise(ramp(frame, 112 + i * 14), 30),
          }}
        >
          <div
            style={{
              width: 18,
              height: 18,
              borderRadius: 9,
              background: VIOLET,
            }}
          />
          {t}
        </div>
      ))}
    </>
  );
};

const DesignUI: React.FC = () => {
  const frame = useCurrentFrame();
  return (
    <>
      <div
        style={{
          ...glass,
          borderRadius: 30,
          padding: "22px 34px",
          fontSize: 40,
          ...rise(ramp(frame, 28)),
        }}
      >
        ✦ “Tech fest का poster”
      </div>
      <div style={{ display: "flex", gap: 24, marginTop: 28 }}>
        {[
          ["#ff7a59", "#7a1fa2"],
          ["#17c3b2", "#1b3a8a"],
          ["#ffd166", "#ef476f"],
        ].map(([a, b], i) => {
          const p = ramp(frame, 66 + i * 16, 26);
          return (
            <div
              key={a}
              style={{
                flex: 1,
                height: 270,
                borderRadius: 28,
                background: `linear-gradient(160deg, ${a}, ${b})`,
                padding: 24,
                scale: String(0.8 + p * 0.2),
                opacity: p,
              }}
            >
              <div style={{ fontSize: 44, fontWeight: 900, lineHeight: 1.1 }}>
                TECH
                <br />
                FEST
              </div>
              <div
                style={{
                  marginTop: 28,
                  width: 100,
                  height: 100,
                  borderRadius: i === 1 ? 20 : 50,
                  border: "8px solid #ffffffcc",
                  rotate: `${frame + i * 30}deg`,
                }}
              />
            </div>
          );
        })}
      </div>
      <div
        style={{
          marginTop: 28,
          textAlign: "center",
          padding: "14px 0",
          borderRadius: 30,
          background: AMBER,
          color: "#1a1030",
          fontSize: 42,
          fontWeight: 800,
          ...rise(ramp(frame, 128)),
        }}
      >
        Design चुनिए और edit कीजिए
      </div>
    </>
  );
};

const TOOLS = {
  perplexity: {
    n: 1,
    name: "Perplexity",
    tag: "Sources के साथ AI search",
    color: CYAN,
    UI: SearchUI,
  },
  notebook: {
    n: 2,
    name: "Gemini Notebook",
    tag: "पहले NotebookLM",
    color: VIOLET,
    UI: NotebookUI,
  },
  canva: {
    n: 3,
    name: "Canva",
    tag: "AI से design",
    color: AMBER,
    UI: DesignUI,
  },
};

const Tool: React.FC<{
  id: keyof typeof TOOLS;
  logos: Record<string, string>;
}> = ({ id, logos }) => {
  const tool = TOOLS[id];
  const logo = usePop(2);
  const name = usePop(9);
  const card = usePop(16);
  return (
    <AbsoluteFill style={{ alignItems: "center" }}>
      <div
        style={{
          position: "absolute",
          top: 190,
          fontSize: 40,
          fontWeight: 800,
          letterSpacing: 10,
          color: tool.color,
        }}
      >
        TOOL {tool.n} / 3
      </div>
      <div
        style={{
          position: "absolute",
          top: 295,
          scale: String(logo),
        }}
      >
        <Logo id={id} color={tool.color} size={210} logos={logos} />
      </div>
      <div
        style={{
          position: "absolute",
          top: 555,
          textAlign: "center",
          ...rise(name),
        }}
      >
        <div style={{ fontSize: 94, fontWeight: 900, lineHeight: 1.2 }}>
          {tool.name}
        </div>
        <div style={{ fontSize: 44, color: "#c7ccf0" }}>{tool.tag}</div>
      </div>
      <div
        style={{
          ...glass,
          position: "absolute",
          top: 790,
          left: 80,
          right: 80,
          height: 630,
          padding: 44,
          overflow: "hidden",
          ...rise(card, 160),
        }}
      >
        <tool.UI />
      </div>
    </AbsoluteFill>
  );
};

const Cta: React.FC<{ logos: Record<string, string> }> = ({ logos }) => {
  const frame = useCurrentFrame();
  const head = usePop(0);
  const button = usePop(34);
  return (
    <AbsoluteFill style={{ alignItems: "center", paddingTop: 240 }}>
      <div
        style={{
          fontSize: 104,
          fontWeight: 900,
          textAlign: "center",
          lineHeight: 1.25,
          ...rise(head),
        }}
      >
        आज कौन सा
        <br />
        <span style={{ color: CYAN }}>try करेंगे?</span>
      </div>
      <div style={{ width: 800, marginTop: 60 }}>
        {(Object.keys(TOOLS) as (keyof typeof TOOLS)[]).map((id, i) => (
          <div
            key={id}
            style={{
              ...glass,
              display: "flex",
              alignItems: "center",
              gap: 50,
              padding: "30px 50px",
              marginBottom: 30,
              fontSize: 54,
              fontWeight: 800,
              ...rise(ramp(frame, 10 + i * 7)),
            }}
          >
            <Logo id={id} color={TOOLS[id].color} size={96} logos={logos} />
            {TOOLS[id].name}
          </div>
        ))}
      </div>
      <div
        style={{
          marginTop: 20,
          padding: "28px 80px",
          borderRadius: 80,
          background: `linear-gradient(90deg, ${CYAN}, ${VIOLET})`,
          color: "#080a1c",
          fontSize: 54,
          fontWeight: 900,
          scale: String(button * (1 + Math.sin(frame / 7) * 0.025)),
        }}
      >
        Save + Follow करें
      </div>
    </AbsoluteFill>
  );
};

const SceneShell: React.FC<{
  length: number;
  first: boolean;
  last: boolean;
  children: React.ReactNode;
}> = ({ length, first, last, children }) => {
  const frame = useCurrentFrame();
  const enter = first ? 1 : ramp(frame, 0, 14);
  const exit = last
    ? 0
    : interpolate(frame, [length - 9, length], [0, 1], {
        ...clamp,
        easing: Easing.in(Easing.cubic),
      });
  return (
    <AbsoluteFill
      style={{
        opacity: enter * (1 - exit),
        scale: String(1.08 - 0.08 * enter - 0.06 * exit),
        filter: `blur(${(1 - enter) * 14 + exit * 14}px)`,
      }}
    >
      {children}
    </AbsoluteFill>
  );
};

const Overlay: React.FC<{
  captions: Props["captions"];
  durations: number[];
}> = ({ captions, durations }) => {
  const frame = useCurrentFrame();
  const caption = captions.find((c) => frame >= c.from && frame < c.to);
  const p = caption ? ramp(frame, caption.from, 7) : 0;
  return (
    <AbsoluteFill>
      <div
        style={{
          position: "absolute",
          top: 90,
          left: 80,
          width: 920 * (frame / TOTAL),
          height: 8,
          borderRadius: 4,
          background: `linear-gradient(90deg, ${CYAN}, ${VIOLET})`,
        }}
      />
      {getScenes(durations)
        .slice(1)
        .map((s) => (
          <div
            key={s.id}
            style={{
              position: "absolute",
              top: -200,
              bottom: -200,
              width: 260,
              rotate: "14deg",
              left: interpolate(
                frame,
                [s.from - 10, s.from + 10],
                [-600, 1500],
                clamp,
              ),
              background:
                "linear-gradient(90deg, transparent, #bff3ff55, transparent)",
            }}
          />
        ))}
      {caption && (
        <div
          style={{
            position: "absolute",
            top: 1440,
            left: 70,
            right: 70,
            display: "flex",
            justifyContent: "center",
          }}
        >
          <div
            style={{
              background: "#05060fd9",
              border: "2px solid #ffffff26",
              borderRadius: 28,
              padding: "14px 36px",
              fontSize: 52,
              fontWeight: 700,
              lineHeight: 1.5,
              textAlign: "center",
              ...rise(p, 24),
            }}
          >
            {caption.text}
          </div>
        </div>
      )}
      <div
        style={{
          position: "absolute",
          top: 1660,
          width: "100%",
          textAlign: "center",
          fontSize: 28,
          color: "#9aa0c8",
        }}
      >
        Free plans में usage limits हैं · UI सिर्फ़ illustration है
      </div>
    </AbsoluteFill>
  );
};

const Reel: React.FC<Props> = ({
  durations,
  voice,
  captions,
  music,
  logos,
}) => (
  <AbsoluteFill style={{ fontFamily: FONT, color: "white" }}>
    <Background durations={durations} />
    {getScenes(durations).map((s, i, all) => (
      <Sequence key={s.id} from={s.from} durationInFrames={s.length}>
        <SceneShell
          length={s.length}
          first={i === 0}
          last={i === all.length - 1}
        >
          {s.id === "hook" && <Hook logos={logos} />}
          {s.id === "cta" && <Cta logos={logos} />}
          {s.id in TOOLS && (
            <Tool id={s.id as keyof typeof TOOLS} logos={logos} />
          )}
        </SceneShell>
      </Sequence>
    ))}
    <Overlay captions={captions} durations={durations} />
    {music && (
      <Audio
        src={staticFile(music)}
        volume={(f) =>
          interpolate(f, [0, 15, TOTAL - 30, TOTAL], [0, 0.55, 0.55, 0], clamp)
        }
      />
    )}
    {voice.map((v) => (
      <Sequence key={v.src} from={v.from}>
        <Audio src={staticFile(v.src)} />
      </Sequence>
    ))}
  </AbsoluteFill>
);

export const ReelRoot: React.FC = () => (
  <Composition
    id="AIToolsReel"
    component={Reel}
    durationInFrames={TOTAL}
    fps={FPS}
    width={1080}
    height={1920}
    defaultProps={DEFAULT_PROPS}
  />
);
