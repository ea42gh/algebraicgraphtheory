"""Ordered color values, numeric domains, and bounded immutable palette tables.

No graph, pane, callable, or frame data is stored in the shared palette cache.
Per-viewer channels own those values; palette/domain edits can reuse them.
"""

from collections.abc import Mapping
from dataclasses import dataclass
from functools import cached_property, lru_cache
from numbers import Real
import colorsys
import re

import colorcet
from matplotlib import colormaps
from matplotlib.colors import to_rgba
import numpy as np
from plotly import colors as plotly_colors


def _rgba(color):
    if isinstance(color, str):
        if color.lower() == "transparent":
            return (0., 0., 0., 0.)
        match = re.fullmatch(r"(rgba?|hsla?)\(([^)]+)\)", color.strip(), re.I)
        if match:
            kind, parts = match.group(1).lower(), match.group(2).split(",")
            if len(parts) != (4 if kind.endswith("a") else 3):
                raise ValueError(f"Invalid color {color!r}")
            if kind.startswith("hsl"):
                h = float(parts[0]) / 360
                s, l = [float(p.strip().rstrip("%")) / 100 for p in parts[1:3]]
                if not 0 <= s <= 1 or not 0 <= l <= 1:
                    raise ValueError(f"Invalid color {color!r}")
                rgb = colorsys.hls_to_rgb(h % 1, l, s)
            else:
                rgb = tuple(float(p.strip().rstrip("%")) / (100 if "%" in p else 255)
                            for p in parts[:3])
            alpha = float(parts[3]) if len(parts) == 4 else 1.
            result = (*rgb, alpha)
        else:
            result = to_rgba(color)
    else:
        values = np.asarray(color)
        if values.shape not in ((3,), (4,)) or values.dtype.kind not in "iuf":
            raise ValueError("Literal RGB(A) colors require 3 or 4 real channels")
        rgb = values[:3].astype(float)
        if values.dtype.kind in "iu":
            rgb /= 255
        result = (*rgb, float(values[3]) if len(values) == 4 else 1.)
    if not np.isfinite(result).all() or any(v < 0 or v > 1 for v in result):
        raise ValueError(f"Color channels must be finite and in range: {color!r}")
    return tuple(float(v) for v in result)



def literal_color_picker(value, *, mode='auto'):
    """Return canonical RGB hex and editability without resolving data sources.

    Alpha literals retain their RGB preview, but require explicit replacement by
    an opaque color. A string category is data even when it is also a CSS name.
    """
    if mode not in ('auto','literal') or not isinstance(value,str):
        return None,False
    try:
        rgba=_rgba(value)
    except (TypeError,ValueError):
        return None,False
    rgb=''.join(f'{int(channel*255+1e-10):02x}' for channel in rgba[:3])
    return '#'+rgb,rgba[3]==1.

def _css(rgba):
    rgb = tuple(int(np.clip(v, 0, 1) * 255 + 1e-10) for v in rgba[:3])
    if rgba[3] == 1:
        return f"rgb({rgb[0]},{rgb[1]},{rgb[2]})"
    return f"rgba({rgb[0]},{rgb[1]},{rgb[2]},{rgba[3]:.8g})"


@dataclass(frozen=True)
class Palette:
    """Immutable, shareable Plotly stops and matching sampling colors."""

    stops: tuple
    rgba: tuple

    @cached_property
    def validated_stops(self):
        """Validate the immutable table once before any figure edits are committed.

        The existing bounded palette cache owns this result; it retains no figure,
        trace or caller data. Live Plotly assignment still validates normally.
        """
        import plotly.graph_objects as go
        go.scatter.Marker(colorscale=self.stops)
        return self.stops

    def sample(self, normalized):
        x = np.asarray(normalized, dtype=float)
        if not np.isfinite(x).all():
            raise ValueError("Palette sample positions must be finite")
        positions = [p for p, _ in self.stops]
        table = np.asarray(self.rgba)
        sampled = np.column_stack([np.interp(x, positions, table[:, i]) for i in range(4)])
        # Quantize the whole channel once. Scalar np.clip dispatch per RGB
        # component dominates materialization for large edge/signal channels.
        rgb = (np.clip(sampled[:, :3], 0, 1) * 255 + 1e-10).astype(np.int64)
        return tuple(f"rgb({r},{g},{b})" if alpha == 1 else
                     f"rgba({r},{g},{b},{alpha:.8g})"
                     for (r, g, b), alpha in zip(rgb, sampled[:, 3]))


