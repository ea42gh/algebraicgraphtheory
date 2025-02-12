import pytest
import warnings

from alg_graphs.color_conversions import (
    convert_to_rgb, convert_to_rgb_batch, convert_tuple_or_numeric_to_rgb,
    convert_rgba_to_rgb, convert_rgb_to_rgb, convert_str_triplet_to_rgb,
    convert_triplet_to_rgb, convert_hsl_to_rgb, convert_hex_to_rgb,
    convert_named_color_to_rgb
)

def test_convert_to_rgb():
    assert convert_to_rgb("red") == "rgb(255,0,0)"
    assert convert_to_rgb("#ff0000") == "rgb(255,0,0)"
    assert convert_to_rgb("rgb(255,0,0)") == "rgb(255,0,0)"
    assert convert_to_rgb("rgba(255,0,0,0.5)") == "rgb(255,0,0)"
    assert convert_to_rgb("hsl(0,100%,50%)") == "rgb(255,0,0)"
    assert convert_to_rgb((255, 0, 0)) == "rgb(255,0,0)"
    assert convert_to_rgb(128) == "rgb(128,128,128)"
    with pytest.warns(UserWarning):
        assert convert_to_rgb("invalid") == "rgb(0,0,0)"
        assert convert_to_rgb("#gggggg") == "rgb(0,0,0)"
        assert convert_to_rgb("hsl(-10,150%,200%)") == "rgb(0,0,0)"
        assert convert_to_rgb((260, -10, 500)) == "rgb(0,0,0)"
        assert convert_to_rgb("rgb(500,-20,300)") == "rgb(0,0,0)"
        assert convert_to_rgb(None) == "rgb(0,0,0)"

def test_convert_to_rgb_batch():
    colors = {
        "color1": "red",
        "color2": "#00ff00",
        "color3": "rgb(0,0,255)",
        "color4": "rgba(255,255,0,0.5)",
        "color5": "hsl(240,100%,50%)",
        "color6": None
    }
    expected = {
        "color1": "rgb(255,0,0)",
        "color2": "rgb(0,255,0)",
        "color3": "rgb(0,0,255)",
        "color4": "rgb(255,255,0)",
        "color5": "rgb(0,0,255)",
        "color6": "rgb(0,0,0)"
    }
    with pytest.warns(UserWarning):
        assert convert_to_rgb_batch(colors) == expected
        assert convert_to_rgb_batch("invalid") == {}
        assert convert_to_rgb_batch({}) == {}

def test_convert_tuple_or_numeric_to_rgb():
    assert convert_tuple_or_numeric_to_rgb((255, 255, 255)) == "rgb(255,255,255)"
    assert convert_tuple_or_numeric_to_rgb([0, 0, 0]) == "rgb(0,0,0)"
    assert convert_tuple_or_numeric_to_rgb(128) == "rgb(128,128,128)"
    with pytest.raises(ValueError):
        convert_tuple_or_numeric_to_rgb((300, 0, 0))
    with pytest.raises(ValueError):
        convert_tuple_or_numeric_to_rgb((-1, 0, 0))
    with pytest.raises(ValueError):
        convert_tuple_or_numeric_to_rgb("string")
    with pytest.raises(ValueError):
        convert_tuple_or_numeric_to_rgb((255, 255))
    with pytest.raises(ValueError):
        convert_tuple_or_numeric_to_rgb((255, 255, 255, 255, 255))

def test_convert_rgba_to_rgb():
    assert convert_rgba_to_rgb("rgba(255,0,0,1)") == "rgb(255,0,0)"
    assert convert_rgba_to_rgb("rgba(0,255,0,0.5)") == "rgb(0,255,0)"
    with pytest.raises(ValueError):
        convert_rgba_to_rgb("rgba(255,0,0)")
    with pytest.raises(ValueError):
        convert_rgba_to_rgb("rgba(255,0,0,2)")
    with pytest.raises(ValueError):
        convert_rgba_to_rgb("rgba(255,0,0,-1)")

def test_convert_rgb_to_rgb():
    assert convert_rgb_to_rgb("rgb(255,0,0)") == "rgb(255,0,0)"
    with pytest.raises(ValueError):
        convert_rgb_to_rgb("rgb(300,0,0)")
    with pytest.raises(ValueError):
        convert_rgb_to_rgb("rgb(-10,0,0)")
    with pytest.raises(ValueError):
        convert_rgb_to_rgb("invalid")
    with pytest.raises(ValueError):
        convert_rgb_to_rgb("rgb(255,255)")

def test_convert_hsl_to_rgb():
    assert convert_hsl_to_rgb("hsl(0,100%,50%)") == "rgb(255,0,0)"
    assert convert_hsl_to_rgb("hsl(120,100%,50%)") == "rgb(0,255,0)"
    assert convert_hsl_to_rgb("hsl(240,100%,50%)") == "rgb(0,0,255)"
    with pytest.raises(ValueError):
        convert_hsl_to_rgb("hsl(400,100%,50%)")
    with pytest.raises(ValueError):
        convert_hsl_to_rgb("hsl(0,150%,50%)")
    with pytest.raises(ValueError):
        convert_hsl_to_rgb("hsl(180,100,50)")


def test_convert_hex_to_rgb():
    assert convert_hex_to_rgb("#ff0000") == "rgb(255,0,0)"
    assert convert_hex_to_rgb("#00ff00") == "rgb(0,255,0)"
    assert convert_hex_to_rgb("#0000ff") == "rgb(0,0,255)"
    with pytest.raises(ValueError):
        convert_hex_to_rgb("#xyzxyz")
    with pytest.raises(ValueError):
        convert_hex_to_rgb("#1234567")

def test_convert_named_color_to_rgb():
    assert convert_named_color_to_rgb("red") == "rgb(255,0,0)"
    assert convert_named_color_to_rgb("blue") == "rgb(0,0,255)"
    assert convert_named_color_to_rgb("green") == "rgb(0,128,0)"
    with pytest.raises(ValueError):
        convert_named_color_to_rgb("not_a_color")
    with pytest.raises(ValueError):
        convert_named_color_to_rgb(123)

