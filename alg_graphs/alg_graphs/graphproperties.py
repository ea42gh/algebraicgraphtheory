import networkx as nx
import random
import math
from numbers import Integral, Real
import numpy as np
from collections.abc import Sequence

def compute_node_centrality(G, centrality_type="betweenness", normalized=True):
    """
    Computes centrality measures for nodes.

    Args:
        G (nx.Graph): The input graph.
        centrality_type (str): Type of centrality ("betweenness", "degree", "closeness", "eigenvector").
        normalized (bool): Whether to normalize centrality values (where applicable).

    Returns:
        dict: Dictionary mapping nodes to centrality values.

    Raises:
        ValueError: If an unsupported centrality type is provided.
        RuntimeError: If the centrality calculation fails.
    """
    try:
        if centrality_type == "betweenness":
            return nx.betweenness_centrality(G, normalized=normalized)
        elif centrality_type == "degree":
            return dict(G.degree())
        elif centrality_type == "closeness":
            if not nx.is_connected(G):
                raise RuntimeError("Closeness centrality is undefined for disconnected graphs.")
            return nx.closeness_centrality(G, wf_improved=normalized)  # Improved closeness calculation
        elif centrality_type == "eigenvector":
            return nx.eigenvector_centrality(G, max_iter=1000, tol=1e-6)  # More efficient than NumPy version
        else:
            raise ValueError(f"Unsupported centrality type: {centrality_type}")
    except nx.NetworkXException as e:
        raise RuntimeError(f"Error computing {centrality_type} centrality: {e}")

def _finite_path_cost(value):
    if isinstance(value, np.generic):
        value = float(value) if isinstance(value, np.floating) else value.item()
    if not isinstance(value, Real) or not 0 <= value < math.inf:
        raise ValueError("Edge costs must be finite nonnegative real values; NumPy floats must fit float64")
    return int(value) if isinstance(value, Integral) else value


def _edge_cost_function(graph, weight):
    """Normalize costs only when visited; None hides callable-weight edges."""
    if callable(weight):
        def cost(source, target, data):
            value = weight(source, target, data)
            return None if value is None else _finite_path_cost(value)
    elif graph.is_multigraph():
        def cost(source, target, data):
            return min(_finite_path_cost(attrs.get(weight, 1)) for attrs in data.values())
    else:
        def cost(source, target, data):
            return _finite_path_cost(data.get(weight, 1))
    return cost


def _diameter_cost_snapshot(graph, weight):
    """Validate once, retaining only this query's normalized adjacency costs."""
    cost = _edge_cost_function(graph, weight)
    return {source: {target: cost(source, target, data) for target, data in neighbors.items()}
            for source, neighbors in graph.adjacency()}


def compute_graph_diameter(G, approximate=False, weight=None):
    """
    Computes the diameter of a graph.

    Args:
        G (nx.Graph): The input graph.
        approximate (bool): Use an unweighted approximation. Weighted approximation
            is unsupported and raises ValueError rather than ignoring weights.
        weight (str, optional): Edge attribute to use as weight. Defaults to None (unweighted).

    Returns:
        int or float: The graph diameter.

    Raises:
        ValueError: If the graph is empty or weighted approximation is requested.

    Directed graphs are treated as undirected. Disconnected exact results are the
    maximum component diameter. Weighted distances use Dijkstra and require
    finite nonnegative real costs; absent attributes default to one. Boolean
    costs are zero/one; NumPy integers normalize to exact Python integers and
    NumPy floats must be representable as finite float64. Named None values are
    invalid; NetworkX callable weights may return None to hide an edge. Costs are
    snapshotted once per oriented adjacency without modifying the caller graph.
    Floating distances that overflow are rejected rather than returned as infinity.
    """
    if approximate and weight is not None:
        raise ValueError("Weighted approximate diameter is unsupported; use approximate=False")
    num_nodes = G.number_of_nodes()

    if num_nodes == 0:
        raise ValueError("Graph is empty, diameter is undefined.")
    # Convert directed graphs to undirected only if necessary
    if G.is_directed():
        G = G.to_undirected(as_view=True)  # Avoids unnecessary memory duplication

    if weight is not None:
        costs = _diameter_cost_snapshot(G, weight)
        if num_nodes == 1 or G.number_of_edges() == 0:
            return 0
        diameter = 0
        # Stream distance rows; retain O(V+E) costs, never a dense distance matrix.
        for _, lengths in nx.all_pairs_dijkstra_path_length(
                G, weight=lambda source, target, data: costs[source][target]):
            farthest = max(lengths.values())
            if not 0 <= farthest < math.inf:
                raise ValueError("Weighted distances must remain finite; reduce the cost scale")
            diameter = max(diameter, farthest)
        return diameter

    if num_nodes == 1 or G.number_of_edges() == 0:
        return 0
    if approximate:
        return nx.approximation.diameter(G)
    return max(nx.diameter(G.subgraph(component))
               for component in nx.connected_components(G))


