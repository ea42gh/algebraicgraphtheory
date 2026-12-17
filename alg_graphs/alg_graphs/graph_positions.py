"""Owned, finite real position candidates in explicit graph node order."""

from collections.abc import Mapping
from numbers import Real
import math

import numpy as np


def prepare_positions(nodes, positions, *, dimension=None, empty_dimension=2):
    """Validate complete uniform coordinates before returning an owned mapping/XYZ array.

    An explicit dimension must match nonempty coordinates; an empty candidate
    uses that dimension or the caller's documented empty-dimension policy.
    """
    if dimension is not None and (isinstance(dimension, (bool, np.bool_))
                                  or not isinstance(dimension, (int, np.integer)) or dimension not in (2, 3)):
        raise ValueError("position dimension must be 2 or 3")
    if not isinstance(positions, Mapping) or set(positions) != set(nodes):
        raise ValueError("positions must map exactly all graph nodes to coordinates")
    owned, lengths = {}, set()
    try:
        for node in nodes:
            point = positions[node]
            if not isinstance(point, (tuple, list, np.ndarray)) or np.ndim(point) != 1 or len(point) not in (2, 3):
                raise ValueError("position vectors must have length 2 or 3")
            if any(isinstance(value, (bool, np.bool_)) or not isinstance(value, Real) for value in point):
                raise ValueError("position coordinates must be real numeric scalars")
            values = tuple(float(value) for value in point)
            if not all(np.isfinite(value) for value in values):
                raise ValueError("position coordinates must be finite")
            owned[node] = values
            lengths.add(len(values))
        if len(lengths) > 1:
            raise ValueError("positions must use one uniform dimension")
        actual = next(iter(lengths), dimension if dimension is not None else empty_dimension)
        if dimension is not None and actual != dimension:
            raise ValueError("position dimension does not match coordinate vectors")
        points = np.asarray(list(owned.values()), dtype=float).reshape(len(owned), actual)
        xyz = np.column_stack((points, np.zeros(len(owned)))) if actual == 2 else points.copy()
    except (TypeError, ValueError, OverflowError) as error:
        raise ValueError(f"invalid positions: {error}") from error
    return owned, xyz, actual == 3


def validate_geometry(*coordinates):
    """Reject nonfinite generated geometry before Plotly can serialize it as null."""
    if not all(math.isfinite(value) for value in coordinates):
        raise ValueError('rendered geometry must remain finite; reduce coordinate or geometry scale')


def geometry_norm(*coordinates):
    """Scaled Euclidean norm with an explicit representability boundary."""
    result=math.hypot(*coordinates)
    validate_geometry(result)
    return result


def geometry_midpoint(first,second):
    total=first+second
    return total/2 if math.isfinite(total) else first/2+second/2
