"""Portable category snapshots for GUI settings; no render-time serialization."""

import hashlib
import json
import math
from numbers import Integral, Real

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
