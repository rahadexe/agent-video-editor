import React, {createContext, useContext} from 'react';
import {Easing, Img, spring, staticFile} from 'remotion';

/* =====================================================================
   Motion-graphics engine
   - Every actor is a function of ABSOLUTE time `t` (seconds), so objects can
     fly, orbit, travel along curves, morph position/scale and stay on screen
     across a whole idea instead of being re-created every beat.
   ===================================================================== */

export type XY = [number, number];
export type Fn<T> = T | ((t: number) => T);

const TC = createContext<{t: number; fps: number; out: number}>({t: 0, fps: 30, out: 1e9});
export const TimeProvider = TC.Provider;
export const useT = () => useContext(TC);

export const clamp01 = (x: number) => Math.max(0, Math.min(1, x));
export const seg = (
  t: number,
  a: number,
  b: number,
  e: (x: number) => number = Easing.inOut(Easing.cubic)
) => e(clamp01((t - a) / Math.max(1e-6, b - a)));
export const lin = (x: number) => x;
export const outC = Easing.out(Easing.cubic);
export const mix = (a: number, b: number, p: number) => a + (b - a) * p;
export const mixXY = (a: XY, b: XY, p: number): XY => [mix(a[0], b[0], p), mix(a[1], b[1], p)];
export const orb = (c: XY, rx: number, ry: number, ang: number): XY => [
  c[0] + Math.cos(ang) * rx,
  c[1] + Math.sin(ang) * ry,
];
const val = <T,>(v: Fn<T> | undefined, t: number, d: T): T =>
  v === undefined ? d : typeof v === 'function' ? (v as (t: number) => T)(t) : v;

const quad = (a: XY, c: XY, b: XY, u: number): XY => [
  (1 - u) * (1 - u) * a[0] + 2 * (1 - u) * u * c[0] + u * u * b[0],
  (1 - u) * (1 - u) * a[1] + 2 * (1 - u) * u * c[1] + u * u * b[1],
];
const ctrl = (a: XY, b: XY, curve: number): XY => {
  const mx = (a[0] + b[0]) / 2;
  const my = (a[1] + b[1]) / 2;
  const dx = b[0] - a[0];
  const dy = b[1] - a[1];
  const L = Math.max(1, Math.hypot(dx, dy));
  return [mx + (-dy / L) * curve, my + (dx / L) * curve];
};

export const NAVY = '#0F172A';
export const BLUE = '#1E6FB8';
export const GREEN = '#1FB56B';
export const RED = '#E0343B';
export const YELLOW = '#E8FF2B';

/* ---------------- common wrapper: position / entrance / exit / idle ---------------- */
export type C = {
  at: number;
  out?: number;
  pos?: Fn<XY>;
  scale?: Fn<number>;
  rot?: Fn<number>;
  opacity?: Fn<number>;
  from?: 'left' | 'right' | 'top' | 'bottom' | 'pop' | 'none';
  exit?: 'shrink' | 'fall' | 'up';
  float?: number;
  seed?: number;
  z?: number;
};

const DIR: Record<string, XY> = {
  left: [-190, 0],
  right: [190, 0],
  top: [0, -140],
  bottom: [0, 140],
  pop: [0, 0],
  none: [0, 0],
};

export const Wrap: React.FC<{c: C; children?: React.ReactNode; style?: React.CSSProperties}> = ({
  c,
  children,
  style,
}) => {
  const {t, out: sceneOut} = useT();
  const rel = t - c.at;
  if (rel < 0) return null;
  const mode = c.from ?? 'pop';
  // Silky critically-damped cubic ease-out: ZERO overshoot bounce / ZERO shake!
  const p = mode === 'none' ? 1 : seg(rel, 0, 0.38, outC);
  const out = c.out ?? sceneOut;
  const ex = 1 - seg(t, out, out + 0.32, Easing.in(Easing.cubic));
  if (ex <= 0.002) return null;
  const base = val<XY>(c.pos, t, [0, 0]);
  const sc = val<number>(c.scale, t, 1);
  const rot = val<number>(c.rot, t, 0);
  const op = val<number>(c.opacity, t, 1);
  const d = DIR[mode];
  const fl = (c.float ?? 4) * Math.sin((t + (c.seed ?? 0)) * 1.4);
  const exitMode = c.exit ?? 'shrink';
  let ox = (1 - p) * d[0];
  let oy = (1 - p) * d[1] + fl;
  let es = 1;
  let er = 0;
  let eo = 1;
  if (exitMode === 'fall') {
    oy += (1 - ex) * 900;
    er = (1 - ex) * 12;
    eo = Math.min(1, ex * 3);
  } else if (exitMode === 'up') {
    oy -= (1 - ex) * 260;
    eo = ex;
  } else {
    es = 0.85 + 0.15 * ex;
    eo = ex;
  }
  const entS = mode === 'pop' ? 0.82 + 0.18 * p : 0.94 + 0.06 * p;
  return (
    <div
      style={{
        position: 'absolute',
        left: 960 + base[0] + ox,
        top: 540 + base[1] + oy,
        transform: `translate(-50%,-50%) rotate(${rot + er}deg) scale(${sc * entS * es})`,
        opacity: Math.min(1, p * 1.8) * eo * op,
        zIndex: c.z ?? 10,
        ...style,
      }}
    >
      {children}
    </div>
  );
};

/* ---------------- Logo tile (supports full-bleed circular mascot or natural silhouette without box!) ---------------- */
export const Logo: React.FC<
  C & {src: string; size?: number; tile?: boolean; glow?: string; label?: string; round?: boolean; cover?: boolean}
> = ({src, size = 220, tile = true, glow, label, round, cover, ...c}) => (
  <Wrap c={c}>
    <div
      style={{
        width: size,
        height: size,
        borderRadius: round ? size : tile ? size * 0.26 : 0,
        background: tile ? '#FFFFFF' : 'transparent',
        boxShadow: tile
          ? `0 ${size * 0.08}px ${size * 0.22}px rgba(15,23,42,0.18)${
              glow ? `, 0 0 ${size * 0.32}px ${glow}` : ''
            }`
          : 'none',
        filter: !tile ? 'drop-shadow(0 18px 28px rgba(15,23,42,0.26))' : undefined,
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
        overflow: tile || round ? 'hidden' : 'visible',
      }}
    >
      <Img
        src={staticFile(`assets/logos/${src}`)}
        style={{
          width: cover ? '100%' : size * (tile ? 0.62 : 1),
          height: cover ? '100%' : size * (tile ? 0.62 : 1),
          objectFit: cover ? 'cover' : 'contain',
        }}
      />
    </div>
    {label ? (
      <div
        style={{
          position: 'absolute',
          left: '50%',
          top: size + 14,
          transform: 'translateX(-50%)',
          padding: '6px 24px',
          borderRadius: 999,
          background: NAVY,
          color: '#fff',
          fontWeight: 900,
          fontSize: 30,
          whiteSpace: 'nowrap',
        }}
      >
        {label}
      </div>
    ) : null}
  </Wrap>
);

