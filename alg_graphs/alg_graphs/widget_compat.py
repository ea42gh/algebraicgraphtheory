"""Small Panel compatibility boundaries shared by controls and accessibility.

Use label where supported and name on the pinned legacy stack. Do not select by
version strings, retry invalid construction or create replacement linked widgets.
"""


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
