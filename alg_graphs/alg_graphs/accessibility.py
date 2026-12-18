"""Per-view frontend semantics for Panel controls; no global DOM hooks."""
from importlib.resources import files
from weakref import ref
import panel as pn
import param
from bokeh.models import ColumnDataSource
from .tab_headers import TAB_HEADER_SCRIPT, TabHeaderLifetime
from .lifecycle import CleanupErrors, _LifecycleRow, _dispose_initializer, _cleanup_detached_widget_models
from .widget_compat import SemanticLiteralInput, displayed_param_widgets, get_widget_label, literal_input_semantics

# Ship action contrast with each owned Button's initial model, before layout.
PRIMARY_ACTION_STYLE = """
button.bk-btn-primary {
  color: #fff !important; background-color: #286090 !important; border-color: #204d74 !important;
}
button.bk-btn-primary:hover, button.bk-btn-primary:active {
  background-color: #204d74 !important;
}
button.bk-btn-success {
  color: #fff !important; background-color: #2e7d32 !important; border-color: #1b5e20 !important;
}
button.bk-btn-success:hover, button.bk-btn-success:active {
  background-color: #1b5e20 !important;
}
"""

_SCRIPT = TAB_HEADER_SCRIPT + "\nbindTabHeaders(data.tab_lifetime, view.parent);\n" + files(__package__).joinpath("accessibility.js").read_text(encoding="utf-8")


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
    "self_loop_scale": "_self_loop_scale_widget",
    "reciprocal_edge_curve_strength": "_reciprocal_edge_curve_strength_widget",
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
    for field, widget in owner._color_text_widgets.items():
        add(field, widget)
    result["node_textfont"] = list(dict.fromkeys(
        identity for field in ("color", "size", "family")
        for identity in result.get("node_textfont." + field, [])))
    result["height"] = [owner._height_widget.id]
    result["width"] = [owner._width_widget.id]
    return result


class AccessibilityInitializer(pn.reactive.ReactiveHTML):
    labels = param.Dict(default={})
    fields = param.Dict(default={})
    color_entries = param.Dict(default={})
    validation = param.Dict(default={})
    focus_buttons = param.List(default=[])
    tab_lifetime = param.ClassSelector(class_=ColumnDataSource, default=None, allow_None=True)
    disposed = param.Boolean(default=False)
    _template = '<div id="accessibility" aria-hidden="true"></div>'
    _scripts = {"after_layout": _SCRIPT, "disposed": "state.dispose?.();",
                "remove": "state.dispose?.();", "labels": "state.reconcile?.();",
                "fields": "state.reconcile?.();", "color_entries": "state.reconcile?.();",
                "validation": "state.reconcile?.();", "focus_buttons": "state.reconcile?.();"}

    def _get_model(self, doc, root=None, parent=None, comm=None):
        # Controls precede this owned child. Populate IDs before serializing its
        # first model so the initial frontend script has stable labels/fields.
        row = self._row()
        created = None
        previous_model = self._models.get(root.id) if root is not None else None
        def require_live():
            if row is not None:
                owner = row._mounts.owner()
                if row._mounts.disposing or self.disposed or (owner is not None and owner.closed):
                    raise RuntimeError("Graph viewer closed during accessibility construction")
        initialized = root is not None and row is not None and root.id in row._accessibility_initializers
        try:
            require_live()
            if root is not None and row is not None:
                row._accessibility_initializers[root.id] = self
                row._refresh_accessibility()
                require_live()
                if root.id not in row._tab_header_lifetimes:
                    created = TabHeaderLifetime(root, parent, register=False)
                    row._tab_header_lifetimes[root.id] = created
                    created.register()
                require_live()
            model = super()._get_model(doc, root, parent, comm)
            require_live()
            if row is not None and root is not None:
                model.data.tab_lifetime = row._tab_header_lifetimes[root.id].signal
                require_live()
        except BaseException as error:
            # Clear every ledger even if rollback observers fail, and preserve
            # the construction error alongside independent cleanup failures.
            if created is not None and row._tab_header_lifetimes.get(root.id) is created:
                row._tab_header_lifetimes.pop(root.id)
            lifetime = created
            if not initialized and root is not None and row is not None:
                row._accessibility_initializers.pop(root.id, None)
            errors = CleanupErrors(catch=BaseException)
            if lifetime is not None:
                errors.run(lifetime.close)
            if root is not None and self._models.get(root.id) is not previous_model and root.id in self._models:
                errors.run(super()._cleanup, root)
            if errors.errors:
                raise BaseExceptionGroup("Accessibility construction and rollback failed",
                                         [error, *errors.errors]) from None
            raise
        return model


