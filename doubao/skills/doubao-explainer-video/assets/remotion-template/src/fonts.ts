import {loadFont} from '@remotion/fonts';
import type {FontFormat} from '@remotion/fonts';
import {staticFile} from 'remotion';
import data from './generated/timeline.json';

const formats: Record<string, FontFormat> = {otf: 'opentype', ttf: 'truetype', woff: 'woff', woff2: 'woff2'};
const extension = data.font.file.split('.').pop()?.toLowerCase() ?? 'otf';
// loadFont holds the render until the supplied local font is loaded.
loadFont({family: data.font.family, url: staticFile(data.font.file), format: formats[extension], weight: '400'});
