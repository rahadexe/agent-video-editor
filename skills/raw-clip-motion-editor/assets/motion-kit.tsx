// Motion kit: ready-made animated building blocks for Remotion. Copy to edit/src/motion-kit.tsx.
// Compose every motion-graphic beat from THESE; do not redraw elements from scratch or invent new boxes.
// All times are in frames, relative to the start of the beat's <Sequence>. No dependency except `remotion`.
// Never split Bangla text into letters; pass whole words as children.
import React from 'react';
import {Easing, interpolate, spring, useCurrentFrame, useVideoConfig} from 'remotion';

const clamp = {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'} as const;
export const ease = Easing.bezier(0.4, 0, 0.2, 1);
export const LEAD = 0.15; // seconds: visuals start this long before the spoken word

/** Which sync event is active. events = [{t, ...}] in seconds, beatStart in seconds. Returns step 0..n. */
export const useStep = (events: {t: number}[], beatStart: number) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  return events.filter((e) => frame >= Math.max(0, Math.round((e.t - LEAD - beatStart) * fps))).length;
};
/** Frame at which event i fires (use as `start` of any element). */
export const evFrame = (e: {t: number}, beatStart: number, fps: number) =>
  Math.max(0, Math.round((e.t - LEAD - beatStart) * fps));

/** Slow camera move over the whole beat: push-in (to > from) or pull-back, with optional pan in px. */
export const CameraRig: React.FC<{children: React.ReactNode; dur: number; from?: number; to?: number; panX?: number; panY?: number}> =
  ({children, dur, from = 1, to = 1.06, panX = 0, panY = 0}) => {
    const f = useCurrentFrame();
    const p = interpolate(f, [0, dur], [0, 1], {...clamp, easing: ease});
    return (
      <div style={{position: 'absolute', inset: 0, transform: `translate(${panX * p}px, ${panY * p}px) scale(${from + (to - from) * p})`}}>
        {children}
      </div>
    );
  };

/** Entrance: spring scale + fade (+ optional slide from dx,dy). */
export const Pop: React.FC<{children: React.ReactNode; start?: number; dx?: number; dy?: number; style?: React.CSSProperties}> =
  ({children, start = 0, dx = 0, dy = 0, style}) => {
    const f = useCurrentFrame();
    const {fps} = useVideoConfig();
    const s = spring({frame: f - start, fps, config: {damping: 14, stiffness: 120}});
    const o = interpolate(f - start, [0, 6], [0, 1], clamp);
    return <div style={{opacity: o, transform: `translate(${(1 - s) * dx}px, ${(1 - s) * dy}px) scale(${0.85 + 0.15 * s})`, ...style}}>{children}</div>;
  };

/** Idle motion: gentle float and tilt so no object is ever perfectly still. */
export const Float: React.FC<{children: React.ReactNode; amp?: number; tilt?: number; speed?: number; phase?: number; style?: React.CSSProperties}> =
  ({children, amp = 6, tilt = 1.5, speed = 1, phase = 0, style}) => {
    const f = useCurrentFrame();
    const {fps} = useVideoConfig();
    const t = (f / fps) * speed * Math.PI * 2 * 0.35 + phase;
    return <div style={{transform: `translateY(${Math.sin(t) * amp}px) rotate(${Math.sin(t * 0.8) * tilt}deg)`, ...style}}>{children}</div>;
  };

/** Number that counts up over `dur` frames. */
export const Counter: React.FC<{from?: number; to: number; start?: number; dur?: number; prefix?: string; suffix?: string; size?: number; color?: string; weight?: number}> =
  ({from = 0, to, start = 0, dur = 30, prefix = '', suffix = '', size = 140, color = '#0F172A', weight = 800}) => {
    const f = useCurrentFrame();
    const v = interpolate(f - start, [0, dur], [from, to], {...clamp, easing: Easing.out(Easing.cubic)});
    return <span style={{fontSize: size, fontWeight: weight, color, fontVariantNumeric: 'tabular-nums', lineHeight: 1}}>{prefix}{Math.round(v).toLocaleString('en-US')}{suffix}</span>;
  };

