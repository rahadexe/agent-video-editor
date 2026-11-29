import React from 'react';
import {AbsoluteFill, Easing, interpolate, spring, useCurrentFrame, useVideoConfig} from 'remotion';
import {CleanLightBackdrop} from '../../styles';

const STAGES = [
  {num: '01', title: 'Raw Cut', sub: 'Silences & retakes removed'},
  {num: '02', title: 'Beat EDL', sub: 'Transcript synced to frames'},
  {num: '03', title: 'Motion Studio', sub: '1080p / 4K Remotion render'},
];

export const StarterDemo: React.FC = () => {
  const frame = useCurrentFrame();
  const {fps, width, height} = useVideoConfig();
  const isVertical = height > width;

  const titleEnter = spring({frame, fps, config: {damping: 20, stiffness: 140}});
  const scalePush = interpolate(frame, [0, 150], [1.0, 1.035], {
    extrapolateRight: 'clamp',
    easing: Easing.out(Easing.quad),
  });

  return (
    <AbsoluteFill style={{fontFamily: 'Inter, system-ui, -apple-system, sans-serif'}}>
      <CleanLightBackdrop frame={frame} variant="intro" />
      <AbsoluteFill
        style={{
          transform: `scale(${scalePush})`,
          display: 'flex',
          flexDirection: 'column',
          alignItems: 'center',
          justifyContent: 'center',
          padding: isVertical ? '120px 72px' : '80px 120px',
          gap: isVertical ? 56 : 48,
        }}
      >
        <div
          style={{
            textAlign: 'center',
            opacity: interpolate(titleEnter, [0, 1], [0, 1]),
            transform: `translate3d(0, ${interpolate(titleEnter, [0, 1], [32, 0])}px, 0)`,
          }}
        >
          <div
            style={{
              display: 'inline-flex',
              alignItems: 'center',
              gap: 10,
              padding: '10px 22px',
              borderRadius: 999,
              background: 'rgba(30, 111, 184, 0.10)',
              color: '#1E6FB8',
              fontSize: isVertical ? 24 : 20,
              fontWeight: 700,
              letterSpacing: '0.06em',
              textTransform: 'uppercase',
              marginBottom: 24,
            }}
          >
            <svg width="16" height="16" viewBox="0 0 16 16" fill="none">
              <circle cx="8" cy="8" r="6" fill="#1E6FB8" />
            </svg>
            Zero-Asset Starter Composition
          </div>
          <div
            style={{
              fontSize: isVertical ? 84 : 92,
              fontWeight: 800,
              color: '#0F172A',
              letterSpacing: '-0.035em',
              lineHeight: 1.04,
            }}
          >
            Agent Video Editor
          </div>
          <div
            style={{
              marginTop: 18,
              fontSize: isVertical ? 32 : 28,
              fontWeight: 500,
              color: '#64748B',
            }}
          >
            Drop raw footage. Let your AI agent cut, animate &amp; render.
          </div>
        </div>

        <div
          style={{
            display: 'flex',
            flexDirection: isVertical ? 'column' : 'row',
            gap: 28,
            width: isVertical ? '100%' : 'auto',
          }}
        >
          {STAGES.map((stage, i) => {
            const p = spring({
              frame: Math.max(0, frame - (16 + i * 12)),
              fps,
              config: {damping: 20, stiffness: 150},
            });
            return (
              <div
                key={stage.num}
                style={{
                  width: isVertical ? '100%' : 360,
                  padding: '32px 34px',
                  borderRadius: 28,
                  background: 'rgba(255, 255, 255, 0.88)',
                  border: '1.5px solid rgba(15, 23, 42, 0.08)',
                  boxShadow: '0 22px 48px rgba(15, 23, 42, 0.08)',
                  opacity: interpolate(p, [0, 1], [0, 1]),
                  transform: `translate3d(0, ${interpolate(p, [0, 1], [36, 0])}px, 0)`,
                }}
              >
                <div style={{fontSize: 22, fontWeight: 800, color: '#1E6FB8', marginBottom: 10}}>
                  {stage.num}
                </div>
                <div style={{fontSize: 34, fontWeight: 800, color: '#0F172A', letterSpacing: '-0.02em'}}>
                  {stage.title}
                </div>
                <div style={{fontSize: 22, fontWeight: 500, color: '#64748B', marginTop: 8}}>
                  {stage.sub}
                </div>
              </div>
            );
          })}
        </div>
      </AbsoluteFill>
    </AbsoluteFill>
  );
};
