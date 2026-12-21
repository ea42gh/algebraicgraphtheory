"""Per-view lifecycle bookkeeping; no global viewer or graph registry."""

from dataclasses import dataclass
from contextlib import contextmanager
from contextvars import ContextVar
from weakref import ref
from bokeh.model import Model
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
    errors = CleanupErrors()
    for watcher in list(watchers):
        def release(watcher=watcher):
            source = watcher.inst if watcher.inst is not None else watcher.cls
            # A provider can remove its handle before raising. Retrying that
            # exact release must not unwatch again or touch caller handles.
            if any(current is watcher for current in parameter_watchers(source)):
                source.param.unwatch(watcher)
            watchers[:] = [current for current in watchers if current is not watcher]
        errors.run(release)
    errors.raise_if_any()


class _CleanupPass:
    def __init__(self):
        self.active = True
        self.attempted = {}


_active_cleanup_pass = ContextVar("alg_graphs_cleanup_pass", default=None)


@contextmanager
def cleanup_pass():
    """Join nested synchronous close calls without retaining resources afterward."""
    current = _active_cleanup_pass.get()
    if current is not None and current.active:
        yield current
        return
    current = _CleanupPass()
    token = _active_cleanup_pass.set(current)
    try:
        yield current
    finally:
        current.active = False
        current.attempted.clear()
        _active_cleanup_pass.reset(token)


class CleanupRetries:
    """Retain only unfinished release actions, joining recursive attempts."""

    _DEFERRED = object()

    def __init__(self, *, once_per_cleanup=False):
        self._once_per_cleanup = once_per_cleanup
        self._pending = []
        self._running = set()
        self._attempted = None

    @property
    def pending_count(self):
        return len(self._pending)

    def add(self, function, *args):
        """Enroll an exact release without executing a provider."""
        entry = next((item for item in self._pending
                      if (item[0] is function or
                          (getattr(item[0], "__self__", None) is getattr(function, "__self__", None)
                           and getattr(item[0], "__func__", item[0]) is getattr(function, "__func__", function)))
                      and len(item[1]) == len(args)
                      and all(a is b for a, b in zip(item[1], args))), None)
        if entry is None:
            entry = (function, args)
            self._pending.append(entry)
        return entry

    @staticmethod
    def call_method(owner, name, *args):
        return getattr(owner, name)(*args)

    def add_method(self, owner, name, *args):
        return self.add(self.call_method, owner, name, *args)

    @staticmethod
    def close_component(component):
        # An after-close observer can fail after the child acknowledged complete
        # physical disposal. Preserve its first error, but do not call it again.
        # Terminal flags alone are not acknowledgement of physical completion.
        if getattr(component, "_cleanup_complete", None) is True:
            return
        component.close()
        if getattr(component, "_cleanup_complete", None) is False:
            return CleanupRetries._DEFERRED

    def add_close(self, component):
        return self.add(self.close_component, component)


    @staticmethod
    def set_attribute(owner, name, value):
        if getattr(owner, name, object()) is not value:
            setattr(owner, name, value)

    @staticmethod
    def set_parameter(owner, name, value):
        with param.parameterized.discard_events(owner):
            CleanupRetries.set_attribute(owner, name, value)

    def run(self, errors, function, *args):
        entry = self.add(function, *args)
        self._run_entry(errors, entry)
        if any(item is entry for item in self._pending):
            return self._DEFERRED

    def _run_entry(self, errors, entry):
        if not any(item is entry for item in self._pending) or id(entry) in self._running:
            return
        if self._attempted is not None:
            if id(entry) in self._attempted:
                return
            # Retain identities for this pass so temporary entries cannot reuse
            # an earlier entry's id after nested completion.
            self._attempted[id(entry)] = entry
        current = _active_cleanup_pass.get()
        if self._once_per_cleanup and current is not None and current.active:
            if id(entry) in current.attempted:
                return
            current.attempted[id(entry)] = entry
        function, args = entry
        self._running.add(id(entry))
        def release():
            result = function(*args)
            if result is not self._DEFERRED:
                self._pending[:] = [item for item in self._pending if item is not entry]
        try:
            errors.run(release)
        finally:
            self._running.remove(id(entry))

    def retry(self, errors):
        outer = self._attempted is None
        if outer:
            self._attempted = {}
        try:
            for entry in list(self._pending):
                self._run_entry(errors, entry)
        finally:
            if outer:
                self._attempted = None


