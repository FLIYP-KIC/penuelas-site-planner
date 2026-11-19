/* North-up plan view helpers (step 5), loaded before the viewer.
   The viewer frame has x east and z south, so north is -z. It is a linear longitude/latitude frame, so
   screen-up is true north; grid north in EPSG:32161 differs by about 0.09° at the site. East-west distances
   in the frame read 0.03% short of the WGS84 ellipsoid (3 cm per 100 m), and north-south distances agree.
   See docs/presentation.md. */

/** The plan camera sits this far above its target, high above the most exaggerated terrain (about 700 m). */
const PLAN_CAMERA_HEIGHT_M = 5000;
/** Scale-bar lengths are 1, 2 or 5 times a power of ten, tried longest first. */
const PLAN_SCALE_STEPS = [5, 2, 1];
const FEET_PER_METRE = 3.28084;
const PLAN_KEY_BAR_HEIGHT_PX = 6;
/** How far the held 3D camera leans south of vertical: enough to give it a defined heading, too little to see. */
const TOP_DOWN_TILT_RAD = 1e-4;
const PLAN_IMAGE_NOTE = 'North-up plan view · scale true for horizontal distances · document-based, not field verified';

/** Drop floating-point residue such as 0.20000000000000004. */
function tidyLength(metres) {
  return Number(metres.toPrecision(6));
}

function feetText(metres) {
  const feet = metres * FEET_PER_METRE;
  return feet < 10 ? feet.toFixed(1) : Math.round(feet).toLocaleString('en-US');
}

function planScaleLabel(metres) {
  const main = metres >= 1000 ? `${tidyLength(metres / 1000)} km` : `${tidyLength(metres)} m`;
  return `${main} · ${feetText(metres)} ft`;
}

/**
 * The longest 1-2-5 length whose bar fits in the space available.
 * @param {number} metresPerPixel ground metres per CSS pixel in the plan view
 * @param {number} maxPx longest bar allowed, in CSS pixels
 * @returns {{metres:number, px:number, label:string}|null} null when the view gives no usable scale
 */
function planScaleBar(metresPerPixel, maxPx) {
  if (!(metresPerPixel > 0) || !Number.isFinite(metresPerPixel) || !(maxPx > 0)) return null;
  const room = metresPerPixel * maxPx * (1 + 1e-9);
  const decade = Math.pow(10, Math.floor(Math.log10(room)));
  const step = PLAN_SCALE_STEPS.find((s) => s * decade <= room);
  const metres = tidyLength(step * decade);
  return { metres, px: metres / metresPerPixel, label: planScaleLabel(metres) };
}

/** Half the plan's visible height: what a perspective camera at this distance shows at its target. */
function planHalfHeight(distance, fovDeg) {
  return distance * Math.tan((fovDeg * Math.PI) / 360);
}

function planMetresPerPixel(halfHeight, viewportHeightPx) {
  return (2 * halfHeight) / viewportHeightPx;
}

/** The plan's half height and ground metres per CSS pixel; the plan camera and the scale bar both use this. */
function planViewScale(distance, fovDeg, viewportHeightPx) {
  const halfHeight = planHalfHeight(distance, fovDeg);
  return { halfHeight, metresPerPixel: planMetresPerPixel(halfHeight, viewportHeightPx) };
}

/**
 * Where the 3D camera sits while the plan is shown: straight above the target and a hair to the south, so
 * it faces north like the plan. The orbit controls take their pan directions from this camera.
 */
function topDownPosition(target, distance) {
  return { x: target.x, y: target.y + distance * Math.cos(TOP_DOWN_TILT_RAD), z: target.z + distance * Math.sin(TOP_DOWN_TILT_RAD) };
}

/**
 * The control distance at which the plan shows the whole of `bounds`, with `margin` to spare on the tighter side.
 * @param {{minX:number,maxX:number,minZ:number,maxZ:number}} bounds viewer-frame metres
 */
function planFitDistance(bounds, aspect, fovDeg, margin) {
  const halfHeight = Math.max((bounds.maxZ - bounds.minZ) / 2, (bounds.maxX - bounds.minX) / 2 / aspect) * (1 + margin);
  return halfHeight / Math.tan((fovDeg * Math.PI) / 360);
}

/** The summary's plan image is always this size, so the printed page does not depend on the window. */
const SUMMARY_PLAN_SIZE = { width: 1600, height: 1000 };

/**
 * Frame the whole of `bounds` in an image of `size` pixels, with `margin` to spare on the tighter side.
 * @returns {{centre:{x:number,z:number}, halfHeight:number, metresPerPixel:number}}
 */
