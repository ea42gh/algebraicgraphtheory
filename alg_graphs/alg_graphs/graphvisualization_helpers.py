import math
import warnings

def normalize_values(value_dict, min_value, max_value, scale_factor=1.0, equalizer=None):
    """Normalizes values between min_value and max_value with an optional transformation."""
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

