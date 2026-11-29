import {staticFile} from 'remotion';

/**
 * Canonical Asset Vault helpers for Remotion compositions.
 * All reusable assets live under `engine/public/assets/` and are indexed in
 * `engine/public/assets/registry.json` via `python scripts/pipeline.py sync-assets`.
 */
export const brandLogo = (filename: string) => staticFile(`assets/logos/${filename}`);
export const characterAsset = (filename: string) => staticFile(`assets/characters/${filename}`);
export const creatorAsset = (filename: string) => staticFile(`assets/creator/${filename}`);
export const thumbAsset = (filename: string) => staticFile(`assets/thumbnails/${filename}`);
export const sfxAsset = (filename: string) => staticFile(`assets/sfx/${filename}`);
export const musicAsset = (filename: string) => staticFile(`assets/music/${filename}`);
export const iconAsset = (filename: string) => staticFile(`assets/icons/${filename}`);
export const fontAsset = (relPath: string) => staticFile(`assets/fonts/${relPath}`);
export const brollAsset = (relPath: string) => staticFile(`assets/broll/${relPath}`);
export const projectMedia = (projectSlug: string, filename: string) =>
  staticFile(`media/${projectSlug}/${filename}`);
