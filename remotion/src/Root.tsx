import React from 'react';
import { Composition, staticFile } from 'remotion';
import { DeltaProofEpisode, type EpisodeProps, type SceneSpec } from './compositions/DeltaProofEpisode';
import { DeltaProofShort, type ShortProps } from './compositions/DeltaProofShort';
import sampleEpisode from '../../episodes/001-why-airlines-are-banks/storyboard.json';

export const RemotionRoot: React.FC = () => {
  const defaultLongFrames = 60 + sampleEpisode.scenes.length * 180 + 60;
  const defaultShortScenes = sampleEpisode.scenes.slice(0, 2) as SceneSpec[];
  const defaultShortFrames = defaultShortScenes.length * 300;

  return (
    <>
      <Composition<any, EpisodeProps>
        id="DeltaProofLong"
        component={DeltaProofEpisode}
        durationInFrames={defaultLongFrames}
        fps={30}
        width={1920}
        height={1080}
        defaultProps={{
          title: sampleEpisode.metadata.title,
          scenes: sampleEpisode.scenes as SceneSpec[],
          audioFile: '',
          words: [],
          introFrames: 60,
          outroFrames: 60,
        }}
        calculateMetadata={({ props }) => {
          const intro = props.introFrames ?? 60;
          const outro = props.outroFrames ?? 60;
          const sceneTotal = props.scenes.reduce((acc, s) => acc + (s.durationInFrames ?? 180), 0);
          return {
            durationInFrames: Math.max(30, intro + sceneTotal + outro),
            props: {
              ...props,
              audioUrl: props.audioFile ? staticFile(props.audioFile) : props.audioUrl,
            },
          };
        }}
      />
      <Composition<any, ShortProps>
        id="DeltaProofShort"
        component={DeltaProofShort}
        durationInFrames={defaultShortFrames}
        fps={30}
        width={1080}
        height={1920}
        defaultProps={{
          hookHeadline: sampleEpisode.shorts[0].hook_headline,
          ctaLine: sampleEpisode.shorts[0].cta_line,
          scenes: defaultShortScenes,
          audioFile: '',
          words: [],
        }}
        calculateMetadata={({ props }) => {
          const total = props.scenes.reduce((acc, s) => acc + (s.durationInFrames ?? 300), 0);
          return {
            durationInFrames: Math.max(30, total),
            props: {
              ...props,
              audioUrl: props.audioFile ? staticFile(props.audioFile) : props.audioUrl,
            },
          };
        }}
      />
    </>
  );
};
