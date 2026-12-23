import { Pause, Play } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { SEVERITY } from "../lib/format";
import { HERO_FILES, type HeroFile } from "../lib/heroFiles";
import { Grade } from "./ui";

// Card geometry, shared by the layout and the animation (px)
const CARD = 348;
const STEP = CARD + 28;
const HEAD = 48;
const LINE = 23;
const PAD = 12;
const LOOP = STEP * HERO_FILES.length;
const COPIES = 3; // enough to fill very wide screens

const SPEED = 46; // px per second
const SPARK_BOX = 240; // width of the canvas around the beam

function Card({ file, scanned }: { file: HeroFile; scanned: boolean }) {
  const severity = file.severity && SEVERITY[file.severity];
  return (
    <div
      style={{ width: CARD, marginRight: STEP - CARD }}
      className={`shrink-0 overflow-hidden rounded-[10px] border bg-surface ${scanned ? "border-ink/25 shadow-[0_12px_32px_-16px_rgb(0_0_0/0.35)] dark:border-ink/30" : "border-line"}`}
    >
      <div style={{ height: HEAD }} className="flex items-center justify-between border-b border-line px-4 font-mono text-[13px]">
        <span className={scanned ? "" : "text-quiet"}>{file.name}</span>
        {scanned && <Grade value={file.grade} className="size-8 rounded-md text-base" />}
      </div>
      <div style={{ paddingBlock: PAD }} className="font-mono text-[13px]">
        {Array.from({ length: 7 }, (_, i) => {
          const bad = scanned && i === file.bad;
          const fix = scanned && file.bad !== undefined && i === file.bad + 1;
          return (
            <div
              key={i}
              style={{ height: LINE, lineHeight: `${LINE}px` }}
              className={`overflow-hidden px-4 whitespace-pre ${bad ? "bg-tint font-semibold text-critical" : fix ? "bg-good-tint font-semibold text-good" : scanned ? "" : "text-quiet"}`}
            >
              {fix ? file.fix : file.code[i]}
            </div>
          );
        })}
      </div>
      <div className="flex h-12 items-center gap-2 border-t border-line px-4 text-sm">
        {scanned ? (
          <>
            <span className={`size-2 shrink-0 rounded-full ${severity ? severity.bg : "bg-good"}`} />
            <span className="truncate font-semibold">{file.verdict}</span>
          </>
        ) : (
          <span className="text-quiet">Not checked yet</span>
        )}
      </div>
    </div>
  );
}

function Track({ scanned }: { scanned: boolean }) {
  return (
    <div
      className="absolute inset-0"
      style={{ clipPath: scanned ? "inset(-40px 0 -40px var(--beam))" : "inset(-40px calc(100% - var(--beam)) -40px 0)" }}
    >
      <div className="flex w-max will-change-transform" style={{ transform: "translate3d(var(--shift), 0, 0)" }}>
        {Array.from({ length: COPIES }, (_, copy) => HERO_FILES.map((f) => <Card key={copy + f.name} file={f} scanned={scanned} />))}
      </div>
    </div>
  );
}

interface Spark {
  x: number;
  y: number;
  vx: number;
  vy: number;
  age: number;
  life: number;
  size: number;
}

/**
 * Two identical rows of cards sit on top of each other: unchecked on the left of the beam, scanned on
 * the right. Moving the beam only moves the line where one is clipped and the other begins.
 */