/* ---------------- Kinetic word (letters pop one by one) ---------------- */
export const Word: React.FC<C & {text: string; size?: number; color?: string; bg?: string}> = ({
  text,
  size = 120,
  color = NAVY,
  bg,
  ...c
}) => {
  const {t, fps} = useT();
  return (
    <Wrap c={{...c, from: 'none', float: c.float ?? 0}}>
      <div
        style={{
          display: 'flex',
          padding: bg ? '10px 36px' : 0,
          background: bg,
          borderRadius: 999,
        }}
      >
        {[...text].map((ch, i) => {
          const sp = spring({
            frame: Math.max(0, (t - c.at - i * 0.05) * fps),
            fps,
            config: {damping: 11, stiffness: 170},
          });
          return (
            <span
              key={i}
              style={{
                fontSize: size,
                fontWeight: 900,
                color,
                whiteSpace: 'pre',
                display: 'inline-block',
                lineHeight: 1.1,
                transform: `translateY(${(1 - sp) * 80}px) scale(${0.4 + 0.6 * sp})`,
                opacity: Math.min(1, sp * 2),
                textShadow: '0 6px 22px rgba(0,0,0,0.18)',
              }}
            >
              {ch}
            </span>
          );
        })}
      </div>
    </Wrap>
  );
};

/* ---------------- Rolling counter ---------------- */
export const Count: React.FC<
  Omit<C, 'from'> & {
    from?: number;
    to: number;
    dur?: number;
    size?: number;
    color?: string;
    prefix?: string;
    suffix?: string;
  }
> = ({from = 0, to, dur = 1.2, size = 140, color = NAVY, prefix = '', suffix = '', ...c}) => {
  const {t} = useT();
  const v = mix(from, to, seg(t, c.at, c.at + dur, outC));
  return (
    <Wrap c={c}>
      <div
        style={{
          fontSize: size,
          fontWeight: 900,
          color,
          fontVariantNumeric: 'tabular-nums',
          whiteSpace: 'nowrap',
          lineHeight: 1,
          textShadow: '0 8px 26px rgba(0,0,0,0.2)',
        }}
      >
        {prefix}
        {Math.round(v).toLocaleString('en-US')}
        {suffix}
      </div>
    </Wrap>
  );
};

/* ---------------- Drawn connector line with flowing dots ---------------- */
export const Line: React.FC<{
  a: XY;
  b: XY;
  at: number;
  dur?: number;
  out?: number;
  color?: string;
  width?: number;
  curve?: number;
  dot?: boolean;
  arrow?: boolean;
  z?: number;
}> = ({a, b, at, dur = 0.6, out, color = BLUE, width = 12, curve = 0, dot, arrow, z}) => {
  const {t, out: sceneOut} = useT();
  if (t < at) return null;
  const o = out ?? sceneOut;
  const ex = 1 - seg(t, o, o + 0.3, lin);
  if (ex <= 0.002) return null;
  const A: XY = [a[0] + 960, a[1] + 540];
  const B: XY = [b[0] + 960, b[1] + 540];
  const Cc = ctrl(A, B, curve);
  const p = seg(t, at, at + dur, outC);
  const d = `M ${A[0]} ${A[1]} Q ${Cc[0]} ${Cc[1]} ${B[0]} ${B[1]}`;
  const dots: {pt: XY; op: number}[] = [];
  if (dot && p >= 0.99) {
    const uMin = 0.05;
    const uMax = arrow ? 0.78 : 0.94;
    for (let k = 0; k < 3; k++) {
      const raw = (((t - at - dur) * 0.65 + k / 3) % 1 + 1) % 1;
      const u = uMin + raw * (uMax - uMin);
      const fadeIn = Math.min(1, raw / 0.12);
      const fadeOut = Math.min(1, (1 - raw) / 0.16);
      dots.push({pt: quad(A, Cc, B, u), op: fadeIn * fadeOut});
    }
  }
  const ang = (Math.atan2(B[1] - Cc[1], B[0] - Cc[0]) * 180) / Math.PI;
  const lineEndP = arrow ? p * 0.94 : p;
  return (
    <svg
      width={1920}
      height={1080}
      style={{position: 'absolute', left: 0, top: 0, zIndex: z ?? 5, opacity: ex, pointerEvents: 'none'}}
    >
      <path
        d={d}
        pathLength={1}
        fill="none"
        stroke={color}
        strokeWidth={width}
        strokeLinecap="round"
        strokeDasharray="1 1"
        strokeDashoffset={1 - lineEndP}
        opacity={0.9}
      />
      {dots.map((dq, i) => (
        <circle
          key={i}
          cx={dq.pt[0]}
          cy={dq.pt[1]}
          r={width * 0.95}
          fill="#fff"
          stroke={color}
          strokeWidth={width * 0.48}
          opacity={dq.op}
        />
      ))}
      {arrow && p > 0.85 ? (
        <g transform={`translate(${B[0]} ${B[1]}) rotate(${ang})`}>
          <path d={`M ${-width * 2.5} ${-width * 1.75} L ${width * 0.5} 0 L ${-width * 2.5} ${width * 1.75} Z`} fill={color} />
        </g>
      ) : null}
    </svg>
  );
};

/* ---------------- Cross / Tick / Ring / Burst ---------------- */
export const Cross: React.FC<C & {size?: number; color?: string}> = ({size = 300, color = RED, ...c}) => {
  const {t} = useT();
  const rel = t - c.at;
  const p1 = seg(rel, 0, 0.18, lin);
  const p2 = seg(rel, 0.14, 0.32, lin);
  return (
    <Wrap c={{...c, from: 'none', float: 0}}>
      <svg width={size} height={size} viewBox="0 0 100 100" style={{filter: 'drop-shadow(0 8px 14px rgba(0,0,0,.28))'}}>
        <line x1={14} y1={14} x2={14 + 72 * p1} y2={14 + 72 * p1} stroke={color} strokeWidth={13} strokeLinecap="round" />
        <line x1={86} y1={14} x2={86 - 72 * p2} y2={14 + 72 * p2} stroke={color} strokeWidth={13} strokeLinecap="round" />
      </svg>
    </Wrap>
  );
};

