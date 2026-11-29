import {cleanLightStudio} from './cleanLightStudio';
import {hybridTutorialStudio} from './hybridTutorialStudio';
import {warmEditorialStudio} from './warmEditorialStudio';
import type {VideoStyleDefinition} from './types';

export * from './types';
export {cleanLightStudio, CleanLightBackdrop} from './cleanLightStudio';
export {hybridTutorialStudio, HybridTutorialBackdrop} from './hybridTutorialStudio';
export {warmEditorialStudio, WarmEditorialBackdrop} from './warmEditorialStudio';

export const STYLE_REGISTRY: Record<string, VideoStyleDefinition> = {
  clean_light_studio: cleanLightStudio,
  hybrid_tutorial_studio: hybridTutorialStudio,
  warm_editorial_studio: warmEditorialStudio,
};

export function getStyle(styleId: string): VideoStyleDefinition {
  return STYLE_REGISTRY[styleId] ?? cleanLightStudio;
}
