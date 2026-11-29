import React from 'react';
import {AbsoluteFill} from 'remotion';
import type {VideoStyleDefinition} from './types';

export const HybridTutorialBackdrop: React.FC<{frame: number; variant?: 'intro' | 'body'}> = ({
  frame,
  variant = 'body',
}) => {
  const shiftX = Math.sin(frame / 40) * 55;
  const shiftY = Math.cos(frame / 45) * 40;
  return (
    <AbsoluteFill
      style={{
        background:
          variant === 'intro'
            ? 'linear-gradient(155deg, #FAFCFF 0%, #EEF4FC 55%, #E0ECFA 100%)'
            : 'linear-gradient(145deg, #F4F8FE 0%, #E5EFFB 55%, #D5E6F8 100%)',
        overflow: 'hidden',
      }}
    >
      <div
        style={{
          position: 'absolute',
          right: -160 + shiftX,
          bottom: -180 + shiftY,
          width: 960,
          height: 960,
          borderRadius: 480,
          background: 'radial-gradient(circle, rgba(147, 197, 253, 0.28) 0%, rgba(147, 197, 253, 0) 70%)',
        }}
      />
      <div
        style={{
          position: 'absolute',
          left: -180 - shiftX * 0.7,
          top: -180 - shiftY * 0.7,
          width: 820,
          height: 820,
          borderRadius: 410,
          background: 'radial-gradient(circle, rgba(191, 219, 254, 0.30) 0%, rgba(191, 219, 254, 0) 70%)',
        }}
      />
    </AbsoluteFill>
  );
};

export const hybridTutorialStudio: VideoStyleDefinition = {
  id: 'hybrid_tutorial_studio',
  name: 'Hybrid Screen Tutorial Studio',
  palette: {
    canvasPrimary: 'linear-gradient(155deg, #FAFCFF 0%, #EEF4FC 55%, #E0ECFA 100%)',
    canvasSecondary: 'linear-gradient(145deg, #F4F8FE 0%, #E5EFFB 55%, #D5E6F8 100%)',
    ink: '#0F172A',
    muted: '#64748B',
    primary: '#1E6FB8',
    accent: '#1E6FB8',
    positive: '#1FB56B',
    negative: '#E0343B',
    highlight: '#E8FF2B',
  },
  Backdrop: HybridTutorialBackdrop,
};