export const Tick: React.FC<C & {size?: number; color?: string}> = ({size = 110, color = GREEN, ...c}) => {
  const {t} = useT();
  const p = seg(t - c.at, 0.12, 0.42, lin);
  return (
    <Wrap c={{...c, float: 0}}>
      <svg width={size} height={size} viewBox="0 0 100 100" style={{filter: 'drop-shadow(0 8px 14px rgba(0,0,0,.25))'}}>
        <circle cx={50} cy={50} r={46} fill={color} />
        <path d="M28 52 L44 68 L74 34" pathLength={1} fill="none" stroke="#fff" strokeWidth={10} strokeLinecap="round" strokeLinejoin="round" strokeDasharray="1 1" strokeDashoffset={1 - p} />
      </svg>
    </Wrap>
  );
};

export const Ring: React.FC<{
  at: number;
  out?: number;
  pos?: XY;
  size?: number;
  color?: string;
  count?: number;
  period?: number;
  once?: boolean;
}> = ({at, out, pos = [0, 0], size = 520, color = BLUE, count = 3, period = 1.3, once}) => {
  const {t, out: so} = useT();
  const o = out ?? so;
  if (t < at || t > o + 0.3) return null;
  const rings: React.ReactNode[] = [];
  for (let i = 0; i < count; i++) {
    const raw = (t - at) / period - i / count;
    if (raw < 0) continue;
    if (once && raw > 1) continue;
    const u = once ? raw : raw % 1;
    rings.push(
      <div
        key={i}
        style={{
          position: 'absolute',
          left: 960 + pos[0] - (size * (0.35 + 0.65 * u)) / 2,
          top: 540 + pos[1] - (size * (0.35 + 0.65 * u)) / 2,
          width: size * (0.35 + 0.65 * u),
          height: size * (0.35 + 0.65 * u),
          borderRadius: '50%',
          border: `${2 + 7 * (1 - u)}px solid ${color}`,
          opacity: (1 - u) * 0.85,
          zIndex: 3,
        }}
      />
    );
  }
  return <>{rings}</>;
};

export const Burst: React.FC<{at: number; pos?: XY; colors?: string[]; n?: number; power?: number}> = ({
  at,
  pos = [0, 0],
  colors = [YELLOW, GREEN, BLUE, '#FF5E7E'],
  n = 22,
  power = 1,
}) => {
  const {t} = useT();
  const u = (t - at) / 1.2;
  if (u < 0 || u > 1) return null;
  const e = outC(u);
  return (
    <>
      {Array.from({length: n}).map((_, i) => {
        const ang = (i / n) * Math.PI * 2 + i * 0.37;
        const sp = (380 + (i % 4) * 120) * power;
        const x = Math.cos(ang) * sp * e;
        const y = Math.sin(ang) * sp * e + 260 * u * u;
        const s = 12 + (i % 3) * 7;
        return (
          <div
            key={i}
            style={{
              position: 'absolute',
              left: 960 + pos[0] + x - s / 2,
              top: 540 + pos[1] + y - s / 2,
              width: s,
              height: s,
              borderRadius: i % 2 ? '50%' : 4,
              background: colors[i % colors.length],
              opacity: 1 - u,
              transform: `rotate(${u * 360 + i * 20}deg)`,
              zIndex: 30,
            }}
          />
        );
      })}
    </>
  );
};

/* ---------------- Clip thumbnail (renders user-provided B-roll frame or clean studio gradient fallback) ---------------- */
export const ClipThumb: React.FC<{idx?: number; src?: string; w: number; h: number; radius?: number}> = ({
  idx = 0,
  src,
  w,
  h,
  radius = 18,
}) => {
  const hue = (205 + idx * 29) % 360;
  return (
    <div
      style={{
        width: w,
        height: h,
        borderRadius: radius,
        overflow: 'hidden',
        position: 'relative',
        background: `linear-gradient(145deg, hsl(${hue}, 42%, 18%) 0%, hsl(${(hue + 28) % 360}, 48%, 11%) 100%)`,
        boxShadow: '0 12px 26px rgba(15,23,42,0.28)',
      }}
    >
      {src ? <Img src={staticFile(src)} style={{width: '100%', height: '100%', objectFit: 'cover'}} /> : null}
    </div>
  );
};

/* ---------------- Travel: an item flying along a curve ---------------- */
export const Travel: React.FC<{
  a: XY;
  b: XY;
  at: number;
  dur?: number;
  appearAt?: number;
  size?: number;
  src?: string;
  thumb?: number;
  emoji?: string;
  curve?: number;
  startScale?: number;
  endScale?: number;
  absorb?: boolean;
  z?: number;
}> = ({a, b, at, dur = 0.7, appearAt, size = 130, src, thumb, emoji, curve = -120, startScale = 1, endScale = 1, absorb = true, z}) => {
  const {t, fps} = useT();
  const ap = appearAt ?? at;
  if (t < ap) return null;
  const p = seg(t, at, at + dur, Easing.inOut(Easing.cubic));
  if (absorb && t > at + dur) return null;
  const pos = quad(a, ctrl(a, b, curve), b, p);
  const pop = seg(t - ap, 0, 0.22, outC);
  const absorbP = absorb ? seg(p, 0.72, 1.0, Easing.in(Easing.cubic)) : 0;
  const sc = mix(startScale, endScale, p) * (0.45 + 0.55 * pop) * (1 - 0.82 * absorbP);
  const op = Math.min(1, pop * 1.8) * (1 - absorbP);
  if (op <= 0.01) return null;
  return (
    <div
      style={{
        position: 'absolute',
        left: 960 + pos[0],
        top: 540 + pos[1],
        transform: `translate(-50%,-50%) scale(${sc}) rotate(${p * 18}deg)`,
        opacity: op,
        zIndex: z ?? 14,
      }}
    >
      {src ? (
        <div style={{width: size, height: size, borderRadius: size * 0.26, background: '#fff', boxShadow: '0 12px 30px rgba(0,0,0,.28)', display: 'flex', alignItems: 'center', justifyContent: 'center'}}>
          <Img src={staticFile(`assets/logos/${src}`)} style={{width: size * 0.6, height: size * 0.6, objectFit: 'contain'}} />
        </div>
      ) : null}
      {thumb !== undefined ? <ClipThumb idx={thumb} w={size * 0.8} h={size} radius={size * 0.14} /> : null}
      {emoji ? <div style={{fontSize: size, lineHeight: 1}}>{emoji}</div> : null}
    </div>
  );
};