/** SVG path that draws itself. Put inside an <svg>. */
export const DrawPath: React.FC<{d: string; start?: number; dur?: number; color?: string; width?: number; cap?: 'round' | 'butt'}> =
  ({d, start = 0, dur = 14, color = '#1E6FB8', width = 10, cap = 'round'}) => {
    const f = useCurrentFrame();
    const p = interpolate(f - start, [0, dur], [0, 1], {...clamp, easing: ease});
    return <path d={d} pathLength={1} fill="none" stroke={color} strokeWidth={width} strokeLinecap={cap} strokeLinejoin="round" strokeDasharray={1} strokeDashoffset={1 - p} />;
  };

/** Tick that draws itself. */
export const Tick: React.FC<{start?: number; size?: number; color?: string}> = ({start = 0, size = 120, color = '#1FB56B'}) => (
  <svg width={size} height={size} viewBox="0 0 100 100"><DrawPath d="M20 54 L42 76 L82 28" start={start} dur={12} color={color} width={12} /></svg>
);
/** Red X that draws itself (use to cross something out). */
export const CrossX: React.FC<{start?: number; size?: number; color?: string}> = ({start = 0, size = 120, color = '#E0343B'}) => (
  <svg width={size} height={size} viewBox="0 0 100 100">
    <DrawPath d="M22 22 L78 78" start={start} dur={9} color={color} width={12} />
    <DrawPath d="M78 22 L22 78" start={start + 7} dur={9} color={color} width={12} />
  </svg>
);

/** Hub with spokes: lines draw from the hub to each node, a dot travels along each, nodes pop in. */
export const HubSpokes: React.FC<{hub: React.ReactNode; nodes: React.ReactNode[]; radius?: number; start?: number; stagger?: number; color?: string; size?: number}> =
  ({hub, nodes, radius = 330, start = 0, stagger = 8, color = '#1E6FB8', size = 900}) => {
    const f = useCurrentFrame();
    const c = size / 2;
    return (
      <div style={{position: 'relative', width: size, height: size}}>
        <svg width={size} height={size} style={{position: 'absolute', inset: 0}}>
          {nodes.map((_, i) => {
            const a = (i / nodes.length) * Math.PI * 2 - Math.PI / 2;
            const x = c + Math.cos(a) * radius, y = c + Math.sin(a) * radius;
            const s0 = start + i * stagger;
            const p = interpolate((f - s0 - 14) % 40, [0, 40], [0, 1], clamp);
            return (
              <g key={i}>
                <DrawPath d={`M${c} ${c} L${x} ${y}`} start={s0} dur={14} color={color} width={6} />
                {f > s0 + 14 && <circle cx={c + (x - c) * p} cy={c + (y - c) * p} r={9} fill={color} />}
              </g>
            );
          })}
        </svg>
        {nodes.map((n, i) => {
          const a = (i / nodes.length) * Math.PI * 2 - Math.PI / 2;
          return (
            <div key={i} style={{position: 'absolute', left: c + Math.cos(a) * radius, top: c + Math.sin(a) * radius, transform: 'translate(-50%,-50%)'}}>
              <Pop start={start + i * stagger + 10} dy={20}>{n}</Pop>
            </div>
          );
        })}
        <div style={{position: 'absolute', left: c, top: c, transform: 'translate(-50%,-50%)'}}><Pop start={start}>{hub}</Pop></div>
      </div>
    );
  };

/** Items orbit a centre. */
export const Orbit: React.FC<{center?: React.ReactNode; items: React.ReactNode[]; radius?: number; speed?: number; size?: number; start?: number}> =
  ({center, items, radius = 300, speed = 0.25, size = 800, start = 0}) => {
    const f = useCurrentFrame();
    const {fps} = useVideoConfig();
    const rot = ((f / fps) * speed * Math.PI * 2);
    return (
      <div style={{position: 'relative', width: size, height: size}}>
        <svg width={size} height={size} style={{position: 'absolute', inset: 0}}>
          <circle cx={size / 2} cy={size / 2} r={radius} fill="none" stroke="rgba(30,111,184,.35)" strokeWidth={3} strokeDasharray="10 14" />
        </svg>
        {items.map((it, i) => {
          const a = rot + (i / items.length) * Math.PI * 2;
          return <div key={i} style={{position: 'absolute', left: size / 2 + Math.cos(a) * radius, top: size / 2 + Math.sin(a) * radius, transform: 'translate(-50%,-50%)'}}><Pop start={start + i * 6} dy={0}>{it}</Pop></div>;
        })}
        <div style={{position: 'absolute', left: size / 2, top: size / 2, transform: 'translate(-50%,-50%)'}}><Pop start={start}>{center}</Pop></div>
      </div>
    );
  };

