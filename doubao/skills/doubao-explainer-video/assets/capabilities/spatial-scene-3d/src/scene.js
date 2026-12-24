import plan from '../spatial-plan.json';
import {createSpatialVideo} from './video.js';
export function setup(context){return createSpatialVideo(context,plan);}