/* ---------------- Smooth 9:16 Smartphone Player (silky continuous Ken Burns + crossfade, NO choppy slideshow!) ---------------- */
export const Phone: React.FC<
  C & {w?: number; speed?: number; single?: number; clipId?: number; frameA?: string; frameB?: string; tilt?: number; border?: string}
> = ({
  w = 270,
  clipId = 0,
  frameA,
  frameB,
  tilt = 0,
  border = '#0F172A',
  ...c
}) => {
  const {t} = useT();
  const h = Math.round(w * 1.88);
  const rel = Math.max(0, t - c.at);
  // Silky continuous Ken Burns zoom + gentle crossfade between 2 moments (NEVER jerky 0.28s cuts!)
  const zoomA = 1.0 + Math.min(0.14, rel * 0.045);
  const fadeB = seg(rel, 1.05, 1.85, Easing.inOut(Easing.cubic));
  const zoomB = 1.02 + Math.max(0, rel - 1.0) * 0.045;
  const progressPct = Math.min(100, (rel / 3.2) * 100);

  return (
    <Wrap c={{...c, rot: (c.rot as any) ?? tilt}}>
      <div
        style={{
          width: w,
          height: h,
          borderRadius: Math.round(w * 0.16),
          border: `${Math.max(8, Math.round(w * 0.034))}px solid ${border}`,
          background: '#050810',
          overflow: 'hidden',
          position: 'relative',
          boxShadow: '0 26px 56px rgba(15,23,42,0.24)',
        }}
      >
        {frameA ? (
          <Img
            src={staticFile(frameA)}
            style={{
              position: 'absolute',
              inset: 0,
              width: '100%',
              height: '100%',
              objectFit: 'cover',
              transform: `scale(${zoomA})`,
            }}
          />
        ) : (
          <div
            style={{
              position: 'absolute',
              inset: 0,
              background: `linear-gradient(160deg, hsl(${(210 + clipId * 27) % 360}, 48%, 22%) 0%, #0F172A 100%)`,
              transform: `scale(${zoomA})`,
            }}
          />
        )}
        {frameB && fadeB > 0.01 && (
          <Img
            src={staticFile(frameB)}
            style={{
              position: 'absolute',
              inset: 0,
              width: '100%',
              height: '100%',
              objectFit: 'cover',
              opacity: fadeB,
              transform: `scale(${zoomB})`,
            }}
          />
        )}
        {/* Sleek dynamic island notch */}
        <div
          style={{
            position: 'absolute',
            left: '50%',
            top: 11,
            transform: 'translateX(-50%)',
            width: Math.round(w * 0.28),
            height: 11,
            borderRadius: 99,
            background: '#0F172A',
            zIndex: 5,
          }}
        />
        {/* Minimal live playback bar at bottom */}
        <div style={{position: 'absolute', left: 14, right: 14, bottom: 14, height: 4, borderRadius: 99, background: 'rgba(255,255,255,0.28)', overflow: 'hidden', zIndex: 5}}>
          <div style={{width: `${progressPct}%`, height: '100%', background: '#FFFFFF', borderRadius: 99}} />
        </div>
      </div>
    </Wrap>
  );
};

/* ---------------- Growing bars ---------------- */
export const Bars: React.FC<C & {w?: number; h?: number; values: number[]; gap?: number; colors?: string[]}> = ({
  w = 700,
  h = 380,
  values,
  gap = 0.25,
  colors,
  ...c
}) => {
  const {t, fps} = useT();
  const bw = w / values.length;
  return (
    <Wrap c={{...c, from: 'none', float: 0}}>
      <div style={{width: w, height: h, display: 'flex', alignItems: 'flex-end', gap: bw * 0.22, position: 'relative'}}>
        {values.map((v, i) => {
          const sp = spring({frame: Math.max(0, (t - c.at - i * gap) * fps), fps, config: {damping: 11, stiffness: 120}});
          const last = i === values.length - 1;
          return (
            <div key={i} style={{flex: 1, height: h * v * Math.max(0, sp), borderRadius: '18px 18px 6px 6px', background: colors ? colors[i % colors.length] : last ? `linear-gradient(180deg, ${YELLOW}, ${GREEN})` : 'linear-gradient(180deg,#38BDF8,#1E6FB8)', boxShadow: last ? '0 0 40px rgba(232,255,43,.55)' : 'none'}} />
          );
        })}
      </div>
    </Wrap>
  );
};

/* ---------------- Toggle ---------------- */
export const Toggle: React.FC<C & {size?: number; onAt: number}> = ({size = 300, onAt, ...c}) => {
  const {t} = useT();
  const on = seg(t, onAt, onAt + 0.25, outC);
  const h = size / 2;
  return (
    <Wrap c={c}>
      <div style={{width: size, height: h, borderRadius: h, background: '#CBD5E1', position: 'relative', boxShadow: on > 0.5 ? '0 0 50px rgba(31,181,107,.55)' : '0 14px 30px rgba(15,23,42,.2)'}}>
        <div style={{position: 'absolute', inset: 0, borderRadius: h, background: GREEN, opacity: on}} />
        <div style={{position: 'absolute', top: h * 0.1, left: h * 0.1 + on * (size - h), width: h * 0.8, height: h * 0.8, borderRadius: '50%', background: '#fff', display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: h * 0.3, fontWeight: 900, color: on > 0.5 ? GREEN : '#64748B', boxShadow: '0 6px 14px rgba(0,0,0,.25)'}}>
          {on > 0.5 ? 'ON' : 'OFF'}
        </div>
      </div>
    </Wrap>
  );
};

