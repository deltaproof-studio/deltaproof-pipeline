import React from 'react';
import { AbsoluteFill, Audio, Sequence, useCurrentFrame, useVideoConfig } from 'remotion';
import { DELTA_THEME } from '../theme';
import { IntroCard, OutroCard, ParallaxGrid, WatermarkChrome } from '../components/BrandChrome';
import { KineticCaptions, type WordTiming } from '../components/KineticCaptions';
import {
  AnimatedCurveScene,
  ComparisonChartScene,
  HeroMetricScene,
  MonteCarloPathsScene,
  StepMathScene,
} from '../components/AnimatedScenes';

export interface DataPoint {
  label: string;
  value: number;
  unit?: string;
}

export interface SceneSpec {
  id: string;
  title: string;
  narration: string;
  visual_type: string;
  accent_color: string;
  on_screen_metric?: string;
  on_screen_subtext?: string;
  data_points?: DataPoint[];
  source_citation?: string;
  durationInFrames?: number;
}

export type EpisodeProps = {
  title: string;
  scenes: SceneSpec[];
  audioUrl?: string;
  audioFile?: string;
  words?: WordTiming[];
  introFrames?: number;
  outroFrames?: number;
};

const SceneRenderer: React.FC<{ scene: SceneSpec; durationInFrames: number; compact?: boolean }> = ({
  scene,
  durationInFrames,
  compact = false,
}) => {
  switch (scene.visual_type) {
    case 'curve_simulation':
      return <AnimatedCurveScene scene={scene} durationInFrames={durationInFrames} compact={compact} />;
    case 'monte_carlo':
      return <MonteCarloPathsScene scene={scene} durationInFrames={durationInFrames} compact={compact} />;
    case 'step_math':
    case 'flow_diagram':
      return <StepMathScene scene={scene} durationInFrames={durationInFrames} compact={compact} />;
    case 'bar_comparison':
      return <ComparisonChartScene scene={scene} durationInFrames={durationInFrames} compact={compact} />;
    default:
      return <HeroMetricScene scene={scene} durationInFrames={durationInFrames} compact={compact} />;
  }
};

export const DeltaProofEpisode: React.FC<EpisodeProps> = ({
  title,
  scenes,
  audioUrl,
  words = [],
  introFrames = 60,
  outroFrames = 60,
}) => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();
  const globalProgress = frame / Math.max(1, durationInFrames - 1);

  let cursor = introFrames;
  const scheduled = scenes.map((scene, idx) => {
    const dur = scene.durationInFrames ?? 180;
    const from = cursor;
    cursor += dur;
    return { scene, idx, from, dur };
  });

  const activeEntry = scheduled.find((s) => frame >= s.from && frame < s.from + s.dur);
  const currentAccent = activeEntry ? activeEntry.scene.accent_color : DELTA_THEME.primarySky;

  return (
    <AbsoluteFill style={{ backgroundColor: DELTA_THEME.bgObsidian }}>
      {audioUrl ? (
        <Sequence from={introFrames}>
          <Audio src={audioUrl} />
        </Sequence>
      ) : null}

      {/* 2s Animated Intro */}
      <Sequence from={0} durationInFrames={introFrames}>
        <IntroCard title={title} />
      </Sequence>

      {/* Main Animated Scenes */}
      {scheduled.map(({ scene, idx, from, dur }) => (
        <Sequence key={scene.id} from={from} durationInFrames={dur}>
          <ParallaxGrid accentColor={scene.accent_color} />
          <SceneRenderer scene={scene} durationInFrames={dur} />
          <WatermarkChrome
            sceneIndex={idx}
            totalScenes={scenes.length}
            sceneTitle={scene.title}
            accentColor={scene.accent_color}
            globalProgress={globalProgress}
          />
        </Sequence>
      ))}

      {/* Word-synced lower-third kinetic captions */}
      <KineticCaptions words={words} accentColor={currentAccent} audioStartFrame={introFrames} bottomOffset={34} windowSize={9} fontSize={28} />

      {/* 2s Animated Outro */}
      <Sequence from={cursor} durationInFrames={outroFrames}>
        <OutroCard />
      </Sequence>
    </AbsoluteFill>
  );
};
