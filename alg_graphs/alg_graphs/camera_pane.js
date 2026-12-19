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
  if (view._alg_graphs_dispose || view._alg_graphs_camera_layout || typeof view._layout_data !== "function" || !view.container) continue;
  const container = view.container;
  const original_layout = view._layout_data;
  const original = original_layout.bind(view);
  const revisionOnly = typeof revision_camera !== "undefined" && revision_camera;
  let requested = signature({camera: revisionOnly ? null : JSON.parse(initial_camera), revision: initial_revision});
  let retired = false, cleanupComplete = false, installing = true, disposing = false;
  const completed = new Set();
  const acquired = new Set(["frame"]);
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
    if (retired) return;
    intent = {source: view.model.id,
      revision: view.container.layout?.scene?.uirevision ??
        view.model.layout.scene?.uirevision ?? view.model.layout.uirevision ?? initial_revision};
  };
  const cancel_capture = () => {
    generation++;
    const pending = frame;
    if (pending !== null) {
      cancelAnimationFrame(pending);
      if (frame === pending) frame = null;
    }
  };
  const remember = () => {
    if (retired) return;
    const scene = view.container?._fullLayout?.scene?._scene;
    if (typeof scene?.getCamera === "function") {
      const camera = scene.getCamera();
      if (!retired) live = structuredClone(camera);
    }
  };
  // Notebook embedding may not emit DocumentReady; capture before the first redraw too.
  const release = () => {
    if (retired) return;
    cancel_capture();
    if (retired) return;
    const capture_generation = generation;
    remember();
    if (retired) return;
    let previous = signature(live), stable = 0, remaining = 60;
    const settle = () => {
      if (retired || capture_generation !== generation) return;
      frame = null;
      remember();
      if (retired || capture_generation !== generation) return;
      const current = signature(live);
      stable = current === previous ? stable + 1 : 0;
      previous = current;
      // Camera inertia can outlive release by several frames. This is bounded
      // interaction work, canceled on disposal; no permanent polling task.
      if (stable < 3 && --remaining > 0) frame = requestAnimationFrame(settle);
      else if (stable >= 3 && live) {
        // Publish the final interaction once, so SAVE sees the same camera as
        // the display even when Plotly's release payload preceded inertia.
        const observation = {"scene.camera": structuredClone(live),
          ...(revisionOnly && intent ? {_alg_graphs_camera: {...intent, sequence:next_sequence()}} : {})};
        if (!retired && capture_generation === generation) view.model.relayout_data = observation;
      }
    };
    frame = requestAnimationFrame(settle);
  };
  const starts = ['pointerdown', 'mousedown', 'keydown'];
  const events = ["mouseup", "pointerup"];
  const wheel = () => {begin(); release();};
  const camera_events = ["plotly_relayouting", "plotly_relayout"];
  const camera_change = payload => {
    if (!retired && payload && Object.keys(payload).some(key => key.startsWith("scene.camera"))) release();
  };
  const original_remove = view.remove;
  const attempt = (errors, stage) => {try {return stage();} catch (error) {errors.push(error);}};
  const report = errors => {
    if (errors.length === 1) throw errors[0];
    if (errors.length) throw new AggregateError(errors, "Camera cleanup failed");
  };
  const stage = (errors, key, action) => {
    if (!acquired.has(key) || completed.has(key)) return;
    try {action(); completed.add(key);} catch (error) {errors.push(error);}
  };
  const dispose = () => {
    if (cleanupComplete || disposing) return;
    retired = true;
    if (installing) return;
    disposing = true;
    const errors = [];
    try {
      stage(errors, 'wheel', () => container.removeEventListener("wheel", wheel, true));
      for (const event of starts) stage(errors, 'start:'+event, () => container.removeEventListener(event, begin, true));
      for (const event of events) stage(errors, 'end:'+event, () => container.removeEventListener(event, release, true));
      for (const event of camera_events) stage(errors, 'camera:'+event, () => container.removeListener?.(event, camera_change));
      stage(errors, 'frame', cancel_capture);
      live = null;
      intent = null;
      stage(errors, 'layout', () => {if (view._layout_data === layout) view._layout_data = original_layout;});
      stage(errors, 'remove', () => {if (view.remove === remove) view.remove = original_remove;});
      // Metadata deletion depends on successful resource cleanup. Retain the
      // exact disposer while any independent stage still needs a retry.
      if (!errors.length) stage(errors, 'marker', () => {
        if (view._alg_graphs_camera_layout === layout) delete view._alg_graphs_camera_layout;
      });
      if (!errors.length) stage(errors, 'helper', () => {
        if (view._alg_graphs_dispose === dispose) delete view._alg_graphs_dispose;
      });
      cleanupComplete = errors.length === 0;
    } finally {disposing = false;}
    report(errors);
  };
  const remove = function(...args) {
    const work = errors => {
      attempt(errors, dispose);
      return attempt(errors, () => original_remove.apply(this, args));
    };
    const boundary = view._alg_graphs_native_lifecycle;
    if (boundary) return boundary.remove(work);
    // Standalone legacy CustomJS has no owning pane/native reporting boundary.
    const errors = [];
    const result = work(errors);
    report(errors);
    return result;
  };
  const layout = function() {
    if (retired) return original();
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
  const acquire = (key, action) => {
    // Claim before invoking a provider: it may throw after its effect or request
    // retirement reentrantly. Cleanup waits until this acquisition unwinds.
    acquired.add(key);
    action();
    if (retired) throw new Error('Camera adapter retired during installation');
  };
  try {
    acquire('helper', () => {view._alg_graphs_dispose = dispose;});
    remember();
    if (retired) throw new Error('Camera adapter retired during installation');
    acquire('remove', () => {view.remove = remove;});
    acquire('layout', () => {view._layout_data = layout;});
    for (const event of starts) acquire('start:'+event, () => container.addEventListener(event, begin, true));
    acquire('wheel', () => container.addEventListener('wheel', wheel, true));
    for (const event of events) acquire('end:'+event, () => container.addEventListener(event, release, true));
    for (const event of camera_events) acquire('camera:'+event, () => container.on?.(event, camera_change));
    acquire('marker', () => {view._alg_graphs_camera_layout = layout;});
    installing = false;
  } catch (error) {
    installing = false;
    try {dispose();}
    catch (cleanup) {throw new AggregateError([error, cleanup], 'Camera installation and rollback failed');}
    throw error;
  }
}