/* ---------------- Clock (spins fast, settles on 7:00) ---------------- */
export const Clock: React.FC<C & {size?: number; settleAt: number}> = ({size = 340, settleAt, ...c}) => {
  const {t} = useT();
  const s0 = settleAt - 0.7;
  const mSpin = (x: number) => (x - c.at) * 900;
  const hSpin = (x: number) => (x - c.at) * 75;
  const Tm = Math.ceil(mSpin(s0) / 360 + 0.3) * 360;
  const Th = Math.ceil((hSpin(s0) - 210) / 360 + 0.3) * 360 + 210;
  const minute = t < s0 ? mSpin(t) : mix(mSpin(s0), Tm, seg(t, s0, settleAt, outC));
  const hour = t < s0 ? hSpin(t) : mix(hSpin(s0), Th, seg(t, s0, settleAt, outC));
  const done = seg(t, settleAt, settleAt + 0.2, lin);
  return (
    <Wrap c={c}>
      <div style={{width: size, height: size, borderRadius: '50%', background: '#fff', border: `${size * 0.04}px solid ${NAVY}`, position: 'relative', boxShadow: done > 0.5 ? '0 0 60px rgba(31,181,107,.5), 0 24px 50px rgba(15,23,42,.25)' : '0 24px 50px rgba(15,23,42,.25)'}}>
        {Array.from({length: 12}).map((_, i) => (
          <div key={i} style={{position: 'absolute', left: '50%', top: '50%', width: size * 0.014, height: size * (i % 3 === 0 ? 0.08 : 0.045), background: NAVY, transformOrigin: `50% ${size * 0.44}px`, transform: `translate(-50%,-${size * 0.44}px) rotate(${i * 30}deg)`}} />
        ))}
        <div style={{position: 'absolute', left: '50%', top: '50%', width: size * 0.03, height: size * 0.26, borderRadius: 99, background: NAVY, transformOrigin: '50% 100%', transform: `translate(-50%,-100%) rotate(${hour}deg)`}} />
        <div style={{position: 'absolute', left: '50%', top: '50%', width: size * 0.022, height: size * 0.38, borderRadius: 99, background: done > 0.5 ? GREEN : BLUE, transformOrigin: '50% 100%', transform: `translate(-50%,-100%) rotate(${minute}deg)`}} />
        <div style={{position: 'absolute', left: '50%', top: '50%', width: size * 0.07, height: size * 0.07, borderRadius: '50%', background: NAVY, transform: 'translate(-50%,-50%)'}} />
      </div>
    </Wrap>
  );
};

/* ---------------- Dial (ring progress with live center text) ---------------- */
export const Dial: React.FC<C & {size?: number; dur: number; color?: string; center?: (p: number) => string; textColor?: string}> = ({
  size = 420,
  dur,
  color = BLUE,
  center,
  textColor = NAVY,
  ...c
}) => {
  const {t} = useT();
  const p = seg(t, c.at, c.at + dur, Easing.inOut(Easing.quad));
  const r = 44;
  const circ = 2 * Math.PI * r;
  return (
    <Wrap c={c}>
      <div style={{width: size, height: size, position: 'relative'}}>
        <svg width={size} height={size} viewBox="0 0 100 100" style={{transform: 'rotate(-90deg)'}}>
          <circle cx={50} cy={50} r={r} fill="rgba(255,255,255,.85)" stroke="#E2E8F0" strokeWidth={7} />
          <circle cx={50} cy={50} r={r} fill="none" stroke={color} strokeWidth={7} strokeLinecap="round" strokeDasharray={circ} strokeDashoffset={circ * (1 - p)} />
        </svg>
        <div style={{position: 'absolute', inset: 0, display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: size * 0.24, fontWeight: 900, color: textColor, fontVariantNumeric: 'tabular-nums'}}>
          {center ? center(p) : ''}
        </div>
      </div>
    </Wrap>
  );
};

/* ---------------- Lock ---------------- */
export const Lock: React.FC<C & {size?: number; unlockAt?: number; good?: boolean}> = ({size = 200, unlockAt, good, ...c}) => {
  const {t} = useT();
  const u = unlockAt ? seg(t, unlockAt, unlockAt + 0.3, outC) : 0;
  const color = good || u > 0.5 ? GREEN : RED;
  const rel = t - c.at;
  const shake = rel < 0.5 && u === 0 && !good ? Math.sin(rel * 60) * 8 * (1 - rel / 0.5) : 0;
  return (
    <Wrap c={c}>
      <svg width={size} height={size} viewBox="0 0 100 100" style={{transform: `translateX(${shake}px)`, filter: 'drop-shadow(0 10px 18px rgba(0,0,0,.3))'}}>
        <path d={`M30 ${46 - u * 14} V32 a20 20 0 0 1 40 0 V${40 - u * 8}`} fill="none" stroke="#475569" strokeWidth={9} strokeLinecap="round" transform={u > 0 ? `rotate(${-u * 18} 30 ${46 - u * 14})` : undefined} />
        <rect x={20} y={44} width={60} height={44} rx={10} fill={color} />
        <circle cx={50} cy={64} r={6} fill="#fff" />
        <rect x={47} y={64} width={6} height={13} rx={3} fill="#fff" />
      </svg>
    </Wrap>
  );
};

/* ---------------- Monitor with inner items ---------------- */
export const Monitor: React.FC<C & {w?: number; children?: React.ReactNode; dark?: boolean}> = ({w = 700, children, dark, ...c}) => {
  const h = w * 0.62;
  const bez = w * 0.022;
  return (
    <Wrap c={c}>
      <div style={{width: w, position: 'relative'}}>
        <div style={{width: w, height: h, borderRadius: w * 0.035, background: 'linear-gradient(160deg,#334155,#0F172A)', padding: bez, boxShadow: '0 30px 60px rgba(15,23,42,.35)'}}>
          <div style={{width: '100%', height: '100%', borderRadius: w * 0.02, background: dark ? '#0B1220' : '#F8FAFC', position: 'relative', overflow: 'hidden'}}>{children}</div>
        </div>
        <div style={{width: w * 0.12, height: w * 0.1, margin: '0 auto', background: 'linear-gradient(180deg,#475569,#334155)'}} />
        <div style={{width: w * 0.34, height: w * 0.025, margin: '0 auto', borderRadius: 99, background: '#334155'}} />
      </div>
    </Wrap>
  );
};

export const Inner: React.FC<{at: number; x: number; y: number; out?: number; children?: React.ReactNode; from?: 'pop' | 'left' | 'bottom'}> = ({at, x, y, out, children, from = 'pop'}) => {
  const {t, fps, out: so} = useT();
  if (t < at) return null;
  const p = spring({frame: (t - at) * fps, fps, config: {damping: 12, stiffness: 160}});
  const o = out ?? so;
  const ex = 1 - seg(t, o, o + 0.3, lin);
  if (ex <= 0.002) return null;
  const dx = from === 'left' ? (1 - p) * -200 : 0;
  const dy = from === 'bottom' ? (1 - p) * 160 : 0;
  return (
    <div style={{position: 'absolute', left: x + dx, top: y + dy, transform: `translate(-50%,-50%) scale(${from === 'pop' ? 0.3 + 0.7 * p : 1})`, opacity: Math.min(1, p * 2) * ex}}>{children}</div>
  );
};

