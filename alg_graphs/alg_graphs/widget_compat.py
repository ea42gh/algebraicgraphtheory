"""Small Panel compatibility boundaries shared by controls and accessibility.

Use label where supported and name on the pinned legacy stack. Do not select by
version strings, retry invalid construction or create replacement linked widgets.
"""

import panel as pn


def make_widget(widget_type, label, **params):
    keyword = 'label' if 'label' in widget_type.param else 'name'
    return widget_type(**{keyword: label}, **params)


def set_widget_label(widget, label):
    keyword = 'label' if 'label' in widget.param else 'name'
    setattr(widget, keyword, label)


def get_widget_label(widget):
    return getattr(widget, 'label', '') or widget.name


def displayed_param_widgets(pane):
    """Return existing displayed links through one localized private Panel boundary."""
    names = pane.parameters if pane.parameters is not None else pane.object.param
    return {name: pane._widgets[name] for name in names if name in pane._widgets}


class StyleFloatInput(pn.widgets.FloatInput):
    """Preserve Bokeh Spinner's null value for mixed/automatic style inputs.

    Panel converts None to NaN, which the formatted Spinner displays as 'NaN'.
    Bokeh's supported null value displays the placeholder without a DOM patch.
    """

    def _process_param_change(self, params):
        empty = {key for key in ('value', 'value_throttled') if key in params and params[key] is None}
        properties = super()._process_param_change(dict(params))
        properties.update({key: None for key in empty if key in properties})
        return properties
