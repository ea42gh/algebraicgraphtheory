"""Root-owned native tab compatibility, including temporarily hidden viewers."""
from importlib.resources import files
from bokeh.events import DocumentReady
from bokeh.models import ColumnDataSource, CustomJS
from .lifecycle import CleanupErrors

TAB_HEADER_SCRIPT = files(__package__).joinpath("tab_headers.js").read_text(encoding="utf-8")


class TabHeaderLifetime:
    """Keep the cleanup signal reachable while a dynamic host removes child views.

    A real document-ready callback owns the initialization/cleanup model. It adds
    no DOM/root, does not retain the viewer model, and is removed by identity.
    """
    def __init__(self, root, owner_model, *, register=True):
        self.root = root
        self.signal = ColumnDataSource(data={"closed": [False]})
        self.callback = CustomJS(args={"lifetime": self.signal, "owner_id": owner_model.id}, code=TAB_HEADER_SCRIPT + """
const model = cb_obj.document?.get_model_by_id(owner_id);
const owners = model ? [...Bokeh.index.find(model)] : [];
bindTabHeaders(lifetime, owners[0]);
""")
        self.closed = False
        self._registered = False
        self._registering = False
        if register:
            self.register()

    def register(self):
        """Attach only after the acquiring row can track and roll back this object."""
        if self.closed:
            raise RuntimeError("Tab header lifetime is closed")
        if self._registered:
            return
        self._registered = True
        self._registering = True
        errors = CleanupErrors(catch=BaseException)
        try:
            try:
                self.signal.js_on_change("data", self.callback)
                if self.closed:
                    raise RuntimeError("Tab header lifetime closed during registration")
                self.root.js_on_event(DocumentReady, self.callback)
                if self.closed:
                    raise RuntimeError("Tab header lifetime closed during registration")
            except BaseException as error:
                errors.errors.append(error)
                errors.run(self.close)
        finally:
            self._registering = False
            # Bokeh is still reconciling its model-reference set inside an
            # attachment observer. Detach after that setter has unwound.
            if self.closed:
                errors.run(self._detach_callback)
        errors.raise_if_any()

    def close(self):
        if self.closed:
            return
        self.closed = True
        # Deliver disposal before detaching the root's reference. This also runs
        # when the viewer currently has no frontend view in a dynamic host.
        errors = CleanupErrors(catch=BaseException)
        errors.run(setattr, self.signal, "data", {"closed": [True]})
        if not self._registering:
            errors.run(self._detach_callback)
        errors.raise_if_any()

    def _detach_callback(self):
        callbacks = dict(self.root.js_event_callbacks)
        event = DocumentReady.event_name
        remaining = [callback for callback in callbacks.get(event, []) if callback is not self.callback]
        if remaining:
            callbacks[event] = remaining
        else:
            callbacks.pop(event, None)
        self.root.js_event_callbacks = callbacks
