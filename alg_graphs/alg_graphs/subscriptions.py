"""Explicit ownership of imperative Param and Bokeh callbacks."""

from contextlib import ExitStack
from functools import wraps
from types import FunctionType
from weakref import WeakKeyDictionary, WeakMethod, WeakSet, WeakValueDictionary, ref
import panel as pn
from .lifecycle import CleanupErrors, parameter_watchers, unwatch_all


class _LegacyOwnedBokeh(pn.pane.Bokeh):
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

        return lambda: self._disconnect_change(model, attribute, callback)

    @classmethod
    def _disconnect_change(cls, model, attribute, callback):
        # Panel may wrap an existing callback again when another root mounts.
        # Only our traceable dispatch wrappers may be unwrapped for ownership.
        for current in list(model._callbacks.get(attribute, [])):
            if cls._unwrap_dispatch(current) is callback:
                model.remove_on_change(attribute, current)


# Panel 1.12 owns dispatch-wrapper lifetimes per root. Keep the 1.11 adapter
# isolated; snapshotting/restoring newer wrappers would resurrect released
# notebook contexts. Detect the ownership protocol, not an upstream version.
if hasattr(pn.pane.Bokeh, "_release_callback_wrappers"):
    class _OwnedBokeh(pn.pane.Bokeh):
        """Use Panel's root-owned wrappers and preserve exact caller callbacks."""

        # Weak dispatcher identities, not pane/model/session ownership. Only
        # objects obtained from actual owned root ledgers enter this index.
        _root_dispatchers = WeakValueDictionary()
        _local_dispatch_owners = WeakKeyDictionary()

        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            self._callback_contexts = {}
            self._local_dispatchers = WeakSet()

        def _get_model(self, doc, root=None, parent=None, comm=None):
            model = super()._get_model(doc, root, parent, comm)
            if root is not None:
                self._callback_contexts[root.ref['id']] = (doc, comm)
                for dispatcher in self._callback_wrappers.get(root.ref['id'], ()):
                    self._root_dispatchers[id(dispatcher)] = dispatcher
            return model

        def _cleanup(self, root=None):
            super()._cleanup(root)
            if root is not None:
                self._callback_contexts.pop(root.ref['id'], None)
            if not self._callback_contexts:
                for callbacks in self.object._callbacks.values():
                    callbacks[:] = [self._unwrap_inactive_dispatch(cb) for cb in callbacks]

        def watch_change(self, attribute, callback):
            model = self.object
            registered = callback
            if self.autodispatch and any(comm is not None for _, comm in self._callback_contexts.values()):
                owner = ref(self)
                @wraps(callback)
                def dispatch(attr, old, new):
                    pane = owner()
                    contexts = list(pane._callback_contexts.values()) if pane is not None and pane.autodispatch else []
                    with ExitStack() as holds:
                        seen = set()
                        for doc, comm in contexts:
                            key = (id(doc), id(comm))
                            if comm is not None and key not in seen:
                                seen.add(key)
                                holds.enter_context(pn.io.hold(doc, comm=comm))
                        return callback(attr, old, new)
                self._local_dispatchers.add(dispatch)
                self._local_dispatch_owners[dispatch] = owner
                registered = dispatch
            # Existing caller dispatchers and root ledgers are never rebuilt.
            # The prepared identity is already known if on_change has an effect
            # and then raises; the subscription ledger can remove that exact route.
            model.on_change(attribute, registered)
            return lambda: self._disconnect_change(model, attribute, callback)

        @classmethod
        def _unwrap_inactive_dispatch(cls, callback):
            # Another pane can reveal this local function only after its own
            # upstream root dispatcher has retired. Weak exact identities let
            # that pane finish restoration without touching live owner contexts.
            while isinstance(callback, FunctionType):
                owner_ref = cls._local_dispatch_owners.get(callback)
                if owner_ref is None:
                    break
                owner = owner_ref()
                if owner is not None and owner._callback_contexts:
                    break
                callback = callback.__wrapped__
            return callback

        def _unwrap_local_dispatch(self, callback):
            while isinstance(callback, FunctionType) and callback in self._local_dispatchers:
                callback = callback.__wrapped__
            return callback

        def _disconnect_change(self, model, attribute, callback):
            # Only actual upstream ledger objects identify dispatchers. Caller
            # decorators and copied function metadata cannot transfer ownership.
            for current in list(model._callbacks.get(attribute, [])):
                original = current
                while True:
                    if self._root_dispatchers.get(id(original)) is original:
                        original = original.callback
                        continue
                    unwrapped = self._unwrap_local_dispatch(original)
                    if unwrapped is original:
                        break
                    original = unwrapped
                if original is callback:
                    model.remove_on_change(attribute, current)
