import warnings
import re
import colorsys
from matplotlib.colors import to_rgb, CSS4_COLORS

def convert_to_rgb(color):
    """Convert a color from various formats to an RGB string 'rgb(R,G,B)', ensuring values are within range.

    If the input is invalid, the function:
    - Issues a warning.
    - Returns 'rgb(0,0,0)'.
    """
    try:
        if isinstance(color, str):
            color = color.strip().lower()

            # 1. Convert from Named Colors
            if color in CSS4_COLORS:
                return convert_named_color_to_rgb(color)

            # 2. Already in "rgb(R,G,B)" format
            elif color.startswith('rgb(') and color.endswith(')'):
                rgb = [min(255, max(0, int(float(x)))) for x in re.findall(r'-?\d+', color)]
                if len(rgb) != 3:
                    warnings.warn(f"Invalid RGB format: {color}. Returning black.", UserWarning)
                    return "rgb(0,0,0)"
                return f'rgb({rgb[0]},{rgb[1]},{rgb[2]})'

            # 3. Convert from HEX (#RRGGBB and #RGB)
            elif color.startswith("#"):
                hex_color = color.lstrip("#")
                if len(hex_color) == 3:  # Expand shorthand HEX
                    hex_color = "".join([c*2 for c in hex_color])
                if not re.match(r"^[0-9A-Fa-f]{6}$", hex_color):
                    warnings.warn(f"Invalid HEX color: {color}. Returning black.", UserWarning)
                    return "rgb(0,0,0)"
                r, g, b = [int(hex_color[i:i+2], 16) for i in (0, 2, 4)]
                return f"rgb({r},{g},{b})"

            # 4. Convert from "rgba(R,G,B,A)" (remove alpha)
            elif color.startswith('rgba(') and color.endswith(')'):
                rgba = [min(255, max(0, int(float(x)))) for x in re.findall(r'-?\d+', color)]
                if len(rgba) < 4:
                    warnings.warn(f"Invalid RGBA format: {color}. Returning black.", UserWarning)
                    return "rgb(0,0,0)"
                return f'rgb({rgba[0]},{rgba[1]},{rgba[2]})'

            # 5. Convert from HSL
            elif color.startswith("hsl(") and color.endswith(")"):
                return convert_hsl_to_rgb(color)
            else:
                warnings.warn(f"Invalid color format: {color}. Returning black.", UserWarning)
                return 'rgb(0,0,0)'

        elif isinstance(color, (tuple,list)) and len(color) in (3, 4):
            if all(isinstance(c, (int, np.integer)) and 0 <= c <= 255 for c in color[:3]):
                return f"rgb({color[0]},{color[1]},{color[2]})"
            elif all(isinstance(c, (float, np.floating)) and 0.0 <= c <= 1.0 for c in color[:3]):
                r, g, b = [int(float(c) * 255) for c in color[:3]]
                return f"rgb({r},{g},{b})"

        # ❌ Invalid input
        warnings.warn(f"Unable to convert '{color}' to RGB. Returning black.", UserWarning)
        return "rgb(0,0,0)"

    except Exception as e:
        warnings.warn(f"Error processing '{color}': {str(e)}. Returning black.", UserWarning)
        return "rgb(0,0,0)"


#def convert_to_rgb(color:str) -> str:
#    """
#    Convert a color from various formats (HEX, RGB, RGBA, HSL, named colors) to RGB.
#    """
#    try:
#        if isinstance(color, str):
#            color = color.strip().lower()
#
#            if color in CSS4_COLORS:  # Use `CSS4_COLORS` for named colors
#                rgb_tuple = to_rgb(color)
#                return f'rgb({int(rgb_tuple[0]*255)},{int(rgb_tuple[1]*255)},{int(rgb_tuple[2]*255)})'
#
#            elif color.startswith("rgb(") and color.endswith(")"):
#                rgb = [min(255, max(0, int(float(x)))) for x in re.findall(r'\d+(?:\.\d+)?', color)]
#                return f'rgb({rgb[0]},{rgb[1]},{rgb[2]})'
#
#            elif color.startswith("rgba(") and color.endswith(")"):
#                rgba = [min(255, max(0, int(float(x)))) for x in re.findall(r'\d+(?:\.\d+)?', color)]
#                return f'rgb({rgba[0]},{rgba[1]},{rgba[2]})'
#
#            elif color.startswith("#"):
#                return convert_hex_to_rgb(color)  # Handle HEX properly
#
#            elif color.startswith("hsl(") and color.endswith(")"):
#                return convert_hsl_to_rgb(color)
#
#            else:
#                warnings.warn(f"Invalid color format: {color}. Returning black.", UserWarning)
#                return 'rgb(0,0,0)'
#
#        elif isinstance(color, (tuple, list)) and len(color) >= 3:
#            return f'rgb({min(255, max(0, int(color[0])))},{min(255, max(0, int(color[1])))},{min(255, max(0, int(color[2])))})'
#
#        warnings.warn(f"Invalid color input: {color}. Returning black.", UserWarning)
#        return "rgb(0,0,0)"
#
#    except Exception as e:
#        warnings.warn(f"Unexpected error converting '{color}' to RGB: {str(e)}. Returning black.", UserWarning)
#        return 'rgb(0,0,0)'