/** Waveform bars that move (deterministic, no randomness). */
export const Waveform: React.FC<{bars?: number; color?: string; height?: number; width?: number; start?: number}> =
  ({bars = 28, color = '#F0A070', height = 220, width = 700, start = 0}) => {
    const f = useCurrentFrame();
    const gap = width / bars;
    return (
      <svg width={width} height={height}>
        {Array.from({length: bars}).map((_, i) => {
          const amp = 0.25 + 0.75 * Math.abs(Math.sin(i * 1.7 + f * 0.22) * Math.cos(i * 0.6 + f * 0.11));
          const on = interpolate(f - start - i * 0.5, [0, 8], [0, 1], clamp);
          const h = height * amp * on;
          return <rect key={i} x={i * gap + gap * 0.2} y={(height - h) / 2} width={gap * 0.6} height={h} rx={gap * 0.3} fill={color} />;
        })}
      </svg>
    );
  };

/** Ring that fills to `value` (0-1). */
export const ProgressRing: React.FC<{value?: number; start?: number; dur?: number; size?: number; color?: string; track?: string; children?: React.ReactNode}> =
  ({value = 1, start = 0, dur = 40, size = 360, color = '#1E6FB8', track = 'rgba(15,23,42,.1)', children}) => {
    const f = useCurrentFrame();
    const p = interpolate(f - start, [0, dur], [0, value], {...clamp, easing: ease});
    const r = size / 2 - 18, C = 2 * Math.PI * r;
    return (
      <div style={{position: 'relative', width: size, height: size, display: 'flex', alignItems: 'center', justifyContent: 'center'}}>
        <svg width={size} height={size} style={{position: 'absolute', transform: 'rotate(-90deg)'}}>
          <circle cx={size / 2} cy={size / 2} r={r} stroke={track} strokeWidth={22} fill="none" />
          <circle cx={size / 2} cy={size / 2} r={r} stroke={color} strokeWidth={22} fill="none" strokeLinecap="round" strokeDasharray={C} strokeDashoffset={C * (1 - p)} />
        </svg>
        {children}
      </div>
    );
  };

/** Cursor that glides through points [{x,y,f}] (frames) and clicks at clickAt (frame). */
export const Cursor: React.FC<{points: {x: number; y: number; f: number}[]; clickAt?: number; color?: string}> =
  ({points, clickAt, color = '#1E6FB8'}) => {
    const f = useCurrentFrame();
    const fs = points.map((p) => p.f);
    const x = interpolate(f, fs, points.map((p) => p.x), {...clamp, easing: ease});
    const y = interpolate(f, fs, points.map((p) => p.y), {...clamp, easing: ease});
    const press = clickAt !== undefined ? interpolate(f - clickAt, [0, 4, 8], [1, 0.85, 1], clamp) : 1;
    const ring = clickAt !== undefined ? interpolate(f - clickAt, [0, 14], [0, 1], {...clamp, easing: Easing.out(Easing.quad)}) : 0;
    return (
      <div style={{position: 'absolute', left: x, top: y}}>
        {clickAt !== undefined && f >= clickAt && <div style={{position: 'absolute', left: -18 - 40 * ring, top: -18 - 40 * ring, width: 36 + 80 * ring, height: 36 + 80 * ring, borderRadius: '50%', border: `5px solid ${color}`, opacity: 1 - ring}} />}
        <svg width={64} height={64} viewBox="0 0 24 24" style={{transform: `scale(${press})`, filter: 'drop-shadow(0 4px 6px rgba(0,0,0,.25))'}}>
          <path d="M4 2 L4 19 L8.5 15 L11.5 22 L14 21 L11 14 L17 14 Z" fill="#fff" stroke="#0F172A" strokeWidth={1.4} strokeLinejoin="round" />
        </svg>
      </div>
    );
  };

