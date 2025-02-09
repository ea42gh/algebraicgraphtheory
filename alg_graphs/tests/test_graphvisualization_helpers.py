import pytest
from alg_graphs.graphvisualization_helpers import normalize_values
import math

def test_normalize_values():
    """Tests the normalize_values function with and without equalizers."""
    
    test_cases = [
        # Linear normalization
        ({"A": 1, "B": 2, "C": 3}, 0, 10, None, {"A": 0, "B": 5, "C": 10}),
        
        # Log normalization
        ({"A": 1, "B": 10, "C": 100}, 1, 5, math.log1p, None),
        
        # Single unique value
        ({"A": 3, "B": 3, "C": 3}, 10, 20, None, {"A": 15, "B": 15, "C": 15})
    ]
    
    for i, (value_dict, min_val, max_val, equalizer, expected) in enumerate(test_cases):
        result = normalize_values(value_dict, min_val, max_val, equalizer=equalizer)
        
        if expected is None:
            assert all(min_val <= v <= max_val for v in result.values()), f"Test {i+1} failed."
        else:
            assert result == expected, f"Test {i+1} failed: Expected {expected}, got {result}."
    
    print("✅ test_normalize_values: PASSED")

