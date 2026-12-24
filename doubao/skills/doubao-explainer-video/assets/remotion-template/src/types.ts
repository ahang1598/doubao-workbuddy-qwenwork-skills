export type JsonValue = null | boolean | number | string | JsonValue[] | JsonObject;
export type JsonObject = {[key: string]: JsonValue};
export type CustomVisual<TData extends JsonObject = JsonObject> = {kind: 'custom'; renderer: string; props: TData; assets?: string[]};

export type Visual =
  | {kind: 'steps'; items: {label: string; detail?: string; cue?: string}[]}
  | {kind: 'curve'; values: number[]; xLabel: string; yLabel: string; dataKind: 'illustrative' | 'provided' | 'verified'; sourceLabel: string; cue?: string}
  | {kind: 'text'; statement: string; supporting: string; cue?: string}
  | {kind: 'comparison'; left: {label: string; detail?: string; value?: string}; right: {label: string; detail?: string; value?: string}; conclusion?: string; cue?: string}
  | {kind: 'diagram'; arrangement?: 'chain' | 'radial'; nodes: {id: string; label: string; detail?: string; cue?: string}[]; edges: {from: string; to: string; label?: string}[]}
  | CustomVisual;

export type PresetArtDirection = 'editorial' | 'blueprint' | 'cutout' | 'minimal';
export type ArtDirection = PresetArtDirection | 'custom';
export type Composition = 'split' | 'center' | 'poster' | 'stack';
export type Motion = 'reveal' | 'build' | 'drift';
export type Palette = {background: string; surface: string; ink: string; secondary: string; accent: string; line: string};
export interface PresetVideoDesign {
  direction: PresetArtDirection;
  background?: 'solid' | 'paper' | 'grid' | 'shapes';
  rationale?: string;
  palette?: Partial<Palette>;
}
export interface CustomVideoDesign {
  direction: 'custom';
  name: string;
  rationale: string;
  tokens?: JsonObject;
}
export type VideoDesign = PresetVideoDesign | CustomVideoDesign;

export interface TimelineScene {
  id: string;
  title: string;
  visual: Visual;
  composition?: Composition;
  motion?: Motion;
  index: number;
  totalScenes: number;
  startFrame: number;
  durationInFrames: number;
  leadFrames: number;
  contentFrames: number;
  tailFrames: number;
  contentSec: number;
  audioFile: string | null;
  cueFrames: Record<string, number>;
  captions?: import('./captions.mjs').Caption[];
  captionFrames?: import('./captions.mjs').FrameCaption[];
}

export interface PreparedVideo {
  title: string;
  footer: string;
  design?: VideoDesign;
  audioMode: 'silent' | 'narration' | 'music';
  music: {file: string; volume: number; loop: boolean; playbackFrames: number; fadeInFrames: number; fadeOutFrames: number} | null;
  video: {width: number; height: number; fps: number};
  font: {family: string; file: string; licenseFile: string};
  durationInFrames: number;
  scenes: TimelineScene[];
}