/** Few faint shapes drifting with parallax: ambient life for the background. */
export const Particles: React.FC<{count?: number; color?: string}> = ({count = 8, color = 'rgba(30,111,184,.18)'}) => {
  const f = useCurrentFrame();
  const {width, height} = useVideoConfig();
  return (
    <div style={{position: 'absolute', inset: 0, overflow: 'hidden', pointerEvents: 'none'}}>
      {Array.from({length: count}).map((_, i) => {
        const depth = 0.4 + ((i * 37) % 10) / 12;
        const x = ((i * 211) % 100) / 100 * width, y = ((i * 131) % 100) / 100 * height;
        const s = 14 + ((i * 17) % 28);
        return <div key={i} style={{position: 'absolute', left: x + Math.sin(f / 60 + i) * 24 * depth, top: y - ((f * 0.4 * depth) % 80), width: s, height: s, borderRadius: i % 2 ? '50%' : 6, background: color}} />;
      })}
    </div>
  );
};

/** Phone or laptop frame that slides in, tilts, and holds any children (a screen recording, a clip, a chat). */
export const DeviceFrame: React.FC<{kind?: 'phone' | 'laptop'; children?: React.ReactNode; start?: number; tilt?: number; width?: number}> =
  ({kind = 'phone', children, start = 0, tilt = 6, width}) => {
    const w = width ?? (kind === 'phone' ? 380 : 900), h = kind === 'phone' ? w * 2.05 : w * 0.62;
    return (
      <Pop start={start} dx={140} dy={0}>
        <Float amp={5} tilt={1}>
          <div style={{transform: `perspective(1600px) rotateY(${-tilt}deg)`}}>
            <div style={{width: w, height: h, borderRadius: kind === 'phone' ? w * 0.13 : 22, background: '#0B1220', padding: kind === 'phone' ? 14 : 12, boxShadow: '0 40px 80px rgba(15,23,42,.35)'}}>
              <div style={{width: '100%', height: '100%', borderRadius: kind === 'phone' ? w * 0.1 : 12, background: '#EAF2FB', overflow: 'hidden'}}>{children}</div>
            </div>
            {kind === 'laptop' && <div style={{width: w * 1.12, height: 18, margin: '0 auto', transform: `translateX(-${w * 0.06}px)`, background: '#CBD5E1', borderRadius: '0 0 24px 24px'}} />}
          </div>
        </Float>
      </Pop>
    );
  };

/** Clip strips on tracks; clips snap in one after another, a playhead sweeps, optional cut line. */
export const Timeline: React.FC<{tracks?: number; clips?: number; start?: number; dur?: number; width?: number; cutAt?: number}> =
  ({tracks = 3, clips = 3, start = 0, dur = 60, width = 900, cutAt}) => {
    const f = useCurrentFrame();
    const colors = ['#1E6FB8', '#7C6CF0', '#F0A070', '#1FB56B'];
    const head = interpolate(f - start, [0, dur], [0, width], {...clamp, easing: ease});
    return (
      <div style={{position: 'relative', width, padding: 20, background: '#fff', borderRadius: 24, boxShadow: '0 24px 60px rgba(15,23,42,.18)'}}>
        {Array.from({length: tracks}).map((_, t) => (
          <div key={t} style={{position: 'relative', height: 60, marginBottom: 14}}>
            {Array.from({length: clips}).map((_, c) => {
              const w = (width - 40) / clips;
              return <div key={c} style={{position: 'absolute', left: c * w + 4, width: w - 8, height: 60, borderRadius: 12, background: colors[(t + c) % 4], opacity: interpolate(f - start - (t * clips + c) * 4, [0, 8], [0, 1], clamp), transform: `translateX(${interpolate(f - start - (t * clips + c) * 4, [0, 10], [60, 0], {...clamp, easing: ease})}px)`}} />;
            })}
          </div>
        ))}
        <div style={{position: 'absolute', top: 6, bottom: 6, left: 20 + head, width: 5, background: '#0F172A', borderRadius: 3}} />
        {cutAt !== undefined && f > cutAt && <div style={{position: 'absolute', top: 0, bottom: 0, left: width / 2, width: 4, background: '#E0343B', opacity: interpolate(f - cutAt, [0, 6], [0, 1], clamp)}} />}
      </div>
    );
  };

