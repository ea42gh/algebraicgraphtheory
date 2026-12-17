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
  const revisionOnly = typeof revision_camera !== "undefined" && revision_camera;
  let requested = signature({camera: revisionOnly ? null : JSON.parse(initial_camera), revision: initial_revision});
  let live = null;
  let frame = null;
  let generation = 0;
  let intent = null;
  const next_sequence = () => {
    // The model/initializer outlive view recreation. Allocate for each settled
    // observation: one long gesture can settle more than once before release.
    const sequence = Math.max(sequence_state.camera_sequence,
      view.model._alg_graphs_camera_sequence ?? 0) + 1;
    sequence_state.camera_sequence = sequence;
    view.model._alg_graphs_camera_sequence = sequence;
    return sequence;
  };
  const begin = () => {
    intent = {source: view.model.id,
      revision: view.container.layout?.scene?.uirevision ??
        view.model.layout.scene?.uirevision ?? view.model.layout.uirevision ?? initial_revision};
  };
  const cancel_capture = () => {
    generation++;
    if (frame !== null) cancelAnimationFrame(frame);
    frame = null;
  };
  const remember = () => {
    const scene = view.container?._fullLayout?.scene?._scene;
    if (typeof scene?.getCamera === "function") live = structuredClone(scene.getCamera());
  };
  // Notebook embedding may not emit DocumentReady; capture before the first redraw too.
  remember();
  const release = () => {
    cancel_capture();
    const capture_generation = generation;
    remember();
    let previous = signature(live), stable = 0, remaining = 60;
    const settle = () => {
      if (capture_generation !== generation) return;
      frame = null;
      remember();
      const current = signature(live);
      stable = current === previous ? stable + 1 : 0;
      previous = current;
      // Camera inertia can outlive release by several frames. This is bounded
      // interaction work, canceled on disposal; no permanent polling task.
      if (stable < 3 && --remaining > 0) frame = requestAnimationFrame(settle);
      else if (stable >= 3 && live) {
        // Publish the final interaction once, so SAVE sees the same camera as
        // the display even when Plotly's release payload preceded inertia.
        view.model.relayout_data = {"scene.camera": structuredClone(live),
          ...(revisionOnly && intent ? {_alg_graphs_camera: {...intent, sequence:next_sequence()}} : {})};
      }
    };
    frame = requestAnimationFrame(settle);
  };
  const starts = ['pointerdown', 'mousedown', 'keydown'];
  for (const event of starts) view.container.addEventListener(event, begin, true);
  const events = ["mouseup", "pointerup"];
  const wheel = () => {begin(); release();};
  view.container.addEventListener("wheel", wheel, true);
  for (const event of events) view.container.addEventListener(event, release, true);
  const camera_events = ["plotly_relayouting", "plotly_relayout"];
  const camera_change = payload => {
    if (payload && Object.keys(payload).some(key => key.startsWith("scene.camera"))) release();
  };
  for (const event of camera_events) view.container.on?.(event, camera_change);
  const original_remove = view.remove;
  const dispose = () => {
    view.container.removeEventListener("wheel", wheel, true);
    for (const event of starts) view.container.removeEventListener(event, begin, true);
    for (const event of events) view.container.removeEventListener(event, release, true);
    for (const event of camera_events) view.container.removeListener?.(event, camera_change);
    cancel_capture();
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
    const input = signature({camera: revisionOnly ? null : layout.scene?.camera ?? null,
      revision: layout.scene?.uirevision ?? layout.uirevision ?? null});
    if (layout.scene && input === requested && live) {
      layout.scene.camera = structuredClone(live);
    } else if (input !== requested) {
      cancel_capture();
      intent = null;
      live = null;
    }
    requested = input;
    return layout;
  };
  view._alg_graphs_camera_layout = true;
}
