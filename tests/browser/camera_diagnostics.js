// Test-only observers. No provider/gesture replacement and no promise draining.
() => {
  const events = [], errors = [], resources = [], apis = new Set(), models = new Set();
  const namespace = '.r154_camera_' + window.crypto.randomUUID();
  let dropped = 0, dropped_errors = 0, retired = false, releasing = false;
  const copy = value => value === undefined ? null : JSON.parse(JSON.stringify(value));
  const record = (kind, value) => {
    if (retired) return;
    const entry = {time:performance.now(),kind,value:copy(value)};
    if (events.length === 128) {events.shift(); dropped++;}
    events.push(entry);
  };
  const recordError = error => {
    if (retired) return;
    let message;
    try {message = String(error);} catch {message = 'Unprintable diagnostic error';}
    if (errors.length === 128) {errors.shift(); dropped_errors++;}
    errors.push(message);
  };
  const roots = () => {
    const result = [document];
    for (let i=0;i<result.length;i++) for (const e of result[i].querySelectorAll('*')) if(e.shadowRoot) result.push(e.shadowRoot);
    return result;
  };
  const acquire = (release, register) => {
    // Publish exact rollback before a provider can take effect and then throw.
    if (retired) throw new Error('Camera diagnostic observer is retired');
    resources.push(release);
    try {
      register();
      if (retired) throw new Error('Camera diagnostic observer retired during attachment');
    } catch (error) {
      // A reentrant release can precede a provider's late effect.
      if (!resources.includes(release)) resources.push(release);
      throw error;
    }
  };
  const attach = () => {
    if (retired) throw new Error('Camera diagnostic observer is retired');
    try {
      for (const doc of window.Bokeh?.documents ?? []) for (const model of doc._all_models.values()) {
        if (models.has(model)) continue;
        const keys = model.properties?.commit && model.properties?.revision ? ['commit','revision'] :
          model.properties?.relayout_request ? ['relayout_request'] :
          model.properties?.value && String(model.title ?? '').includes('Camera') ? ['value'] : [];
        if (!keys.length) continue;
        models.add(model);
        for (const key of keys) {
          const observe = () => {
            if (retired) return;
            try {record(`${model.id}:${key}`,model[key]);} catch(e) {recordError(e)}
          };
          const signal = model.properties[key].change;
          acquire(()=>signal.disconnect(observe),()=>signal.connect(observe));
          observe();
        }
      }
      for (const root of roots()) for (const target of root.querySelectorAll('.noUi-target')) {
        const api = target.noUiSlider;
        if (!api || apis.has(api)) continue;
        apis.add(api);
        acquire(()=>api.off(namespace),()=>{
          for (const kind of ['change','set']) api.on(kind+namespace,(_formatted,handle,values)=>{
            if (!retired) record(`native:${kind}`,values[handle]);
          });
        });
      }
    } catch (primary) {
      try {dispose();} catch (cleanup) {
        throw new AggregateError([primary,...cleanup.errors],'Camera diagnostic attachment and rollback failed');
      }
      throw primary;
    }
  };
  const revision_ready = expected => {
    if (retired || !Number.isInteger(expected) || expected < 0) return false;
    const current = (window.Bokeh?.documents ?? []).flatMap(doc=>[...doc._all_models.values()])
      .filter(model=>model.properties?.commit && model.properties?.revision);
    return current.length === 1 && current[0].revision === expected;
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
    return {events:copy(events),dropped,errors:[...errors],dropped_errors,lifecycle:{retired,pending_releases:resources.length},native_camera:copy(camera),layout_camera:copy(plot?.layout?.scene?.camera),
      sliders:roots().flatMap(root=>[...root.querySelectorAll('[role="slider"]')]).map(e=>({label:e.getAttribute('aria-label'),value:e.getAttribute('aria-valuenow')})),
      providers:views.map(v=>({model:v.model.id,initialized:!!v._plotInitialized,reacting:!!v._reacting,scheduled:!!v._plot_scheduled,
        pending_updates:v._pending_updates?.length ?? 0,axes_pending:!!v._alg_graphs_native_lifecycle?.axesPending,
        // Presence is not settlement/completion evidence for this mutable pointer.
        promise_present:!!v._plot_promise}))};
  };
  const dispose = () => {
    retired = true;
    if (releasing) return;
    releasing = true;
    const failures = [];
    try {
      for (const release of [...resources].reverse()) {
        try {
          release();
          resources.splice(resources.indexOf(release),1);
        } catch (error) {failures.push(error);}
      }
    } finally {releasing = false;}
    if (!resources.length) {apis.clear();models.clear();}
    if (failures.length) throw new AggregateError(failures,'Camera diagnostic cleanup failed');
  };
  // The caller acquires this handle before attachment can have any effects.
  return {attach,snapshot,dispose,revision_ready};
}