def convert_to_rgb_batch(colors:dict) -> dict:
    """
    Convert a dictionary of colors from various formats to RGB.

    Args:
    colors (dict or list): Colors in various formats (name, hex, rgb, rgba, hsl).

    Returns:
    dict or list: Colors in RGB format 'rgb(r,g,b)'.

    Remark:
        This function only throws warnings
    """

    sample_color = next(iter(colors.values()), "No Value")

    try:
        if isinstance(sample_color, str):
            if sample_color.startswith("rgb("):
                return {k: convert_rgb_to_rgb(v) for k, v in colors.items()}
            if sample_color.startswith("rgba("):
                return {k: convert_rgba_to_rgb(v) for k, v in colors.items()}
            if sample_color.startswith("hsl("):
                return {k: convert_hsl_to_rgb(v) for k, v in colors.items()}
            if sample_color.startswith("#"):
                return {k: convert_hex_to_rgb(v) for k, v in colors.items()}
            if sample_color in CSS4_COLORS:  # Named colors check
                return {k: convert_named_color_to_rgb(v) for k, v in colors.items()}
            return {k: convert_str_triplet_to_rgb(v) for k, v in colors.items()}
        else:
            if isinstance(sample_color, tuple) and len(sample_color) == 3 and all(isinstance(c, int) for c in sample_color):
                return {k: convert_triplet_to_rgb(v) for k, v in colors.items()}
            warnings.warn(f"Expected a a dictionary of color:str, returning dict() ", UserWarning)
            return {}

    except ValueError:
        # If batch conversion fails, fall back to per-item conversion
        warnings.warn(f"mixed color entries, returning best values", UserWarning)
        return {k: convert_to_rgb(v) for k, v in colors.items()}

def convert_rgba_to_rgb(rgba_color):
    """Convert an RGBA string to an RGB string by removing the alpha channel."""
    rgba = [float(x) for x in re.findall(r'-?\d+(?:\.\d+)?', rgba_color)]
    if len(rgba) != 4:
        raise ValueError(f"Invalid RGBA format: {rgba_color}")
    if not all(0 <= c <= 255 for c in rgba[:3]):
        raise ValueError(f"RGB values out of range: {rgba_color}")
    if not (0 <= rgba[3] <= 1):
        raise ValueError(f"Alpha value out of range: {rgba_color}")
    return f'rgb({int(rgba[0])},{int(rgba[1])},{int(rgba[2])})'

def convert_rgb_to_rgb(color: str) -> str:
    """
    Verifies that a given string is a properly formatted 'rgb(R,G,B)' string.

    Args:
        color (str): A string in the format 'rgb(R,G,B)'.

    Returns:
        str: The same input string if valid.

    Raises:
        ValueError: If the input is not a valid 'rgb(R,G,B)' string.
    """
    # ✅ Regular expression to match 'rgb(R,G,B)' format
    rgb_pattern = re.compile(r"^rgb\((-?\d{1,3}),\s*(-?\d{1,3}),\s*(-?\d{1,3})\)$")

    match = rgb_pattern.match(color)
    if not match:
        raise ValueError(f"Invalid RGB format: {color}. Expected 'rgb(R,G,B)'.")

    # ✅ Extract numeric values and ensure they are within range 0-255
    r, g, b = map(int, match.groups())
    if not (0 <= r <= 255 and 0 <= g <= 255 and 0 <= b <= 255):
        raise ValueError(f"RGB values out of range: {color}. Must be between 0-255.")

    return color  # ✅ Return unchanged if valid

def convert_str_triplet_to_rgb(color: str) -> tuple[int, int, int]:
    """
    Converts a string of the form "(R,G,B)" to an (R, G, B) tuple.

    Args:
        color (str): A string in the format "(R,G,B)".

    Returns:
        tuple[int, int, int]: A validated RGB triplet.

    Raises:
        ValueError: If the input is not a valid (R,G,B) formatted string.
    """
    rgb_pattern = re.compile(r"^\(\s*(-?\d{1,3})\s*,\s*(-?\d{1,3})\s*,\s*(-?\d{1,3})\s*\)$")

    match = rgb_pattern.match(color)
    if not match:
        raise ValueError(f"Invalid RGB format: {color}. Expected '(R,G,B)'.")

    r, g, b = map(int, match.groups())

    if not (0 <= r <= 255 and 0 <= g <= 255 and 0 <= b <= 255):
        raise ValueError(f"RGB values out of range: {color}. Must be between 0-255.")

    return (r, g, b)

