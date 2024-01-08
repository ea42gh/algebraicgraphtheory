import holoviews as hv; hv.extension('bokeh', 'matplotlib', logo=False)
import panel as pn;     pn.extension('katex', 'mathjax')
import hvplot.networkx as hvnx

import matplotlib.pyplot as plt
from matplotlib.figure import Figure   # <- necessary to use panel!

#import graphblas as gb
#from graphblas import Matrix, Vector, Scalar
#from graphblas import unary, binary, monoid, semiring

import networkx as nx
import numpy as np
import scipy as sp

from IPython.display import HTML as html_print
from IPython.display import Markdown, display
# -----------------------------------------------------------------------------------------------
def stem_plot(data, curve=True, marker=True):
    x = list( range(1,len(data)+1))
    y = np.zeros( len(data ))
    e = data
    vlines = [ np.array( [[x[i], y[i]], [x[i], e[i]]]) for i in range(len(x)) ]

    hs = hv.Path( vlines, ["vertex","value"] ).opts( show_legend=True, muted_alpha=0.)

    if marker: hs = hs * hv.Scatter((x,e)).opts(size=4)
    if curve:  hs = hs * hv.Curve((x,y)).opts(line_width=0.8)
    return hs
# -----------------------------------------------------------------------------------------------
def make_colorbar(cmap, clim, orientation = 'horizontal', position = 'top', colorbar_opts = {}, **kwargs):
    ## create an invisible hv.Heatmap plot just to use its colorbar
    hm = hv.HeatMap([(0, 0, clim[0]), (0, 1, clim[1])])
    kwargs.update(dict(colorbar=True, 
                   colorbar_opts=colorbar_opts, 
                   clim=clim,
                   alpha=0,
                   show_frame=False,
                   frame_height=0,
                   colorbar_position=position, 
                   toolbar="disable",
                   margin=(-10,0),
                   cmap=cmap,))

    return hm.opts(**kwargs)
# -----------------------------------------------------------------------------------------------
def pr( txt, color='blue',sz=20,ht=25):  display(Markdown(f'<strong style="font_size:{sz}px;height:{ht}px;color:{color};">{txt}</strong>'))
# -----------------------------------------------------------------------------------------------
def raster(a): return hv.Raster(np.array(a)).opts(cmap="Greys",xaxis=None,yaxis=None)
# -----------------------------------------------------------------------------------------------
def nxgraph_from_adjacencymatrix( adjacency_matrix, graph_type=nx.Graph ):
    am         = np.array(adjacency_matrix)
    rows, cols = np.where(am == 1)
    edges      = zip([i+1 for i in rows.tolist()], [j+1 for j in cols.tolist()])
    gr         = graph_type()
    gr.add_edges_from(edges)
    return gr
# -----------------------------------------------------------------------------------------------
def draw_nxgraph(G, layout=None, figsize=(4,3), options=None):
    if options is None:
        options = {
            'node_color': 'lightgreen',
            'node_size': 200,
            'width': 1,
            'font_weight': 'bold',
        }
    fig  = Figure(figsize=figsize)
    ax   = fig.subplots()
    pos  = None if layout is None else layout(G)
    nx.draw(G, pos=pos, with_labels=True, **options, ax=ax)
    return fig
