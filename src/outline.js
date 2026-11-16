/* Outline geometry helpers. No DOM or THREE access, so tests/outline.test.cjs can run them in Node. */

/** A mitred corner may reach this many half-widths from its vertex before it is cut short. */
const MITER_LIMIT = 2.5;

/**
 * Split the edges of a closed ring so none is longer than maxStep. Points are [x, y, ...extras];
 * length is measured on x and y, and every component is interpolated. Repeated points are dropped.
 * @param {number[][]} ring
 * @param {number} maxStep
 * @returns {number[][]}
 */
function densifyRing(ring, maxStep) {
  const samePlace = (a, b) => a[0] === b[0] && a[1] === b[1];
  const corners = ring.filter((point, i) => i === 0 || !samePlace(point, ring[i - 1]));
  if (corners.length > 1 && samePlace(corners[0], corners[corners.length - 1])) corners.pop();
  return corners.flatMap((start, i) => {
    const end = corners[(i + 1) % corners.length];
    const steps = Math.max(1, Math.ceil(Math.hypot(end[0] - start[0], end[1] - start[1]) / maxStep));
    return Array.from({ length: steps }, (_, k) => start.map((value, c) => value + (end[c] - value) * (k / steps)));
  });
}

/**
 * For each vertex of a closed ring, the vector that moves it sideways by one unit of line
 * half-width while keeping mitred corners at full width. All vectors point to the same side.
 * @param {number[][]} ring points as [x, y, ...]
 * @returns {number[][]} one [x, y] offset per vertex
 */
function ringMiterOffsets(ring) {
  const leftNormal = (from, to) => {
    const dx = to[0] - from[0], dy = to[1] - from[1], size = Math.hypot(dx, dy);
    return size ? [-dy / size, dx / size] : null;
  };
  return ring.map((point, i) => {
    // An edge with no length has no direction, so borrow the neighbouring edge's.
    const into = leftNormal(ring[(i + ring.length - 1) % ring.length], point);
    const out = leftNormal(point, ring[(i + 1) % ring.length]);
    const before = into || out || [0, 0], after = out || into || [0, 0];
    const sum = [before[0] + after[0], before[1] + after[1]];
    const size = Math.hypot(sum[0], sum[1]);
    const bisector = size < 1e-9 ? before : [sum[0] / size, sum[1] / size];
    const alongNormal = bisector[0] * before[0] + bisector[1] * before[1];
    const reach = Math.min(MITER_LIMIT, 1 / Math.max(alongNormal, 1e-9));
    return [bisector[0] * reach, bisector[1] * reach];
  });
}
