// Panel 1.11 synchronizes a shared Cartesian viewport using view.el, but
// Plotly owns view.container. Install before first layout so another view's
// initial viewport cannot relayout an uninitialized or non-Plotly element.
const target_view = view.parent?._child_views?.get(data.target);
if (target_view) {
  if (data.disposed) target_view._alg_graphs_dispose_viewport?.();
  else if (!data.target.layout.scene && !target_view._alg_graphs_dispose_viewport) {
    const original_update = target_view._updateViewportFromProperty;
    const original_remove = target_view.remove;
    let retired = false, applying = false, queued = null;
    const ownedPromises = new WeakSet();
    const update = function() {
      // Panel uses this flag for its own synchronous viewport observations too.
      // Preserve external requests during our relayout, but do not echo the
      // native render's self-observation over an already queued request.
      if (retired || !this.model.viewport || (this._settingViewport && !applying)) return Promise.resolve();
      const viewport = structuredClone(this.model.viewport);
      if (queued && !queued.started && this._plot_promise === queued.continuation &&
          (!this._plot_scheduled || queued.afterScheduled)) {
        queued.viewport = viewport;
        return queued.result;
      }
      if (queued && !queued.started) queued.viewport = null;
      const job = {viewport, started:false, afterScheduled:!!this._plot_scheduled};
      const previous = this._plot_promise;
      const operation = Promise.resolve(previous).then(async () => {
        // Panel's scheduled plot publishes its actual promise only when it
        // starts. Await that native work, never a later owned continuation
        // which can itself depend on this job.
        let native = this._plot_promise;
        while (native && native !== previous && !ownedPromises.has(native)) {
          await native;
          if (retired || native === this._plot_promise) break;
          native = this._plot_promise;
        }
        job.started = true;
        const request = job.viewport;
        job.viewport = null;
        if (retired || !request || !window.Plotly || !this.container?._fullLayout) return;
        const current = this.container._fullLayout;
        const changed = Object.entries(request).some(([key, value]) => {
          const previous = key.split('.').reduce((item, part) => item?.[part], current);
          return JSON.stringify(previous) !== JSON.stringify(value);
        });
        const payload = {...request, _update_from_property:true};
        this._settingViewport = applying = true;
        try {
          if (changed) await window.Plotly.relayout(this.container, payload);
          if (!retired && queued === job) {
            // A render can publish its own axes while this request waits.
            // Reconcile the last accepted request without echoing it locally.
            applying = false;
            this.model.viewport = structuredClone(request);
          }
        } finally { this._settingViewport = applying = false; }
      });
      const finished = () => {if (queued === job) queued = null;};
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
    const dispose = () => {
      if (retired) return;
      retired = true;
      if (queued) queued.viewport = null;
      queued = null;
      if (target_view._updateViewportFromProperty === update)
        target_view._updateViewportFromProperty = original_update;
      if (target_view.remove === remove) target_view.remove = original_remove;
      delete target_view._alg_graphs_dispose_viewport;
    };
    const remove = function(...args) {
      dispose();
      return original_remove.apply(this, args);
    };
    target_view._updateViewportFromProperty = update;
    target_view.remove = remove;
    target_view._alg_graphs_dispose_viewport = dispose;
  }
}
