
"""Exact bulk palette sampling and deterministic per-item work budgets."""
import numpy as np
import pytest
from alg_graphs.color_scales import get_palette


@pytest.mark.parametrize("palette", [
    "viridis",
    [(0., "rgba(0,0,255,0)"), (.4, "rgba(123,45,67,0.123456789)"), (1., "white")],
])
@pytest.mark.parametrize("points", [
    [], [0.], [-1., 0., .4, .5, 1., 2.], np.linspace(0, 1, 257)[::2],
    np.nextafter(np.arange(256) / 255., -np.inf),
    np.nextafter(np.arange(256) / 255., np.inf),
])
def test_bulk_sampling_preserves_exact_scalar_quantization_and_alpha(palette, points):
    """Interpolation, clipping, floor boundaries and alpha formatting remain byte exact."""
    from alg_graphs.color_scales import _css
    compiled = get_palette(palette)
    x = np.asarray(points, dtype=float)
    table = np.asarray(compiled.rgba)
    positions = [p for p, _ in compiled.stops]
    expected = tuple(_css(row) for row in np.column_stack(
        [np.interp(x, positions, table[:, i]) for i in range(4)]))
    assert compiled.sample(x) == expected


def test_sampling_bounds_python_clipping_calls_independently_of_entity_count(monkeypatch):
    """Thousands of edge colors must not dispatch three Python clip calls per entity."""
    palette = get_palette("viridis")
    original, calls = np.clip, []
    def clip(values, *args, **kwargs):
        calls.append(np.asarray(values).shape)
        return original(values, *args, **kwargs)
    monkeypatch.setattr(np, "clip", clip)
    assert len(palette.sample(np.linspace(0, 1, 4096))) == 4096
    assert len(calls) <= 4, "Color materialization still dispatches scalar clipping per entity"


@pytest.mark.parametrize("bad", [[np.nan], [np.inf], [-np.inf]])
def test_bulk_sampling_rejects_nonfinite_positions(bad):
    with pytest.raises(ValueError, match="finite"):
        get_palette("viridis").sample(bad)
