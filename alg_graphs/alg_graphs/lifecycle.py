"""Per-view lifecycle bookkeeping; no global viewer or graph registry."""

from weakref import ref
from bokeh.core.property.descriptors import UnsetValueError
import panel as pn
import param



class CleanupErrors:
    """Finish independent owned cleanup stages, then report every failure."""

    def __init__(self, *, catch=Exception):
        # Acquisition rollback explicitly opts in to cancellation cleanup.
        self.errors = []
        self._catch = catch

    def run(self, function, *args, **kwargs):
        try:
            return function(*args, **kwargs)
        except self._catch as error:
            self.errors.append(error)

    def raise_if_any(self):
        if len(self.errors) == 1:
            raise self.errors[0]
        if self.errors:
            raise BaseExceptionGroup("Graph viewer cleanup failed", self.errors)


def _reactive_data(model):
    """A session may destroy required data before invoking its cleanup callbacks."""
    try:
        return model.data
    except UnsetValueError:
        return None


def _dispose_initializer(component):
    for key, (model, _) in list(component._models.items()):
        if _reactive_data(model) is None:
            component._models.pop(key, None)
    component.disposed = True


def parameter_watchers(obj):
    watchers = {}
    for entries in obj.param.watchers.values():
        for group in entries.values():
            watchers.update((id(w), w) for w in group)
    return list(watchers.values())


def unwatch_all(watchers):
    for watcher in watchers:
        (watcher.inst if watcher.inst is not None else watcher.cls).param.unwatch(watcher)
    watchers.clear()


class _Mounts:
    def __init__(self, owner=None):
        self.owner = ref(owner) if owner is not None else lambda: None
        self.roots = {}
        self.disposing = False

    def add(self, root, doc, component):
        key = root.ref["id"]
        if key in self.roots:
            return
        weak_component = ref(component)
        def destroyed(context):
            view = weak_component()
            if view is not None:
                view._cleanup(root)
        doc.on_session_destroyed(destroyed)
        self.roots[key] = (root, doc, destroyed)

    def release(self, root, component):
        if root is None:
            return
        entry = self.roots.pop(root.ref["id"], None)
        if entry is None:
            return
        view = pn.state._views.get(root.ref["id"])
        if view is not None and view[0] is component:
            pn.state._views.pop(root.ref["id"], None)
        _, doc, callback = entry
        doc.session_destroyed_callbacks = doc.session_destroyed_callbacks - {callback}
        owner = self.owner()
        if not self.roots and not self.disposing and owner is not None:
            owner.close()

    def dispose(self, component):
        self.disposing = True
        errors = CleanupErrors()
        for key, (root, _, _) in list(self.roots.items()):
            errors.run(component._cleanup, root)
            errors.run(self.release, root, component)
            view = pn.state._views.get(key)
            # Never remove a caller's enclosing/shared view or its comm.
            if view is not None and view[0] is component:
                pn.state._views.pop(key, None)
        self.owner = lambda: None
        errors.raise_if_any()


class _LifecycleRow(pn.Row):
    def __init__(self, owner, *objects, **params):
        self._mounts = _Mounts(owner)
        super().__init__(*objects, **params)

    def _get_model(self, doc, root=None, parent=None, comm=None):
        if self._mounts.disposing:
            raise RuntimeError("Graph viewer is closed")
        owner = self._mounts.owner()
        if owner is not None:
            owner._require_open()
        model = super()._get_model(doc, root, parent, comm)
        self._mounts.add(root or model, doc, self)
        return model

    def _cleanup(self, root=None):
        super()._cleanup(root)
        self._mounts.release(root, self)


def detach_param_pane(pane):
    # Param owns the exact widget/model binding handles in this list.
    unwatch_all(pane._internal_callbacks)
    with param.parameterized.discard_events(pane):
        pane.object = None
    pane._widgets.clear()


def cleanup_components(components, roots):
    errors = CleanupErrors()
    for component in components:
        if isinstance(component, pn.pane.Plotly):
            for model, _ in getattr(component, "_plot_models", component._models).values():
                for source in model.data_sources:
                    errors.run(setattr, source, "data", {})
                errors.run(model.update, data_sources=[], data=[], layout={})
        for root in roots:
            errors.run(component._cleanup, root)
        if hasattr(component, "_callback_context"):
            component._callback_context = None
    errors.raise_if_any()



def _cleanup_detached_widget_models(widget, roots):
    """Finish stale per-root registrations only after a parent detached its model.

    Legacy mapping-layout deletion can lose its old-object snapshot. Delegate
    cleanup back to Panel for disconnected owned roots, never attached models or
    another caller's root. This is retirement work, not an update-time scan.
    """
    for key, root in roots.items():
        entry = widget._models.get(key)
        if entry is None:
            continue
        model, parent = entry
        if parent is not None and model not in parent.references():
            widget._cleanup(root)
