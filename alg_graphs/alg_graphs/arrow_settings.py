"""Pure arrow-spec normalization shared by runtime patches and settings snapshots."""

import warnings
import math
from numbers import Real
from types import MappingProxyType

import numpy as np


DEFAULT_ARROW_SPEC = MappingProxyType({
    "offset_fraction": 0.52,
    "style": 3,
    "head_size": 1.5,
    "shaft_length": 0.06,
    "arrow_width": 1.0,
    "arrow_opacity": 1.0,
})
_LIMITS = {"offset_fraction": (0.0, 1.0), "head_size": (0.3, None),
           "shaft_length": (0.0, None), "arrow_width": (0.1, None),
           "arrow_opacity": (0.0, 1.0)}


def resolve_arrow_spec(patch, base=None):
    """Return a validated copy; omitted base means defaults, not receiver history.

    Runtime callers supply their current spec to retain cumulative patch semantics.
    Unknown keys keep the existing warning-and-ignore policy.
    """
    if not isinstance(patch, dict):
        raise ValueError("arrow_params must be a mapping")
    candidate = dict(DEFAULT_ARROW_SPEC if base is None else base)
    for key, value in patch.items():
        if key == "style":
            if isinstance(value, bool) or not isinstance(value, (int, np.integer)) or not 0 <= value <= 8:
                raise ValueError("arrow_params style must be an integer from 0 to 8")
            candidate[key] = int(value)
        elif key in _LIMITS:
            lower, upper = _LIMITS[key]
            domain = f"[{lower}, {upper}]" if upper is not None else f">= {lower}"
            message = f"arrow_params {key} must be a finite float in {domain}"
            if isinstance(value, (bool, np.bool_)) or not isinstance(value, Real):
                raise ValueError(message)
            try:
                number = float(value)
            except (TypeError, ValueError, OverflowError) as error:
                raise ValueError(message) from error
            if not math.isfinite(number) or value < lower or (upper is not None and value > upper):
                raise ValueError(message)
            candidate[key] = number
    invalid_keys = set(patch) - DEFAULT_ARROW_SPEC.keys()
    if invalid_keys:
        warnings.warn(f"Ignoring invalid arrow parameters: {invalid_keys}")
    return candidate


def validate_arrow_sizing(*values):
    """Reject nonfinite derived sizes before Plotly accepts and exports nulls."""
    if not all(math.isfinite(value) for value in values):
        raise ValueError('arrow_scale_factor: rendered arrow sizing must remain finite; reduce size or scale')