class _GUIControlCleanup:
    """Own discovery and every independent GUI teardown stage until completion."""

    def __init__(self, tops, roots, layout, download):
        self._roots = tuple(roots)
        self._components = {}
        self._discovery = CleanupRetries()
        self._bindings = CleanupRetries()
        self._before_models = CleanupRetries()
        self._models = CleanupRetries()
        self._after_models = CleanupRetries()
        self._layouts = CleanupRetries()
        self._add_component(layout)
        for top in tops:
            if top is not None:
                self._add_component(top)
                self._discovery.add(self._discover, top)
        if download is not None:
            self._before_models.add(self._clear_download, download)
        if layout is not None:
            self._before_models.add(setattr, layout, "objects", [])
        for top in tops:
            if isinstance(top, pn.pane.Plotly):
                self._before_models.add(self.close_component, top)
        if layout is not None:
            self._after_models.add_method(layout._mounts, "dispose", layout)
            self._after_models.add_method(layout, "_release_accessibility")

    @staticmethod
    def close_component(component):
        return CleanupRetries.close_component(component)

    @staticmethod
    def _disable(widget):
        with param.parameterized.discard_events(widget):
            widget.disabled = True

    @staticmethod
    def _clear_download(widget):
        with param.parameterized.discard_events(widget):
            widget.callback = None

    def _add_component(self, component):
        if component is None or id(component) in self._components:
            return
        # Retain identities until the plan completes; a repaired discovery must
        # not confuse a newly allocated component with a released object's id.
        self._components[id(component)] = component
        if isinstance(component, pn.Param):
            self._bindings.add(detach_param_pane, component)
        if isinstance(component, pn.widgets.Widget):
            self._bindings.add(self._disable, component)
        self._models.add(cleanup_components, (component,), self._roots)
        if isinstance(component, (pn.Row, pn.Column, pn.Tabs)):
            self._layouts.add(setattr, component, "objects", [])

    def _discover(self, top):
        # Snapshot before changing bindings or children. A failed discovery stays
        # owned, while known independent panes/models can still be retired.
        components = list(top.select())
        for component in components:
            self._add_component(component)

    def close(self):
        errors = CleanupErrors(catch=BaseException)
        for journal in (self._discovery, self._bindings, self._before_models,
                        self._models, self._after_models):
            journal.retry(errors)
        # Keep undiscovered controls structurally available for a repaired retry.
        if not self._discovery.pending_count:
            self._layouts.retry(errors)
        errors.raise_if_any()
        if any(journal.pending_count for journal in (self._discovery, self._bindings, self._before_models,
                                                     self._models, self._after_models, self._layouts)):
            return CleanupRetries._DEFERRED


