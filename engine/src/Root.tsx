import React from 'react';
import {Composition} from 'remotion';
import {StarterDemo} from './projects/starter_demo/StarterDemo';

export const RemotionRoot: React.FC = () => {
  return (
    <>
      <Composition
        id="StarterDemo16x9"
        component={StarterDemo}
        durationInFrames={150}
        fps={30}
        width={1920}
        height={1080}
      />
      <Composition
        id="StarterDemo9x16"
        component={StarterDemo}
        durationInFrames={150}
        fps={30}
        width={1080}
        height={1920}
      />
    </>
  );
};
