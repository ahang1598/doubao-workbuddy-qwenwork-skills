import React from 'react';

// Conservative CJK/Latin estimates for the bundled font. In particular digits
// are not narrow glyphs (Noto's '1' advances 0.555em). Final frames still need
// visual inspection when substituting another font.
function glyphWidth(char: string): number {
  if (/\s/.test(char)) return 0.32;
  if (/[ilI.,:;!'|]/.test(char)) return 0.4;
  if (/[MWmw@%&]/.test(char)) return 1.05;
  if (/[A-Z]/.test(char)) return 0.85;
  if (char.charCodeAt(0) < 128) return 0.65;
  return 1;
}

export function wrapText(text: string, maxWidth: number, fontSize: number, letterSpacing = 0): string[] {
  const lines: string[] = [];
  for (const paragraph of text.split('\n')) {
    let line = '';
    let width = 0;
    for (const char of Array.from(paragraph)) {
      const charWidth = glyphWidth(char) * fontSize + (line ? letterSpacing : 0);
      if (line && width + charWidth > maxWidth) {
        lines.push(line.trimEnd());
        line = '';
        width = 0;
      }
      line += char;
      width += glyphWidth(char) * fontSize + (line.length > char.length ? letterSpacing : 0);
    }
    lines.push(line.trimEnd());
  }
  return lines;
}

export type TextFitOptions = {text: string; width: number; height?: number; size: number; minSize?: number; lineHeight?: number; letterSpacing?: number};
export type FittedText = {lines: string[]; size: number; height: number};

export class TextLayoutError extends Error {
  readonly code = 'TEXT_LAYOUT_OVERFLOW';
  constructor(text: string, width: number, height: number | undefined, minSize: number) {
    super(`[TEXT_LAYOUT_OVERFLOW] Screen text ${JSON.stringify(text.slice(0, 48))} does not fit ${Math.round(width)} × ${height === undefined ? 'auto' : Math.round(height)} at minimum ${minSize}px. Change composition, shorten the on-screen text, or split the scene; text has not been cropped.`);
    this.name = 'TextLayoutError';
  }
}

// A caller can use this same measurement to lay out adjoining fields. Failure
// is explicit and shared by MP4 rendering and the browser-free frame preview.
export function fitText({text, width, height, size, minSize = 18, lineHeight = 1.35, letterSpacing = 0}: TextFitOptions): FittedText {
  if (!text) return {lines: [], size, height: 0};
  if (width <= 0 || (height !== undefined && height <= 0)) throw new TextLayoutError(text, width, height, minSize);
  let resolved = Math.max(minSize, size);
  let lines = wrapText(text, width, resolved, letterSpacing);
  while (height !== undefined && lines.length * resolved * lineHeight > height + 0.001 && resolved > minSize) {
    resolved = Math.max(minSize, resolved - 1);
    lines = wrapText(text, width, resolved, letterSpacing);
  }
  const measuredHeight = lines.length * resolved * lineHeight;
  const tooWide = lines.some((line) => Array.from(line).reduce((sum, char, index) => sum + glyphWidth(char) * resolved + (index ? letterSpacing : 0), 0) > width + 0.001);
  if (tooWide || (height !== undefined && measuredHeight > height + 0.001)) throw new TextLayoutError(text, width, height, minSize);
  return {lines, size: resolved, height: measuredHeight};
}

type Props = TextFitOptions & {x: number; y: number; fill: string; align?: 'start' | 'middle' | 'end'; weight?: number; opacity?: number};

export function SvgText({text, x, y, width, height, size, minSize = 18, fill, align = 'start', lineHeight = 1.35, weight = 400, opacity = 1, letterSpacing = 0}: Props) {
  if (!text) return null;
  const fitted = fitText({text, width, height, size, minSize, lineHeight, letterSpacing});
  const textX = align === 'middle' ? x + width / 2 : align === 'end' ? x + width : x;
  return <text x={textX} y={y + fitted.size} fill={fill} fontSize={fitted.size} fontWeight={weight} textAnchor={align} opacity={opacity} letterSpacing={letterSpacing}>
    {fitted.lines.map((line, index) => <tspan x={textX} dy={index === 0 ? 0 : fitted.size * lineHeight} key={index}>{line}</tspan>)}
  </text>;
}