def convert_triplet_to_rgb(color: tuple[int, int, int]) -> str:
    """
    Converts an (R, G, B) tuple to an 'rgb(R,G,B)' string.

    Args:
        color (tuple[int, int, int]): A tuple with three integers (R, G, B).

    Returns:
        str: A properly formatted 'rgb(R,G,B)' string.

    Raises:
        ValueError: If the input is not a valid (R, G, B) triplet.
    """
    if not (isinstance(color, tuple) and len(color) == 3):
        raise ValueError(f"Invalid format: {color}. Expected a tuple of (R,G,B).")

    if not all(isinstance(c, int) for c in color):
        raise ValueError(f"Invalid values: {color}. RGB values must be integers.")

    if not all(0 <= c <= 255 for c in color):
        raise ValueError(f"RGB values out of range: {color}. Must be between 0-255.")

    return f"rgb({color[0]},{color[1]},{color[2]})"

def convert_rgba_to_rgb(rgba_color:str) -> str:
    """Convert an RGBA string to an RGB string by removing the alpha channel.

    Raises:
        ValueError: If the input is not a valid RGBA string.
    """
    # Extract numerical values from the RGBA string
    rgba = [float(x) for x in re.findall(r'-?\d+(?:\.\d+)?', rgba_color)]

    if len(rgba) != 4:
        raise ValueError(f"Invalid RGBA color format: '{rgba_color}'. Expected format: 'rgba(R,G,B,A)'.")

    r, g, b, a = rgba  # Extract values

    if not all(0 <= c <= 255 for c in (r, g, b)):
        raise ValueError(f"RGB values out of range in '{rgba_color}': {r, g, b}. Must be between 0–255.")
    if not (0 <= a <= 1):
        raise ValueError(f"Alpha value out of range in '{rgba_color}': {a}. Must be between 0–1.")

    return f'rgb({int(r)},{int(g)},{int(b)})'


def convert_hsl_to_rgb(hsl_color:str) -> str:
    """Converts an HSL string to an RGB string."""
    hsl_match = re.match(r"hsl\((-?\d+),(-?\d+)%?,(-?\d+)%?\)", hsl_color.strip().lower())
    if not hsl_match:
        raise ValueError(f"Invalid HSL color format: {hsl_color}")  # 🚀 Raise exception

    h, s, l = map(int, hsl_match.groups())

    if not (0 <= h <= 360):
        raise ValueError(f"Hue {h} is out of range (0-360). Clamping.", UserWarning)
    if not (0 <= s <= 100):
        raise ValueError(f"Saturation {s}% is out of range (0-100%). Clamping.", UserWarning)
    if not (0 <= l <= 100):
        raise ValueError(f"Lightness {l}% is out of range (0-100%). Clamping.", UserWarning)

    h = max(0, min(360, h))  # Ensure hue is between 0-360
    s = max(0, min(100, s)) / 100  # Normalize saturation
    l = max(0, min(100, l)) / 100  # Normalize lightness

    if s == 0:
        r = g = b = int(l * 255)
    else:
        def hue_to_rgb(p, q, t):
            if t < 0:
                t += 1
            if t > 1:
                t -= 1
            if t < 1/6:
                return p + (q - p) * 6 * t
            if t < 1/2:
                return q
            if t < 2/3:
                return p + (q - p) * (2/3 - t) * 6
            return p

        q = l * (1 + s) if l < 0.5 else l + s - l * s
        p = 2 * l - q
        r = hue_to_rgb(p, q, h / 360 + 1/3)
        g = hue_to_rgb(p, q, h / 360)
        b = hue_to_rgb(p, q, h / 360 - 1/3)

        r = int(round(r * 255))
        g = int(round(g * 255))
        b = int(round(b * 255))

    return f'rgb({r},{g},{b})'

def convert_hex_to_rgb(hex_color):
    """Convert a HEX color to an RGB string."""
    hex_color = hex_color.lstrip("#")
    if len(hex_color) == 3:  # Handle shorthand HEX
        hex_color = "".join([c*2 for c in hex_color])
    if not re.match(r"^[0-9A-Fa-f]{6}$", hex_color):
        raise ValueError(f"Invalid HEX color: {hex_color}")
    r, g, b = [int(hex_color[i:i+2], 16) for i in (0, 2, 4)]
    return f"rgb({r},{g},{b})"

#def convert_hex_to_rgb(hex_color:str) -> str:
#    """Convert a HEX color code to an RGB string.
#
#    Raises:
#        ValueError: If the input is not a valid 3- or 6-character HEX code.
#    """
#    hex_color = hex_color.lstrip("#")
#
#    if not re.fullmatch(r"[0-9A-Fa-f]{3}|[0-9A-Fa-f]{6}", hex_color):
#        raise ValueError(f"Invalid HEX color format: {hex_color}")
#
#    if len(hex_color) == 3:
#        hex_color = "".join([c * 2 for c in hex_color])
#
#    r, g, b = [int(hex_color[i:i+2], 16) for i in (0, 2, 4)]
#    return f"rgb({r},{g},{b})"

def convert_named_color_to_rgb(named_color:str) -> str:
    rgb_tuple = to_rgb(named_color)
    return f'rgb({int(rgb_tuple[0]*255)},{int(rgb_tuple[1]*255)},{int(rgb_tuple[2]*255)})'
