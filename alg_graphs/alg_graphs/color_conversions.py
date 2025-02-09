import warnings
import re
import colorsys
from matplotlib.colors import to_rgb

def convert_to_rgb(color):
    """
    Convert a color from various formats to RGB.

    Args:
    color (str, tuple, or list): Color in various formats (name, hex, rgb, rgba, hsl).

    Returns:
    str: Color in RGB format 'rgb(r,g,b)'.
    """
    try:
        if isinstance(color, str):
            if color.startswith('rgb(') and color.endswith(')'):
                return color
            elif color.startswith('rgba(') and color.endswith(')'):
                rgba = [int(float(x)) for x in re.findall(r'\d+(?:\.\d+)?', color)]
                return f'rgb({rgba[0]},{rgba[1]},{rgba[2]})'
            elif color.startswith('hsl(') and color.endswith(')'):
                h, s, l = [float(x.strip('%')) for x in re.findall(r'\d+(?:\.\d+)?%?', color)]
                r, g, b = colorsys.hls_to_rgb(h/360, l/100, s/100)
                return f'rgb({int(r*255)},{int(g*255)},{int(b*255)})'
        elif isinstance(color, (tuple, list)) and len(color) >= 3:
            return f'rgb({int(color[0])},{int(color[1])},{int(color[2])})'

        rgb_tuple = to_rgb(color)
        return f'rgb({int(rgb_tuple[0]*255)},{int(rgb_tuple[1]*255)},{int(rgb_tuple[2]*255)})'
    except Exception as e:
        warnings.warn(f"Unable to convert color '{color}' to RGB format: {str(e)}. Returning black.")
        return 'rgb(0,0,0)'

def convert_to_rgb_batch(colors):
    """
    Convert a batch of colors from various formats to RGB.

    Args:
    colors (dict or list): Colors in various formats (name, hex, rgb, rgba, hsl).

    Returns:
    dict or list: Colors in RGB format 'rgb(r,g,b)'.
    """
    if isinstance(colors, dict):
        # Determine the format of the first color
        if not colors: return colors
        sample_color = next(iter(colors.values()))
        if isinstance(sample_color, str):
            if all(c.startswith('rgb(') for c in colors.values()):
                return colors  # Already in RGB format
            elif all(c.startswith('rgba(') for c in colors.values()):
                return {k: convert_rgba_to_rgb(v) for k, v in colors.items()}
            elif all(c.startswith('hsl(') for c in colors.values()):
                return {k: convert_hsl_to_rgb(v) for k, v in colors.items()}
            elif all(c.startswith('#') for c in colors.values()):
                return {k: convert_hex_to_rgb(v) for k, v in colors.items()}
        elif isinstance(sample_color, (tuple, list)) and all(isinstance(v, (tuple, list)) for v in colors.values()):
            return {k: f'rgb({int(v[0])},{int(v[1])},{int(v[2])})' for k, v in colors.items()}
        # If formats are mixed, fall back to individual conversion
        return {k: convert_to_rgb(v) for k, v in colors.items()}
    elif isinstance(colors, list):
        return [convert_to_rgb(c) for c in colors]
    else:
        return convert_to_rgb(colors)

def convert_rgba_to_rgb(rgba_color):
    rgba = [int(float(x)) for x in re.findall(r'\d+(?:\.\d+)?', rgba_color)]
    return f'rgb({rgba[0]},{rgba[1]},{rgba[2]})'

def convert_hsl_to_rgb(hsl_color):
    h, s, l = [float(x.strip('%')) for x in re.findall(r'\d+(?:\.\d+)?%?', hsl_color)]
    h /= 360
    s /= 100
    l /= 100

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
        r = hue_to_rgb(p, q, h + 1/3)
        g = hue_to_rgb(p, q, h)
        b = hue_to_rgb(p, q, h - 1/3)

        r = int(round(r * 255))
        g = int(round(g * 255))
        b = int(round(b * 255))

    return f'rgb({r},{g},{b})'

def convert_hex_to_rgb(hex_color):
    rgb = tuple(int(hex_color.lstrip('#')[i:i+2], 16) for i in (0, 2, 4))
    return f'rgb({rgb[0]},{rgb[1]},{rgb[2]})'

def convert_named_color_to_rgb(named_color):
    try:
        rgb_tuple = to_rgb(named_color)
        return f'rgb({int(rgb_tuple[0]*255)},{int(rgb_tuple[1]*255)},{int(rgb_tuple[2]*255)})'
    except ValueError:
        warnings.warn(f"Invalid color name: {named_color}. Returning black.", UserWarning)
        return "rgb(0,0,0)"  # Default fallback
