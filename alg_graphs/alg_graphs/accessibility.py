"""Per-view frontend semantics for Panel controls; no global DOM hooks."""
from importlib.resources import files
import panel as pn
import param
from .lifecycle import _LifecycleRow, _dispose_initializer

_SCRIPT = files(__package__).joinpath("accessibility.js").read_text(encoding="utf-8")


class AccessibilityInitializer(pn.reactive.ReactiveHTML):
    labels = param.Dict(default={})
    disposed = param.Boolean(default=False)
    _template = '<div id="accessibility" aria-hidden="true"></div>'
    _scripts = {"after_layout": _SCRIPT, "disposed": "state.dispose?.();",
                "remove": "state.dispose?.();"}


class _AccessibleViewerRow(_LifecycleRow):
    def __init__(self, owner, *objects, **params):
        self._accessibility_initializers = {}
        super().__init__(owner, *objects, **params)

    def _get_model(self, doc, root=None, parent=None, comm=None):
        model = super()._get_model(doc, root, parent, comm)
        root = root or model
        owner = self._mounts.owner()
        labels = {}
        if owner is not None:
            for widget in owner.controls.select(pn.widgets.Widget):
                entry = widget._models.get(root.ref["id"])
                label = getattr(widget, "label", "") or widget.name
                if entry is not None and label:
                    labels[entry[0].id] = str(label)
            labels[owner._height_widget.id] = "Height"
            labels[owner._width_widget.id] = "Width"
        initializer = AccessibilityInitializer(labels=labels, height=0, width=0, margin=0)
        bootstrap = initializer._get_model(doc, root, model, comm)
        model.children = [*model.children, bootstrap]
        self._accessibility_initializers[root.ref["id"]] = initializer
        return model

    def _cleanup(self, root=None):
        keys = list(self._accessibility_initializers) if root is None else [root.ref["id"]]
        for key in keys:
            initializer = self._accessibility_initializers.pop(key, None)
            if initializer is not None:
                _dispose_initializer(initializer)
                initializer._cleanup(root)
        super()._cleanup(root)