# -----------------------------------------------------------------------------------------------
#def orig_draw_nxmultigraph(G, layout=nx.random_layout, figsize=(4,3), arrows='->', e_lbl=None, node_options=None, label_options=None ):
#    pos   = layout(G)
#    names = {name: name for name in G.nodes}
#
#    if node_options is None:
#        node_options = {
#            'node_color': 'lightgreen',
#            'node_size': 200,
#        }
#    if label_options is None:
#        label_options = { #font_size=12,font_color='w'
#            #'font_weight': 'bold',
#            'font_color':  'b',
#        }
#    fig  = Figure(figsize=figsize)
#    ax   = fig.subplots()
#
#    nx.draw_networkx_nodes( G, pos, **node_options, ax=ax) #node_color = 'b', node_size = 250, alpha = 1)
#    nx.draw_networkx_labels(G, pos, names, **label_options, ax=ax )
#
#    if e_lbl is not None:
#        edge_labels = dict([((n1, n2), d[e_lbl])
#                    for n1, n2, d in G.edges(data=True)])
#        nx.draw_networkx_edge_labels(G, pos, edge_labels=edge_labels,
#                                     label_pos=0.5, **label_options, ax=ax )
#
#    for e in G.edges:
#        l = 0 if len(e)==2 else e[2]
#        ax.annotate("",
#                    xy         = pos[e[1]], xycoords='data',
#                    xytext     = pos[e[0]], textcoords='data',
#                    arrowprops = dict(arrowstyle=arrows, color="0",
#                                    shrinkA=10, shrinkB=10,
#                                    patchA=None, patchB=None,
#                                    connectionstyle=f"arc3,rad={str(0.3*l)}",
#                                    ),
#                    )
#    ax.axis("off")
#
#    return fig
# -----------------------------------------------------------------------------------------------
def draw_nxmultigraph(G, layout=nx.random_layout, figsize=(4,3), arrows='->', e_lbl=None, node_options=None, label_options=None ):
    pos   = layout(G)
    names = {name: name for name in G.nodes}

    if node_options is None:
        node_options = {
            'node_color': 'lightgreen',
            'node_size': 200,
        }
    if label_options is None:
        label_options = { #font_size=12,font_color='w'
            #'font_weight': 'bold',
            'font_color':  'b',
        }
    fig  = Figure(figsize=figsize)
    ax   = fig.subplots()

    nx.draw_networkx_nodes( G, pos, **node_options, ax=ax) #node_color = 'b', node_size = 250, alpha = 1)
    nx.draw_networkx_labels(G, pos, names, **label_options, ax=ax )

    # draw loops, if any
    loops = [e for e in G.edges if e[0]==e[1]]
    if len(loops) > 0:
        loop_vertices = {e[0] for e in loops}
        G_loops = nx.MultiGraph()
        G_loops.add_edges_from(loops)
        if arrows is None or arrows=='-':
            nx.draw_networkx_edges( G_loops, pos={k: pos[k] for k in loop_vertices}, ax=ax)
        else:
            nx.draw_networkx_edges( G_loops, pos={k: pos[k] for k in loop_vertices}, arrows=(arrows!='-'), arrowstyle=arrows, ax=ax)

    if e_lbl is not None:
        edge_labels = dict([((n1, n2), d[e_lbl])
                    for n1, n2, d in G.edges(data=True)])
        nx.draw_networkx_edge_labels(G, pos, edge_labels=edge_labels,
                                     label_pos=0.5, **label_options, ax=ax )

    for e in G.edges:
        l = 0 if len(e)==2 else e[2]
        ax.annotate("",
                    xy         = pos[e[1]], xycoords='data',
                    xytext     = pos[e[0]], textcoords='data',
                    arrowprops = dict(arrowstyle=arrows, color="0",
                                    shrinkA=10, shrinkB=10,
                                    patchA=None, patchB=None,
                                    connectionstyle=f"arc3,rad={str(0.3*l)}",
                                    ),
                    )
    ax.axis("off")

    return fig
# -----------------------------------------------------------------------------------------------
def format_matrix(matrix, environment="pmatrix", formatter=str):
    """Format a matrix using LaTeX syntax"""

    if not isinstance(matrix, np.ndarray):
        try:
            matrix = np.array(matrix)
        except Exception:
            raise TypeError("Could not convert to Numpy array")

    if len(shape := matrix.shape) == 1:
        matrix = matrix.reshape(1, shape[0])
    elif len(shape) > 2:
        raise ValueError("Array must be 2 dimensional")

    body_lines = [" & ".join(map(formatter, row)) for row in matrix]

    body = "\\\\\n".join(body_lines)
    if environment=='array':
        txt = r'\left(\begin{array}{'+ str(matrix.shape[1]*'r')+'}'+body+r'\end{array}\right)'
    else:
        txt = f"""\\begin{{{environment}}}
{body}
\\end{{{environment}}}"""
    return txt
