def compute_node_centrality(G, centrality_type="betweenness"):
    """
    Computes centrality measures for nodes.

    Args:
        G (nx.Graph): The input graph.
        centrality_type (str): Type of centrality ("betweenness", "degree", "closeness", "eigenvector").

    Returns:
        dict: Dictionary mapping nodes to centrality values.
    """
    if centrality_type == "betweenness":
        return nx.betweenness_centrality(G)
    elif centrality_type == "degree":
        return dict(G.degree())
    elif centrality_type == "closeness":
        return nx.closeness_centrality(G)
    elif centrality_type == "eigenvector":
        return nx.eigenvector_centrality_numpy(G)
    else:
        raise ValueError(f"Unsupported centrality type: {centrality_type}")

def compute_graph_diameter(G):
    """
    Computes the diameter of a graph.

    Args:
        G (nx.Graph): The input graph.

    Returns:
        int or float: The graph diameter.
    """
    if nx.is_connected(G):
        return nx.diameter(G)
    else:
        return max(nx.diameter(G.subgraph(c)) for c in nx.connected_components(G))

def compute_shortest_paths(G, source):
    """
    Computes shortest paths from a given source node.

    Args:
        G (nx.Graph): The input graph.
        source (node): The source node.

    Returns:
        dict: Dictionary mapping target nodes to shortest path distances.
    """
    return nx.single_source_shortest_path_length(G, source)

def remove_isolated_nodes(G):
    """
    Removes isolated nodes (nodes without edges).

    Args:
        G (nx.Graph): The input graph.

    Returns:
        nx.Graph: A new graph without isolated nodes.
    """
    G = G.copy()
    G.remove_nodes_from(list(nx.isolates(G)))
    return G

def convert_to_unweighted_graph(G):
    """
    Converts a weighted graph into an unweighted graph.

    Args:
        G (nx.Graph): The input graph.

    Returns:
        nx.Graph: A new unweighted graph.
    """
    unweighted_G = nx.Graph()
    unweighted_G.add_edges_from(G.edges())
    return unweighted_G

def assign_random_edge_weights(G, weight_range=(1, 10)):
    """
    Assigns random edge weights.

    Args:
        G (nx.Graph): The input graph.
        weight_range (tuple): Minimum and maximum weights.

    Returns:
        dict: Dictionary mapping edges to weights.
    """
    return {edge: random.uniform(*weight_range) for edge in G.edges()}

def assign_node_community_labels(G):
    """
    Assigns nodes to communities using modularity clustering.

    Args:
        G (nx.Graph): The input graph.

    Returns:
        dict: Dictionary mapping nodes to community labels.
    """
    communities = list(nx_comm.greedy_modularity_communities(G))
    return {node: i for i, comm in enumerate(communities) for node in comm}

