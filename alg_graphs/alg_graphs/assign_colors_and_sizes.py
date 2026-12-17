import math
import warnings
import colorcet as cc
from matplotlib import colormaps
from numbers import Real
import numpy as np
from .color_scales import get_palette
from .color_conversions import convert_to_rgb_batch


def _resolve_colormap(cmap):
    """
    Resolve a colormap from colorcet or matplotlib, accepting common case variants.
    Returns None when no colormap can be resolved.
    """
    if cmap is None:
        return None

    name = str(cmap).strip()
    if not name:
        return None

    # 1) Try colorcet exact key first.
    cm = cc.cm.get(name)
    if cm is not None:
        return cm

    # 2) Try matplotlib exact name.
    try:
        return colormaps[name]
    except Exception:
        pass

    # 3) Try case-insensitive matplotlib match (e.g. blues_r -> Blues_r).
    lname = name.lower()
    for candidate in colormaps:
        if candidate.lower() == lname:
            try:
                return colormaps[candidate]
            except Exception:
                continue

    return None
# -------------------------------------------------------------------------------------------------
def all_values_equal(value_dict:dict, tolerance=1e-6):
    """
    Checks if all numerical values in a dictionary are equal within a given tolerance.

    Args:
        value_dict (dict): Dictionary of numerical values.
        tolerance (float): Acceptable numerical difference.

    Returns:
        bool: True if all values are approximately equal, False otherwise.
    """
    values = [v for v in value_dict.values() if isinstance(v, Real)]
    if not values:
        return True  # Default to True for empty input
    return max(values) - min(values) <= tolerance
# -------------------------------------------------------------------------------------------------
def normalize_values(value_dict: dict, min_value, max_value, scale_factor=1.0, equalizer=None):
    """Normalizes numerical values between min_value and max_value with an optional transformation."""

    if not value_dict:
        return {}

    # Remove None and non-numeric values
    filtered_values = {k: v for k, v in value_dict.items() if isinstance(v, Real)}

    if not filtered_values:
        warnings.warn("All values are None or invalid. Returning an empty dictionary.")
        return {}

    # Apply equalizer if provided
    original_values = filtered_values.copy()
    if equalizer:
        try:
            filtered_values = {k: equalizer(v) for k, v in filtered_values.items()}
        except Exception as e:
            warnings.warn(f"Equalizer function failed: {e}. Using raw values.")
            filtered_values = original_values  # Revert to original values

    message = "Normalization requires finite real values and finite representable results"
    try:
        parameters = (min_value,max_value,scale_factor)
        if any(not isinstance(value,Real) for value in (*filtered_values.values(),*parameters)):
            raise ValueError(message)
        filtered_values = {key:float(value) for key,value in filtered_values.items()}
        low,high,scale = map(float,parameters)
        if not all(math.isfinite(value) for value in (*filtered_values.values(),low,high,scale)):
            raise ValueError(message)
    except (TypeError,ValueError,OverflowError) as error:
        raise ValueError(message) from error

    def scaled(value):
        result = value*scale
        if not math.isfinite(result):
            raise ValueError(message)
        return result

    v_min,v_max = min(filtered_values.values()),max(filtered_values.values())
    if v_min == v_max:
        total = low+high
        midpoint = total/2 if math.isfinite(total) else low/2+high/2
        return {key:scaled(midpoint) for key in value_dict}

    span = v_max-v_min
    output_span = high-low
    def normalize(value):
        fraction = ((value-v_min)/span if math.isfinite(span) else
                    (value/2-v_min/2)/(v_max/2-v_min/2))
        mapped = (fraction*output_span+low if math.isfinite(output_span) else
                  (1-fraction)*low+fraction*high)
        return scaled(mapped)
    return {key:normalize(value) for key,value in filtered_values.items()}
# -------------------------------------------------------------------------------------------------
def compute_node_size(value_dict:dict, min_size=5, max_size=20, scale_factor=1.0, equalizer=None):
    return normalize_values(value_dict, min_size, max_size, scale_factor, equalizer)
# -------------------------------------------------------------------------------------------------
def compute_edge_width(value_dict:dict, min_width=0.5, max_width=5.0, scale_factor=1.0, equalizer=None):
    return normalize_values(value_dict, min_width, max_width, scale_factor, equalizer)
# -------------------------------------------------------------------------------------------------
def assign_colors(value_dict: dict, cmap="viridis", equalizer=None, all_equal_tolerance=1e-6):
    """Compatibility dictionary adapter over the shared immutable palette cache."""
    values = {key: value for key, value in value_dict.items() if value is not None}
    if not values:
        return {}
    if not all(isinstance(value, Real) for value in values.values()):
        return convert_to_rgb_batch(values)
    if not np.isfinite(list(values.values())).all():
        raise ValueError("Numeric color values must be finite")
    try:
        palette = get_palette(cmap)
    except ValueError:
        warnings.warn(f"Colormap '{cmap}' not found. Defaulting to gray.", UserWarning)
        return {key: "rgb(128,128,128)" for key in values}
    if all_values_equal(values, tolerance=all_equal_tolerance):
        normalized = {key: 0.5 for key in values}
    else:
        normalized = normalize_values(values, 0, 1, equalizer=equalizer)
    colors = dict(zip(normalized, palette.sample(list(normalized.values()))))
    result = convert_to_rgb_batch(colors)
    return result if result else {key: "rgb(128,128,128)" for key in values}
# 18-21, 26-54, 57, 60, 65-102
