// All coordinates and widths use Artifact Tool slide pixels.
// Pass the usable body area below the subtitle and above any notes or footer.
export function splitEvidencePanels({left, top, width, height}, {
  rightPanels = 1, leftShare = rightPanels === 2 ? 2 / 3 : 0.5, gap = 24,
} = {}) {
  if (![1, 2].includes(rightPanels) ||
      ![left, top, width, height, gap, leftShare].every(Number.isFinite) ||
      gap < 0 || width <= gap || height <= gap * (rightPanels - 1) ||
      leftShare <= 0 || leftShare >= 1) {
    throw new RangeError("Provide a usable body area, one or two right panels, and a left share between zero and one");
  }
  const leftWidth = (width - gap) * leftShare;
  const rightLeft = left + leftWidth + gap;
  const rightWidth = width - gap - leftWidth;
  const rightHeight = (height - gap * (rightPanels - 1)) / rightPanels;
  return {
    primary: {left, top, width: leftWidth, height},
    supporting: Array.from({length: rightPanels}, (_, index) => ({
      left: rightLeft, top: top + index * (rightHeight + gap), width: rightWidth, height: rightHeight,
    })),
  };
}

// Start with the heights each native row needs after wrapping. Keep the header compact.
export function expandPanelTableRows(rowHeights, targetHeight) {
  if (!Array.isArray(rowHeights) || rowHeights.length < 2 ||
      !rowHeights.every(height => Number.isFinite(height) && height > 0) ||
      !Number.isFinite(targetHeight) || targetHeight <= 0) {
    throw new RangeError("Provide positive heights for the header, data rows and target table");
  }
  const naturalHeight = rowHeights.reduce((sum, height) => sum + height, 0);
  const extraPerRow = Math.max(0, targetHeight - naturalHeight) / (rowHeights.length - 1);
  return rowHeights.map((height, index) => index === 0 ? height : height + Math.min(extraPerRow, height / 2));
}

// Set treatment to "plain", "ruled" or "filled". Omit it for the original bold ruled heading.
// Supply the title in the intended case. Plain defaults to caps; uppercase: false preserves it.
export function addPanelHeading(slide, {
  title, left, top, width, height, treatment, uppercase = treatment === "plain",
  textStyle, fillColor = "dk2", ruleColor = "accent1", ruleWidth = 1,
}) {
  const layout = treatment === undefined ? "ruled" : treatment;
  if (!["plain", "ruled", "filled"].includes(layout)) {
    throw new Error("Unknown panel heading treatment: " + layout);
  }
  const filled = layout === "filled";
  const heading = slide.shapes.add({
    name: title, geometry: filled ? "roundRect" : "textbox",
    position: { left, top, width, height },
    fill: filled ? fillColor : "none", line: { fill: "none", width: 0 },
  });
  heading.text = uppercase ? title.toUpperCase() : title;
  heading.text.style = {
    bold: treatment === undefined || layout === "plain",
    insets: 0,
    ...(filled && {
      color: "#FFFFFF", verticalAlignment: "middle",
      insets: { left: 10, right: 10, top: 0, bottom: 0 },
    }),
    ...textStyle,
  };
  if (layout !== "ruled") return { heading, rule: null };
  const rule = slide.shapes.add({
    name: title + " panel rule", geometry: "connector", kind: "straight",
    position: { left, top: top + height, width, height: 0 },
    line: { fill: ruleColor, width: ruleWidth },
  });
  return { heading, rule };
}

// Each row supplies a stable id and the outer edge/center of its displayed row.
// Place target just outside the callout so every curve stays in the clear gutter.
export function addSubtotalLeaders(slide, {
  rows, contributorIds, target, color = "accent1", lineWidth = 1.5,
}) {
  const byId = new Map(rows.map(row => [row.id, row]));
  if (byId.size !== rows.length || new Set(contributorIds).size !== contributorIds.length) {
    throw new Error("Row and contributor identifiers must each be unique");
  }
  const selected = contributorIds.map(id => {
    const row = byId.get(id);
    if (!row || ![row.x, row.y, target.x, target.y].every(Number.isFinite) || row.x === target.x) {
      throw new Error("Missing row or clear horizontal gutter for " + id);
    }
    return row;
  });
  return selected.map(row => {
    const left = Math.min(row.x, target.x);
    const top = Math.min(row.y, target.y);
    const width = Math.abs(target.x - row.x);
    const height = Math.max(1, Math.abs(target.y - row.y));
    const x = row.x - left, y = row.y - top;
    const endX = target.x - left, endY = target.y - top;
    const midX = width / 2;
    return slide.shapes.add({
      name: "Subtotal leader from " + row.id, geometry: "custom",
      position: { left, top, width, height }, fill: "none",
      line: { style: "dotted", fill: color, width: lineWidth },
      customPaths: [{ width, height, commands: [
        { moveTo: { x, y } },
        { cubicBezTo: { x1: midX, y1: y, x2: midX, y2: endY, x: endX, y: endY } },
      ] }],
    });
  });
}