class _Mounts:
    def __init__(self, owner=None):
        self.owner = ref(owner) if owner is not None else lambda: None
        self.roots = {}
        self.pending = {}
        self.disposing = False
        self._dispose_retries = CleanupRetries()
        self._dispose_roots = {}
        self._callback_retries = CleanupRetries(once_per_cleanup=True)

    def add(self, root, doc, component):
        key = root.ref["id"]
        if key in self.roots:
            return
        weak_component = ref(component)
        def destroyed(context):
            view = weak_component()
            if view is not None:
                view._cleanup(root)
        entry = (root, doc, destroyed)
        self.roots[key] = entry
        try:
            doc.on_session_destroyed(destroyed)
        except BaseException as error:
            errors = CleanupErrors(catch=BaseException)
            retirement = errors.run(self._unregister, doc, destroyed)
            if not errors.errors and retirement is not CleanupRetries._DEFERRED and self.roots.get(key) is entry:
                self.roots.pop(key)
            if errors.errors:
                raise BaseExceptionGroup("Mount registration and rollback failed", [error, *errors.errors]) from None
            raise
        if self.roots.get(key) is not entry:
            # Reentrant close may finish before a caller's registration wrapper.
            self._unregister(doc, destroyed)

    @staticmethod
    def _remove_callback(doc, callback):
        if callback in doc.session_destroyed_callbacks:
            doc.session_destroyed_callbacks = doc.session_destroyed_callbacks - {callback}

    def _unregister(self, doc, callback):
        errors = CleanupErrors(catch=BaseException)
        result = self._callback_retries.run(errors, self._remove_callback, doc, callback)
        errors.raise_if_any()
        return result

    def discard(self, root, component):
        """Unregister an acquisition without treating rollback as final-view disposal."""
        if root is None:
            return False
        entry = self.roots.get(root.ref["id"])
        view = pn.state._views.get(root.ref["id"])
        if view is not None and view[0] is component:
            pn.state._views.pop(root.ref["id"], None)
        if entry is None:
            return False
        _, doc, callback = entry
        if self._unregister(doc, callback) is CleanupRetries._DEFERRED:
            return CleanupRetries._DEFERRED
        if self.roots.get(root.ref["id"]) is entry:
            self.roots.pop(root.ref["id"])
        return True

    def release(self, root, component):
        result = self.discard(root, component)
        if result is CleanupRetries._DEFERRED:
            return result
        if not result:
            return
        owner = self.owner()
        if not self.roots and not self.disposing and owner is not None:
            owner.close()

    def pending_roots(self, component, attempt=None):
        """Return roots captured from each exact Panel model acquisition."""
        attempts = [attempt] if attempt is not None else list(self.pending.values())
        return {construction["root"].id: construction["root"] for construction in attempts
                if construction["model"] is not None}

    def roots_for_cleanup(self, component):
        roots = {key: entry[0] for key, entry in self.roots.items()}
        roots.update(self.pending_roots(component))
        return roots

    @staticmethod
    def _discard_owned_view(component, key):
        view = pn.state._views.get(key)
        if view is not None and view[0] is component:
            pn.state._views.pop(key, None)

    @cleanup_pass()
    def dispose(self, component):
        self.disposing = True
        # Releasing a mount can remove it before another stage reports failure.
        # Keep the exact component/root work independent of that discovery map.
        for key, root in self.roots_for_cleanup(component).items():
            if key in self._dispose_roots:
                continue
            self._dispose_roots[key] = root
            self._dispose_retries.add_method(component, "_cleanup", root)
            self._dispose_retries.add_method(self, "release", root, component)
            self._dispose_retries.add(self._discard_owned_view, component, key)
        errors = CleanupErrors(catch=BaseException)
        self._dispose_retries.retry(errors)
        self._callback_retries.retry(errors)
        self.owner = lambda: None
        if not self._dispose_retries.pending_count:
            self._dispose_roots.clear()
        errors.raise_if_any()
        if self._dispose_retries.pending_count or self._callback_retries.pending_count:
            return CleanupRetries._DEFERRED


@dataclass
class _RootAcquisition:
    primary_attempt: object | None = None
    root: Model | None = None
    children: tuple = ()


