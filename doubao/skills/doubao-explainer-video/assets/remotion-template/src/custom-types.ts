import type {ComponentType} from 'react';
import type {JsonObject, PreparedVideo, TimelineScene} from './types';

export type {JsonObject, JsonValue} from './types';

// A task-owned renderer receives the actual frame dimensions and local scene
// frame. It owns the whole frame: SVG or HTML, layout, background and motion.
export interface CustomFrameProps<TData extends JsonObject = JsonObject> {
  scene: TimelineScene;
  frame: number;
  prepared: PreparedVideo;
  width: number;
  height: number;
  data: TData;
}

// Registry entries have different JSON data shapes. Their individual propsSchema
// validates the data before rendering; only the heterogeneous registry erases it.
export type CustomRendererMap = Record<string, ComponentType<CustomFrameProps<any>>>;