export const Bar: React.FC<{w: number; h?: number; color?: string; r?: number}> = ({w, h = 22, color = '#CBD5E1', r}) => (
  <div style={{width: w, height: h, borderRadius: r ?? h / 2, background: color}} />
);

/* ---------------- Proper 9:16 Phone-Framed Row/Grid of DISTINCT HD Clips (NO duplicate neighbors!) ---------------- */
export const Grid: React.FC<C & {cols: number; rows: number; tile?: number; gap?: number; stagger?: number}> = ({cols, rows, tile = 180, gap = 26, stagger = 0.12, ...c}) => {
  const {t} = useT();
  const h = Math.round(tile * 1.78);
  return (
    <Wrap c={{...c, from: 'none', float: 0}}>
      <div style={{display: 'grid', gridTemplateColumns: `repeat(${cols}, ${tile}px)`, gap}}>
        {Array.from({length: cols * rows}).map((_, i) => {
          const p = seg(t - c.at - i * stagger, 0, 0.36, outC);
          const zoom = 1.0 + Math.min(0.1, Math.max(0, t - c.at - i * stagger) * 0.035);
          return (
            <div
              key={i}
              style={{
                width: tile,
                height: h,
                borderRadius: Math.round(tile * 0.15),
                border: '6px solid #0F172A',
                background: '#050810',
                overflow: 'hidden',
                position: 'relative',
                boxShadow: '0 18px 36px rgba(15,23,42,0.22)',
                transform: `translateY(${(1 - p) * 40}px) scale(${0.88 + 0.12 * p})`,
                opacity: Math.min(1, p * 1.8),
              }}
            >
              <div
                style={{
                  width: '100%',
                  height: '100%',
                  background: `linear-gradient(155deg, hsl(${(205 + i * 24) % 360}, 46%, 24%) 0%, #0F172A 100%)`,
                  transform: `scale(${zoom})`,
                }}
              />
            </div>
          );
        })}
      </div>
    </Wrap>
  );
};

/* ---------------- Waveform scanner ---------------- */
export const Wave: React.FC<C & {w?: number; h?: number; n?: number; scanAt: number; scanEnd: number; peaks: number[]; liftAt?: number}> = ({
  w = 1300,
  h = 360,
  n = 44,
  scanAt,
  scanEnd,
  peaks,
  liftAt,
  ...c
}) => {
  const {t} = useT();
  const s = seg(t, scanAt, scanEnd, lin);
  const bw = w / n;
  return (
    <Wrap c={{...c, from: 'none', float: 0}}>
      <div style={{width: w, height: h, position: 'relative', display: 'flex', alignItems: 'flex-end', gap: bw * 0.25}}>
        {Array.from({length: n}).map((_, i) => {
          const isPeak = peaks.includes(i);
          const base = 0.2 + 0.22 * Math.abs(Math.sin(i * 0.7)) + 0.12 * Math.abs(Math.sin(i * 1.9 + 1)) + 0.04 * Math.sin(t * 6 + i);
          const scanned = i / n < s;
          const hh = (isPeak ? 0.96 : base) * h;
          const lift = isPeak && liftAt ? seg(t, liftAt, liftAt + 0.5, outC) : 0;
          return (
            <div key={i} style={{flex: 1, height: hh, position: 'relative', transform: `translateY(${-lift * h * 0.9}px)`, opacity: 1 - lift * 0.9}}>
              <div style={{position: 'absolute', inset: 0, borderRadius: 12, background: isPeak && scanned ? YELLOW : '#38BDF8', opacity: isPeak && scanned ? 1 : 0.75, boxShadow: isPeak && scanned ? '0 0 30px rgba(232,255,43,.8)' : 'none'}} />
              {isPeak && scanned ? <div style={{position: 'absolute', top: -58, left: '50%', transform: 'translateX(-50%)', fontSize: 52, color: '#F59E0B'}}>★</div> : null}
            </div>
          );
        })}
        {t >= scanAt && t <= scanEnd + 0.4 ? <div style={{position: 'absolute', left: s * w, top: -30, width: 8, height: h + 60, background: '#fff', boxShadow: '0 0 30px 10px rgba(30,111,184,.6)', borderRadius: 4}} /> : null}
      </div>
    </Wrap>
  );
};

/* ---------------- Typing input bar ---------------- */
export const InputBar: React.FC<C & {w?: number; blocks: number[]; sendAt: number; icon?: string; blockGap?: number}> = ({w = 1000, blocks, sendAt, icon, blockGap = 0.35, ...c}) => {
  const {t, fps} = useT();
  const sent = seg(t, sendAt, sendAt + 0.3, outC);
  const pulse = t >= sendAt && t < sendAt + 0.5 ? 1 + 0.25 * Math.sin(((t - sendAt) / 0.5) * Math.PI) : 1;
  let shown = 0;
  return (
    <Wrap c={c}>
      <div style={{width: w, height: 120, borderRadius: 60, background: '#fff', boxShadow: '0 20px 50px rgba(15,23,42,.22)', display: 'flex', alignItems: 'center', padding: '0 28px', gap: 16, border: '3px solid #CFE0F5'}}>
        {icon ? <div style={{fontSize: 56}}>{icon}</div> : null}
        <div style={{flex: 1, display: 'flex', gap: 14, alignItems: 'center'}}>
          {blocks.map((bw, i) => {
            const sp = spring({frame: Math.max(0, (t - c.at - 0.3 - i * blockGap) * fps), fps, config: {damping: 14, stiffness: 160}});
            if (sp > 0.05) shown = i + 1;
            return <div key={i} style={{width: bw * Math.min(1, sp), height: 34, borderRadius: 17, background: i % 2 ? '#94A3B8' : NAVY, opacity: sp}} />;
          })}
          <div style={{width: 5, height: 52, background: BLUE, opacity: Math.sin(t * 9) > 0 && sent < 0.5 ? 1 : 0}} />
        </div>
        <div style={{width: 80, height: 80, borderRadius: '50%', background: sent > 0.3 ? GREEN : BLUE, display: 'flex', alignItems: 'center', justifyContent: 'center', color: '#fff', fontSize: 44, fontWeight: 900, transform: `scale(${pulse})`, boxShadow: sent > 0.3 ? '0 0 40px rgba(31,181,107,.6)' : 'none'}}>
          ↑
        </div>
      </div>
    </Wrap>
  );
};