class _RootAcquisitionMixin:
    """Keep public preprocessing/publication inside the owning component's rollback."""

    def __init__(self, *args, **kwargs):
        self._root_acquisitions = []
        super().__init__(*args, **kwargs)

    def _pending_model_acquisition(self, root):
        if root is None:
            return None
        return next((item for item in self._mounts.pending.values() if item["root"] is root), None)

    def _require_model_root_available(self, root):
        self._require_live()
        if self._pending_model_acquisition(root) is not None:
            raise RuntimeError("Graph viewer is already being constructed for this root")

    def _require_model_acquisition_live(self, attempt):
        self._require_live()
        if attempt.get("unsupported_parent_reentry"):
            raise RuntimeError("ReactiveHTML parent reentry during graph construction is unsupported; retry parent.param.trigger('objects') after the construction callback returns")
        if attempt["released"]:
            raise RuntimeError("Graph viewer model acquisition was released during construction")

    def _acquire_model(self, doc, root, parent=None, comm=None):
        self._require_live()
        attempt = self._pending_model_acquisition(root)
        if attempt is not None:
            self._require_model_acquisition_live(attempt)
            if (parent is None or attempt["parent"] is not parent or attempt["model"] is None
                    or self._models.get(root.id, (None,))[0] is not attempt["model"]):
                raise RuntimeError("Graph viewer is already being constructed for this root")
            if "children" in parent.properties() and isinstance(parent.children, dict):
                # ReactiveHTML does not implement ListPanel's RerenderError
                # handshake. Refuse partial publication even if a caller catches
                # this error; the primary attempt must roll back and be retried.
                attempt["unsupported_parent_reentry"] = True
                self._require_model_acquisition_live(attempt)
            # Reuse only the staged public model and exact primary parent lease.
            return super()._acquire_model(doc, root, parent, comm)
        if root.id in self._models or parent is None:
            return super()._acquire_model(doc, root, parent, comm)
        # Panel may reuse an unchanged child's cache during reentrant parent
        # publication. Its outer snapshot must then be reconciled after commit.
        def snapshot(value):
            if isinstance(value, dict):
                return tuple((key, snapshot(item)) for key, item in value.items())
            if isinstance(value, (list, tuple)):
                return tuple(snapshot(item) for item in value)
            return value
        contents = {name: snapshot(getattr(parent, name)) for name in ("children", "tabs")
                    if name in parent.properties()}
        model = super()._acquire_model(doc, root, parent, comm)
        # Compare actual contents: Document.hold can defer property callbacks
        # until after the enclosing publication, too late to request a rerender.
        changed = any(snapshot(getattr(parent, name)) != previous for name, previous in contents.items())
        if changed:
            from panel.pane.base import RerenderError
            # The successful child is already committed. Panel retries from its
            # current objects and reuses that exact model and parent lease.
            raise RerenderError("Caller contents changed during graph construction")
        return model

    def _release_model(self, root, parent=None):
        attempt = self._pending_model_acquisition(root)
        if attempt is not None:
            # A rejected parent never acquired this pending model. Its removal
            # must not invoke Panel's unregistered-model cleanup fallback.
            if attempt["parent"] is parent:
                attempt["released"] = True
                self._rollback_construction(root, children=attempt.get("children", ()))
            return
        if (root is not None and root.id not in self._models
                and root.id not in self._model_parents and root.id not in self._mounts.roots):
            return
        return super()._release_model(root, parent)

    def _claim_root_acquisition(self, token):
        if not self._root_acquisitions:
            return None
        acquisition = self._root_acquisitions[-1]
        if acquisition.primary_attempt is not None:
            return None
        acquisition.primary_attempt = token
        return acquisition

    def _commit_root_acquisition(self, acquisition, token, root, children=()):
        if acquisition is None:
            return
        if acquisition.primary_attempt is not token:
            raise RuntimeError("Public root acquisition belongs to another model attempt")
        acquisition.root, acquisition.children = root, children

    def get_root(self, doc=None, comm=None, preprocess=True):
        acquisition = _RootAcquisition()
        self._root_acquisitions.append(acquisition)
        try:
            root = super().get_root(doc, comm, preprocess)
            self._require_live()
            return root
        except BaseException as error:
            if acquisition.root is not None:
                errors = CleanupErrors(catch=BaseException)
                errors.run(self._rollback_construction, acquisition.root, children=acquisition.children)
                if errors.errors:
                    raise BaseExceptionGroup("Graph viewer publication and rollback failed", [error, *errors.errors]) from None
            raise
        finally:
            self._root_acquisitions.pop()


