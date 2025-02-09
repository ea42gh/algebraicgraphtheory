import pytest
import warnings

from alg_graphs.color_conversions import convert_to_rgb, convert_to_rgb_batch, convert_rgba_to_rgb, convert_hsl_to_rgb, convert_hex_to_rgb, convert_named_color_to_rgb

def test_convert_to_rgb():
    #print("Test named colors")
    assert convert_to_rgb("red") == "rgb(255,0,0)"
    assert convert_to_rgb("olive") == "rgb(128,128,0)"

    #print("Test hex colors")
    assert convert_to_rgb("#00FF00") == "rgb(0,255,0)"
    assert convert_to_rgb("#123ABC") == "rgb(18,58,188)"

    #print("Test RGB strings")
    assert convert_to_rgb("rgb(0,0,255)") == "rgb(0,0,255)"
    assert convert_to_rgb("rgb(100,150,200)") == "rgb(100,150,200)"

    #print("Test RGBA strings")
    assert convert_to_rgb("rgba(255,0,0,0.5)") == "rgb(255,0,0)"
    assert convert_to_rgb("rgba(100,150,200,0.7)") == "rgb(100,150,200)"

    #print("Test tuples and lists")
    assert convert_to_rgb((128, 128, 128)) == "rgb(128,128,128)"
    assert convert_to_rgb([64, 64, 64]) == "rgb(64,64,64)"

    #print("Test HSL strings")
    assert convert_to_rgb("hsl(120,100%,50%)") == "rgb(0,255,0)"
    assert convert_to_rgb("hsl(0,100%,50%)") == "rgb(255,0,0)"

    #print("Test error handling")
    with pytest.warns(UserWarning):
        assert convert_to_rgb("not_a_color") == "rgb(0,0,0)"

    with pytest.warns(UserWarning):
        assert convert_to_rgb(123) == "rgb(0,0,0)"

def test_convert_to_rgb_batch():
    # Test dictionary input with same format
    colors_dict = {
        'node1': 'red',
        'node2': 'blue',
        'node3': 'green'
    }
    result = convert_to_rgb_batch(colors_dict)
    assert result == {
        'node1': 'rgb(255,0,0)',
        'node2': 'rgb(0,0,255)',
        'node3': 'rgb(0,128,0)'
    }

    # Test list input
    colors_list = ['red', '#00FF00', 'rgb(0,0,255)', 'hsl(60,100%,50%)', (128, 128, 128)]
    result = convert_to_rgb_batch(colors_list)
    assert result == ['rgb(255,0,0)', 'rgb(0,255,0)', 'rgb(0,0,255)', 'rgb(254,255,0)', 'rgb(128,128,128)']

    # Test single color input
    assert convert_to_rgb_batch('red') == 'rgb(255,0,0)'

    # Test dictionary with mixed formats, including invalid input
    mixed_dict = {
        'node1': 'red',
        'node2': '#00FF00',
        'node3': 'rgb(0,0,255)',
        'node4': (128, 128, 128),
        'node5': 'hsl(60,100%,50%)',
        'node6': 'rgba(255,0,0,0.5)',
        'node7': 123  # Invalid input
    }
    with pytest.warns(UserWarning):
        result = convert_to_rgb_batch(mixed_dict)
        assert result == {
            'node1': 'rgb(255,0,0)',
            'node2': 'rgb(0,255,0)',
            'node3': 'rgb(0,0,255)',
            'node4': 'rgb(128,128,128)',
            'node5': 'rgb(254,255,0)',
            'node6': 'rgb(255,0,0)',
            'node7': 'rgb(0,0,0)'  # Expected result for invalid input
        }

    # Test warning for invalid input
    with pytest.warns(UserWarning):
        result = convert_to_rgb_batch({'node1': 123})
        assert result == {'node1': 'rgb(0,0,0)'}

    # Test empty inputs
    assert convert_to_rgb_batch({}) == {}
    assert convert_to_rgb_batch([]) == []


