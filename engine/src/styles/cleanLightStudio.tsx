import React from 'react';
import {AbsoluteFill} from 'remotion';
import type {VideoStyleDefinition} from './types';

export const CleanLightBackdrop: React.FC<{frame: number; variant?: 'intro' | 'body'}> = ({
  frame,
  variant = 'body',
}) => {
  const shiftX = Math.sin(frame / 46) * 52;
  const shiftY = Math.cos(frame / 52) * 38;
  return (
    <AbsoluteFill
      style={{
        background:
          variant === 'intro'
            ? 'linear-gradient(155deg, #FAFCFF 0%, #EEF4FC 55%, #E0ECFA 100%)'
            : 'linear-gradient(145deg, #F5F9FF 0%, #E7F0FC 55%, #D8E8FA 100%)',
        overflow: 'hidden',
      }}
    >
      <div
        style={{
          position: 'absolute',
          right: -180 + shiftX,
          bottom: -200 + shiftY,
          width: 980,
          height: 980,
          borderRadius: 490,
          background: 'radial-gradient(circle, rgba(147, 197, 253, 0.28) 0%, rgba(147, 197, 253, 0) 70%)',
        }}
      />
      <div
        style={{
          position: 'absolute',
          left: -190 - shiftX * 0.7,
          top: -190 - shiftY * 0.7,
          width: 860,
          height: 860,
          borderRadius: 430,
          background: 'radial-gradient(circle, rgba(191, 219, 254, 0.30) 0%, rgba(191, 219, 254, 0) 70%)',
        }}
      />
    </AbsoluteFill>
  );
};

export const cleanLightStudio: VideoStyleDefinition = {
  id: 'clean_light_studio',
  name: 'Clean Light Studio Minimal',
  palette: {
    canvasPrimary: 'linear-gradient(155deg, #FAFCFF 0%, #EEF4FC 55%, #E0ECFA 100%)',
    canvasSecondary: 'linear-gradient(145deg, #F5F9FF 0%, #E7F0FC 55%, #D8E8FA 100%)',
    ink: '#0F172A',
    muted: '#64748B',
    primary: '#1E6FB8',
    accent: '#D97757',
    positive: '#10B981',
    negative: '#E0343B',
  },
  Backdrop: CleanLightBackdrop,
};
