"""Explicit ownership of imperative Param and Bokeh callbacks."""

from functools import wraps
from types import FunctionType
from weakref import WeakMethod, WeakSet, ref
import panel as pn
from .lifecycle import CleanupErrors, unwatch_all


class _OwnedBokeh(pn.pane.Bokeh):
    """Keep dispatch wrappers traceable and wrap callbacks added after mount."""

    _callback_context = None
    _dispatch_wrappers = WeakSet()

    @classmethod
    def _property_callback_wrapper(cls, cb, doc, comm, callbacks):
        wrapper = wraps(cb)(super()._property_callback_wrapper(cb, doc, comm, callbacks))
        cls._dispatch_wrappers.add(wrapper)
        return wrapper

    @classmethod
    def _event_callback_wrapper(cls, cb, doc, comm, callbacks):
        wrapper = wraps(cb)(super()._event_callback_wrapper(cb, doc, comm, callbacks))
        cls._dispatch_wrappers.add(wrapper)
        return wrapper

    @classmethod
    def _unwrap_dispatch(cls, callback):
        # Identity, not __wrapped__ alone, identifies our notebook dispatchers.
        # A caller's functools.wraps decorator must remain the exact callable.
        while isinstance(callback, FunctionType) and callback in cls._dispatch_wrappers:
            callback = callback.__wrapped__
        return callback

    def _get_model(self, doc, root=None, parent=None, comm=None):
        model = super()._get_model(doc, root, parent, comm)
        self._callback_context = (doc, comm)
        return model

    def _cleanup(self, root=None):
        # Bokeh is caller-observable. Preserve application handlers, unwrapping
        # dead notebook dispatch contexts after our ledger removed its handlers.
        callbacks = {}
        for name, group in self.object._callbacks.items():
            callbacks[name] = []
            for callback in group:
                callbacks[name].append(self._unwrap_dispatch(callback))
        events = {}
        for name, group in self.object._event_callbacks.items():
            events[name] = []
            for callback in group:
                events[name].append(self._unwrap_dispatch(callback))
        super()._cleanup(root)
        self.object._callbacks.update(callbacks)
        self.object._event_callbacks.update(events)
        if not self._models:
            self._callback_context = None

    def watch_change(self, attribute, callback):
        model = self.object
        registered = callback
        if self._callback_context is not None:
            doc, comm = self._callback_context
            if comm and self.autodispatch:
                registered = self._property_callback_wrapper(
                    callback, doc, comm, model._callbacks.setdefault(attribute, []))
        model.on_change(attribute, registered)

        def disconnect():
            # Panel can wrap an existing handler again when mounting a new root.
            for current in list(model._callbacks.get(attribute, [])):
                original = self._unwrap_dispatch(current)
                if original is callback:
                    model.remove_on_change(attribute, current)
        return disconnect


class _Subscriptions:
    def __init__(self, owner=None):
        self._disconnectors = []
        self._clearing = False
        self._callbacks = []
        self._owner = ref(owner) if owner is not None else None

    def _guard(self, callback, source=None):
        self._callbacks.append(callback)
        weak_callback = WeakMethod(callback) if getattr(callback, "__self__", None) is not None else ref(callback)
        weak_owner = self._owner
        source_id = id(source) if source is not None else None
        def guarded(*args):
            owner = weak_owner() if weak_owner is not None else None
            if weak_owner is not None and (owner is None or owner.closed):
                return
            if owner is not None and source_id is not None and source_id == getattr(owner, "_projecting_widget", None):
                return
            function = weak_callback()
            if function is not None:
                return function(*args)
        return guarded

    def _require_owner_open(self):
        if self._owner is not None:
            owner = self._owner()
            if owner is None or owner.closed:
                raise RuntimeError("Subscription owner is closed")

    def watch(self, source, callback, parameters, *, onlychanged=True):
        self._require_owner_open()
        watcher = source.param.watch(self._guard(callback, source), parameters, onlychanged=onlychanged)
        handles = [watcher]
        self._disconnectors.append(lambda: unwatch_all(handles))
        self._require_owner_open()
        return watcher

    def click(self, button, callback):
        self._require_owner_open()
        watcher = button.on_click(self._guard(callback, button))
        handles = [watcher]
        self._disconnectors.append(lambda: unwatch_all(handles))
        self._require_owner_open()
        return watcher

    def change(self, pane, attribute, callback):
        self._require_owner_open()
        guarded = self._guard(callback, pane.object)
        def changed(attr, old, new):
            return guarded(attr, old, new)
        self._disconnectors.append(pane.watch_change(attribute, changed))
        self._require_owner_open()

    def clear(self):
        # Remove only callbacks registered here, preserving external subscriptions.
        if self._clearing:
            return
        self._clearing = True
        errors = CleanupErrors()
        try:
            for disconnect in reversed(list(self._disconnectors)):
                def release(disconnect=disconnect):
                    disconnect()
                    self._disconnectors[:] = [item for item in self._disconnectors if item is not disconnect]
                errors.run(release)
            if not self._disconnectors:
                self._callbacks.clear()
        finally:
            self._clearing = False
        errors.raise_if_any()
