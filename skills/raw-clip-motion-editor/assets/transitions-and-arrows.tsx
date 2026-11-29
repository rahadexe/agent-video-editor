import React from 'react';
import {AbsoluteFill, Easing, interpolate, spring, useCurrentFrame, useVideoConfig} from 'remotion';

/**
 * Reusable Production Transition & RAW Arrow Primitives
 * Copy into `edit/src/` alongside `motion-primitives.tsx` and `motion-kit.tsx`.
 */

export const TRANSITION_FRAMES = 12;

/**
 * Smooth 12-frame (0.40s) studio transition for every MG <-> RAW handoff.
 * - Extend the outgoing <Sequence> by `TRANSITION_FRAMES` underneath (`zIndex: idx + 1`).
 * - Keep incoming RAW <Sequence> at exact `from = Math.round(seg.start * fps)` so
 *   <OffthreadVideo startFrom={from}> stays 100% lip-synced.
 */
export const TransitionWrapper: React.FC<{
  kind: 'RAW' | 'MG';
  enterTransition: boolean;
  exitTransition: boolean;
  baseDur: number;
  children: React.ReactNode;
}> = ({kind, enterTransition, exitTransition, baseDur, children}) => {
  const frame = useCurrentFrame();
  const easeOut = Easing.out(Easing.cubic);

  let opacity = 1;
  let scale = 1;
  let ty = 0;
  let radius = 0;
  let shadow = 'none';

  if (enterTransition && frame < TRANSITION_FRAMES) {
    const p = interpolate(frame, [0, TRANSITION_FRAMES], [0, 1], {
      extrapolateLeft: 'clamp',
      extrapolateRight: 'clamp',
      easing: easeOut,
    });
    if (kind === 'RAW') {
      opacity = interpolate(p, [0, 0.55, 1], [0, 0.95, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
      scale = 0.93 + 0.07 * p;
      ty = (1 - p) * 28;
      radius = Math.round((1 - p) * 28);
      shadow = `0 ${Math.round((1 - p) * 32)}px ${Math.round((1 - p) * 70)}px rgba(15, 23, 42, ${(1 - p) * 0.28})`;
    } else {
      opacity = p;
      scale = 1.025 - 0.025 * p;
    }
  } else if (exitTransition && frame >= baseDur) {
    const outP = interpolate(frame, [baseDur, baseDur + TRANSITION_FRAMES], [0, 1], {
      extrapolateLeft: 'clamp',
      extrapolateRight: 'clamp',
      easing: easeOut,
    });
    scale = 1 - 0.03 * outP;
    opacity = 1 - 0.65 * outP;
  }

  return (
    <AbsoluteFill
      style={{
        opacity,
        transform: `translateY(${ty}px) scale(${scale})`,
        borderRadius: radius,
        overflow: 'hidden',
        boxShadow: shadow,
      }}
    >
      {children}
    </AbsoluteFill>
  );
};

/**
 * Curved Tapered Red-and-White SVG Arrow for RAW tutorial callouts.
 * Always calibrate targetX/targetY visually on the exact extracted raw frame!
 */
export const CurvedRedArrow: React.FC<{
  targetX: number;
  targetY: number;
  fromDir?: 'left' | 'top-left' | 'top-right' | 'right';
  localFrame: number;
  startFrame: number;
  endFrame: number;
}> = ({targetX, targetY, fromDir = 'left', localFrame, startFrame, endFrame}) => {
  const {fps} = useVideoConfig();
  const elapsed = Math.max(0, localFrame - startFrame);
  const remain = Math.max(0, endFrame - localFrame);

  const pop = spring({frame: elapsed, fps, config: {damping: 14, stiffness: 170}});
  const fadeOut = interpolate(remain, [0, 7], [0, 1], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  });
  const opacity = Math.min(1, pop * 1.4) * fadeOut;
  const bob = Math.sin(elapsed / 3.5) * 6;

  let angleDeg = 0;
  let offsetX = -8 + bob;
  let offsetY = -4 + bob * 0.35;

  if (fromDir === 'top-left') {
    angleDeg = 28;
    offsetX = -6 + bob * 0.8;
    offsetY = -6 + bob * 0.8;
  } else if (fromDir === 'top-right') {
    angleDeg = 128;
    offsetX = 6 - bob * 0.8;
    offsetY = -6 + bob * 0.8;
  } else if (fromDir === 'right') {
    angleDeg = 165;
    offsetX = 8 - bob;
    offsetY = -4;
  }

  return (
    <div
      style={{
        position: 'absolute',
        left: targetX - 130 + offsetX,
        top: targetY - 82 + offsetY,
        width: 140,
        height: 110,
        transformOrigin: '130px 82px',
        transform: `rotate(${angleDeg}deg) scale(${0.65 + 0.35 * pop})`,
        opacity,
        pointerEvents: 'none',
        zIndex: 40,
        filter: 'drop-shadow(0px 8px 14px rgba(15, 23, 42, 0.38))',
      }}
    >
      <svg width="140" height="110" viewBox="0 0 140 110">
        <path
          d="M 16 18 C 46 14, 82 32, 104 60 L 117 47 L 130 82 L 92 84 L 101 70 C 78 46, 46 26, 16 18 Z"
          fill="#E60023"
          stroke="#FFFFFF"
          strokeWidth="4.5"
          strokeLinejoin="round"
          strokeLinecap="round"
        />
      </svg>
    </div>
  );
};

/**
 * Group beats marked `continues: true` into single unbroken chains so evolving scenes
 * never unmount, reset, or flash between adjacent beats.
 */
export function groupBeatChains(beats: {continues?: boolean}[]): {startIdx: number; endIdx: number}[] {
  const chains: {startIdx: number; endIdx: number}[] = [];
  for (let i = 0; i < beats.length; i++) {
    if (i > 0 && beats[i].continues && chains.length > 0) {
      chains[chains.length - 1].endIdx = i;
    } else {
      chains.push({startIdx: i, endIdx: i});
    }
  }
  return chains;
}