function summaryPlanFraming(bounds, size, margin) {
  const aspect = size.width / size.height;
  const halfHeight = Math.max((bounds.maxZ - bounds.minZ) / 2, (bounds.maxX - bounds.minX) / 2 / aspect) * (1 + margin);
  return {
    centre: { x: (bounds.minX + bounds.maxX) / 2, z: (bounds.minZ + bounds.maxZ) / 2 },
    halfHeight,
    metresPerPixel: planMetresPerPixel(halfHeight, size.height),
  };
}

/** Point an orthographic camera straight down at `target`, with north (-z) at the top of the screen. */
function aimPlanCamera(camera, target, halfHeight, aspect) {
  camera.left = -halfHeight * aspect;
  camera.right = halfHeight * aspect;
  camera.top = halfHeight;
  camera.bottom = -halfHeight;
  camera.near = 1;
  camera.far = 2 * PLAN_CAMERA_HEIGHT_M;
  camera.zoom = 1;
  camera.position.set(target.x, target.y + PLAN_CAMERA_HEIGHT_M, target.z);
  camera.up.set(0, 0, -1);
  camera.lookAt(target.x, target.y, target.z);
  camera.updateProjectionMatrix();
  camera.updateMatrixWorld();
}

/** Split the note at its separators so each line fits the image. */
function noteLines(ctx, note, maxWidth) {
  const lines = [];
  note.split(' · ').forEach((part) => {
    const joined = lines.length ? `${lines[lines.length - 1]} · ${part}` : part;
    if (lines.length && ctx.measureText(joined).width <= maxWidth) lines[lines.length - 1] = joined;
    else lines.push(part);
  });
  return lines;
}

/**
 * Draw the north arrow, scale bar and accuracy note onto a saved image of the plan view.
 * @param {CanvasRenderingContext2D} ctx
 * @param {{px:number,label:string}|null} bar from planScaleBar, in CSS pixels
 * @param {{width:number,height:number,pixelRatio:number}} frame image size in device pixels
 */
function drawPlanKey(ctx, bar, frame) {
  const r = frame.pixelRatio || 1;
  const pad = 10 * r, margin = 16 * r, arrowWidth = 18 * r, gap = 12 * r;
  const barHeight = PLAN_KEY_BAR_HEIGHT_PX * r, keyHeight = 48 * r;
  const ink = '#eef7f3', chip = 'rgba(14,27,24,0.92)';
  ctx.save();
  ctx.textBaseline = 'alphabetic';
  ctx.font = `600 ${12 * r}px system-ui, sans-serif`;
  const barWidth = bar ? bar.px * r : 0;
  const scaleWidth = bar ? Math.max(ctx.measureText(bar.label).width, barWidth) : 0;
  const keyWidth = pad + arrowWidth + (bar ? gap + scaleWidth : 0) + pad;
  const x0 = frame.width - margin - keyWidth, y0 = frame.height - margin - keyHeight;
  ctx.fillStyle = chip;
  ctx.fillRect(x0, y0, keyWidth, keyHeight);
  const ax = x0 + pad + arrowWidth / 2, top = y0 + 6 * r;
  ctx.fillStyle = ink;
  ctx.textAlign = 'center';
  ctx.fillText('N', ax, top + 11 * r);
  ctx.beginPath();
  ctx.moveTo(ax, top + 14 * r);
  ctx.lineTo(ax + 7 * r, top + 36 * r);
  ctx.lineTo(ax, top + 30 * r);
  ctx.lineTo(ax - 7 * r, top + 36 * r);
  ctx.closePath();
  ctx.fill();
  if (bar) {
    const bx = x0 + pad + arrowWidth + gap, by = y0 + keyHeight - pad - barHeight, half = barWidth / 2;
    ctx.textAlign = 'left';
    ctx.fillText(bar.label, bx, y0 + 21 * r);
    ctx.fillRect(bx, by, half, barHeight);
    ctx.fillStyle = '#10231f';
    ctx.fillRect(bx + half, by, barWidth - half, barHeight);
    ctx.strokeStyle = ink;
    ctx.lineWidth = r;
    ctx.strokeRect(bx, by, barWidth, barHeight);
  }
  ctx.font = `${11 * r}px system-ui, sans-serif`;
  ctx.textAlign = 'left';
  const lines = noteLines(ctx, PLAN_IMAGE_NOTE, frame.width - 2 * margin - 2 * pad);
  const lineHeight = 15 * r;
  const noteWidth = Math.max(...lines.map((line) => ctx.measureText(line).width)) + 2 * pad;
  ctx.fillStyle = chip;
  ctx.fillRect(margin, margin, noteWidth, lines.length * lineHeight + 10 * r);
  ctx.fillStyle = ink;
  lines.forEach((line, i) => ctx.fillText(line, margin + pad, margin + 5 * r + (i + 1) * lineHeight - 4 * r));
  ctx.restore();
}
