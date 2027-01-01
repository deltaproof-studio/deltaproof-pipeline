import React from 'react';
import { AbsoluteFill, Audio, Sequence, interpolate, spring, useCurrentFrame, useVideoConfig } from 'remotion';
import { DELTA_THEME } from '../theme';
import type { SceneSpec } from './DeltaProofEpisode';

export type ShortProps = {
  hookHeadline: string;
  ctaLine: string;
  scenes: SceneSpec[];
  audioUrl?: string;
  audioFile?: string;
};

const ShortBeat: React.FC<{ hookHeadline: string; scene: SceneSpec }> = ({ hookHeadline, scene }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const pop = spring({ frame, fps, config: { damping: 14, stiffness: 150 } });
  const scale = interpolate(pop, [0, 1], [0.92, 1]);

  return (
    <AbsoluteFill
      style={{
        backgroundColor: DELTA_THEME.bgObsidian,
        backgroundImage: `linear-gradient(${DELTA_THEME.gridLine} 1px, transparent 1px), linear-gradient(90deg, ${DELTA_THEME.gridLine} 1px, transparent 1px)`,
        backgroundSize: '54px 54px',
        padding: '240px 72px 260px',
        justifyContent: 'space-between',
        fontFamily: DELTA_THEME.fontBody,
      }}
    >
      {/* Upper safe-zone curiosity hook for muted scrollers */}
      <div
        style={{
          fontFamily: DELTA_THEME.fontDisplay,
          fontSize: 56,
          fontWeight: 700,
          lineHeight: 1.12,
          color: DELTA_THEME.primarySky,
          textTransform: 'uppercase',
          letterSpacing: -1,
        }}
      >
        {hookHeadline}
      </div>

      <div style={{ transform: `scale(${scale})` }}>
        {scene.on_screen_metric && (
          <div
            style={{
              fontFamily: DELTA_THEME.fontDisplay,
              fontSize: 112,
              fontWeight: 700,
              color: scene.accent_color,
              lineHeight: 1.0,
              marginBottom: 24,
            }}
          >
            {scene.on_screen_metric}
          </div>
        )}
        <div
          style={{
            fontSize: 40,
            lineHeight: 1.38,
            color: DELTA_THEME.textPrimary,
            fontWeight: 600,
          }}
        >
          {scene.on_screen_subtext || scene.narration}
        </div>
      </div>

      <div
        style={{
          fontFamily: DELTA_THEME.fontMono,
          fontSize: 24,
          color: DELTA_THEME.accentMint,
        }}
      >
        @DeltaProof
      </div>
    </AbsoluteFill>
  );
};

export const DeltaProofShort: React.FC<ShortProps> = ({ hookHeadline, scenes, audioUrl }) => {
  let cursor = 0;
  return (
    <AbsoluteFill style={{ backgroundColor: DELTA_THEME.bgObsidian }}>
      {audioUrl ? <Audio src={audioUrl} /> : null}
      {scenes.map((scene) => {
        const dur = scene.durationInFrames ?? 150;
        const from = cursor;
        cursor += dur;
        return (
          <Sequence key={scene.id} from={from} durationInFrames={dur}>
            <ShortBeat hookHeadline={hookHeadline} scene={scene} />
          </Sequence>
        );
      })}
    </AbsoluteFill>
  );
};