class _LifecycleRow(_RootAcquisitionMixin, pn.Row):
    def __init__(self, owner, *objects, **params):
        self._mounts = _Mounts(owner)
        super().__init__(*objects, **params)

    def _require_live(self):
        if self._mounts.disposing:
            raise RuntimeError("Graph viewer closed during construction")
        owner = self._mounts.owner()
        if owner is not None:
            owner._require_open()

    def _finalize_model(self, model, root):
        """Complete subclass work before mount commitment and the final liveness check."""

    def _get_model(self, doc, root=None, parent=None, comm=None):
        token = object()
        acquisition = self._claim_root_acquisition(token)
        self._require_model_root_available(root)
        attempt = dict(root=root, parent=parent, released=False, model=None, previous_models=dict(self._models),
                       children=tuple(child for child in self.select() if child is not self))
        self._mounts.pending[token] = attempt
        try:
            model = super()._get_model(doc, root, parent, comm)
            self._require_model_acquisition_live(attempt)
            self._finalize_model(model, root or model)
            self._require_model_acquisition_live(attempt)
            self._mounts.add(root or model, doc, self)
            self._require_model_acquisition_live(attempt)
            self._commit_root_acquisition(acquisition, token, root or model, attempt["children"])
            return model
        except BaseException as error:
            errors = CleanupErrors(catch=BaseException)
            for pending_root in self._mounts.pending_roots(self, attempt).values():
                errors.run(self._rollback_construction, pending_root, children=attempt["children"])
            if errors.errors:
                raise BaseExceptionGroup("Graph viewer construction and rollback failed",
                                         [error, *errors.errors]) from None
            raise
        finally:
            self._mounts.pending.pop(token, None)

    def _get_objects(self, model, old_objects, doc, root, comm=None):
        if self._mounts.pending:
            construction = next(reversed(self._mounts.pending.values()))
            previous = construction["previous_models"].get(root.id)
            if construction["model"] is None and (previous is None or previous[0] is not model):
                # Panel calls this hook with the newly allocated model/root before
                # acquiring children. Regular updates to prior roots are excluded.
                construction["root"] = root
                construction["model"] = model
        return super()._get_objects(model, old_objects, doc, root, comm)

    def _rollback_construction(self, root, *, children):
        errors = CleanupErrors(catch=BaseException)
        errors.run(super()._cleanup, root)
        # A child cleanup failure must not strand its independent siblings.
        for child in children:
            if root.id in getattr(child, "_models", {}):
                errors.run(child._cleanup, root)
        errors.run(self._mounts.discard, root, self)
        errors.raise_if_any()

    def _cleanup(self, root=None):
        super()._cleanup(root)
        return self._mounts.release(root, self)


def detach_param_pane(pane):
    # Param owns the exact widget/model binding handles in this list.
    errors = CleanupErrors()
    errors.run(unwatch_all, pane._internal_callbacks)
    with param.parameterized.discard_events(pane):
        errors.run(setattr, pane, "object", None)
    errors.run(pane._widgets.clear)
    errors.raise_if_any()


def cleanup_components(components, roots):
    errors = CleanupErrors()
    deferred = False
    for component in components:
        # Pane-owned resource journals retain their exact sources through reentry.
        # Plain Panel Plotly panes use the generic buffer-release fallback.
        if isinstance(component, pn.pane.Plotly) and not callable(getattr(component, "_cleanup_resources", None)):
            for model, _ in getattr(component, "_plot_models", component._models).values():
                for source in model.data_sources:
                    errors.run(setattr, source, "data", {})
                errors.run(model.update, data_sources=[], data=[], layout={})
        for root in roots:
            result = errors.run(component._cleanup, root)
            deferred |= result is CleanupRetries._DEFERRED
        if hasattr(component, "_callback_context"):
            component._callback_context = None
    errors.raise_if_any()
    if deferred:
        return CleanupRetries._DEFERRED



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