def _make_palette(stops):
    if not 2 <= len(stops) <= 4096:
        raise ValueError("A palette requires 2 to 4096 stops")
    positions = [p for p, _ in stops]
    if positions[0] != 0 or positions[-1] != 1 or any(
        not np.isfinite(p) or p < 0 or p > 1 for p in positions
    ) or any(a > b for a, b in zip(positions, positions[1:])):
        raise ValueError("Palette stops must be ordered from 0 to 1")
    css = tuple((float(p), _css(_rgba(c))) for p, c in stops)
    return Palette(css, tuple(_rgba(c) for _, c in css))


def _provider_palette_key(provider, name, resolution):
    """Snapshot live registry content without retaining provider objects/callables."""
    if provider == "plotly":
        qualitative = getattr(plotly_colors.qualitative, name, None)
        stops = (zip(np.linspace(0, 1, len(qualitative)), qualitative)
                 if isinstance(qualitative, list) else plotly_colors.get_colorscale(name))
        return ("custom", tuple((float(p), color if type(color) is str else _css(_rgba(color)))
                                for p, color in stops))
    cmap = colorcet.cm[name] if provider == "colorcet" else colormaps[name]
    table = np.asarray(cmap(np.linspace(0, 1, resolution)), dtype=np.float64)
    return ("sampled", table.tobytes())


@lru_cache(maxsize=64)
def _compile_palette(key, resolution, reverse):
    kind, content = key
    if kind == "sampled":
        table = np.frombuffer(content, dtype=np.float64).reshape(-1, 4)
        stops = tuple(zip(np.linspace(0, 1, resolution), (_css(row) for row in table)))
    else:
        stops = content
    if reverse:
        stops = tuple((1 - p, c) for p, c in reversed(stops))
    return _make_palette(stops)


def _palette_names(provider):
    if provider == "colorcet":
        return tuple(colorcet.cm)
    if provider == "matplotlib":
        return tuple(colormaps)
    qualitative = tuple(name for name, value in vars(plotly_colors.qualitative).items()
                        if isinstance(value, list) and not name.startswith("_"))
    return tuple(plotly_colors.named_colorscales()) + qualitative


def get_palette(cmap="viridis", resolution=256, reverse=False):
    """Resolve a named/provider-qualified palette or custom Plotly stop list.

    Existing names prefer Colorcet, then Matplotlib, then Plotly. Provider
    prefixes remove ambiguity. Names resolve against live provider registries;
    bounded compilation keys contain immutable color content, never provider
    objects, callables or object IDs. Registration/removal/replacement needs no
    explicit cache clear. Names and reversal suffixes are case-insensitive;
    explicit reverse=True toggles a reversed name back to its forward direction.
    """
    if not isinstance(resolution, int) or not 2 <= resolution <= 4096:
        raise ValueError("Palette resolution must be an integer from 2 to 4096")
    if not isinstance(cmap, str):
        try:
            if not isinstance(cmap, (list, tuple)) or not 2 <= len(cmap) <= 4096:
                raise ValueError("A custom palette requires 2 to 4096 stops")
            # Validate before retaining a custom specification in the shared cache.
            validated = _make_palette(tuple((float(p), c) for p, c in cmap))
        except (TypeError, ValueError) as error:
            raise ValueError("Invalid custom palette stops") from error
        return _compile_palette(("custom", validated.stops), resolution, bool(reverse))
    name = cmap.strip()
    provider, separator, requested = name.partition(":")
    providers = (provider.lower(),) if separator else ("colorcet", "matplotlib", "plotly")
    requested = requested if separator else name
    for candidate_provider in providers:
        if candidate_provider not in ("colorcet", "matplotlib", "plotly"):
            raise ValueError(f"Unknown palette provider {candidate_provider!r}")
        for candidate in _palette_names(candidate_provider):
            if candidate.casefold() == requested.casefold():
                return _compile_palette(_provider_palette_key(candidate_provider, candidate, resolution),
                                        resolution, bool(reverse))
        if requested.casefold().endswith("_r"):
            for candidate in _palette_names(candidate_provider):
                if candidate.casefold() == requested[:-2].casefold():
                    return _compile_palette(_provider_palette_key(candidate_provider, candidate, resolution),
                                            resolution, not bool(reverse))
    raise ValueError(f"Colormap {cmap!r} not found")


