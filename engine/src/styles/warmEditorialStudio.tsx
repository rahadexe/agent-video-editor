import React from 'react';
import {AbsoluteFill} from 'remotion';
import type {VideoStyleDefinition} from './types';

export const WarmEditorialBackdrop: React.FC<{frame: number; variant?: 'intro' | 'body'}> = ({
  frame,
  variant = 'body',
}) => {
  const driftX = (frame * 0.35) % 44;
  const driftY = (frame * 0.22) % 44;
  return (
    <AbsoluteFill
      style={{
        background:
          variant === 'intro'
            ? 'linear-gradient(155deg, #FCF9F4 0%, #F6F0E6 55%, #EDE4D5 100%)'
            : 'linear-gradient(150deg, #FAF7F2 0%, #F4EEE3 55%, #EFE7DA 100%)',
        overflow: 'hidden',
      }}
    >
      <div
        style={{
          position: 'absolute',
          inset: -60,
          backgroundImage: 'radial-gradient(rgba(15, 23, 42, 0.075) 1.5px, transparent 1.5px)',
          backgroundSize: '44px 44px',
          transform: `translate3d(${driftX}px, ${driftY}px, 0)`,
        }}
      />
      <div
        style={{
          position: 'absolute',
          right: -180,
          bottom: -180,
          width: 900,
          height: 900,
          borderRadius: 450,
          background:
            variant === 'intro'
              ? 'radial-gradient(circle, rgba(225, 29, 72, 0.085) 0%, rgba(225, 29, 72, 0) 68%)'
              : 'radial-gradient(circle, rgba(4, 120, 87, 0.09) 0%, rgba(4, 120, 87, 0) 68%)',
        }}
      />
    </AbsoluteFill>
  );
};

export const warmEditorialStudio: VideoStyleDefinition = {
  id: 'warm_editorial_studio',
  name: 'Warm Editorial Light Studio',
  palette: {
    canvasPrimary: 'linear-gradient(155deg, #FCF9F4 0%, #F6F0E6 55%, #EDE4D5 100%)',
    canvasSecondary: 'linear-gradient(150deg, #FAF7F2 0%, #F4EEE3 55%, #EFE7DA 100%)',
    ink: '#0F172A',
    muted: '#64748B',
    primary: '#047857',
    accent: '#059669',
    positive: '#10B981',
    negative: '#E11D48',
  },
  Backdrop: WarmEditorialBackdrop,
};
