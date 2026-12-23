// Author layout geometry and text styling once; slides keep only semantic text.
import { randomUUID } from 'node:crypto';

export function defineLayoutSlot(layout, {
  name, type, index, position, style, inheritListStyle = false,
  bodySubtitle = type === 'subtitle' && !inheritListStyle,
}) {
  if (!Number.isInteger(index) || index < 0 ||
      layout.placeholders.getAll().some(shape => shape.placeholderIndex === index)) {
    throw new Error('Each layout slot needs a unique nonnegative integer index');
  }
  const slot = layout.placeholders.add({
    name, type, index, position, geometry: 'textbox', text: name,
  });
  // A cover can opt out when its subtitle uses a different alignment.
  slot.text.style = bodySubtitle ? { ...style, verticalAlignment: 'top' } : style;
  if (!inheritListStyle) {
    // PowerPoint can supply a master bullet even for a subtitle. Keep the
    // plain-text override on the layout so its slide instances stay editable.
    for (let level = 0; level <= 9; level++) {
      const paragraphStyle = { tabStops: [], bulletCharacter: '' };
      if (bodySubtitle) Object.assign(paragraphStyle, { marginLeft: 0, indent: 0 });
      slot.levelsStyles.push({ level, paragraphStyle });
    }
  }
  return slot;
}

export function fillLayoutSlot(slide, slot, text) {
  if (!slide.layout.placeholders.getAll().some(shape => shape === slot)) {
    throw new Error('The slot must belong to the slide layout');
  }
  const index = slot.placeholderIndex;
  const type = slot.placeholderType;
  const name = slot.name;
  if (slide.placeholders.items.some(shape => shape.placeholderIndex === index)) {
    throw new Error('The slide already has an instance of this layout slot');
  }
  if (typeof text !== 'string') throw new Error('Supply the editable text for this slot');
  // Intentionally omit geometry/position/style. getItem() copies the layout's
  // formatting onto the slide and prevents future layout font changes.
  return slide.placeholders.add({ name, type, index, text });
}

export function addSlideNumber(scope, { name = 'Page number', position, style }) {
  // The rich-text facade accepts literals only. On the master or layout, create
  // one native model field. PowerPoint supplies each slide's current number.
  const field = scope.shapes.add({ proto: {
    id: randomUUID(), type: 1, name,
    paragraphs: [{ runs: [{ text: '1', fieldType: 'slidenum' }] }],
    children: [], levelsStyles: [], effects: [], citations: [],
  } });
  field.position = position;
  field.text.style = style;
  return field;
}

export function addClassification(scope, { text, position, style = {}, darkBackground = false }) {
  if (typeof text !== 'string' || !text.trim()) {
    throw new Error('Supply the requested confidentiality wording');
  }
  const stamp = scope.shapes.add({
    name: 'Classification', geometry: 'textbox', position,
    fill: 'none', line: { fill: 'none', width: 0 },
  });
  stamp.text = text;
  stamp.text.style = {
    alignment: 'right', insets: 0, ...style,
    color: darkBackground ? '#BFBFBF' : '#737373', bold: false, italic: true,
  };
  return stamp;
}