def clear_palette_cache():
    _compile_palette.cache_clear()


def palette_cache_info():
    return _compile_palette.cache_info()


class ColorValidationError(ValueError):
    """Color preparation error with a stable source field independent of wording."""

    def __init__(self, message, *, field=None):
        super().__init__(message)
        self.field = field


@dataclass(frozen=True)
class ColorScale:
    cmap: object = "viridis"
    limits: tuple | None = None
    center: float | None = None

    def domain(self, values):
        if np.iscomplexobj(values):
            raise ValueError("Numeric color values must be real")
        values = np.asarray(values, dtype=float)
        if values.ndim != 1 or not np.isfinite(values).all():
            raise ValueError("Numeric color values must be a finite real vector")
        if self.limits is not None:
            limits = np.asarray(self.limits, dtype=float)
            if limits.shape != (2,) or not np.isfinite(limits).all() or limits[0] >= limits[1]:
                raise ColorValidationError("Color limits must be two finite increasing values", field="clim")
            return tuple(float(v) for v in limits)
        low, high = (float(values.min()), float(values.max())) if values.size else (0., 1.)
        if self.center is not None:
            if not np.isfinite(self.center):
                raise ColorValidationError("Color center must be finite", field="color_center")
            center = float(self.center)
            radius = max(abs(low - center), abs(high - center)) or 1.
            return self._finite_domain(center - radius, center + radius, field="color_center")
        if low == high:
            padding = max(abs(low) * 0.01, 1.)
            return self._finite_domain(low - padding, high + padding)
        return low, high

    @staticmethod
    def _finite_domain(low, high, *, field=None):
        if not (np.isfinite(low) and np.isfinite(high) and low < high):
            raise ColorValidationError("Automatic color domain is not representable; supply finite increasing limits", field=field)
        return float(low), float(high)


@dataclass(frozen=True)
class ColorValues:
    """A per-viewer input snapshot, independent of palette and normalization."""

    kind: str
    values: tuple

    @cached_property
    def numeric(self):
        result = np.asarray(self.values, dtype=float)
        result.setflags(write=False)
        return result


def resolve_values(source, entities, *, default, domain="node", directed=False, mode="auto"):
    """Resolve a channel once; never infer entity type from tuple labels."""
    if mode not in ("auto", "literal", "numeric", "categorical"):
        raise ValueError(f"Unknown color mode {mode!r}")
    if isinstance(source, Mapping):
        values = []
        for entity in entities:
            if entity in source:
                values.append(source[entity])
            elif domain == "edge" and not directed and (entity[1], entity[0]) in source:
                values.append(source[(entity[1], entity[0])])
            else:
                values.append(default)
    elif callable(source):
        values = [source(entity) for entity in entities]
    elif isinstance(source, (np.ndarray, list, tuple)):
        array = np.asarray(source)
        if array.shape == (len(entities),):
            values = list(source)
        elif array.ndim == 2 and array.shape[0] == len(entities) and array.shape[1] in (3, 4):
            values = list(array)
            mode = "literal" if mode == "auto" else mode
        else:
            raise ValueError(f"Color values must have shape ({len(entities)},), ({len(entities)}, 3), or ({len(entities)}, 4)")
    else:
        values = [default if source is None else source] * len(entities)
    kind = mode
    if kind == "auto":
        kind = "numeric" if values and all(isinstance(v, Real) and not isinstance(v, (bool, np.bool_)) for v in values) else "literal"
    if kind == "numeric":
        if any(not isinstance(v, Real) or isinstance(v, (bool, np.bool_)) for v in values):
            raise ValueError("Numeric colors require real values for every entity")
        result = tuple(float(v) for v in values)
        if not np.isfinite(result).all():
            raise ValueError("Numeric color values must be finite")
    elif kind == "categorical":
        result = tuple(values)
        for value in result:
            if not isinstance(value, (str, Real)) or (isinstance(value, Real) and not np.isfinite(value)):
                raise ValueError("Categories must be finite numbers or strings")
    else:
        # Parse each distinct literal once, preserving alpha; arrays become tuples.
        unique = {}
        result = []
        for value in values:
            try:
                key = value if isinstance(value, str) else tuple(value)
            except TypeError as error:
                raise ValueError(f"Invalid literal color {value!r}") from error
            if key not in unique:
                unique[key] = _css(_rgba(value))
            result.append(unique[key])
        result = tuple(result)
    return ColorValues(kind, result)