/* ---------------- Editor window ---------------- */
export const Editor: React.FC<C & {w?: number}> = ({w = 1000, ...c}) => {
  const {t} = useT();
  const h = w * 0.62;
  const head = ((t * 120) % (w - 120)) + 40;
  const tracks = [
    [['#38BDF8', 2], ['#818CF8', 1], ['#38BDF8', 3]],
    [['#F472B6', 1], ['#FB923C', 2], ['#F472B6', 1]],
    [['#34D399', 4], ['#FBBF24', 1]],
  ] as [string, number][][];
  return (
    <Wrap c={c}>
      <div style={{width: w, height: h, borderRadius: 30, background: '#1E293B', padding: 26, boxShadow: '0 30px 70px rgba(15,23,42,.4)', position: 'relative', overflow: 'hidden'}}>
        <div style={{display: 'flex', gap: 12, marginBottom: 18}}>
          {['#EF4444', '#F59E0B', '#10B981'].map((cc) => (
            <div key={cc} style={{width: 20, height: 20, borderRadius: 10, background: cc}} />
          ))}
        </div>
        <div style={{height: h * 0.34, borderRadius: 18, background: '#0B1220', display: 'flex', alignItems: 'center', justifyContent: 'center', marginBottom: 18}}>
          <ClipThumb idx={4} w={h * 0.22} h={h * 0.3} radius={12} />
        </div>
        {tracks.map((tr, i) => (
          <div key={i} style={{height: 54, borderRadius: 14, background: '#334155', display: 'flex', gap: 8, padding: 7, marginBottom: 12}}>
            {tr.map(([cc, f], k) => (
              <div key={k} style={{flex: f, borderRadius: 9, background: cc, opacity: 0.8}} />
            ))}
          </div>
        ))}
        <div style={{position: 'absolute', left: head, top: h * 0.4, bottom: 16, width: 5, background: '#fff', boxShadow: '0 0 14px #fff'}} />
      </div>
    </Wrap>
  );
};

/* ---------------- Coins rising ---------------- */
export const Coins: React.FC<{at: number; out?: number; pos?: XY; count?: number; spread?: number}> = ({at, out, pos = [0, 0], count = 7, spread = 160}) => {
  const {t, out: so} = useT();
  const o = out ?? so;
  if (t < at || t > o + 0.3) return null;
  return (
    <>
      {Array.from({length: count}).map((_, i) => {
        const u = (((t - at) * 0.6 - i / count) % 1 + 1) % 1;
        if (t - at < i / count / 0.6) return null;
        const x = Math.sin(i * 2.3) * spread;
        return (
          <div key={i} style={{position: 'absolute', left: 960 + pos[0] + x - 40, top: 540 + pos[1] - u * 420 - 40, width: 80, height: 80, borderRadius: '50%', background: 'radial-gradient(circle at 30% 30%,#FDE68A,#F59E0B)', border: '5px solid #D97706', color: '#92400E', fontWeight: 900, fontSize: 46, display: 'flex', alignItems: 'center', justifyContent: 'center', opacity: Math.sin(u * Math.PI), transform: `rotate(${u * 200}deg)`, zIndex: 15}}>
            $
          </div>
        );
      })}
    </>
  );
};

/* ---------------- Vault ---------------- */
export const Vault: React.FC<C & {size?: number; openAt: number; closeAt: number; children?: React.ReactNode}> = ({size = 560, openAt, closeAt, children, ...c}) => {
  const {t} = useT();
  const openP = seg(t, openAt, openAt + 0.7, outC) - seg(t, closeAt, closeAt + 0.55, Easing.inOut(Easing.cubic));
  const handle = 200 * seg(t, openAt - 0.8, openAt, Easing.inOut(Easing.cubic)) - 200 * seg(t, closeAt + 0.45, closeAt + 1.0, Easing.inOut(Easing.cubic));
  return (
    <Wrap c={c}>
      <div style={{width: size, height: size, position: 'relative', perspective: 1400}}>
        <div style={{position: 'absolute', inset: 0, borderRadius: '50%', background: '#0B1220', border: `${size * 0.045}px solid #334155`, overflow: 'hidden', boxShadow: '0 30px 70px rgba(15,23,42,.38)'}}>
          <div style={{position: 'absolute', inset: 0, background: 'radial-gradient(circle at 50% 50%, #1D4ED8 0%, #0F172A 76%)'}}>{children}</div>
        </div>
        <div style={{position: 'absolute', inset: 0, borderRadius: '50%', background: 'radial-gradient(circle at 35% 30%, #CBD5E1, #64748B 60%, #334155)', border: `${size * 0.03}px solid #94A3B8`, transformOrigin: 'left center', transform: `rotateY(${-110 * Math.max(0, openP)}deg)`, boxShadow: '0 18px 40px rgba(0,0,0,.35)', backfaceVisibility: 'hidden'}}>
          {Array.from({length: 8}).map((_, i) => (
            <div key={i} style={{position: 'absolute', left: '50%', top: '50%', width: size * 0.035, height: size * 0.035, borderRadius: '50%', background: '#475569', transform: `rotate(${i * 45}deg) translateY(-${size * 0.4}px) translate(-50%,-50%)`}} />
          ))}
          <div style={{position: 'absolute', left: '50%', top: '50%', width: size * 0.42, height: size * 0.42, transform: `translate(-50%,-50%) rotate(${handle}deg)`}}>
            {[0, 60, 120].map((a) => (
              <div key={a} style={{position: 'absolute', left: '50%', top: '50%', width: size * 0.42, height: size * 0.04, borderRadius: 99, background: '#1E293B', transform: `translate(-50%,-50%) rotate(${a}deg)`}} />
            ))}
            <div style={{position: 'absolute', left: '50%', top: '50%', width: size * 0.12, height: size * 0.12, borderRadius: '50%', background: '#0F172A', transform: 'translate(-50%,-50%)', border: '5px solid #94A3B8'}} />
          </div>
        </div>
      </div>
    </Wrap>
  );
};

/* ---------------- Misc drawn actors ---------------- */
export const Emoji: React.FC<C & {char: string; size?: number}> = ({char, size = 140, ...c}) => (
  <Wrap c={c}>
    <div style={{fontSize: size, lineHeight: 1, filter: 'drop-shadow(0 10px 16px rgba(0,0,0,.25))'}}>{char}</div>
  </Wrap>
);

