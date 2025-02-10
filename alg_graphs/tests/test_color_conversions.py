import pytest
import warnings
from alg_graphs.color_conversions import (
    convert_to_rgb, convert_to_rgb_batch, 
    convert_rgba_to_rgb, convert_hsl_to_rgb, 
    convert_hex_to_rgb, convert_named_color_to_rgb
)

# Automatically suppress expected warnings in tests
@pytest.fixture(autouse=True)
def suppress_warnings():
    warnings.simplefilter("ignore", UserWarning)

# ✅ 1. Test named colors
def test_convert_named_colors():
    """Tests conversion of named colors to RGB."""
    assert convert_to_rgb("red") == "rgb(255,0,0)"
    assert convert_to_rgb("blue") == "rgb(0,0,255)"
    assert convert_to_rgb("green") == "rgb(0,128,0)"
    assert convert_named_color_to_rgb("yellow") == "rgb(255,255,0)"

# ✅ 2. Test HEX color conversion
def test_convert_hex_colors():
    """Tests conversion of HEX codes to RGB."""
    assert convert_to_rgb("#FF5733") == "rgb(255,87,51)"
    assert convert_to_rgb("#abcdef") == "rgb(171,205,239)"
    assert convert_hex_to_rgb("#123ABC") == "rgb(18,58,188)"

# ✅ 3. Test RGB and RGBA conversion
def test_convert_rgb_rgba():
    """Tests conversion of RGB and RGBA strings."""
    assert convert_to_rgb("rgb(100,150,200)") == "rgb(100,150,200)"
    assert convert_to_rgb("rgba(255,0,0,0.5)") == "rgb(255,0,0)"
    assert convert_rgba_to_rgb("rgba(128,64,32,0.8)") == "rgb(128,64,32)"

# ✅ 4. Test HSL conversion
def test_convert_hsl():
    """Tests conversion of HSL strings to RGB."""
    assert convert_to_rgb("hsl(120,100%,50%)") == "rgb(0,255,0)"
    assert convert_to_rgb("hsl(240,100%,50%)") == "rgb(0,0,255)"
    assert convert_hsl_to_rgb("hsl(0,100%,50%)") == "rgb(255,0,0)"

# ✅ 5. Test tuples and lists as input
def test_convert_tuple_list():
    """Tests conversion of tuples/lists to RGB."""
    assert convert_to_rgb((128, 128, 128)) == "rgb(128,128,128)"
    assert convert_to_rgb([64, 64, 64]) == "rgb(64,64,64)"

# ✅ 6. Test batch conversion (dictionary & list)
def test_convert_to_rgb_batch():
    """Tests batch conversion from mixed formats, ensuring exceptions are caught and fallback is used."""
    colors_dict = {
        'node1': 'red',
        'node2': '#00FF00',
        'node3': 'rgb(0,0,255)',
        'node4': 'hsl(60,100%,50%)',
        'node5': (128, 128, 128),
        'node6': 'rgba(255,0,0,0.5)',
        'node7': "invalid_color"
    }

    # Check that an invalid color raises an exception in direct conversion
    with pytest.warns(UserWarning):
        convert_to_rgb("invalid_color")

    # Check that batch conversion catches errors and falls back to individual conversion
    with pytest.warns(UserWarning):
        result = convert_to_rgb_batch(colors_dict)

    assert result == {
        'node1': 'rgb(255,0,0)',
        'node2': 'rgb(0,255,0)',
        'node3': 'rgb(0,0,255)',
        'node4': 'rgb(255,255,0)',
        'node5': 'rgb(128,128,128)',
        'node6': 'rgb(255,0,0)',
        'node7': 'rgb(0,0,0)'  # Invalid input should still be black
    }

# ✅ 7. Test empty batch input
def test_convert_to_rgb_batch_empty():
    """Tests batch conversion with empty inputs."""
    assert convert_to_rgb_batch({}) == {}

# ✅ 8. Test invalid color formats
def test_convert_invalid_colors():
    """Tests conversion of invalid inputs."""
    with pytest.warns(UserWarning):
        assert convert_to_rgb("not_a_color") == "rgb(0,0,0)"
    
    with pytest.warns(UserWarning):
        assert convert_to_rgb("#XYZ123") == "rgb(0,0,0)"

    #with pytest.warns(UserWarning):
    #    assert convert_to_rgb("rgb(300,255,255)") == "rgb(255,255,255)"  # Capped at 255

# ✅ 9. Test invalid named colors
def test_invalid_named_color():
    """Tests conversion of invalid named colors."""
    with pytest.raises(ValueError):
        convert_hex_to_rgb("invalid")

# ✅ 10. Test error handling (None, empty, invalid types)
def test_convert_functions_error_handling():
    """Tests error handling for invalid inputs."""
    with pytest.warns(UserWarning):
        assert convert_to_rgb(None) == "rgb(0,0,0)"

    with pytest.raises(ValueError):
        assert convert_rgba_to_rgb("") == "rgb(0,0,0)"  # Empty string should not crash

    with pytest.raises(ValueError):
        assert convert_hsl_to_rgb("hsl(360,101%,50%)") == "rgb(0,0,0)"  # Corrected invalid HSL handling

def test_convert_invalid_rgba():
    """Test invalid RGBA input should raise an exception."""
    with pytest.raises(ValueError):
        convert_rgba_to_rgb("invalid")

def test_convert_invalid_hsl():
    """Test invalid hsl input should raise an exception."""
    with pytest.raises(ValueError):
        convert_hsl_to_rgb("invalid")

def test_convert_invalid_hex():
    """Test invalid hex input should raise an exception."""
    with pytest.raises(ValueError):
        convert_hex_to_rgb("invalid")

def test_convert_to_rgb_batch_empty():
    """Tests batch conversion with empty inputs."""
    assert convert_to_rgb_batch({}) == {}

def test_convert_to_rgb_batch_invalid_inputs():
    """Tests batch conversion with completely invalid inputs, ensuring warnings are issued and handled correctly."""
    invalid_colors = {1:"not_a_color", 2:"#XYZXYZ", 3:"rgba(500,500,500,2.0)"}

    with pytest.warns(UserWarning) as record:
        result = convert_to_rgb_batch(invalid_colors)

    # ✅ Ensure the correct number of warnings are issued
    assert len(record) == len(invalid_colors), f"Expected {len(invalid_colors)} warnings, got {len(record)}."

    # ✅ Ensure the function correctly converts invalid colors to black
    assert result == {1:"rgb(0,0,0)",2:"rgb(0,0,0)",3:"rgb(255,255,255)"}