/** Padlock that closes with a snap and a glow pulse. */
export const Lock: React.FC<{closeAt?: number; size?: number; color?: string}> = ({closeAt = 12, size = 260, color = '#1FB56B'}) => {
  const f = useCurrentFrame();
  const lift = interpolate(f - closeAt, [0, 6], [-28, 0], {...clamp, easing: Easing.out(Easing.back(2))});
  const glow = interpolate(f - closeAt, [0, 10, 30], [0, 1, 0], clamp);
  return (
    <svg width={size} height={size} viewBox="0 0 100 100" style={{filter: `drop-shadow(0 0 ${24 * glow}px ${color})`}}>
      <path d={`M30 ${46 + lift} V32 a20 20 0 0 1 40 0 V${46 + lift}`} fill="none" stroke="#0F172A" strokeWidth={9} strokeLinecap="round" />
      <rect x={20} y={46} width={60} height={42} rx={10} fill={color} />
      <circle cx={50} cy={64} r={6} fill="#fff" />
    </svg>
  );
};

/** Clock whose hands sweep. */
export const Clock: React.FC<{start?: number; dur?: number; size?: number; turns?: number}> = ({start = 0, dur = 45, size = 300, turns = 1}) => {
  const f = useCurrentFrame();
  const a = interpolate(f - start, [0, dur], [0, 360 * turns], {...clamp, easing: ease});
  return (
    <svg width={size} height={size} viewBox="0 0 100 100">
      <circle cx={50} cy={50} r={44} fill="#fff" stroke="#0F172A" strokeWidth={5} />
      <line x1={50} y1={50} x2={50} y2={20} stroke="#0F172A" strokeWidth={5} strokeLinecap="round" transform={`rotate(${a / 12} 50 50)`} />
      <line x1={50} y1={50} x2={50} y2={12} stroke="#E0343B" strokeWidth={3} strokeLinecap="round" transform={`rotate(${a} 50 50)`} />
      <circle cx={50} cy={50} r={4} fill="#0F172A" />
    </svg>
  );
};

/** Map pin that drops and bounces, with a pulse ring. */
export const Pin: React.FC<{dropAt?: number; size?: number; color?: string}> = ({dropAt = 0, size = 220, color = '#E0343B'}) => {
  const f = useCurrentFrame();
  const {fps} = useVideoConfig();
  const s = spring({frame: f - dropAt, fps, config: {damping: 8, stiffness: 140}});
  const ring = interpolate((f - dropAt - 10) % 40, [0, 40], [0, 1], clamp);
  return (
    <div style={{position: 'relative', width: size, height: size * 1.4}}>
      <div style={{position: 'absolute', left: size * 0.1, bottom: 0, width: size * 0.8, height: size * 0.25, borderRadius: '50%', border: `5px solid ${color}`, opacity: f > dropAt + 10 ? 1 - ring : 0, transform: `scale(${0.5 + ring})`}} />
      <svg width={size} height={size * 1.2} viewBox="0 0 100 120" style={{position: 'absolute', top: -(1 - s) * 220, opacity: interpolate(f - dropAt, [0, 4], [0, 1], clamp)}}>
        <path d="M50 112 C20 72 14 58 14 42 a36 36 0 0 1 72 0 C86 58 80 72 50 112 Z" fill={color} />
        <circle cx={50} cy={42} r={14} fill="#fff" />
      </svg>
    </div>
  );
};

/** Chat bubbles that pop in one after another; `texts` are short labels (whole words). */
export const Bubbles: React.FC<{texts: string[]; start?: number; gap?: number; accent?: string; size?: number}> =
  ({texts, start = 0, gap = 18, accent = '#1E6FB8', size = 44}) => (
    <div style={{display: 'flex', flexDirection: 'column', gap: 16}}>
      {texts.map((t, i) => (
        <Pop key={i} start={start + i * gap} dy={24}>
          <div style={{alignSelf: i % 2 ? 'flex-end' : 'flex-start', marginLeft: i % 2 ? 120 : 0, marginRight: i % 2 ? 0 : 120, padding: '18px 30px', borderRadius: 32, background: i % 2 ? accent : '#fff', color: i % 2 ? '#fff' : '#0F172A', fontSize: size, fontWeight: 700, boxShadow: '0 10px 30px rgba(15,23,42,.12)'}}>{t}</div>
        </Pop>
      ))}
    </div>
  );
