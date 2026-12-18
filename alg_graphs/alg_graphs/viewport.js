// Panel 1.11 synchronizes a shared Cartesian viewport using view.el, but
// Plotly owns view.container. Install before first layout so another view's
// initial viewport cannot relayout an uninitialized or non-Plotly element.
const target_view = view.parent?._child_views?.get(data.target);
if (target_view) {
  if (data.disposed) target_view._alg_graphs_dispose_viewport?.();
  else if (!data.target.layout.scene && !target_view._alg_graphs_dispose_viewport) {
    const original_update = target_view._updateViewportFromProperty;
    const original_remove = target_view.remove;
    const update = async function() {
      if (!window.Plotly || this._settingViewport || this._reacting ||
          !this.model.viewport || !this.container?._fullLayout) return;
      const current = this.container._fullLayout;
      const changed = Object.entries(this.model.viewport).some(([key, value]) => {
        const previous = key.split('.').reduce((item, part) => item?.[part], current);
        return JSON.stringify(previous) !== JSON.stringify(value);
      });
      if (!changed) return;
      const viewport = structuredClone(this.model.viewport);
      viewport._update_from_property = true;
      this._settingViewport = true;
      try { await window.Plotly.relayout(this.container, viewport); }
      finally { this._settingViewport = false; }
    };
    const dispose = () => {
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