class _AccessibleViewerRow(_LifecycleRow):
    """The service is a real Panel child, retained by ordinary Row mutations."""

    def __init__(self, owner, *objects, **params):
        self._accessibility_initializers = {}
        self._tab_header_lifetimes = {}
        self._accessibility_watchers = {}
        weak_row = ref(self)
        def changed(event):
            row = weak_row()
            if row is not None:
                row._refresh_accessibility()
        self._accessibility_changed = changed
        self._accessibility_service = AccessibilityInitializer(height=0, width=0, margin=0)
        self._accessibility_service._row = ref(self)
        super().__init__(owner, *objects, self._accessibility_service, **params)

    def _sync_accessibility_watchers(self, owner):
        targets = {}
        for component in owner.controls.select():
            fields = []
            if isinstance(component, pn.widgets.Widget):
                fields.append('label' if 'label' in component.param else 'name')
                if isinstance(component, SemanticLiteralInput):
                    fields.append('literal_validation')
            # Panel layouts expose list/mapping objects parameters, including
            # FlexBox, GridSpec and named containers beyond Row/Column/Tabs.
            if 'objects' in component.param and isinstance(component.param['objects'], (param.List, param.Dict)):
                fields.append('objects')
            if fields:
                targets[component] = fields
        for component in list(self._accessibility_watchers):
            if component not in targets:
                self._accessibility_watchers.pop(component)()
                if isinstance(component, pn.widgets.Widget):
                    roots = {key: entry[0] for key, entry in self._mounts.roots.items()}
                    _cleanup_detached_widget_models(component, roots)
        for component, field in targets.items():
            if component not in self._accessibility_watchers:
                watcher = component.param.watch(self._accessibility_changed, field)
                self._accessibility_watchers[component] = (
                    lambda component=component, watcher=watcher: component.param.unwatch(watcher))

    def _refresh_accessibility(self):
        owner = self._mounts.owner()
        if owner is None or owner.closed:
            return
        self._sync_accessibility_watchers(owner)
        labels, fields, color_entries, validation = {}, {}, {}, {}
        focus_buttons = []
        # A Panel child can have several mounted models. Each frontend service
        # walks only its parent view; the shared ID registry includes live roots.
        for root_id in self._accessibility_initializers:
            for widget in owner.controls.select(pn.widgets.Widget):
                entry = widget._models.get(root_id)
                label = get_widget_label(widget)
                if isinstance(widget, pn.widgets.LiteralInput):
                    label, status = literal_input_semantics(widget)
                    if entry is not None:
                        validation[entry[0].id] = status
                if entry is not None:
                    labels[entry[0].id] = str(label)
            for attribute in ('_force3d_button', '_camera_force3d_button', '_save_btn'):
                entry = getattr(owner, attribute)._models.get(root_id)
                if entry is not None:
                    focus_buttons.append(entry[0].id)
            # Raw Bokeh sliders use their live frontend title, not a cached label.
            for field, attr in {"node_color":"_node_color_widget", "edge_color":"_edge_color_widget",
                                "node_textfont.color":"_node_textfont_color_widget"}.items():
                picker = getattr(owner, attr)._models.get(root_id)
                entry = owner._color_text_widgets[field]._models.get(root_id)
                if picker is not None and entry is not None:
                    color_entries[picker[0].id] = entry[0].id
            for field, identities in _field_model_ids(owner, root_id).items():
                fields.setdefault(field, []).extend(i for i in identities if i not in fields.get(field, []))
        self._accessibility_service.param.update(labels=labels, fields=fields, color_entries=color_entries, validation=validation, focus_buttons=focus_buttons)

    def _get_model(self, doc, root=None, parent=None, comm=None):
        model = super()._get_model(doc, root, parent, comm)
        root = root or model
        self._accessibility_initializers[root.ref["id"]] = self._accessibility_service
        self._refresh_accessibility()
        return model

    def _release_accessibility(self, root=None, *, rollback=False):
        """Drain registered and in-flight ownership, including roots not mounted yet."""
        errors = CleanupErrors(catch=BaseException if rollback else Exception)
        keys = list(self._accessibility_initializers) if root is None else [root.ref["id"]]
        for key in keys:
            lifetime = self._tab_header_lifetimes.pop(key, None)
            if lifetime is not None:
                errors.run(lifetime.close)
            self._accessibility_initializers.pop(key, None)
        if not self._accessibility_initializers:
            for disconnect in self._accessibility_watchers.values():
                errors.run(disconnect)
            self._accessibility_watchers.clear()
            if not rollback:
                errors.run(_dispose_initializer, self._accessibility_service)
        errors.raise_if_any()

    def _rollback_construction(self, root, *, children):
        errors = CleanupErrors(catch=BaseException)
        errors.run(self._release_accessibility, root, rollback=True)
        errors.run(super()._rollback_construction, root, children=children)
        if self._accessibility_initializers:
            errors.run(self._refresh_accessibility)
        errors.raise_if_any()

    def _cleanup(self, root=None):
        errors = CleanupErrors()
        errors.run(self._release_accessibility, root)
        errors.run(super()._cleanup, root)
        if self._accessibility_initializers:
            errors.run(self._refresh_accessibility)
        errors.raise_if_any()
