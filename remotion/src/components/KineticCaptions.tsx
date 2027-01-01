import React from 'react';
import { useCurrentFrame, useVideoConfig } from 'remotion';
import { DELTA_THEME } from '../theme';

export type WordTiming = {
  word: string;
  start: number;
  end: number;
};

export const KineticCaptions: React.FC<{
  words: WordTiming[];
  accentColor: string;
  audioStartFrame?: number;
  bottomOffset?: number;
  windowSize?: number;
  fontSize?: number;
}> = ({
  words,
  accentColor,
  audioStartFrame = 0,
  bottomOffset = 46,
  windowSize = 8,
  fontSize = 30,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  if (!words || words.length === 0) return null;
  const t = (frame - audioStartFrame) / fps;
  if (t < 0) return null;

  let activeIdx = -1;
  for (let i = 0; i < words.length; i++) {
    if (t >= words[i].start && t <= words[i].end + 0.18) {
      activeIdx = i;
      break;
    }
    if (t > words[i].end) activeIdx = i;
  }
  if (activeIdx < 0) return null;

  const pageStart = Math.floor(activeIdx / windowSize) * windowSize;
  const slice = words.slice(pageStart, pageStart + windowSize);

  return (
    <div
      style={{
        position: 'absolute',
        bottom: bottomOffset,
        left: 0,
        right: 0,
        display: 'flex',
        justifyContent: 'center',
        padding: '0 64px',
        pointerEvents: 'none',
        zIndex: 10,
      }}
    >
      <div
        style={{
          display: 'flex',
          flexWrap: 'wrap',
          justifyContent: 'center',
          gap: '8px 12px',
          padding: '12px 26px',
          borderRadius: 16,
          backgroundColor: 'rgba(7, 13, 25, 0.84)',
          border: `1px solid rgba(148, 163, 184, 0.22)`,
          boxShadow: '0 10px 30px rgba(0, 0, 0, 0.45)',
          maxWidth: 1320,
        }}
      >
        {slice.map((w, idx) => {
          const globalIdx = pageStart + idx;
          const isCurrent = globalIdx === activeIdx;
          const isPast = globalIdx < activeIdx;
          return (
            <span
              key={`${globalIdx}-${w.word}`}
              style={{
                fontFamily: DELTA_THEME.fontBody,
                fontSize,
                fontWeight: isCurrent ? 800 : 600,
                color: isCurrent
                  ? accentColor
                  : isPast
                  ? DELTA_THEME.textPrimary
                  : 'rgba(148, 163, 184, 0.55)',
                transform: isCurrent ? 'scale(1.08)' : 'scale(1)',
                display: 'inline-block',
                textShadow: isCurrent ? `0 0 18px ${accentColor}66` : 'none',
              }}
            >
              {w.word}
            </span>
          );
        })}
      </div>
    </div>
  );
};
