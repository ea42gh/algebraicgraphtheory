"""Validate GUI signal domains and align samples to explicit graph entity order."""

from collections.abc import Mapping
from numbers import Real

import numpy as np


def reject_masked_samples(samples):
    """Reject missing samples before NumPy can expose their underlying storage."""
    if isinstance(samples, np.ma.MaskedArray):
        if np.ma.is_masked(samples):
            raise ValueError("Signal values must not contain masked samples")
    elif not isinstance(samples, np.ndarray):
        if any(isinstance(value, np.ma.MaskedArray) and np.ma.is_masked(value)
               for value in samples):
            raise ValueError("Signal values must not contain masked samples")


def resolve_signal_payload(graph, signal, target="auto"):
    """Return (domain, ordered entities, finite samples), or None for cleared data.

    Auto accepts a complete node mapping first, then a complete edge mapping.
    Edge aliases are canonicalized only for undirected graphs. Supplying both
    orientations of one undirected edge is rejected, even when values agree.
    """
    if target not in {"auto", "node", "edge"}:
        raise ValueError("signal domain must be auto, node or edge")
    if signal is None:
        return None
    if not isinstance(signal, Mapping):
        raise ValueError("signal requires a mapping of graph entities to real samples")
    nodes = list(graph.nodes()) if target != "edge" else None
    if target == "node" or (target == "auto" and set(signal) == set(nodes)):
        prefix, entities, aligned = "node", nodes, signal
        if set(signal) != set(nodes):
            raise ValueError("node signal requires exactly one value per graph node")
    else:
        prefix, entities = "edge", list(graph.edges())
        aliases = {edge: edge for edge in entities}
        if not graph.is_directed():
            aliases.update({(v, u): (u, v) for u, v in entities})
        aligned = {}
        for key, value in signal.items():
            if key not in aliases:
                raise ValueError("signal keys must identify all graph nodes or all graph edges in the selected domain")
            edge = aliases[key]
            if edge in aligned:
                raise ValueError("edge signal has duplicate orientations for an undirected edge")
            aligned[edge] = value
        if len(aligned) != len(entities):
            raise ValueError("edge signal requires exactly one value per graph edge")
    try:
        samples = [aligned[entity] for entity in entities]
        if any(isinstance(sample, (bool, np.bool_)) or not isinstance(sample, Real) for sample in samples):
            raise ValueError("expected real numeric scalars")
        values = np.asarray(samples, dtype=float)
        if not np.isfinite(values).all():
            raise ValueError("samples must remain finite as floats")
    except (TypeError, ValueError, OverflowError) as error:
        raise ValueError(f"{prefix} signal requires one finite real scalar per {prefix}") from error
    return prefix, entities, values
