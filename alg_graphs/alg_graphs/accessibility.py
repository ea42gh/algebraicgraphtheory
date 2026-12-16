"""Per-view frontend semantics for Panel controls; no global DOM hooks."""
from importlib.resources import files
import panel as pn
import param
from .lifecycle import _LifecycleRow, _dispose_initializer
from .widget_compat import displayed_param_widgets, get_widget_label

_SCRIPT = files(__package__).joinpath("accessibility.js").read_text(encoding="utf-8")


# Manual controls are declared by field, never inferred from visible labels.
_MANUAL_FIELDS = {
    "node_color": "_node_color_widget", "node_cmap": "_node_cmap_widget",
    "node_size": "_node_size_widget", "node_opacity": "_node_opacity_widget",
    "node_line_width": "_node_line_width_widget", "node_symbol": "_node_symbol_widget",
    "node_textposition": "_node_textposition_widget",
    "node_textfont.color": "_node_textfont_color_widget",
    "node_textfont.size": "_node_textfont_size_widget",
    "node_textfont.family": "_node_textfont_family_select_widget",
    "edge_color": "_edge_color_widget", "edge_cmap": "_edge_cmap_widget",
    "edge_width": "_edge_width_widget", "edge_opacity": "_edge_opacity_widget",
    "arrow_params": "_arrow_opacity_widget", "arrow_scale_factor": "_arrow_scale_widget",
    "camera_r": "_camera_r_widget", "camera_azimuth": "_camera_az_widget",
    "camera_elevation": "_camera_el_widget", "Load settings": "_settings_load_widget",
}


def _field_model_ids(owner, root_id):
    """Collect only mounted owned controls, including distinct font subfields."""
    result = {}
    def add(field, widget):
        entry = getattr(widget, "_models", {}).get(root_id)
        if entry is not None:
            ids = result.setdefault(field, [])
            if entry[0].id not in ids:
                ids.append(entry[0].id)
    for pane in owner.controls.select(pn.Param):
        if pane.object is owner or pane.object is owner.vis:
            for field, widget in displayed_param_widgets(pane).items():
                add(field, widget)
    for field, attr in _MANUAL_FIELDS.items():
        add(field, getattr(owner, attr, None))
    result["node_textfont"] = list(dict.fromkeys(
        identity for field in ("color", "size", "family")
        for identity in result.get("node_textfont." + field, [])))
    result["height"] = [owner._height_widget.id]
    result["width"] = [owner._width_widget.id]
    return result


class AccessibilityInitializer(pn.reactive.ReactiveHTML):
    labels = param.Dict(default={})
    fields = param.Dict(default={})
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
                label = get_widget_label(widget)
                if entry is not None and label:
                    labels[entry[0].id] = str(label)
            labels[owner._height_widget.id] = "Height"
            labels[owner._width_widget.id] = "Width"
        fields = _field_model_ids(owner, root.ref["id"]) if owner is not None else {}
        initializer = AccessibilityInitializer(labels=labels, fields=fields, height=0, width=0, margin=0)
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
