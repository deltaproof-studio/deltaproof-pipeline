import React from 'react';
import { AbsoluteFill, Audio, Sequence, useCurrentFrame, useVideoConfig } from 'remotion';
import { DELTA_THEME } from '../theme';
import { DeltaProofLogo, ParallaxGrid } from '../components/BrandChrome';
import { KineticCaptions, type WordTiming } from '../components/KineticCaptions';
import {
  AnimatedCurveScene,
  ComparisonChartScene,
  HeroMetricScene,
  MonteCarloPathsScene,
  StepMathScene,
} from '../components/AnimatedScenes';
import type { SceneSpec } from './DeltaProofEpisode';

export type ShortProps = {
  hookHeadline: string;
  ctaLine: string;
  scenes: SceneSpec[];
  audioUrl?: string;
  audioFile?: string;
  words?: WordTiming[];
};

const renderShortVisual = (scene: SceneSpec, durationInFrames: number) => {
  switch (scene.visual_type) {
    case 'curve_simulation':
      return <AnimatedCurveScene scene={scene} durationInFrames={durationInFrames} compact />;
    case 'monte_carlo':
      return <MonteCarloPathsScene scene={scene} durationInFrames={durationInFrames} compact />;
    case 'step_math':
    case 'flow_diagram':
      return <StepMathScene scene={scene} durationInFrames={durationInFrames} compact />;
    case 'bar_comparison':
      return <ComparisonChartScene scene={scene} durationInFrames={durationInFrames} compact />;
    default:
      return <HeroMetricScene scene={scene} durationInFrames={durationInFrames} compact />;
  }
};

export const DeltaProofShort: React.FC<ShortProps> = ({
  hookHeadline,
  ctaLine,
  scenes,
  audioUrl,
  words = [],
}) => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();
  const progress = frame / Math.max(1, durationInFrames - 1);

  let cursor = 0;
  const scheduled = scenes.map((scene) => {
    const dur = scene.durationInFrames ?? 300;
    const from = cursor;
    cursor += dur;
    return { scene, from, dur };
  });
  const active = scheduled.find((s) => frame >= s.from && frame < s.from + s.dur);
  const accent = active ? active.scene.accent_color : DELTA_THEME.primarySky;

  return (
    <AbsoluteFill style={{ backgroundColor: DELTA_THEME.bgObsidian }}>
      {audioUrl ? <Audio src={audioUrl} /> : null}

      {scheduled.map(({ scene, from, dur }) => (
        <Sequence key={scene.id} from={from} durationInFrames={dur}>
          <ParallaxGrid accentColor={scene.accent_color} gridSize={54} />
          {renderShortVisual(scene, dur)}
        </Sequence>
      ))}

      {/* Upper safe-zone hook (y: 120..300) */}
      <div
        style={{
          position: 'absolute',
          top: 126,
          left: 56,
          right: 56,
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          gap: 18,
          padding: '16px 24px',
          borderRadius: 18,
          backgroundColor: 'rgba(15, 23, 42, 0.86)',
          border: `1px solid ${accent}66`,
        }}
      >
        <div
          style={{
            fontFamily: DELTA_THEME.fontDisplay,
            fontSize: 36,
            fontWeight: 700,
            lineHeight: 1.12,
            color: DELTA_THEME.textPrimary,
            textTransform: 'uppercase',
            letterSpacing: -0.5,
          }}
        >
          {hookHeadline}
        </div>
        <DeltaProofLogo size={54} />
      </div>

      {/* Word-by-word kinetic karaoke captions in Shorts safe zone */}
      <KineticCaptions words={words} accentColor={accent} bottomOffset={328} windowSize={5} fontSize={44} />

      {/* Bottom CTA + Progress */}
      <div
        style={{
          position: 'absolute',
          bottom: 266,
          left: 56,
          right: 56,
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
          fontFamily: DELTA_THEME.fontMono,
          fontSize: 22,
          color: DELTA_THEME.accentMint,
        }}
      >
        <span>@DeltaProof</span>
        <span style={{ color: DELTA_THEME.textMuted, fontSize: 18 }}>{ctaLine}</span>
      </div>

      <div style={{ position: 'absolute', bottom: 0, left: 0, right: 0, height: 8, backgroundColor: 'rgba(30,41,59,0.9)' }}>
        <div style={{ height: '100%', width: `${progress * 100}%`, backgroundColor: accent }} />
      </div>
    </AbsoluteFill>
  );
};
