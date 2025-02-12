# NEED FIXING: #>> statements
# pytest tests/
# pytest -vv tests/test_color_conversions.py::test_convert_to_rgb
# pytest --cov=alg_graphs --cov-report=term-missing
# 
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

def test_convert_to_rgb():
    """Ensure convert_to_rgb() correctly converts all supported formats while clamping values."""
    
    # ✅ 1. Test Valid RGB Strings
    assert convert_to_rgb("rgb(255,255,255)") == "rgb(255,255,255)"
    assert convert_to_rgb("rgb(0,0,0)") == "rgb(0,0,0)"
    assert convert_to_rgb("rgb(100,150,200)") == "rgb(100,150,200)"
    
    # ✅ 2. Test Valid RGBA Strings (should remove alpha)
    assert convert_to_rgb("rgba(255,0,0,0.5)") == "rgb(255,0,0)"
    assert convert_to_rgb("rgba(100,150,200,0.7)") == "rgb(100,150,200)"
    
    # ✅ 3. Test Valid HEX Colors
    assert convert_to_rgb("#00FF00") == "rgb(0,255,0)"
    assert convert_to_rgb("#123456") == "rgb(18,52,86)"
    assert convert_to_rgb("#abc") == "rgb(170,187,204)"  # 3-character HEX
    
    # ✅ 4. Test Valid HSL Colors
    assert convert_to_rgb("hsl(60,100%,50%)") == "rgb(255,255,0)"
    
    # ✅ 5. Test Named Colors
    assert convert_to_rgb("red") == "rgb(255,0,0)"
    assert convert_to_rgb("blue") == "rgb(0,0,255)"
    
    # ✅ 6. Test Tuple & List Inputs
    assert convert_to_rgb((255, 128, 64)) == "rgb(255,128,64)"
    assert convert_to_rgb([50, 200, 100]) == "rgb(50,200,100)"

    # ✅ 7. Clamping Cases
    assert convert_to_rgb("rgb(300,255,255)") == "rgb(255,255,255)"
    assert convert_to_rgb("rgb(-10,50,50)") == "rgb(0,50,50)"
    assert convert_to_rgb((300, -50, 128)) == "rgb(255,0,128)"

    # Grayscale cases
    assert convert_to_rgb(123) == "rgb(123,123,123)"  # NEW EXPECTED OUTPUT
    assert convert_to_rgb(0) == "rgb(0,0,0)"  # Edge case: 0 should remain black
    assert convert_to_rgb(255) == "rgb(255,255,255)"  # Edge case: max value should remain white
    assert convert_to_rgb(300) == "rgb(255,255,255)"  # Clamping behavior (previously unsupported)
    assert convert_to_rgb(-10) == "rgb(0,0,0)"  # Clamping negative values


    # ✅ 8. Invalid Inputs (should return "rgb(0,0,0)" and emit warnings)
    with pytest.warns(UserWarning):
        assert convert_to_rgb("rgb(255,255)") == "rgb(0,0,0)"  # Missing one value

    with pytest.warns(UserWarning):
        assert convert_to_rgb("rgba(255,255,255)") == "rgb(0,0,0)"  # Missing alpha

    with pytest.warns(UserWarning):
        assert convert_to_rgb("invalid_color") == "rgb(0,0,0)"  # Not a valid format

    with pytest.warns(UserWarning):
        assert convert_to_rgb("#12G34F") == "rgb(0,0,0)"  # Invalid HEX

# ✅ 7. Test batch conversion (dictionary & list)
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

# ✅ 8. Test empty batch input
def test_convert_to_rgb_batch_empty():
    """Tests batch conversion with empty inputs."""
    assert convert_to_rgb_batch({}) == {}

# ✅ 9. Test invalid color formats
def test_convert_invalid_colors():
    """Tests conversion of invalid inputs."""
    with pytest.warns(UserWarning):
        assert convert_to_rgb("not_a_color") == "rgb(0,0,0)"
    
    with pytest.warns(UserWarning):
        assert convert_to_rgb("#XYZ123") == "rgb(0,0,0)"

    #>>with pytest.warns(UserWarning):
    #>>    assert convert_to_rgb("rgb(300,255,255)") == "rgb(255,255,255)"  # Capped at 255

