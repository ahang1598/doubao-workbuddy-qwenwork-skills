import type {PresetArtDirection, Palette, VideoDesign} from './types';
import tokens from './design-tokens.json';

export type ResolvedTheme = Palette & {direction: PresetArtDirection; accentAlt: string; radius: number; stroke: number};

// Shared with plan validation: one source of palette and graphic treatments.
const directions = tokens as Record<PresetArtDirection, Omit<ResolvedTheme, 'direction'>>;
export function resolveTheme(design?: VideoDesign): ResolvedTheme {
  if (design?.direction === 'custom') {
    throw new Error('[CUSTOM_DESIGN_HAS_NO_PRESET_THEME] A custom renderer owns its frame and design tokens; it cannot resolve to a preset theme.');
  }
  const direction = design?.direction ?? 'editorial';
  return {direction, ...directions[direction], ...design?.palette, accentAlt: design?.palette?.surface ?? directions[direction].accentAlt};
}