else:
    _OwnedBokeh = _LegacyOwnedBokeh


class _CallbackPhase:
    """Logical delivery is independent of unfinished physical release."""

    def __init__(self):
        self.state = "preparing"

    def activate(self):
        if self.state != "preparing":
            raise RuntimeError("Callback registration was retired before commitment")
        self.state = "active"

    def retire(self):
        self.state = "retired"


class _Subscriptions:
    def __init__(self, owner=None):
        self._disconnectors = []
        self._clearing = False
        self._release_generation = 0
        self._callbacks = []
        self._owner = ref(owner) if owner is not None else None

    def _guard(self, callback, phase, source=None):
        weak_callback = WeakMethod(callback) if getattr(callback, "__self__", None) is not None else ref(callback)
        weak_owner = self._owner
        source_id = id(source) if source is not None else None
        def guarded(*args):
            if phase.state != "active":
                return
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
        if self._clearing:
            raise RuntimeError("Subscriptions are releasing")
        if self._owner is not None:
            owner = self._owner()
            if owner is None or owner.closed:
                raise RuntimeError("Subscription owner is closed")

    def _acquire(self, callback, acquire, release, phase):
        self._require_owner_open()
        generation = self._release_generation
        # The release and callback keeper exist before a provider can have any
        # effect. Native callbacks retain only the weak guard, not this keeper.
        keeper = (callback,)
        def disconnect():
            phase.retire()
            release()
            self._disconnectors[:] = [item for item in self._disconnectors if item is not disconnect]
            self._callbacks[:] = [item for item in self._callbacks if item is not keeper]
        def claim():
            if not any(item is disconnect for item in self._disconnectors):
                self._disconnectors.append(disconnect)
            if not any(item is keeper for item in self._callbacks):
                self._callbacks.append(keeper)
        disconnect.retire = phase.retire
        claim()
        try:
            result = acquire()
            self._require_owner_open()
            if generation != self._release_generation:
                raise RuntimeError("Subscription acquisition was released during registration")
            phase.activate()
            return result
        except BaseException as primary:
            # Reentrant close may have released the stage before the provider
            # returned a late effect. Reclaim it for exact rollback and retry.
            claim()
            errors = CleanupErrors(catch=BaseException)
            errors.run(disconnect)
            if errors.errors:
                raise BaseExceptionGroup("Subscription acquisition and rollback failed", [primary, *errors.errors]) from None
            raise

    def _watch(self, source, callback, acquire):
        self._require_owner_open()
        phase = _CallbackPhase()
        guarded = self._guard(callback, phase, source)
        handles = []
        def register():
            watcher = acquire(guarded)
            handles.append(watcher)
            return watcher
        def release():
            # A throwing provider may never return its handle. The prepared
            # guard is unique, so foreign reentrant registrations stay untouched.
            targets = {id(w): w for w in handles}
            targets.update((id(w), w) for w in parameter_watchers(source) if w.fn is guarded)
            unwatch_all(list(targets.values()))
        return self._acquire(callback, register, release, phase)

    def watch(self, source, callback, parameters, *, onlychanged=True):
        return self._watch(source, callback, lambda guarded:
                           source.param.watch(guarded, parameters, onlychanged=onlychanged))

    def click(self, button, callback):
        self._require_owner_open()
        return self._watch(button, callback, button.on_click)

    def change(self, pane, attribute, callback):
        self._require_owner_open()
        model = pane.object
        phase = _CallbackPhase()
        guarded = self._guard(callback, phase, model)
        def changed(attr, old, new):
            return guarded(attr, old, new)
        self._acquire(callback, lambda: pane.watch_change(attribute, changed),
                      lambda: pane._disconnect_change(model, attribute, changed), phase)

    def clear(self):
        # Remove only callbacks registered here, preserving external subscriptions.
        if self._clearing:
            return
        self._clearing = True
        # Invalidate providers already in flight, including a late returned handle.
        self._release_generation += 1
        errors = CleanupErrors()
        try:
            snapshot = list(self._disconnectors)
            for disconnect in snapshot:
                retire = getattr(disconnect, "retire", None)
                if retire is not None:
                    retire()
            for disconnect in reversed(snapshot):
                def release(disconnect=disconnect):
                    disconnect()
                    self._disconnectors[:] = [item for item in self._disconnectors if item is not disconnect]
                errors.run(release)
            if not self._disconnectors:
                self._callbacks.clear()
        finally:
            self._clearing = False
        errors.raise_if_any()
