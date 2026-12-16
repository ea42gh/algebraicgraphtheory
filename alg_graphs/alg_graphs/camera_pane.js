// Runs as a Bokeh CustomJS callback. State and listeners belong to each view.
const signature = value => JSON.stringify(value, (_key, item) =>
  item && typeof item === "object" && !Array.isArray(item)
    ? Object.fromEntries(Object.entries(item).sort(([a], [b]) => a.localeCompare(b))) : item);
const index = Bokeh.index;
const views = [];
if (typeof plot_view !== "undefined" && plot_view) {
  views.push(plot_view);
} else if (typeof index.find === "function") {
  views.push(...index.find(plot));
} else {
  const seen = new Set();
  const visit = view => {
    if (!view || seen.has(view)) return;
    seen.add(view);
    if (view.model === plot) views.push(view);
    const children = typeof view.children === "function" ? view.children() :
      (view.child_views ?? view._child_views ?? []);
    for (const child of typeof children.values === "function" ? children.values() :
      (Symbol.iterator in Object(children) ? children : Object.values(children))) visit(child);
  };
  for (const root of Object.values(index)) visit(root);
}
for (const view of views) {
  if (typeof dispose_camera !== "undefined" && dispose_camera) {
    view._alg_graphs_dispose?.();
    continue;
  }
  if (view._alg_graphs_camera_layout || typeof view._layout_data !== "function" || !view.container) continue;
  const original_layout = view._layout_data;
  const original = original_layout.bind(view);
  let requested = signature({camera: JSON.parse(initial_camera), revision: initial_revision});
  let live = null;
  let frame = null;
  const remember = () => {
    const scene = view.container?._fullLayout?.scene?._scene;
    if (typeof scene?.getCamera === "function") live = structuredClone(scene.getCamera());
  };
  // Notebook embedding may not emit DocumentReady; capture before the first redraw too.
  remember();
  const release = () => {
    remember();
    if (frame !== null) cancelAnimationFrame(frame);
    frame = requestAnimationFrame(() => { frame = null; remember(); });
  };
  const events = ["mouseup", "pointerup", "wheel"];
  for (const event of events) view.container.addEventListener(event, release, true);
  const camera_events = ["plotly_relayouting", "plotly_relayout"];
  const camera_change = payload => {
    if (payload && Object.keys(payload).some(key => key.startsWith("scene.camera"))) release();
  };
  for (const event of camera_events) view.container.on?.(event, camera_change);
  const original_remove = view.remove;
  const dispose = () => {
    for (const event of events) view.container.removeEventListener(event, release, true);
    for (const event of camera_events) view.container.removeListener?.(event, camera_change);
    if (frame !== null) cancelAnimationFrame(frame);
    frame = null;
    live = null;
    view._layout_data = original_layout;
    view.remove = original_remove;
    delete view._alg_graphs_dispose;
    delete view._alg_graphs_camera_layout;
  };
  view._alg_graphs_dispose = dispose;
  view.remove = function(...args) {
    dispose();
    return original_remove.apply(this, args);
  };
  view._layout_data = function() {
    const layout = original();
    const input = signature({camera: layout.scene?.camera ?? null,
      revision: layout.scene?.uirevision ?? layout.uirevision ?? null});
    if (layout.scene && input === requested && live) {
      layout.scene.camera = structuredClone(live);
    } else if (input !== requested) {
      live = null;
    }
    requested = input;
    return layout;
  };
  view._alg_graphs_camera_layout = true;
}
