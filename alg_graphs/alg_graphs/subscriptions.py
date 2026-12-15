"""Explicit ownership of imperative Param and Bokeh callbacks."""

from functools import wraps
import panel as pn


class _OwnedBokeh(pn.pane.Bokeh):
    """Keep dispatch wrappers traceable and wrap callbacks added after mount."""

    _callback_context = None

    @classmethod
    def _property_callback_wrapper(cls, cb, doc, comm, callbacks):
        return wraps(cb)(super()._property_callback_wrapper(cb, doc, comm, callbacks))

    def _get_model(self, doc, root=None, parent=None, comm=None):
        model = super()._get_model(doc, root, parent, comm)
        self._callback_context = (doc, comm)
        return model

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
                original = current
                while hasattr(original, "__wrapped__"):
                    original = original.__wrapped__
                if original is callback:
                    model.remove_on_change(attribute, current)
        return disconnect


class _Subscriptions:
    def __init__(self):
        self._disconnectors = []

    def watch(self, source, callback, parameters):
        watcher = source.param.watch(callback, parameters)
        self._disconnectors.append(lambda: source.param.unwatch(watcher))
        return watcher

    def click(self, button, callback):
        watcher = button.on_click(callback)
        self._disconnectors.append(lambda: button.param.unwatch(watcher))
        return watcher

    def change(self, pane, attribute, callback):
        self._disconnectors.append(pane.watch_change(attribute, callback))

    def clear(self):
        # Remove only callbacks registered here, preserving external subscriptions.
        while self._disconnectors:
            self._disconnectors[-1]()
            self._disconnectors.pop()
