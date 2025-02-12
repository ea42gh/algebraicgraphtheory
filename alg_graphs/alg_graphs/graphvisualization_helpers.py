import math
import warnings
import colorcet as cc
import matplotlib.pyplot as plt
from .color_conversions import convert_to_rgb_batch

def all_values_equal(value_dict:dict, tolerance=1e-6):
    """
    Checks if all numerical values in a dictionary are equal within a given tolerance.

    Args:
        value_dict (dict): Dictionary of numerical values.
        tolerance (float): Acceptable numerical difference.

    Returns:
        bool: True if all values are approximately equal, False otherwise.
    """
    values = [v for v in value_dict.values() if isinstance(v, (int, float))]
    if not values:
        return True  # Default to True for empty input
    return max(values) - min(values) <= tolerance

def normalize_values(value_dict:dict, min_value, max_value, scale_factor=1.0, equalizer=None):
    """Normalizes numerical values between min_value and max_value with an optional transformation."""
    if not value_dict:
        return {}

    filtered_values = {k: v for k, v in value_dict.items() if v is not None and isinstance(v, (int, float))}

    if not filtered_values:
        warnings.warn("All values are None or invalid. Returning an empty dictionary.")
        return {}

    if equalizer:
        try:
            filtered_values = {k: equalizer(v) for k, v in filtered_values.items()}
        except Exception as e:
            warnings.warn(f"Equalizer function failed: {e}. Using raw values.")

    v_min, v_max = min(filtered_values.values()), max(filtered_values.values())

    if v_max == v_min:
        uniform_value = ((min_value + max_value) / 2) * scale_factor
        return {key: uniform_value for key in value_dict}

    normalize = lambda v: ((v - v_min) / (v_max - v_min)) * (max_value - min_value) + min_value
    return {key: normalize(value) * scale_factor for key, value in filtered_values.items()}

def compute_node_size(value_dict:dict, min_size=5, max_size=20, scale_factor=1.0, equalizer=None):
    return normalize_values(value_dict, min_size, max_size, scale_factor, equalizer)

def compute_edge_width(value_dict:dict, min_width=0.5, max_width=5.0, scale_factor=1.0, equalizer=None):
    return normalize_values(value_dict, min_width, max_width, scale_factor, equalizer)

def assign_colors(value_dict:dict, cmap="viridis", equalizer=None, all_equal_tolerance=1e-6 ):
    """
    Assigns colors to entities (nodes, edges) based on a colormap and a dict of numerical values.

    Args:
        value_dict (dict): Dictionary mapping entities to numerical values.
        cmap (str): Name of the colormap (from colorcet or Matplotlib).
        equalizer (callable, optional): Function to adjust distribution before normalization.
        all_equal_tolerance: when all values are within tolerance, use a unique color rather than a cmap

    Returns:
        dict: Mapping of {entity: 'rgb(r,g,b)'}.
    """
    if not value_dict:
        return { "rgb(0,0,0)"}

    if all_values_equal(value_dict, tolerance=all_equal_tolerance ):
        colormap = cc.cm.get(cmap, plt.get_cmap(cmap))
        base_color = convert_to_rgb_batch({k: colormap(0.5) for k in value_dict})
        return base_color

    # Normalize values using `normalize_values()`
    normalized_values = normalize_values(value_dict, 0, 1, equalizer=equalizer)

    # Handle case where all values are identical
    if len(set(normalized_values.values())) == 1:
        colormap = cc.cm.get(cmap, plt.get_cmap(cmap))  # Use colorcet if available, otherwise Matplotlib
        base_color = convert_to_rgb_batch({k: colormap(0.5) for k in value_dict})
        return base_color

    # Select colormap: Use colorcet if available, otherwise fallback to Matplotlib
    try:
        colormap = cc.cm.get(cmap, plt.get_cmap(cmap.lower()))
    except (KeyError, ValueError):
        warnings.warn(f"Colormap '{cmap}' not found. Defaulting to gray.", UserWarning)
        return {key: "rgb(128,128,128)" for key in value_dict}

    # Generate colors using the colormap
    color_mapping = {key: colormap(value) for key, value in normalized_values.items()}

    # Convert colormap output to valid "rgb(R,G,B)" format using `convert_to_rgb_batch()`
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", UserWarning)  # Suppress expected warnings
        result = convert_to_rgb_batch(color_mapping)

    return result