def compute_shortest_paths(G, source, weight=None, reverse=False):
    """
    Computes shortest paths from a given source node.

    Args:
        G (nx.Graph): The input graph.
        source (node): The source node.
        weight (str, optional): Edge attribute to use as weight (for weighted graphs). Defaults to None (unweighted).
        reverse (bool): If True, computes shortest paths in the reverse direction (for directed graphs).

    Returns:
        dict: Reachable target nodes and their shortest distances, including the
            source at zero. Unreachable nodes are omitted for every graph density,
            direction and weight mode. Weighted searches follow NetworkX Dijkstra
            semantics. Examined named costs must be finite nonnegative reals;
            missing costs default to one and named None is rejected. NumPy
            integers accumulate as exact Python integers; NumPy floats must fit
            float64. Callable None hides an edge. Nonfinite/unrepresentable
            accumulated distances raise ValueError. Unreachable regions are not
            pre-scanned and caller attributes are never rewritten.

    Raises:
        ValueError: If the source node is not in the graph.
    """
    if source not in G:
        raise ValueError(f"Source node {source} is not in the graph.")

    effective = G.reverse(copy=False) if G.is_directed() and reverse else G
    if weight is None:
        return nx.single_source_shortest_path_length(effective, source)
    message = "Weighted distances must remain finite; reduce the cost scale"
    try:
        distances = nx.single_source_dijkstra_path_length(
            effective, source, weight=_edge_cost_function(effective, weight))
    except (OverflowError, FloatingPointError) as error:
        raise ValueError(message) from error
    if any(not 0 <= distance < math.inf for distance in distances.values()):
        raise ValueError(message)
    return distances


def remove_isolated_nodes(G, inplace=False, condition=None):
    """
    Removes isolated nodes (nodes without edges) or nodes that match a custom condition.

    Args:
        G (nx.Graph): The input graph.
        inplace (bool): If True, modifies the input graph directly instead of creating a copy.
        condition (callable, optional): A function that takes (node, degree) and returns True if the node should be removed.

    Returns:
        nx.Graph: A graph without isolated nodes or nodes matching the condition.
    """
    if condition is None:
        condition = lambda node, degree: degree == 0  # Default to removing isolated nodes

    # Find nodes to remove using efficient set update
    to_remove = set()
    to_remove.update(node for node, degree in G.degree() if condition(node, degree))

    # Return early if no nodes need removal
    if not to_remove:
        return G

    # Modify in-place if required
    if inplace:
        G.remove_nodes_from(to_remove)
        return G

    # Otherwise, return a new modified copy
    new_G = G.copy()
    new_G.remove_nodes_from(to_remove)
    return new_G

