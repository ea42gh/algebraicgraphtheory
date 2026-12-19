// Panel 1.11 synchronizes a shared Cartesian viewport using view.el, but
// Plotly owns view.container. Install before first layout so another view's
// initial viewport cannot relayout an uninitialized or non-Plotly element.
const target_view = view.parent?._child_views?.get(data.target);
// Native work has the Bokeh view's lifetime, not one adapter installation.
// Keep one guard layer until that view is collected: restoring these methods
// on adapter retirement would revive already scheduled native work.
if (target_view && !target_view._alg_graphs_native_lifecycle) {
  let terminal = false;
  const dead = () => terminal || target_view.is_destroyed === true || target_view.abort_signal?.aborted === true;
  const bindings = new Map();
  const drains = new Set();
  // Publication belongs to the native view, independently of adapter replacement.
  // Retain a detached snapshot so synchronous observers can submit newer intent.
  let publication = null, viewportTimer = null, publisherGeneration = 0, settingOwner = null;
  const claimSetting = fallback => {
    const lease = {previous:settingOwner ? settingOwner.previous : (target_view._settingViewport ?? fallback)};
    settingOwner = lease;
    target_view._settingViewport = true;
    return lease;
  };
  const releaseSetting = lease => {
    if (settingOwner !== lease) return;
    target_view._settingViewport = lease.previous;
    if (settingOwner === lease) settingOwner = null;
  };
  const cancelViewport = () => {
    publisherGeneration++;
    if (viewportTimer !== null) {window.clearTimeout(viewportTimer); viewportTimer = null;}
  };
  const publishViewport = viewport => {
    if (dead() || target_view._settingViewport) return;
    const frame = {viewport:structuredClone(viewport), lease:claimSetting(undefined)};
    publication = frame;
    try {target_view.model.viewport = viewport;}
    finally {
      releaseSetting(frame.lease);
      if (publication === frame) publication = null;
    }
  };
  const configureViewport = function() {
    cancelViewport();
    const generation = publisherGeneration;
    let lastRan = 0;
    this._setViewport = viewport => {
      if (dead() || generation !== publisherGeneration) return;
      if (this.model.viewport_update_policy !== 'throttle') return publishViewport(viewport);
      if (viewportTimer !== null) {window.clearTimeout(viewportTimer); viewportTimer = null;}
      const remaining = this.model.viewport_update_throttle - (Date.now() - lastRan);
      if (remaining <= 0) {publishViewport(viewport); lastRan = Date.now();}
      else viewportTimer = window.setTimeout(() => {
        viewportTimer = null;
        if (dead() || generation !== publisherGeneration) return;
        publishViewport(viewport); lastRan = Date.now();
      }, remaining);
    };
  };
  const cancelDrains = () => {
    cancelViewport();
    // Panel detaches each pending array synchronously, then reads its length
    // between awaited operations. Cancel those exact leases, not a copied queue.
    for (const lease of drains) lease.pending.length = 0;
    if (Array.isArray(target_view._pending_updates)) target_view._pending_updates.length = 0;
  };
  target_view.abort_signal?.addEventListener?.('abort', cancelDrains, {once:true});
  for (const name of ['plot', 'resize_layout', '_updateViewportProperty', '_install_callbacks', '_apply_pending_updates']) {
    const original = target_view[name];
    if (typeof original !== 'function') continue;
    const async = name === 'plot' || name === '_apply_pending_updates';
    const guarded = function(...args) {
      if (dead()) {
        if (name === 'resize_layout') this._rendered = false;
        return async ? Promise.resolve() : undefined;
      }
      if (name !== '_apply_pending_updates' || !Array.isArray(this._pending_updates)) return original.apply(this, args);
      const lease = {pending:this._pending_updates};
      drains.add(lease);
      let result;
      try {result = original.apply(this, args);}
      catch (error) {drains.delete(lease); throw error;}
      // Return the cleanup continuation so an ignored native rejection stays
      // observable. A handled-and-discarded observer would silently swallow it.
      return result.finally(() => drains.delete(lease));
    };
    bindings.set(name, guarded);
    target_view[name] = guarded;
  }
  if (typeof target_view._updateSetViewportFunction === 'function') {
    bindings.set('_updateSetViewportFunction', configureViewport);
    target_view._updateSetViewportFunction = configureViewport;
    configureViewport.call(target_view);
  }
  let removal = null;
  const notify = errors => {
    if (!errors.length) return;
    const error = errors.length === 1 ? errors[0] : new AggregateError([...errors], 'Plotly native removal failed');
    // Native remove returns void. Throwing through it aborts Bokeh's remaining
    // child removals/builds. Report the same failure after that synchronous stage.
    queueMicrotask(() => {throw error;});
  };
  target_view._alg_graphs_native_lifecycle = {
    bindings, claimSetting, releaseSetting,
    get publication() {return publication?.viewport;},
    terminate() {terminal = true; cancelDrains(); target_view._rendered = false;},
    report(errors) {if (removal) removal.errors.push(...errors); else notify(errors);},
    remove(work) {
      if (removal) return work(removal.errors);
      const frame = {errors:[]};
      removal = frame;
      try {return work(frame.errors);}
      catch (error) {frame.errors.push(error);}
      finally {removal = null; notify(frame.errors);}
    },
  };
}
if (target_view) {
  if (data.disposed) {
    const errors = [];
    for (const retire of [target_view._alg_graphs_dispose, target_view._alg_graphs_dispose_viewport]) {
      try {retire?.();} catch (error) {errors.push(error);}
    }
    target_view._alg_graphs_native_lifecycle.report(errors);
  }
  else if (!target_view._alg_graphs_dispose_viewport) {
    const original_update = target_view._updateViewportFromProperty;
    const original_remove = target_view.remove;
    let retired = false, cleanupComplete = false, disposing = false, applying = false, ownsSetting = false, publishing = null, queued = null;
    const pending = new Set();
    const ownedPromises = new WeakSet();
    let lastRelayout = null;
    const enqueue = function(viewport, axis, camera = false) {
      if (retired) return Promise.resolve();
      viewport = structuredClone(viewport);
      if ((axis || camera) && queued?.axis === axis && queued.camera === camera && !queued.started &&
          this._plot_promise === queued.continuation && (!this._plot_scheduled || queued.afterScheduled)) {
        // Absolute scalar camera fields commute within one pending segment.
        // Merge disjoint fields, overwrite newer values, and retain one promise.
        queued.viewport = camera ? {...queued.viewport, ...viewport} : viewport;
        return queued.result;
      }
      if (axis && queued?.axis && !queued.started) queued.viewport = null;
      const job = {viewport, axis, camera, started:false, afterScheduled:!!this._plot_scheduled};
      pending.add(job);
      const previous = this._plot_promise;
      const operation = Promise.resolve(previous).then(async () => {
        // Retirement ends this generation's dependency ownership. A successor
        // can already depend on us: never inspect its live promise pointer.
        if (retired) return;
        // Panel's scheduled plot publishes its actual promise only when it
        // starts. Await that native work, never a later owned continuation
        // which can itself depend on this job.
        let native = this._plot_promise;
        while (!retired && native && native !== previous && !ownedPromises.has(native)) {
          await native;
          if (retired || native === this._plot_promise) break;
          native = this._plot_promise;
        }
        job.started = true;
        const request = job.viewport;
        job.viewport = null;
        if (retired || (axis && this.model.layout?.scene) || !request || !window.Plotly || !this.container?._fullLayout) return;
        const current = this.container._fullLayout;
        const changed = !axis || Object.entries(request).some(([key, value]) => {
          const previous = key.split('.').reduce((item, part) => item?.[part], current);
          return JSON.stringify(previous) !== JSON.stringify(value);
        });
        const payload = axis ? {...request, _update_from_property:true} : request;
        if (axis) {ownsSetting = target_view._alg_graphs_native_lifecycle.claimSetting(false); applying = true;}
        try {
          if (changed) await window.Plotly.relayout(this.container, payload);
          if (axis && !retired && queued === job) {
            // A render can publish its own axes while this request waits.
            // Reconcile the last accepted request without echoing it locally.
            applying = false;
            publishing = structuredClone(request);
            try {this.model.viewport = structuredClone(publishing);}
            finally {publishing = null;}
          }
        } finally {
          if (axis && ownsSetting) {target_view._alg_graphs_native_lifecycle.releaseSetting(ownsSetting); ownsSetting = false;}
          applying = false;
        }
      });
      const finished = () => {pending.delete(job); if (queued === job) queued = null;};
      // Keep Panel's native render chain usable after rejection. The separate
      // returned promise still rejects: callers observe it, or the browser
      // reports an unhandled rejection when a native signal ignores its result.
      job.continuation = operation.then(finished, finished);
      ownedPromises.add(job.continuation);
      job.result = operation.then(value => value);
      this._plot_promise = job.continuation;
      queued = job;
      return job.result;
    };
    const update = function() {
      // Panel's synchronous self-observation must not replace queued intent.
      if (this.model.layout?.scene || !this.model.viewport) return Promise.resolve();
      if (this._settingViewport && !applying) {
        const viewport = this.model.viewport;
        // Native and adapter publications suppress only their exact detached
        // echo; distinct synchronous observer intent belongs to a new request.
        const snapshot = publishing ?? target_view._alg_graphs_native_lifecycle.publication;
        const echo = snapshot && Object.keys(viewport).length === Object.keys(snapshot).length &&
          Object.entries(snapshot).every(([key, value]) => Object.hasOwn(viewport, key) && JSON.stringify(value) === JSON.stringify(viewport[key]));
        if (!snapshot || echo) return Promise.resolve();
      }
      return enqueue.call(this, this.model.viewport, true);
    };
    const submit = (payload, token) => {
      if (retired) return Promise.resolve();
      if (token && lastRelayout?.source === token.source && lastRelayout.sequence >= token.sequence) return Promise.resolve();
      lastRelayout = token;
      const entries = Object.entries(payload);
      const camera = token?.coalesce_camera === true && entries.length > 0 && entries.every(([key, value]) => {
        if (/^scene\.camera\.(eye|up|center)\.[xyz]$/.test(key)) return Number.isFinite(value);
        if (key === 'scene.camera.projection.type') return value === 'orthographic' || value === 'perspective';
        return key === 'scene.uirevision' && (typeof value === 'string' || Number.isFinite(value));
      });
      return enqueue.call(target_view, payload, false, camera);
    };
    const attempt = (errors, stage) => {try {return stage();} catch (error) {errors.push(error);}};
    const report = errors => {
      if (errors.length === 1) throw errors[0];
      if (errors.length) throw new AggregateError(errors, "Viewport cleanup failed");
    };
    const dispose = () => {
      if (cleanupComplete || disposing) return;
      retired = true;
      disposing = true;
      try {
        for (const job of pending) job.viewport = null;
        pending.clear();
        queued = null;
        lastRelayout = null;
        const errors = [];
        // Ownership includes final model publication, after self-observation
        // suppression ends. Release it before a reentrant replacement accepts intent.
        applying = false;
        if (ownsSetting) attempt(errors, () => {
          target_view._alg_graphs_native_lifecycle.releaseSetting(ownsSetting);
          ownsSetting = false;
        });
        attempt(errors, () => {
          if (target_view._updateViewportFromProperty === update)
            target_view._updateViewportFromProperty = original_update;
        });
        attempt(errors, () => {if (target_view.remove === remove) target_view.remove = original_remove;});
        attempt(errors, () => {
          if (target_view._alg_graphs_submit_relayout === submit) delete target_view._alg_graphs_submit_relayout;
        });
        // Keep the exact disposer available if another stage needs a retry.
        // A saved retired delegate must never remove a later lifetime's handles.
        if (!errors.length) attempt(errors, () => {
          if (target_view._alg_graphs_dispose_viewport === dispose) delete target_view._alg_graphs_dispose_viewport;
        });
        cleanupComplete = errors.length === 0;
        report(errors);
      } finally {disposing = false;}
    };
    const remove = function(...args) {
      return target_view._alg_graphs_native_lifecycle.remove(errors => {
        attempt(errors, dispose);
        // Explicit terminal intent also covers a native remove that itself fails
        // before Bokeh can abort its view. Live adapter disposal does not do this.
        attempt(errors, () => target_view._alg_graphs_native_lifecycle.terminate());
        return attempt(errors, () => original_remove.apply(this, args));
      });
    };
    target_view._updateViewportFromProperty = update;
    target_view.remove = remove;
    target_view._alg_graphs_dispose_viewport = dispose;
    target_view._alg_graphs_submit_relayout = submit;
  }
  if (!data.disposed && data.relayout_request && target_view._alg_graphs_submit_relayout) {
    target_view._alg_graphs_submit_relayout(data.relayout_request.payload,
      {source:data.id, sequence:data.relayout_request.sequence, coalesce_camera:data.relayout_request.coalesce_camera});
  }
}
