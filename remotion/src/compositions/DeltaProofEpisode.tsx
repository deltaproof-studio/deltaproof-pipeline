import React from 'react';
import { AbsoluteFill, Audio, Sequence, interpolate, spring, useCurrentFrame, useVideoConfig } from 'remotion';
import { DELTA_THEME } from '../theme';

export interface SceneSpec {
  id: string;
  title: string;
  narration: string;
  visual_type: string;
  accent_color: string;
  on_screen_metric?: string;
  on_screen_subtext?: string;
  source_citation?: string;
  durationInFrames?: number;
}

export type EpisodeProps = {
  title: string;
  scenes: SceneSpec[];
  audioUrl?: string;
  audioFile?: string;
};

const SceneCard: React.FC<{ scene: SceneSpec }> = ({ scene }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const enter = spring({ frame, fps, config: { damping: 18, stiffness: 120 } });
  const opacity = interpolate(frame, [0, 12], [0, 1], { extrapolateRight: 'clamp' });
  const translateY = interpolate(enter, [0, 1], [36, 0]);

  return (
    <AbsoluteFill
      style={{
        backgroundColor: DELTA_THEME.bgObsidian,
        backgroundImage: `linear-gradient(${DELTA_THEME.gridLine} 1px, transparent 1px), linear-gradient(90deg, ${DELTA_THEME.gridLine} 1px, transparent 1px)`,
        backgroundSize: '64px 64px',
        padding: '96px 120px',
        justifyContent: 'center',
        fontFamily: DELTA_THEME.fontBody,
      }}
    >
      <div style={{ opacity, transform: `translateY(${translateY}px)` }}>
        <div
          style={{
            fontFamily: DELTA_THEME.fontMono,
            fontSize: 22,
            color: scene.accent_color,
            letterSpacing: 2,
            textTransform: 'uppercase',
            marginBottom: 20,
          }}
        >
          DELTAPROOF // {scene.title}
        </div>
        {scene.on_screen_metric && (
          <div
            style={{
              fontFamily: DELTA_THEME.fontDisplay,
              fontSize: 128,
              fontWeight: 700,
              color: DELTA_THEME.textPrimary,
              lineHeight: 1.02,
              letterSpacing: -3,
              marginBottom: 24,
            }}
          >
            {scene.on_screen_metric}
          </div>
        )}
        <div
          style={{
            fontSize: 38,
            lineHeight: 1.4,
            color: DELTA_THEME.textSecondary,
            maxWidth: 1180,
          }}
        >
          {scene.on_screen_subtext || scene.narration}
        </div>
      </div>

      {scene.source_citation && (
        <div
          style={{
            position: 'absolute',
            bottom: 48,
            left: 120,
            fontFamily: DELTA_THEME.fontMono,
            fontSize: 20,
            color: DELTA_THEME.textMuted,
          }}
        >
          Source: {scene.source_citation}
        </div>
      )}
    </AbsoluteFill>
  );
};

export const DeltaProofEpisode: React.FC<EpisodeProps> = ({ scenes, audioUrl }) => {
  let cursor = 0;
  return (
    <AbsoluteFill style={{ backgroundColor: DELTA_THEME.bgObsidian }}>
      {audioUrl ? <Audio src={audioUrl} /> : null}
      {scenes.map((scene) => {
        const dur = scene.durationInFrames ?? 180;
        const from = cursor;
        cursor += dur;
        return (
          <Sequence key={scene.id} from={from} durationInFrames={dur}>
            <SceneCard scene={scene} />
          </Sequence>
        );
      })}
    </AbsoluteFill>
  );
};
