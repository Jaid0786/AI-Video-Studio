import {
  AbsoluteFill,
  Audio,
  Composition,
  Sequence,
  interpolate,
  spring,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";
import script from "./script.json";

type Demo = { question: string; answer: string; source: string };
type Scene = {
  id: string;
  kind: "title" | "note" | "tool";
  seconds: number;
  title?: string;
  subtitle?: string;
  points?: string[];
  number?: number;
  name?: string;
  accent?: string;
  tagline?: string;
  steps?: string[];
  demo?: Demo;
  captions: string[];
};
type Props = {
  durations: number[];
  voice: { src: string; from: number }[];
  captions: { text: string; from: number; to: number }[];
  music: string | null;
};

const FPS = script.fps;
const FONT = "'Noto Sans', 'Noto Sans Devanagari', sans-serif";
const SCENES = script.scenes as Scene[];
const BG = "#07090f";
const TEXT = "#f4f7fb";
const MUTED = "#9aa7bd";
const CARD = "rgba(255,255,255,0.06)";
const BORDER = "rgba(255,255,255,0.12)";

const clamp = {
  extrapolateLeft: "clamp" as const,
  extrapolateRight: "clamp" as const,
};

const DEFAULT_DURATIONS = SCENES.map((s) => Math.round(s.seconds * FPS));
const TOTAL_FRAMES = DEFAULT_DURATIONS.reduce((a, b) => a + b, 0);

// Estimated subtitle timing for Studio preview. The render workflow replaces it
// with real word timings from the voiceover.
let cursor = 0;
const DEFAULT_CAPTIONS = SCENES.flatMap((s, i) => {
  const start = cursor;
  const len = DEFAULT_DURATIONS[i];
  cursor += len;
  return s.captions.map((text, j) => ({
    text,
    from: start + Math.round((len * j) / s.captions.length),
    to: start + Math.round((len * (j + 1)) / s.captions.length),
  }));
});

const DEFAULT_PROPS: Props = {
  durations: DEFAULT_DURATIONS,
  voice: [],
  captions: DEFAULT_CAPTIONS,
  music: null,
};

const fade = (local: number, length: number) =>
  interpolate(local, [0, 12, length - 12, length], [0, 1, 1, 0], clamp);

const Background: React.FC = () => {
  const frame = useCurrentFrame();
  const drift = Math.sin(frame / 90) * 60;
  const drift2 = Math.cos(frame / 120) * 80;
  return (
    <AbsoluteFill style={{ background: BG, overflow: "hidden" }}>
      <AbsoluteFill
        style={{
          backgroundImage:
            "linear-gradient(rgba(53,224,255,0.06) 1px, transparent 1px), linear-gradient(90deg, rgba(53,224,255,0.06) 1px, transparent 1px)",
          backgroundSize: "80px 80px",
          transform: `perspective(900px) rotateX(48deg) scale(1.8) translateY(${(frame * 0.4) % 80}px)`,
          transformOrigin: "50% 80%",
        }}
      />
      <div
        style={{
          position: "absolute",
          width: 900,
          height: 900,
          left: -200 + drift,
          top: -300 + drift2,
          borderRadius: "50%",
          background:
            "radial-gradient(circle, rgba(53,224,255,0.25), transparent 70%)",
          filter: "blur(40px)",
        }}
      />
      <div
        style={{
          position: "absolute",
          width: 800,
          height: 800,
          right: -250 - drift,
          bottom: -300 - drift2,
          borderRadius: "50%",
          background:
            "radial-gradient(circle, rgba(167,139,250,0.22), transparent 70%)",
          filter: "blur(40px)",
        }}
      />
    </AbsoluteFill>
  );
};

const BrandOverlay: React.FC = () => {
  return <AbsoluteFill style={{pointerEvents:"none"}}>
    <div style={{position:"absolute",right:70,top:32,display:"flex",alignItems:"center",gap:18,color:"#dceaff",fontSize:22,letterSpacing:3}}>
      <div style={{border:"2px solid #35e0ff",borderRadius:12,padding:"8px 12px",fontWeight:900,boxShadow:"0 0 24px #35e0ff55"}}>KV</div>KATARIA VERSE
    </div>
  </AbsoluteFill>;
};

const TitleScene: React.FC<{ scene: Scene; local: number }> = ({
  scene,
  local,
}) => {
  const { fps } = useVideoConfig();
  const s = spring({ frame: local - 4, fps, config: { damping: 14, stiffness: 120 } });
  const sub = interpolate(local, [30, 50], [0, 1], clamp);
  return (
    <AbsoluteFill
      style={{
        justifyContent: "center",
        alignItems: "center",
        textAlign: "center",
        padding: "80px 120px 200px",
      }}
    >
      <div
        style={{ fontSize: 40, color: "#35e0ff", letterSpacing: 6, opacity: s }}
      >
        KATARIA VERSE · AI TOOLS
      </div>
      <div
        style={{
          fontSize: 132,
          fontWeight: 800,
          color: TEXT,
          lineHeight: 1.1,
          marginTop: 20,
          opacity: s,
          transform: `scale(${0.9 + 0.1 * s})`,
        }}
      >
        {scene.title}
      </div>
      <div style={{ fontSize: 52, color: MUTED, marginTop: 30, opacity: sub }}>
        {scene.subtitle}
      </div>
    </AbsoluteFill>
  );
};

const NoteScene: React.FC<{ scene: Scene; local: number }> = ({
  scene,
  local,
}) => {
  const { fps } = useVideoConfig();
  const head = spring({ frame: local, fps, config: { damping: 18 } });
  return (
    <AbsoluteFill
      style={{ justifyContent: "center", alignItems: "center", padding: "80px 140px 200px" }}
    >
      <div
        style={{
          fontSize: 80,
          fontWeight: 700,
          color: TEXT,
          marginBottom: 60,
          opacity: head,
          transform: `translateY(${(1 - head) * 30}px)`,
        }}
      >
        {scene.title}
      </div>
      <div style={{ display: "flex", flexDirection: "column", gap: 28, width: 1300 }}>
        {(scene.points ?? []).map((p, i) => {
          const t = spring({
            frame: local - 20 - i * 14,
            fps,
            config: { damping: 16 },
          });
          return (
            <div
              key={p}
              style={{
                opacity: t,
                transform: `translateX(${(1 - t) * -80}px)`,
                background: CARD,
                border: `1px solid ${BORDER}`,
                borderRadius: 24,
                padding: "28px 40px",
                fontSize: 46,
                color: TEXT,
                display: "flex",
                alignItems: "center",
                gap: 28,
              }}
            >
              <div
                style={{
                  width: 16,
                  height: 16,
                  borderRadius: 8,
                  background: "#35e0ff",
                  boxShadow: "0 0 20px #35e0ff",
                }}
              />
              {p}
            </div>
          );
        })}
      </div>
    </AbsoluteFill>
  );
};

const ToolScene: React.FC<{ scene: Scene; local: number; length: number }> = ({
  scene,
  local,
  length,
}) => {
  const { fps } = useVideoConfig();
  const accent = scene.accent ?? "#35e0ff";
  const head = spring({ frame: local, fps, config: { damping: 18 } });
  const steps = scene.steps ?? [];
  const colors = ["#35e0ff", "#60a5fa", "#a78bfa", "#f472b6"];
  const icons = ["◎", "↑", "?", "↗"];
  const demo = scene.demo;
  const qLen = demo ? demo.question.length : 0;
  const demoAt = Math.min(45, Math.round(length * 0.1));
  const typeEnd = demoAt + 20 + qLen * 1.1;
  const typed = demo
    ? Math.floor(interpolate(local, [demoAt + 20, typeEnd], [0, qLen], clamp))
    : 0;
  const panel = spring({
    frame: local - demoAt,
    fps,
    config: { damping: 20 },
  });
  const answerOpacity = interpolate(local, [typeEnd, typeEnd + 25], [0, 1], clamp);
  const cursorOn = Math.floor(local / 15) % 2 === 0;
  const activeStep = Math.floor(local / Math.round(fps * 2.5)) % Math.max(1, steps.length);

  return (
    <AbsoluteFill style={{ padding: "105px 90px 180px 90px" }}>
      <div
        style={{
          display: "flex",
          alignItems: "center",
          gap: 36,
          opacity: head,
          transform: `translateY(${(1 - head) * -30}px)`,
        }}
      >
        <div
          style={{
            width: 120,
            height: 120,
            borderRadius: 30,
            background: `linear-gradient(135deg, ${accent}, #8b5cf6)`,
            boxShadow: `0 0 38px ${accent}66`,
            color: BG,
            fontSize: 78,
            fontWeight: 800,
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
          }}
        >
          {scene.number}
        </div>
        <div>
          <div style={{ fontSize: 72, fontWeight: 800, color: TEXT }}>
            {scene.name}
          </div>
          <div style={{ fontSize: 42, color: accent, marginTop: 6 }}>
            {scene.tagline}
          </div>
        </div>
      </div>

      <div style={{ display: "flex", flexDirection: (scene.number ?? 1) % 2 === 0 ? "row-reverse" : "row", gap: 42, marginTop: 36, height: 580 }}>
        <div style={{ flex: 1, display: "flex", flexDirection: "column", gap: 14, justifyContent: "center", position: "relative", paddingLeft: 24 }}>
          <div style={{position:"absolute",left:4,top:50,width:4,height: interpolate(local,[12,100],[0,470],clamp),background:"linear-gradient(#35e0ff,#a78bfa,#f472b6)",borderRadius:4}} />
          {steps.map((st, i) => {
            const t = spring({
              frame: local - 12 - i * 18,
              fps,
              config: { damping: 18 },
            });
            return (
              <div
                key={st}
                style={{
                  opacity: t,
                  transform: `translateX(${(1 - t) * -60}px)`,
                  background: `linear-gradient(110deg, ${colors[i % 4]}20, rgba(15,20,40,0.88))`,
                  border: `1px solid ${colors[i % 4]}${activeStep === i ? "ff" : "55"}`,
                  boxShadow: activeStep === i ? `0 0 28px ${colors[i % 4]}55` : `0 8px 28px #0006`,
                  borderRadius: 22,
                  padding: "15px 22px",
                  display: "flex",
                  gap: 24,
                  alignItems: "center",
                  fontSize: 32,
                  color: TEXT,
                }}
              >
                <div
                  style={{
                    minWidth: 56,
                    height: 56,
                    borderRadius: 28,
                    background: `linear-gradient(135deg, ${colors[i % 4]}, #29304d)`,
                    color: TEXT,
                    display: "flex",
                    alignItems: "center",
                    justifyContent: "center",
                    fontWeight: 800,
                    fontSize: 30,
                  }}
                >
                  {icons[i % 4]}
                </div>
                <div>{st}</div>
              </div>
            );
          })}
        </div>

        {demo && (
          <div
            style={{
              width: 830,
              boxSizing: "border-box",
              opacity: panel,
              transform: `perspective(1600px) rotateY(${(1-panel)*-12+Math.sin(local/180)*1.5}deg) scale(${0.95 + 0.05 * panel})`,
              background: "rgba(10,14,24,0.9)",
              border: `1px solid ${accent}55`,
              borderRadius: 28,
              padding: 28,
              boxShadow: `0 0 60px ${accent}33`,
              display: "flex",
              flexDirection: "column",
              gap: scene.id === "blender" ? 12 : 26,
            }}
          >
            <div style={{ fontSize: 26, color: MUTED, letterSpacing: 2 }}>
              ●  ●  ●     {scene.name} · DEMO
            </div>
            {scene.id === "blender" && <div style={{height:285,position:"relative",overflow:"hidden",borderRadius:18,background:"radial-gradient(ellipse at 50% 40%,#233b60,#101827 75%)",perspective:700}}>
              <div style={{position:"absolute",bottom:20,left:"15%",width:"70%",height:90,transform:"rotateX(65deg)",backgroundImage:"linear-gradient(#35e0ff33 1px,transparent 1px),linear-gradient(90deg,#35e0ff33 1px,transparent 1px)",backgroundSize:"28px 28px"}}/>
              <div style={{position:"absolute",left:"50%",top:15,width:150,height:245,transformStyle:"preserve-3d",transform:`translateX(-50%) rotateY(${Math.sin(local/45)*28}deg)`}}>
                <div style={{position:"absolute",left:40,top:0,width:70,height:70,borderRadius:"50%",background:"radial-gradient(circle at 30% 25%,#fff0c7,#d69a66 55%,#70452f)",boxShadow:"0 8px 15px #0007"}}><div style={{position:"absolute",top:29,left:18,width:8,height:10,borderRadius:8,background:"#152033",boxShadow:"25px 0 #152033"}}/></div>
                <div style={{position:"absolute",left:31,top:72,width:88,height:92,borderRadius:24,background:"linear-gradient(110deg,#7eeaff,#1684bd 55%,#123b68)"}}/>
                {[0,1].map(i=><div key={i} style={{position:"absolute",left:i?112:12,top:77,width:25,height:85,borderRadius:18,transformOrigin:"50% 12px",transform:`rotate(${i? -65-55*Math.sin(local/12):12}deg)`,background:"linear-gradient(90deg,#7eeaff,#17649c)"}}><div style={{position:"absolute",bottom:-9,width:25,height:25,borderRadius:"50%",background:"radial-gradient(circle at 30% 25%,#ffe6bd,#bd8053)"}}/></div>)}
                {[0,1].map(i=><div key={i} style={{position:"absolute",left:36+i*44,top:158,width:34,height:75,borderRadius:13,background:"linear-gradient(90deg,#566b92,#18253f)"}}/>)}
              </div>
              <div style={{position:"absolute",left:14,top:12,color:"#a5f3fc",fontSize:19}}>POSE MODE · illustrative demo</div>
              <div style={{position:"absolute",bottom:8,left:16,right:16,height:8,background:"#34445b",borderRadius:8}}><div style={{width:`${(local%48)/48*100}%`,height:8,background:"#35e0ff",borderRadius:8}}/></div>
            </div>}
            <div
              style={{
                fontSize: 32,
                color: TEXT,
                background: CARD,
                borderRadius: 18,
                padding: scene.id === "blender" ? "8px 16px" : "22px 26px",
                minHeight: scene.id === "blender" ? 35 : 90,
              }}
            >
              {demo.question.slice(0, typed)}
              <span style={{ color: accent, opacity: cursorOn ? 1 : 0 }}>|</span>
            </div>
            <div
              style={{
                fontSize: 30,
                color: accent,
                opacity: answerOpacity,
                lineHeight: 1.35,
              }}
            >
              {demo.answer}
            </div>
            <div style={{ fontSize: 26, color: TEXT, opacity: answerOpacity, background:"#f472b61a", border:"1px solid #f472b6", borderRadius:14, padding:16 }}>
              {demo.source}
              {scene.id === "notebooklm" && <span style={{display:"block",color:"#fde68a",marginTop:8}}>Source के साथ जवाब · ① ②</span>}
            </div>
          </div>
        )}
      </div>
    </AbsoluteFill>
  );
};

const SceneLayer: React.FC<{ scene: Scene; length: number }> = ({
  scene,
  length,
}) => {
  const local = useCurrentFrame();
  let content: React.ReactNode;
  if (scene.kind === "tool") {
    content = <ToolScene scene={scene} local={local} length={length} />;
  } else if (scene.kind === "note") {
    content = <NoteScene scene={scene} local={local} />;
  } else {
    content = <TitleScene scene={scene} local={local} />;
  }
  return <AbsoluteFill style={{ opacity: fade(local, length) }}>{content}</AbsoluteFill>;
};

const Subtitles: React.FC<{ captions: Props["captions"] }> = ({ captions }) => {
  const frame = useCurrentFrame();
  const active = captions.find((c) => frame >= c.from && frame < c.to);
  if (!active) return null;
  return (
    <div
      style={{
        position: "absolute",
        left: 0,
        right: 0,
        bottom: 56,
        display: "flex",
        justifyContent: "center",
      }}
    >
      <div
        style={{
          background: "rgba(0,0,0,0.72)",
          color: "#ffffff",
          fontFamily: FONT,
          fontSize: 46,
          fontWeight: 600,
          padding: "14px 36px",
          borderRadius: 16,
          maxWidth: 1600,
          textAlign: "center",
          lineHeight: 1.35,
        }}
      >
        {active.text}
      </div>
    </div>
  );
};

const Progress: React.FC<{ total: number }> = ({ total }) => {
  const frame = useCurrentFrame();
  return (
    <div
      style={{
        position: "absolute",
        left: 0,
        top: 0,
        height: 8,
        width: `${Math.min(100, (frame / total) * 100)}%`,
        background: "linear-gradient(90deg, #35e0ff, #a78bfa)",
      }}
    />
  );
};

export const LongVideo: React.FC<Props> = ({
  durations,
  voice,
  captions,
  music,
}) => {
  const total = durations.reduce((a, b) => a + b, 0);
  let start = 0;
  const scenes = SCENES.map((scene, i) => {
    const from = start;
    start += durations[i];
    return { scene, from, length: durations[i] };
  });
  return (
    <AbsoluteFill style={{ fontFamily: FONT }}>
      <Background />
      <BrandOverlay />
      {scenes.map(({ scene, from, length }) => (
        <Sequence key={scene.id} from={from} durationInFrames={length}>
          <SceneLayer scene={scene} length={length} />
        </Sequence>
      ))}
      <Progress total={total} />
      <Subtitles captions={captions} />
      {voice.map((v) => (
        <Sequence key={v.src} from={v.from}>
          <Audio src={staticFile(v.src)} />
        </Sequence>
      ))}
      {music && <Audio src={staticFile(music)} volume={0.07} />}
    </AbsoluteFill>
  );
};

export const LongThumbnail: React.FC = () => (
  <AbsoluteFill style={{ background: BG, fontFamily: FONT, padding: 100, justifyContent: "center" }}>
    <Background />
    <div style={{ fontSize: 150, fontWeight: 900, color: TEXT, lineHeight: 1.05 }}>
      5 FREE
      <br />
      <span style={{ color: "#35e0ff" }}>AI TOOLS</span>
    </div>
    <div style={{ fontSize: 56, color: "#ffb547", marginTop: 30 }}>
      रोज़ घंटे बचाएँ
    </div>
  </AbsoluteFill>
);

export const LongRoot: React.FC = () => (
  <>
    <Composition
      id="LongVideo"
      component={LongVideo}
      fps={FPS}
      width={1920}
      height={1080}
      durationInFrames={TOTAL_FRAMES}
      defaultProps={DEFAULT_PROPS}
      calculateMetadata={({ props }) => ({
        durationInFrames: props.durations.reduce((a, b) => a + b, 0),
      })}
    />
    <Composition
      id="LongThumbnail"
      component={LongThumbnail}
      fps={FPS}
      width={1280}
      height={720}
      durationInFrames={1}
    />
  </>
);
