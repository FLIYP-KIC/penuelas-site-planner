/* Pure interaction helpers. No DOM or THREE access, so tests/interaction.test.cjs can run them in Node. */

/** Pointer travel, in CSS pixels, beyond which a press is a drag rather than a click. */
const CLICK_MOVE_TOLERANCE_PX = 5;
/** Lot-number width in metres. Typical lots are 12–13 m wide, so neighbours do not overlap. */
const LOT_LABEL_BASE_WIDTH_M = 12;
/** Beyond this camera distance the digits fall under about 9 px on a 900 px-tall view, so the number is hidden. */
const LOT_LABEL_MAX_DISTANCE_M = 280;
/** The selected lot's number widens by this many metres per metre of camera distance. */
const SELECTED_LABEL_WIDTH_PER_M = 0.035;

/**
 * Dragging to orbit ends with a browser click event; only a near-stationary press should select.
 * @param {{x: number, y: number} | null} down where the pointer went down, if recorded
 * @param {{x: number, y: number}} up where the click was released
 * @returns {boolean}
 */
function isClickGesture(down, up) {
  if (!down) return true;
  return Math.hypot(up.x - down.x, up.y - down.y) <= CLICK_MOVE_TOLERANCE_PX;
}

/**
 * Decide whether a lot number is drawn and how wide, given how far the camera is from it.
 * @param {number} distance camera-to-label distance in metres
 * @param {{numbersOn: boolean, selected: boolean}} options
 * @returns {{visible: boolean, width: number}}
 */
function lotLabelState(distance, { numbersOn, selected }) {
  if (selected) {
    return { visible: true, width: Math.max(LOT_LABEL_BASE_WIDTH_M, distance * SELECTED_LABEL_WIDTH_PER_M) };
  }
  return { visible: numbersOn && distance <= LOT_LABEL_MAX_DISTANCE_M, width: LOT_LABEL_BASE_WIDTH_M };
}

/**
 * What the terrain is drawn with. The plan overlay is painted on the satellite imagery, so it
 * needs the imagery; elevation colours temporarily replace both.
 * @typedef {{satellite: boolean, overlay: boolean, elevation: boolean}} TerrainState
 */

/**
 * The state after one of the three terrain buttons is pressed.
 * @param {TerrainState} state not modified
 * @param {'satellite' | 'overlay' | 'elevation'} button
 * @returns {TerrainState}
 */
function nextTerrainState(state, button) {
  if (button === 'elevation') return { ...state, elevation: !state.elevation };
  if (state.elevation) {
    // Asking for imagery while elevation shows means "show me that", not "toggle what I cannot see".
    return { satellite: true, overlay: button === 'overlay' || state.overlay, elevation: false };
  }
  if (button === 'overlay') {
    const overlay = !state.overlay;
    return { ...state, overlay, satellite: overlay || state.satellite };
  }
  const satellite = !state.satellite;
  return { ...state, satellite, overlay: satellite && state.overlay };
}

/**
 * @param {TerrainState} state
 * @returns {'elevation' | 'ground' | 'overlay' | 'satellite'} the surface actually on screen
 */
function terrainSurface(state) {
  if (state.elevation) return 'elevation';
  if (!state.satellite) return 'ground';
  return state.overlay ? 'overlay' : 'satellite';
}

/**
 * Which buttons should look pressed: only those whose layer is actually visible.
 * @param {TerrainState} state
 * @returns {TerrainState}
 */
function terrainPressed(state) {
  return { satellite: state.satellite && !state.elevation, overlay: state.overlay && !state.elevation, elevation: state.elevation };
}

/** Keep map picking at the actual hit point; elevation-grid rounding can move a click into a neighboring lot. */
function terrainHitCoordinates(x,z,meta){
  return {lon:meta.minlon+((x+meta.W/2)/meta.W)*(meta.maxlon-meta.minlon),
          lat:meta.maxlat-((z+meta.D/2)/meta.D)*(meta.maxlat-meta.minlat)};
}