export const FlagBD: React.FC<C & {size?: number}> = ({size = 260, ...c}) => (
  <Wrap c={c}>
    <svg width={size} height={size * 0.6} viewBox="0 0 200 120" style={{filter: 'drop-shadow(0 12px 22px rgba(0,0,0,.3))', borderRadius: 14}}>
      <rect width={200} height={120} rx={14} fill="#006A4E" />
      <circle cx={88} cy={60} r={36} fill="#F42A41" />
    </svg>
  </Wrap>
);

export const Gear: React.FC<C & {size?: number; color?: string; speed?: number}> = ({size = 180, color = BLUE, speed = 70, ...c}) => {
  const {t} = useT();
  const teeth = 10;
  const pts: string[] = [];
  for (let i = 0; i < teeth; i++) {
    const a0 = (i / teeth) * Math.PI * 2;
    const da = (Math.PI * 2) / teeth;
    [[0, 34], [0.18, 34], [0.28, 46], [0.62, 46], [0.72, 34]].forEach(([f, r]) => {
      const a = a0 + f * da;
      pts.push(`${50 + Math.cos(a) * r},${50 + Math.sin(a) * r}`);
    });
  }
  return (
    <Wrap c={{...c, rot: t * speed}}>
      <svg width={size} height={size} viewBox="0 0 100 100">
        <polygon points={pts.join(' ')} fill={color} />
        <circle cx={50} cy={50} r={16} fill="#fff" />
      </svg>
    </Wrap>
  );
};

export const Magnifier: React.FC<C & {size?: number}> = ({size = 200, ...c}) => (
  <Wrap c={c}>
    <svg width={size} height={size} viewBox="0 0 100 100" style={{filter: 'drop-shadow(0 10px 16px rgba(0,0,0,.3))'}}>
      <circle cx={40} cy={40} r={26} fill="rgba(255,255,255,.35)" stroke={NAVY} strokeWidth={9} />
      <line x1={60} y1={60} x2={88} y2={88} stroke={NAVY} strokeWidth={12} strokeLinecap="round" />
    </svg>
  </Wrap>
);

export const Rewind: React.FC<C & {size?: number}> = ({size = 300, ...c}) => (
  <Wrap c={{...c, rot: (t: number) => -(t - c.at) * 200}}>
    <svg width={size} height={size} viewBox="0 0 100 100">
      <path d="M50 14 A36 36 0 1 0 86 50" fill="none" stroke={BLUE} strokeWidth={11} strokeLinecap="round" />
      <path d="M50 0 L28 14 L50 28 Z" fill={BLUE} />
    </svg>
  </Wrap>
);

export const PriceTag: React.FC<C & {size?: number}> = ({size = 260, ...c}) => {
  const {t} = useT();
  return (
    <Wrap c={{...c, rot: Math.sin((t - c.at) * 4) * 10 * Math.exp(-(t - c.at) * 0.15)}}>
      <div style={{width: size, height: size * 0.62, borderRadius: 30, background: GREEN, boxShadow: '0 20px 44px rgba(31,181,107,.45)', display: 'flex', alignItems: 'center', justifyContent: 'center', gap: 14, position: 'relative'}}>
        <div style={{position: 'absolute', left: 22, top: '50%', width: 26, height: 26, borderRadius: '50%', background: '#fff', transform: 'translateY(-50%)'}} />
        <div style={{fontSize: size * 0.34, fontWeight: 900, color: '#fff', marginLeft: 30}}>$</div>
        <div style={{fontSize: size * 0.34, fontWeight: 900, color: YELLOW}}>↓</div>
      </div>
    </Wrap>
  );
};

export const Pill: React.FC<C & {text: string; bg?: string; color?: string; size?: number}> = ({text, bg = NAVY, color = '#fff', size = 54, ...c}) => (
  <Wrap c={c}>
    <div style={{padding: '10px 36px', borderRadius: 999, background: bg, color, fontSize: size, fontWeight: 900, whiteSpace: 'nowrap', boxShadow: '0 14px 30px rgba(0,0,0,.2)'}}>{text}</div>
  </Wrap>
);

export const Caption: React.FC<C & {words: {w: string; at: number}[]; size?: number}> = ({words, size = 54, ...c}) => {
  const {t, fps} = useT();
  let active = -1;
  words.forEach((x, i) => {
    if (t >= x.at) active = i;
  });
  return (
    <Wrap c={{...c, from: 'none', float: 0}}>
      <div style={{display: 'flex', gap: 14}}>
        {words.map((x, i) => {
          if (t < x.at) return null;
          const sp = spring({frame: (t - x.at) * fps, fps, config: {damping: 10, stiffness: 190}});
          return (
            <div key={i} style={{padding: '6px 22px', borderRadius: 14, fontSize: size, fontWeight: 900, background: i === active ? YELLOW : 'rgba(15,23,42,.88)', color: i === active ? NAVY : '#fff', transform: `scale(${0.5 + 0.5 * sp}) rotate(${(1 - sp) * -8}deg)`, boxShadow: '0 10px 22px rgba(0,0,0,.3)'}}>
              {x.w}
            </div>
          );
        })}
      </div>
    </Wrap>
  );
};

export const Cloud: React.FC<C & {size?: number; color?: string}> = ({size = 300, color = '#38BDF8', ...c}) => (
  <Wrap c={c}>
    <svg width={size} height={size * 0.6} viewBox="0 0 100 60" style={{filter: 'drop-shadow(0 14px 22px rgba(30,111,184,.4))'}}>
      <path d="M26 52 a18 18 0 0 1 2-36 a24 24 0 0 1 46 6 a15 15 0 0 1 -2 30 Z" fill={color} />
    </svg>
  </Wrap>
);

export const Shield: React.FC<C & {size?: number}> = ({size = 220, ...c}) => {
  const {t} = useT();
  const p = seg(t - c.at, 0.2, 0.55, lin);
  return (
    <Wrap c={c}>
      <svg width={size} height={size} viewBox="0 0 100 100" style={{filter: 'drop-shadow(0 12px 20px rgba(0,0,0,.3))'}}>
        <path d="M50 6 L86 20 V48 C86 72 70 88 50 95 C30 88 14 72 14 48 V20 Z" fill={GREEN} />
        <path d="M32 50 L46 64 L70 36" pathLength={1} fill="none" stroke="#fff" strokeWidth={9} strokeLinecap="round" strokeLinejoin="round" strokeDasharray="1 1" strokeDashoffset={1 - p} />
      </svg>
    </Wrap>
  );
};
