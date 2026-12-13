/** Record explicit viewport points without moving a pointer or activating a control. */
export function samplePointerReceivers(element, points) {
  const doc = element?.ownerDocument;
  const view = doc?.defaultView;
  if (!element?.isConnected || !view) return { status: 'unavailable', reason: 'detached-target' };
  if (view.top !== view || element.getRootNode() !== doc) {
    return { status: 'unavailable', reason: 'unsupported-frame-or-root' };
  }
  const visual = view.visualViewport;
  if (visual && (visual.scale !== 1 || visual.offsetLeft !== 0 || visual.offsetTop !== 0)) {
    return { status: 'unavailable', reason: 'unsupported-visual-viewport' };
  }
  if (!Array.isArray(points) || !points.length || points.length > 64) {
    throw new TypeError('Provide between 1 and 64 viewport sample points.');
  }
  const names = new Set();
  const coordinates = new Set();
  for (const point of points) {
    if (!point || typeof point.label !== 'string' || !/^[a-z][a-z0-9-]{0,39}$/.test(point.label)
        || !Number.isFinite(point.x) || !Number.isFinite(point.y)) {
      throw new TypeError('Each point needs a short label and finite CSS coordinates.');
    }
    const key = JSON.stringify([point.x, point.y]);
    if (names.has(point.label) || coordinates.has(key)) {
      throw new TypeError('Sample labels and positions must be unique.');
    }
    names.add(point.label);
    coordinates.add(key);
  }
  const { innerWidth: width, innerHeight: height } = view;
  const clientRects = [...element.getClientRects()];
  if (clientRects.length > 64) return { status: 'unavailable', reason: 'fragment-limit' };
  const rectangles = clientRects.map(({ x, y, width, height }) => ({ x, y, width, height }));
  const samples = points.map(({ label, x, y }) => {
    if (x < 0 || y < 0 || x >= width || y >= height) {
      return { label, x, y, receiver: 'outside-viewport' };
    }
    const hit = doc.elementFromPoint(x, y);
    if (!hit) return { label, x, y, receiver: 'no-hit' };
    const receiver = hit === element ? 'target' : element.contains(hit) ? 'descendant' : 'other';
    return { label, x, y, receiver, tag: hit.localName };
  });
  if (!element.isConnected) return { status: 'unavailable', reason: 'detached-target' };
  return { status: 'sampled', viewport: { width, height }, rectangles, samples };
}
