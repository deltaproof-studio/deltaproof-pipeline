import React from 'react';
import { Composition } from 'remotion';
import { DeltaProofEpisode } from './compositions/DeltaProofEpisode';
import { DeltaProofShort } from './compositions/DeltaProofShort';
import sampleEpisode from '../../episodes/001-why-airlines-are-banks/storyboard.json';

export const RemotionRoot: React.FC = () => {
  const longFrames = sampleEpisode.scenes.length * 180;
  const shortScenes = sampleEpisode.scenes.slice(0, 2);
  const shortFrames = shortScenes.length * 150;

  return (
    <>
      <Composition
        id="DeltaProofLong"
        component={DeltaProofEpisode}
        durationInFrames={longFrames}
        fps={30}
        width={1920}
        height={1080}
        defaultProps={{
          title: sampleEpisode.metadata.title,
          scenes: sampleEpisode.scenes,
        }}
      />
      <Composition
        id="DeltaProofShort"
        component={DeltaProofShort}
        durationInFrames={shortFrames}
        fps={30}
        width={1080}
        height={1920}
        defaultProps={{
          hookHeadline: sampleEpisode.shorts[0].hook_headline,
          ctaLine: sampleEpisode.shorts[0].cta_line,
          scenes: shortScenes,
        }}
      />
    </>
  );
};
