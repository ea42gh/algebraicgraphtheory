"""Explicit ownership of Param watchers and button callbacks."""

from weakref import WeakMethod, ref
from .lifecycle import CleanupErrors, parameter_watchers, unwatch_all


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
