// Test-only, bounded observers. No provider/gesture replacement and no promise draining.
() => {
  const events = [], errors = [], bindings = [], apis = new Set(), models = new Set();
  let dropped = 0, disposed = false;
  const copy = value => value === undefined ? null : JSON.parse(JSON.stringify(value));
  const record = (kind, value) => {
    if (disposed) return;
    if (events.length === 128) {events.shift(); dropped++;}
    events.push({time:performance.now(),kind,value:copy(value)});
  };
  const roots = () => {
    const result = [document];
    for (let i=0;i<result.length;i++) for (const e of result[i].querySelectorAll('*')) if(e.shadowRoot) result.push(e.shadowRoot);
    return result;
  };
  const attach = () => {
    for (const doc of window.Bokeh?.documents ?? []) for (const model of doc._all_models.values()) {
      if (models.has(model)) continue;
      const keys = model.properties?.commit && model.properties?.revision ? ['commit','revision'] :
        model.properties?.relayout_request ? ['relayout_request'] :
        model.properties?.value && String(model.title ?? '').includes('Camera') ? ['value'] : [];
      if (!keys.length) continue;
      models.add(model);
      for (const key of keys) {
        const observe = () => {try {record(`${model.id}:${key}`,model[key]);} catch(e) {errors.push(String(e));}};
        model.properties[key].change.connect(observe);
        bindings.push([model.properties[key].change,observe]); observe();
      }
    }
    for (const root of roots()) for (const target of root.querySelectorAll('.noUi-target')) {
      const api = target.noUiSlider;
      if (!api || apis.has(api)) continue;
      apis.add(api);
      for (const kind of ['change','set']) api.on(`${kind}.r154_camera`,(_formatted,handle,values)=>record(`native:${kind}`,values[handle]));
    }
  };
  const snapshot = () => {
    const plot = roots().flatMap(root=>[...root.querySelectorAll('.js-plotly-plot')]).find(p=>p.getClientRects().length);
    const seen = new Set(), views = [];
    const visit = view => {
      if (!view || seen.has(view)) return;
      seen.add(view);
      if (plot && view.container === plot) views.push(view);
      const children = typeof view.children === 'function' ? view.children() : view.child_views ?? view._child_views ?? [];
      for (const child of typeof children.values === 'function' ? children.values() : Symbol.iterator in Object(children) ? children : Object.values(children)) visit(child);
    };
    const index = window.Bokeh?.index;
    for (const root of index?.roots ?? Object.values(index ?? {})) visit(root);
    const camera = plot?._fullLayout?.scene?._scene?.getCamera?.() ?? null;
    return {events:copy(events),dropped,errors:[...errors],native_camera:copy(camera),layout_camera:copy(plot?.layout?.scene?.camera),
      sliders:roots().flatMap(root=>[...root.querySelectorAll('[role="slider"]')]).map(e=>({label:e.getAttribute('aria-label'),value:e.getAttribute('aria-valuenow')})),
      providers:views.map(v=>({model:v.model.id,initialized:!!v._plotInitialized,reacting:!!v._reacting,scheduled:!!v._plot_scheduled,
        pending_updates:v._pending_updates?.length ?? 0,axes_pending:!!v._alg_graphs_native_lifecycle?.axesPending,
        // Presence is not settlement/completion evidence for this mutable pointer.
        promise_present:!!v._plot_promise}))};
  };
  const dispose = () => {
    if (disposed) return;
    disposed = true;
    for (const [signal,fn] of bindings) signal.disconnect(fn);
    for (const api of apis) api.off('.r154_camera');
    bindings.length=0;apis.clear();models.clear();
  };
  attach();
  return {attach,snapshot,dispose};
}