@dataclass(frozen=True)
class ResolvedChannel:
    values: ColorValues
    literal_colors: tuple
    palette: Palette | None = None
    limits: tuple | None = None
    normalized: object = None

    @cached_property
    def colors(self):
        if self.values.kind == "numeric":
            return self.palette.sample(self.normalized)
        return self.literal_colors

    @cached_property
    def uses_normalized_markers(self):
        # Plotly's native color interpolation also subtracts domain endpoints.
        return self.values.kind == "numeric" and not np.isfinite(self.limits[1] - self.limits[0])

    def marker(self, *, showscale=False, title="Value"):
        if self.values.kind != "numeric":
            color = self.colors[0] if self.colors and len(set(self.colors)) == 1 else list(self.colors)
            return {"color": color, "showscale": False}
        colorbar = dict(title=dict(text=title))
        if self.uses_normalized_markers:
            low, high = self.limits
            colorbar.update(tickmode="array", tickvals=[0., .5, 1.],
                            ticktext=[f"{v:.6g}" for v in (low, low / 2 + high / 2, high)])
        return dict(color=self.normalized if self.uses_normalized_markers else self.values.numeric,
                    colorscale=self.palette.stops,
                    cmin=0. if self.uses_normalized_markers else self.limits[0],
                    cmax=1. if self.uses_normalized_markers else self.limits[1],
                    cauto=False, showscale=showscale, colorbar=colorbar)


def resolve_channel(values, scale, *, categories=None, previous=None, previous_scale=None):
    if values.kind == "literal":
        return ResolvedChannel(values, values.values)
    try:
        palette = get_palette(scale.cmap)
    except (TypeError, ValueError) as error:
        raise ColorValidationError(str(error), field="cmap") from error
    if values.kind == "numeric":
        same_domain = (previous is not None and previous.values is values
                       and previous_scale is not None
                       and previous_scale.limits == scale.limits
                       and previous_scale.center == scale.center)
        if same_domain:
            limits, normalized = previous.limits, previous.normalized
        else:
            limits = scale.domain(values.numeric)
            # Clip before subtracting: out-of-range finite values must not overflow.
            clipped = np.clip(values.numeric, *limits)
            low, high = limits
            span = high - low
            if np.isfinite(span):
                normalized = (clipped - low) / span
            else:
                # Only a domain crossing zero can overflow its finite endpoints.
                normalized = (clipped / 2 - low / 2) / (high / 2 - low / 2)
            normalized = np.clip(normalized, 0, 1)
            normalized.setflags(write=False)
        return ResolvedChannel(values, (), palette, limits, normalized)
    # A finite, stable category registry is owned by each renderer/channel.
    registry = categories if categories is not None else {}
    pending = dict(registry)
    for category in values.values:
        if category not in pending:
            pending[category] = len(pending)
    if len(pending) > len(palette.stops):
        raise ValueError(f"Categorical palette supports at most {len(palette.stops)} categories")
    colors = tuple(palette.stops[pending[v]][1] for v in values.values)
    if categories is not None:
        categories.update(pending)
    return ResolvedChannel(values, colors, palette)


class ColorMapping(Mapping):
    """Compatibility entity lookup; numeric CSS colors are sampled only on demand."""

    def __init__(self, channel, indices):
        self.channel = channel
        self.indices = indices

    def __getitem__(self, entity):
        return self.channel.colors[self.indices[entity]]

    def __iter__(self):
        return iter(self.indices)

    def __len__(self):
        return len(self.indices)
