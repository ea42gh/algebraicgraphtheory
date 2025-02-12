import pytest
import math
import warnings

from alg_graphs.graphvisualization_helpers import (
    all_values_equal, normalize_values, compute_node_size, compute_edge_width, assign_colors
)
from alg_graphs.color_conversions import (
    convert_to_rgb, convert_to_rgb_batch, 
    convert_rgba_to_rgb, convert_hsl_to_rgb, 
    convert_hex_to_rgb, convert_named_color_to_rgb
)

def test_all_values_equal():
    """Tests if all_values_equal correctly identifies nearly equal values."""
    
    # ✅ All values are exactly the same
    values = {'a': 5, 'b': 5, 'c': 5}
    assert all_values_equal(values) is True

    # ✅ Values differ significantly
    values = {'a': 5, 'b': 10, 'c': 5}
    assert all_values_equal(values) is False

    # ✅ Values are within the default tolerance
    values = {'a': 5.0000001, 'b': 5.0000002, 'c': 5.0000003}
    assert all_values_equal(values) is True

    # ✅ Values are just outside tolerance
    values = {'a': 5.000001, 'b': 5.000002, 'c': 5.00001}
    assert all_values_equal(values, tolerance=1e-7) is False

    # ✅ Empty dictionary should return True
    assert all_values_equal({}) is True

    # ✅ Dictionary with None values should return True (ignores them)
    values = {'a': None, 'b': None, 'c': None}
    assert all_values_equal(values) is True

    # ✅ Dictionary with some None values but equal numbers
    values = {'a': None, 'b': 5, 'c': 5}
    assert all_values_equal(values) is True

def test_compute_node_size():
    """Tests node size computation from a dictionary."""

    # ✅ Basic case with different values
    values = {'a': 1, 'b': 3, 'c': 5}
    result = compute_node_size(values, min_size=10, max_size=50)
    assert result['a'] == 10  # Smallest value
    assert result['c'] == 50  # Largest value
    assert 10 < result['b'] < 50  # Intermediate value

    # ✅ Edge case: all values are the same
    uniform_values = {'x': 4, 'y': 4, 'z': 4}
    result = compute_node_size(uniform_values, min_size=10, max_size=50)
    assert len(set(result.values())) == 1  # All sizes should be the same

    # ✅ Test with an equalizer function (log scale)
    result = compute_node_size(values, min_size=10, max_size=50, equalizer=math.log1p)
    assert all(10 <= v <= 50 for v in result.values())


def test_compute_edge_width():
    """Tests edge width computation from a dictionary."""

    # ✅ Basic case with different values
    values = {('a', 'b'): 1, ('b', 'c'): 3, ('c', 'd'): 5}
    result = compute_edge_width(values, min_width=1, max_width=10)
    assert result[('a', 'b')] == 1  # Smallest value
    assert result[('c', 'd')] == 10  # Largest value
    assert 1 < result[('b', 'c')] < 10  # Intermediate value

    # ✅ Edge case: all values are the same
    uniform_values = {('x', 'y'): 4, ('y', 'z'): 4, ('z', 'w'): 4}
    result = compute_edge_width(uniform_values, min_width=1, max_width=10)
    assert len(set(result.values())) == 1  # All widths should be the same

    # ✅ Test with an equalizer function (log scale)
    result = compute_edge_width(values, min_width=1, max_width=10, equalizer=math.log1p)
    assert all(1 <= v <= 10 for v in result.values())

def test_assign_colors():
    """Tests color assignment with batch conversion and tolerance-based equality detection."""
    
    # ✅ Basic case with different values
    values = {'a': 1, 'b': 3, 'c': 5}
    result = assign_colors(values, cmap="viridis")
    assert isinstance(result, dict)
    assert all(v.startswith("rgb(") for v in result.values())  # Ensures correct RGB format

    # ✅ Edge case: all values are exactly the same
    uniform_values = {'x': 4, 'y': 4, 'z': 4}
    result = assign_colors(uniform_values, cmap="magma")
    assert len(set(result.values())) == 1  # All should have the same color

    # ✅ Edge case: all values are within tolerance
    uniform_values = {'x': 4.000001, 'y': 4.000002, 'z': 4.000003}
    result = assign_colors(uniform_values, cmap="magma", all_equal_tolerance=1e-5)
    assert len(set(result.values())) == 1  # All should have the same color

    # ✅ Values slightly outside tolerance should result in varied colors
    varied_values = {'x': 4.000001, 'y': 4.000002, 'z': 4.000001}
    result = assign_colors(varied_values, cmap="magma", all_equal_tolerance=1e-7)
    assert len(set(result.values())) > 1  # Colors should be different

    # ✅ Invalid colormap (should return gray and warn)
    with pytest.warns(UserWarning):
        result = assign_colors(values, cmap="invalid_map")
    assert all(v == "rgb(128,128,128)" for v in result.values())

    # ✅ Empty input
    assert assign_colors({}) == {}

    # ✅ Handle None values (they should be ignored)
    mixed_values = {'a': 1, 'b': None, 'c': 3}
    result = assign_colors(mixed_values, cmap="plasma")
    assert isinstance(result, dict)
    assert 'b' in result  # Ensure the key is there
    assert result['b'] == "rgb(128,128,128)"  # Default gray for None