def convert_to_unweighted_graph(G, preserve_direction=False, preserve_attrs=False, edge_filter=None):
    """
    Converts a weighted graph into an unweighted graph while preserving node attributes.

    Args:
        G (nx.Graph): The input graph (can be directed, undirected, or a MultiGraph).
        preserve_direction (bool): If True, keeps the graph directed if G is directed.
        preserve_attrs (bool): If True, preserves all edge attributes except weight.
        edge_filter (callable, optional): Function that filters edge attributes,
                                          taking a dictionary and returning a modified dictionary.

    Returns:
        nx.Graph or nx.DiGraph: A new unweighted graph, or the original graph if no modifications are needed.
    """
    # Determine graph type
    GraphType = nx.DiGraph if preserve_direction and G.is_directed() else nx.Graph

    # If G has no edges, return as-is
    if G.number_of_edges() == 0:
        return G

    # Check if G contains weights
    has_weights = any("weight" in data for _, _, data in G.edges(data=True))

    # If G is already unweighted and no modifications are required, return it as-is
    if not has_weights and not preserve_attrs and edge_filter is None and (
        (preserve_direction and G.is_directed()) or (not preserve_direction and not G.is_directed())
    ):
        return G  # Return the original object instead of creating a new one

    # Set default edge filtering function
    if edge_filter is None:
        if preserve_attrs:
            edge_filter = lambda attrs: {k: v for k, v in attrs.items() if k != "weight"}
        else:
            edge_filter = lambda attrs: {}

    # Create a new unweighted graph
    unweighted_G = GraphType()
    unweighted_G.add_nodes_from(G.nodes(data=True))

    # Copy edges with attribute processing in one loop
    if G.is_multigraph():
        for u, v, key, data in G.edges(keys=True, data=True):
            attrs = edge_filter(data) or {}  # Ensure attrs is always a dictionary
            unweighted_G.add_edge(u, v, **attrs)
    else:
        for u, v, data in G.edges(data=True):
            attrs = edge_filter(data) or {}  # Ensure attrs is always a dictionary
            unweighted_G.add_edge(u, v, **attrs)

    return unweighted_G

def assign_random_edge_weights(G, weight_range=(1, 10), inplace=False):
    """
    Assigns random weights to all edges in the graph.

    Args:
        G (nx.Graph): The input graph (can be directed, undirected, or a MultiGraph).
        weight_range (tuple or list): A sequence (min_weight, max_weight) defining the range of weights.
        inplace (bool): If True, modifies the input graph instead of creating a copy.

    Returns:
        nx.Graph: The graph with random edge weights assigned.

    Raises:
        ValueError: If weight_range is not a valid sequence of two numbers or min_weight >= max_weight.
    """
    # Validate weight_range
    if (
        not isinstance(weight_range, Sequence) or
        len(weight_range) != 2 or
        not all(isinstance(x, (int, float)) for x in weight_range)
    ):
        raise ValueError("weight_range must be a sequence (min_weight, max_weight) of two numbers.")

    min_weight, max_weight = weight_range
    if min_weight >= max_weight:
        raise ValueError(f"Invalid weight_range: {weight_range}. min_weight must be less than max_weight.")

    # Return early if the graph has no edges
    if G.number_of_edges() == 0:
        return G

    # Create a copy only if inplace=False
    if not inplace:
        G = G.copy()

    # Assign random weights efficiently
    if G.is_multigraph():
        for u, v, key in G.edges(keys=True):
            G[u][v][key]['weight'] = random.uniform(min_weight, max_weight)
    else:
        for u, v in G.edges():
            G[u][v]['weight'] = random.uniform(min_weight, max_weight)

    return G

def assign_node_community_labels(G, num_communities=5, community_labels=None, inplace=False):
    """
    Assigns random community labels to each node in the graph.

    Args:
        G (nx.Graph): The input graph.
        num_communities (int): The number of distinct community labels (ignored if `community_labels` is provided).
        community_labels (list, optional): A list of custom labels to assign randomly.
        inplace (bool): If True, modifies the input graph instead of creating a copy.

    Returns:
        nx.Graph: The graph with community labels assigned to nodes.

    Raises:
        ValueError: If `num_communities` is not a positive integer or `community_labels` is invalid.
    """
    # Validate input
    if community_labels is not None:
        if not isinstance(community_labels, list) or len(community_labels) == 0:
            raise ValueError("community_labels must be a non-empty list.")
        labels = community_labels
    else:
        if not isinstance(num_communities, int) or num_communities < 1:
            raise ValueError("num_communities must be a positive integer.")
        labels = list(range(1, num_communities + 1))

    # Return early if the graph has no nodes
    if not G.nodes:
        return G

    # Create a copy only if inplace=False
    if not inplace:
        G = G.copy()

    # Assign random community labels efficiently
    random_labels = random.choices(labels, k=len(G))
    for node, label in zip(G.nodes(), random_labels):
        G.nodes[node]['community'] = label

    return G
