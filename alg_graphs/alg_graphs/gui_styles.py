"""Canonical renderer-to-control projection; never resolve data callables here."""
from numbers import Real
from contextlib import contextmanager
import numpy as np
import panel as pn
import param
from .widget_compat import make_widget, get_widget_label
from .color_scales import literal_color_picker

_NUMBERS = {
    'node_size':'_node_size_widget', 'node_opacity':'_node_opacity_widget',
    'node_line_width':'_node_line_width_widget', 'edge_width':'_edge_width_widget',
    'edge_opacity':'_edge_opacity_widget', 'arrow_scale_factor':'_arrow_scale_widget',
    'reciprocal_edge_curve_strength':'_reciprocal_edge_curve_strength_widget',
    'self_loop_scale':'_self_loop_scale_widget',
}
_COLORS = {'node_color':'_node_color_widget', 'edge_color':'_edge_color_widget',
           'node_textfont.color':'_node_textfont_color_widget'}


def install_style_actions(owner):
    owner._color_text_widgets = {}
    for field, attr in _COLORS.items():
        picker = getattr(owner, attr)
        entry = make_widget(pn.widgets.TextInput, get_widget_label(picker) + " hex",
                            value=picker.value, placeholder="#rrggbb", width=140)
        owner._color_text_widgets[field] = entry
    # Keep the original picker/palette row inside the fixed-width sidebar.
    for tab, row, entries in (
        (owner.tab_nodes, owner._node_color_row,
         [owner._color_text_widgets['node_color'], owner._color_text_widgets['node_textfont.color']]),
        (owner.tab_edges, owner._edge_color_row, [owner._color_text_widgets['edge_color']]),
    ):
        index = list(tab).index(row)
        tab[index] = pn.Column(row, pn.Row(*entries, margin=0), margin=0)
    owner._uniform_color_buttons = {}
    for field in _COLORS:
        label = 'text' if field.startswith('node_textfont') else field.split('_')[0]
        button = make_widget(pn.widgets.Button, f'Use uniform {label} color', visible=False)
        owner._uniform_color_buttons[field] = button
    owner.tab_nodes.append(pn.Column(owner._uniform_color_buttons['node_color'],
                                 owner._uniform_color_buttons['node_textfont.color']))
    owner.tab_edges.append(owner._uniform_color_buttons['edge_color'])


@contextmanager
def projecting_widget(owner,widget):
    """Suppress this widget's owned feedback, retaining other semantic events."""
    previous=getattr(owner,'_projecting_widget',None)
    owner._projecting_widget=id(widget)
    try:
        yield
    finally:
        owner._projecting_widget=previous


def _project(owner,widget,**changes):
    with projecting_widget(owner,widget):
        # No restoration context is consumed here. Public batching retains
        # coherent observer events without snapshotting every widget Parameter.
        with param.parameterized.batch_call_watchers(widget):
            for name, value in changes.items():
                setattr(widget, name, value)

def sync_style_controls(owner):
    """Project committed base inputs, not signal-derived presentation overrides.

    Numeric mixed/automatic fields stay editable and replace data only on user
    input. A scalar color picker is read-only for a data source until the user
    explicitly requests a uniform color. Palette/family options remain bounded.
    """
    vis = owner.vis
    font = vis.node_textfont if isinstance(vis.node_textfont, dict) else {}
    previous = owner._suppress_widget_callbacks
    owner._suppress_widget_callbacks = False
    try:
        values = {name:getattr(vis,name) for name in _NUMBERS}
        values['node_textfont.size'] = font.get('size')
        values['arrow_params'] = vis.arrow_spec['arrow_opacity']
        for name, value in values.items():
            if owner.closed:return
            widget = getattr(owner, _NUMBERS.get(name, '_arrow_opacity_widget' if name == 'arrow_params' else '_node_textfont_size_widget'), None)
            if widget is None:continue
            scalar = isinstance(value, Real) and not isinstance(value, (bool, np.bool_))
            placeholder = '' if scalar else ('Automatic' if value is None else 'Multiple values') + ' (enter a uniform value)'
            _project(owner,widget,value=float(value) if scalar else None,placeholder=placeholder)
        for field, attr in _COLORS.items():
            if owner.closed:return
            value = font.get('color') if field.startswith('node_textfont') else getattr(vis,field)
            widget = getattr(owner,attr)
            mode = 'literal' if field.startswith('node_textfont') else getattr(vis,field+'_mode')
            rgb,literal = literal_color_picker(value,mode=mode)
            changes = {'disabled':not literal}
            if rgb is not None:changes['value'] = rgb
            _project(owner,widget,**changes)
            if owner.closed:return
            _project(owner,owner._color_text_widgets[field],**changes)
            if owner.closed:return
            owner._uniform_color_buttons[field].visible = not literal
        for layer in ('node','edge'):
            if owner.closed:return
            widget = getattr(owner, f'_{layer}_cmap_widget')
            value = getattr(vis, f'{layer}_cmap')
            if widget.value != value:
                owner._set_palette_value_silent(widget,value)
        family = font.get('family')
        if owner.closed:return
        widget = owner._node_textfont_family_select_widget
        if isinstance(family,str):
            options = {name:name for name in owner._node_textfont_family_options}
            options[family] = family
            _project(owner,widget,options=options,value=family)
        else:
            options = {name:name for name in owner._node_textfont_family_options}
            options['Automatic' if family is None else 'Multiple values'] = None
            _project(owner,widget,options=options,value=None)
        for field, attr in {'show_nodes':'_node_show_widget', 'show_node_labels':'_node_show_labels_widget',
                            'show_edges':'_edge_show_widget', 'show_arrows':'_edge_show_arrows_widget'}.items():
            if owner.closed:return
            _project(owner,getattr(owner,attr),value=getattr(vis,field))
        if not owner.closed:
            _project(owner,owner._node_symbol_widget,value=owner._sanitize_node_symbol(vis.node_symbol))
            owner._set_select_value_silent(owner._node_textposition_widget,vis.node_textposition)
    finally:
        owner._suppress_widget_callbacks = previous or owner.closed