# ✅ 10. Test invalid named colors
def test_invalid_named_color():
    """Tests conversion of invalid named colors."""
    with pytest.raises(ValueError):
        convert_hex_to_rgb("invalid")

# ✅ 11. Test error handling (None, empty, invalid types)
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


def test_convert_rgb_out_of_range():
    """Ensure out-of-range RGB values are capped correctly."""
    assert convert_to_rgb("rgb(300,255,255)") == "rgb(255,255,255)"
    assert convert_to_rgb("rgb(-10,50,50)") == "rgb(0,50,50)"

    with pytest.warns(UserWarning):
        convert_to_rgb("rgb(255,255)")  # Missing one value

    with pytest.warns(UserWarning):
        convert_to_rgb("rgb(,,)")  # Malformed RGB

def test_convert_rgba_alpha_range():
    """Ensure RGBA alpha values are validated properly."""
    with pytest.raises(ValueError):
        convert_rgba_to_rgb("rgba(255,255,255,2.0)")  # Alpha out of range

    with pytest.raises(ValueError):
        convert_rgba_to_rgb("rgba(255,0,0,-1.0)")  # Alpha out of range

    with pytest.raises(ValueError):
        convert_rgba_to_rgb("rgba(255,255,255)")  # Missing alpha

def test_convert_hex_three_char():
    """Ensure 3-character HEX codes expand properly."""
    assert convert_hex_to_rgb("#abc") == "rgb(170,187,204)"

    with pytest.raises(ValueError):
        convert_hex_to_rgb("#12G34F")  # Invalid HEX character
def test_convert_to_rgb_invalid_cases():
    """Tests invalid inputs for convert_to_rgb()."""

    with pytest.warns(UserWarning):
        assert convert_to_rgb("") == "rgb(0,0,0)"  # Empty string

    with pytest.warns(UserWarning):
        assert convert_to_rgb("rgb(255)") == "rgb(0,0,0)"  # Missing values

    #with pytest.warns(UserWarning):
    #    assert convert_to_rgb("rgb(255,255,256)") == "rgb(255,255,255)"  # Clamped

    #>>with pytest.warns(UserWarning):
    #>>    assert convert_to_rgb("rgb(255,-1,100)") == "rgb(255,0,100)"  # Clamped negatives
def test_convert_rgba_invalid_alpha():
    """Ensure invalid alpha values raise errors."""

    with pytest.raises(ValueError):
        convert_rgba_to_rgb("rgba(255,255,255,2.0)")  # Alpha out of range

    with pytest.raises(ValueError):
        convert_rgba_to_rgb("rgba(255,255,255,-0.1)")  # Alpha out of range

    with pytest.raises(ValueError):
        convert_rgba_to_rgb("rgba(255,255,255)")  # Missing alpha
def test_convert_hsl_invalid():
    """Ensure HSL out-of-range values are handled properly."""

    with pytest.raises(ValueError):
        convert_hsl_to_rgb("hsl(400,100%,50%)")  # Hue out of range

    with pytest.raises(ValueError):
        convert_hsl_to_rgb("hsl(120,150%,50%)")  # Saturation out of range

    with pytest.raises(ValueError):
        convert_hsl_to_rgb("hsl(240,50%,-10%)")  # Lightness out of range
def test_convert_hex_invalid():
    """Tests incorrect HEX formats."""

    with pytest.raises(ValueError):
        convert_hex_to_rgb("#XYZXYZ")  # Invalid characters

    with pytest.raises(ValueError):
        convert_hex_to_rgb("#12")  # Too short

    with pytest.raises(ValueError):
        convert_hex_to_rgb("#12345")  # Incorrect length
def test_convert_named_color_invalid():
    """Tests named colors that do not exist."""

    with pytest.raises(ValueError):
        convert_named_color_to_rgb("not_a_color")  # Invalid named color