export function HeroScanner() {
  const stage = useRef<HTMLDivElement>(null);
  const canvas = useRef<HTMLCanvasElement>(null);
  const [paused, setPaused] = useState(() => matchMedia("(prefers-reduced-motion: reduce)").matches);
  const pausedRef = useRef(paused);
  pausedRef.current = paused;

  useEffect(() => {
    const el = stage.current!;
    const cv = canvas.current!;
    const ctx = cv.getContext("2d")!;
    const color = getComputedStyle(el).getPropertyValue("--brand");
    const sparks: Spark[] = [];

    let width = 0;
    let beam = 0;
    let pointer: number | null = null;
    let shift = -LOOP + STEP * 0.55;
    let last = 0;
    let frame = 0;
    let visible = true;

    const place = () => {
      el.style.setProperty("--beam", `${beam.toFixed(1)}px`);
      el.style.setProperty("--shift", `${shift.toFixed(2)}px`);
    };

    const resize = () => {
      width = el.clientWidth;
      const ratio = Math.min(devicePixelRatio, 2);
      cv.width = SPARK_BOX * ratio;
      cv.height = cv.clientHeight * ratio;
      ctx.setTransform(ratio, 0, 0, ratio, 0, 0);
      if (!beam || pointer === null) beam = width / 2;
      place();
    };

    const emit = (dt: number) => {
      // Which file, and which part of it, is under the beam right now?
      const travelled = (((beam - shift) % LOOP) + LOOP) % LOOP;
      const file = HERO_FILES[Math.floor(travelled / STEP)]!;
      if (travelled % STEP > CARD) return;
      const top = cv.clientHeight / 2 - el.clientHeight / 2;
      const spawn = (rate: number, y: () => number, force: number) => {
        for (let n = rate * dt; n > 0; n--) {
          if (n < 1 && Math.random() > n) break;
          sparks.push({
            x: SPARK_BOX / 2, y: y(), vx: (20 + Math.random() * 90) * force, vy: (Math.random() - 0.5) * 26 * force,
            age: 0, life: 0.5 + Math.random() * 0.9, size: 0.8 + Math.random() * 1.3,
          });
        }
      };
      spawn(38, () => top + Math.random() * el.clientHeight, 0.7);
      if (file.bad !== undefined) {
        const y = top + HEAD + PAD + (file.bad + 0.5) * LINE;
        spawn(95, () => y + (Math.random() - 0.5) * LINE, 1.15);
      }
    };

    const draw = (dt: number) => {
      ctx.clearRect(0, 0, SPARK_BOX, cv.clientHeight);
      ctx.fillStyle = color;
      for (let i = sparks.length - 1; i >= 0; i--) {
        const s = sparks[i]!;
        s.age += dt;
        if (s.age >= s.life) {
          sparks.splice(i, 1);
          continue;
        }
        s.x += s.vx * dt;
        s.y += s.vy * dt;
        ctx.globalAlpha = 1 - s.age / s.life;
        ctx.beginPath();
        ctx.arc(s.x, s.y, s.size, 0, Math.PI * 2);
        ctx.fill();
      }
      ctx.globalAlpha = 1;
    };

    const tick = (now: number) => {
      frame = requestAnimationFrame(tick);
      const dt = Math.min((now - last) / 1000, 0.05);
      last = now;
      // The beam follows the pointer even when the files are paused: that is the visitor's own motion.
      beam += ((pointer ?? width / 2) - beam) * (1 - Math.exp(-dt * 9));
      if (!pausedRef.current) {
        shift += SPEED * (pointer === null ? 1 : 0.35) * dt;
        if (shift >= 0) shift -= LOOP;
        emit(dt);
      }
      place();
      draw(dt);
    };

    const run = () => {
      cancelAnimationFrame(frame);
      if (visible && !document.hidden) {
        last = performance.now();
        frame = requestAnimationFrame(tick);
      }
    };

    const move = (e: PointerEvent) => {
      const left = el.getBoundingClientRect().left;
      pointer = Math.max(12, Math.min(width - 12, e.clientX - left));
    };
    const leave = () => {
      pointer = null;
    };

    const sizes = new ResizeObserver(resize);
    const seen = new IntersectionObserver(([entry]) => {
      visible = entry!.isIntersecting;
      run();
    });
    resize();
    sizes.observe(el);
    seen.observe(el);
    document.addEventListener("visibilitychange", run);
    el.addEventListener("pointermove", move);
    el.addEventListener("pointerdown", move);
    el.addEventListener("pointerleave", leave);
    el.addEventListener("pointercancel", leave);
    return () => {
      cancelAnimationFrame(frame);
      sizes.disconnect();
      seen.disconnect();
      document.removeEventListener("visibilitychange", run);
      el.removeEventListener("pointermove", move);
      el.removeEventListener("pointerdown", move);
      el.removeEventListener("pointerleave", leave);
      el.removeEventListener("pointercancel", leave);
    };
  }, []);

  return (
    <div className="relative overflow-hidden py-10">
      <p className="sr-only">Animation: code files pass through a scanner, which marks unsafe lines, suggests fixes and gives each file a grade.</p>
      <div
        ref={stage}
        aria-hidden
        className="relative cursor-ew-resize touch-pan-y select-none"
        style={{ height: HEAD + PAD * 2 + LINE * 7 + 50, ["--beam" as string]: "50%", ["--shift" as string]: "-1200px" }}
      >
        <Track scanned={false} />
        <Track scanned />
        <div className="pointer-events-none absolute -inset-y-10 left-0" style={{ transform: "translate3d(var(--beam), 0, 0)" }}>
          <div className="hero-glow absolute inset-y-0 -left-32 w-64" />
          <div className="hero-beam absolute inset-y-0 -left-px w-[3px]" />
          <canvas ref={canvas} className="absolute inset-y-0 h-full" style={{ width: SPARK_BOX, left: -SPARK_BOX / 2 }} />
        </div>
      </div>
      <button
        type="button"
        onClick={() => setPaused(!paused)}
        aria-label={paused ? "Play animation" : "Pause animation"}
        className="absolute right-4 bottom-0 grid size-11 place-items-center rounded-md text-quiet transition hover:text-ink sm:right-6"
      >
        {paused ? <Play size={16} /> : <Pause size={16} />}
      </button>
    </div>
  );
}
