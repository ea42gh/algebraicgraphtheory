"""Explicit settings inventory, shared conversions and portable category snapshots."""

import hashlib
import json
import math
from numbers import Integral, Real

import numpy as np
import param

from .arrow_settings import resolve_arrow_spec
from .color_scales import get_palette, resolve_values


_CHANNELS = {
    "node_color": ("node", "rgb(173,216,230)"),
    "edge_color": ("edge", "rgb(10,10,10)"),
    "signal_node_color": ("signal", "rgb(173,216,230)"),
    "signal_edge_color": ("signal", "rgb(10,10,10)"),
}


def _category_scalar(value):
    if isinstance(value, str):
        return str(value)
    if isinstance(value, Integral):
        return bool(value) if isinstance(value, bool) else int(value)
    if isinstance(value, Real) and math.isfinite(value):
        return float(value)
    raise ValueError("category_history: categories must be finite numbers or strings")


def _palette_signature(palette):
    content = json.dumps(palette.stops, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(content).hexdigest()


def _categorical_snapshot(viewer, settings, attribute, prefix, default):
    mode = settings.get(prefix + "_color_mode", getattr(viewer, prefix + "_color_mode"))
    if mode != "categorical":
        return None
    entities = viewer.edge_list if attribute == "edge_color" else viewer.node_list
    values = resolve_values(settings.get(attribute, getattr(viewer, attribute)), entities,
                            default=default, domain="edge" if attribute == "edge_color" else "node",
                            directed=viewer.graph.is_directed(), mode=mode)
    return [_category_scalar(value) for value in values.values]


def export_color_settings(viewer):
    """Snapshot categorical inputs and ordered history without mutating renderer state."""
    inputs, history = {}, {}
    for attribute, (prefix, default) in _CHANNELS.items():
        registry = {_category_scalar(key): slot
                    for key, slot in viewer._category_indices.get(attribute, {}).items()}
        values = _categorical_snapshot(viewer, {}, attribute, prefix, default)
        if values is not None:
            inputs[attribute] = values
            for value in values:
                registry.setdefault(value, len(registry))
        if registry:
            palette = get_palette(getattr(viewer, prefix + "_cmap"))
            if len(registry) > len(palette.stops):
                raise ValueError(f"category_history.{attribute}: palette capacity exceeded")
            history[attribute] = {"categories": sorted(registry, key=registry.get),
                                  "palette": _palette_signature(palette)}
    return inputs, history


def validate_color_settings(viewer, settings, history):
    """Prepare replacement registries, checking the complete candidate before application."""
    if not isinstance(history, dict) or set(history) - _CHANNELS.keys():
        raise ValueError("category_history: expected a mapping of known color channels")
    registries = {}
    for attribute, (prefix, default) in _CHANNELS.items():
        registry = {}
        entry = history.get(attribute)
        if attribute in history:
            if not isinstance(entry, dict) or set(entry) != {"categories", "palette"}:
                raise ValueError(f"category_history.{attribute}: expected categories and palette")
            categories = entry["categories"]
            if not isinstance(categories, list) or len(categories) > 4096:
                raise ValueError(f"category_history.{attribute}: expected a bounded category list")
            for category in categories:
                value = _category_scalar(category)
                if value in registry:
                    raise ValueError(f"category_history.{attribute}: duplicate category")
                registry[value] = len(registry)
        values = _categorical_snapshot(viewer, settings, attribute, prefix, default)
        if values is not None:
            for value in values:
                registry.setdefault(value, len(registry))
        if registry or entry is not None:
            try:
                palette = get_palette(settings.get(prefix + "_cmap", getattr(viewer, prefix + "_cmap")))
            except (TypeError, ValueError) as error:
                raise ValueError(f"category_history.{attribute}: invalid palette") from error
            if len(registry) > len(palette.stops):
                raise ValueError(f"category_history.{attribute}: palette capacity exceeded")
            if entry is not None and entry["palette"] != _palette_signature(palette):
                raise ValueError(f"category_history.{attribute}: palette fingerprint mismatch")
        registries[attribute] = registry
    return registries


# Explicit project inventory: additions require a persistence or exclusion decision.
GUI_SETTINGS_FIELDS = dict.fromkeys("""
height width force_3d allow_signal signal_target node_signal_enable node_signal_colorize
node_signal_vertical_bars node_signal_height edge_signal_enable edge_signal_colorize
edge_signal_width edge_signal_width_scale node_signal_cmap edge_signal_cmap
node_signal_height_scale signal_display_option signal_cmap signal_marker_size signal_bar_width
camera_r camera_azimuth camera_elevation display_border display_border_color display_border_width
hide_problematic_camera_modebar_buttons
""".split(), "parameter")
GUI_SETTINGS_FIELDS.update(layout="layout", height="pixels", width="pixels", camera_params="mapping")

VIS_SETTINGS_FIELDS = dict.fromkeys("""
show_nodes show_node_labels node_size node_color node_cmap node_clim node_color_center
node_color_mode node_showscale node_colorbar_title node_opacity node_line_width node_symbol
node_textposition node_textfont edge_width edge_color edge_cmap edge_clim edge_color_center
edge_color_mode edge_showscale edge_colorbar_title edge_opacity show_edges show_arrows
auto_scale_arrows separate_reciprocal_edges reciprocal_edge_curve_strength self_loop_scale
arrow_scale_factor normalize_3d_arrow_screen_size cache_edge_traces dense_graph_mode
dense_graph_edge_stride dense_graph_hide_node_labels dense_graph_hide_arrows dense_graph_hide_signal
dense_graph_reduce_node_size dense_graph_node_size lock_scene_on_update enable_lasso_select
plotly_config fixed_signal_node_size signal_node_color fixed_signal_edge_width signal_edge_color
signal_cmap signal_clim signal_color_center signal_color_mode signal_colorbar_title
signal_node_scalefactor signal_height_scalefactor signal_edge_scalefactor signal_showscale
show_signal arrow_params
""".split(), "parameter")
VIS_SETTINGS_FIELDS.update(**dict.fromkeys(_CHANNELS, "color"))
VIS_SETTINGS_FIELDS.update(arrow_params="arrows")
VIS_SETTINGS_FIELDS.update(node_size="dimension", edge_width="dimension",
                           display_border="optional_bool", display_border_color="optional_str",
                           display_border_width="optional_number")
GUI_SETTINGS_EXCLUDED = {
    "name": "Per-instance framework identity, not view configuration",
    "reset_layout": "Transient action, not persistent state",
    "SAVE": "Transient camera action; active camera is stored separately",
    "RESTORE": "Transient camera action, not a stored command",
    "trigger_update": "Internal invalidation counter",
}
VIS_SETTINGS_EXCLUDED = {
    "name": "Per-instance framework identity, not view configuration",
    "node_text": "Runtime label data or a callable; graph/label identities are not settings",
    "camera_view": "GUI-owned camera orientation is persisted in gui.camera_params",
    "enable_box_select": "Derived from the GUI dimension, never restored independently",
}


def _json_value(value):
    """Copy portable values and reject ambiguous keys or executable objects."""
    if isinstance(value, np.ndarray):
        return _json_value(value.tolist())
    if isinstance(value, np.generic):
        if isinstance(value, np.bool_):
            return bool(value)
        if isinstance(value, np.integer):
            return int(value)
        if isinstance(value, np.floating):
            number = float(value)
            if not np.isfinite(value) or not math.isfinite(number) or (number == 0 and value != 0):
                raise ValueError("expected a NumPy number representable as a finite JSON float")
            return number
        if isinstance(value, np.str_):
            return str(value)
        raise ValueError(f"unsupported NumPy scalar type: {type(value).__name__}")
    if value is None or isinstance(value, (str, bool)):
        return value
    if isinstance(value, Integral):
        return int(value)
    if isinstance(value, Real) and math.isfinite(value):
        return float(value)
    if isinstance(value, (tuple, list)):
        return [_json_value(item) for item in value]
    if isinstance(value, dict):
        if any(not isinstance(key, str) for key in value):
            raise ValueError("non-string mapping keys require an ordered categorical snapshot")
        return {key: _json_value(item) for key, item in value.items()}
    raise ValueError("expected finite JSON values; callables and runtime objects are not portable")


def _convert_setting(owner, name, value, kind, exporting):
    if kind == "arrows":
        # Export includes accumulated accepted state plus the current public patch.
        # Import always fills omitted legacy fields from defaults, never the receiver.
        value = resolve_arrow_spec(value, owner.arrow_spec if exporting else None)
    if kind == "layout":
        layouts = {layout.__name__: layout for layout in owner.param.layout.objects}
        if exporting:
            if value not in layouts.values():
                raise ValueError("layout must be registered in the layout selector")
            return value.__name__
        if not isinstance(value, str) or value not in layouts:
            raise ValueError("layout must name a registered layout")
        return layouts[value]
    parameter = owner.param[name] if name in owner.param else None
    if not exporting and kind == "color" and isinstance(value, dict):
        # Legacy in-memory loads accept entity-keyed mappings, including tuple labels.
        # Preserve keys rather than silently stringifying graph identities for JSON.
        result = {key: _json_value(item) for key, item in value.items()}
        parameter._validate(result)
        return result
    value = _json_value(value)
    if value is None:
        if parameter is not None:
            parameter._validate(value)
        elif not kind.startswith("optional_"):
            raise ValueError("expected a mapping")
        return None
    if isinstance(parameter, param.Boolean) or kind == "optional_bool":
        if not isinstance(value, bool):
            raise ValueError("expected a boolean")
    elif isinstance(parameter, param.Integer):
        if isinstance(value, bool) or not isinstance(value, int):
            raise ValueError("expected an integer")
    elif isinstance(parameter, param.Number) or kind in ("pixels", "optional_number"):
        if isinstance(value, bool) or not isinstance(value, Real):
            raise ValueError("expected a finite number")
        value = int(value) if kind == "pixels" else float(value)
    elif isinstance(parameter, param.NumericTuple):
        if not isinstance(value, list):
            raise ValueError("expected numeric tuple values")
        value = tuple(value)
    elif kind == "optional_str":
        if not isinstance(value, str):
            raise ValueError("expected a string")
    elif kind == "mapping":
        if not isinstance(value, dict):
            raise ValueError("expected a mapping")
    if kind == "dimension" and isinstance(value, list):
        value = np.asarray(value, dtype=float)
    if parameter is not None:
        # Localized Param type/bounds/selector compatibility boundary; no assignments.
        parameter._validate(value)
    return _json_value(value) if exporting else value


def export_settings_fields(owner, fields, section, overrides=None):
    overrides = overrides or {}
    result = {}
    for name, kind in fields.items():
        try:
            result[name] = _convert_setting(owner, name, overrides.get(name, getattr(owner, name, None)), kind, True)
        except (TypeError, ValueError) as error:
            raise ValueError(f"settings.{section}.{name}: {error}") from error
    return result


def decode_settings_fields(owner, values, fields, section):
    result = {}
    for name in values.keys() & fields.keys():
        try:
            result[name] = _convert_setting(owner, name, values[name], fields[name], False)
        except (TypeError, ValueError) as error:
            raise ValueError(f"settings.{section}.{name}: {error}") from error
    return result
