"""Small Panel compatibility boundaries shared by controls and accessibility.

Use label where supported and name on the pinned legacy stack. Do not select by
version strings, retry invalid construction or create replacement linked widgets.
"""

import panel as pn
import param


def make_widget(widget_type, label, **params):
    keyword = 'label' if 'label' in widget_type.param else 'name'
    return widget_type(**{keyword: label}, **params)


def set_widget_label(widget, label):
    keyword = 'label' if 'label' in widget.param else 'name'
    setattr(widget, keyword, label)


def get_widget_label(widget):
    return widget.label if 'label' in widget.param else widget.name


_PARAM_FIELD_TAG = 'alg_graphs.param:'


def make_param_pane(obj, *, parameters, widgets=None, **params):
    """Build a viewer-owned form using public metadata and constructor specs.

    All parameters receive metadata so later parameters changes retain field
    identification. Caller dictionaries/lists are copied; labels are not keys.
    """
    specs = dict(widgets or {})
    for field in obj.param:
        definition = specs.get(field)
        spec = dict(definition) if isinstance(definition, dict) else ({'type': definition} if definition is not None else {})
        tags = [tag for tag in spec.get('tags', [])
                if not (isinstance(tag, str) and tag.startswith(_PARAM_FIELD_TAG))]
        spec['tags'] = [*tags, _PARAM_FIELD_TAG + field]
        specs[field] = spec
    return pn.Param(obj, parameters=parameters, widgets=specs, **params)


def displayed_param_widgets(pane):
    """Find existing viewer form controls through public select/tags, never a factory."""
    names = list(pane.parameters if pane.parameters is not None else pane.object.param)
    found = {}
    for widget in pane.select(pn.widgets.Widget):
        for tag in widget.tags:
            if not isinstance(tag, str) or not tag.startswith(_PARAM_FIELD_TAG):
                continue
            field = tag[len(_PARAM_FIELD_TAG):]
            if field not in names:
                continue
            if field in found and found[field] is not widget:
                raise RuntimeError(f'Ambiguous viewer parameter widget: {field}')
            found[field] = widget
    return {field: found[field] for field in names if field in found}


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


_LITERAL_VALIDATION_STATES = {'': '', ' (invalid)': 'invalid', ' (wrong type)': 'wrong_type'}


class SemanticLiteralInput(pn.widgets.LiteralInput):
    """Keep caller labels separate from native parser status decorations.

    Delegate parsing/type conversion to Panel. Only its title decoration boundary
    is owned here, so a caller's '(invalid)' text survives actual error recovery.
    """

    literal_validation = param.String(default='', constant=True, precedence=-1)
    _rename = dict(pn.widgets.LiteralInput._rename, literal_validation=None)

    def __init__(self, **params):
        super().__init__(**params)
        self._literal_label = get_widget_label(self)
        self._expected_literal_title = None
        field = 'label' if 'label' in self.param else 'name'
        self._internal_callbacks.append(self.param.watch(self._label_changed, field))

    def _label_changed(self, event):
        if event.new != self._expected_literal_title:
            self._literal_label = event.new
        self._expected_literal_title = None

    @property
    def literal_label(self):
        return self._literal_label

    def _process_property_change(self, props):
        field = 'label' if 'label' in self.param else 'name'
        previous, state = get_widget_label(self), self._state
        # Panel removes its old state with str.replace. Feed the original title
        # and empty old decoration so it cannot also remove caller label text.
        with param.parameterized.discard_events(self):
            setattr(self, field, self._literal_label)
            self._state = ''
            try:
                params = super()._process_property_change(props)
            except BaseException:
                self._state = state
                raise
            finally:
                setattr(self, field, previous)
        self._expected_literal_title = params[field]
        with param.edit_constant(self):
            self.literal_validation = _LITERAL_VALIDATION_STATES[self._state]
        return params


def literal_input_semantics(widget):
    """Read native LiteralInput status through one explicit compatibility boundary."""
    state = widget._state
    states = _LITERAL_VALIDATION_STATES
    if state not in states:
        raise RuntimeError(f'Unsupported LiteralInput validation state {state!r}')
    if isinstance(widget, SemanticLiteralInput):
        return widget.literal_label, widget.literal_validation
    label = get_widget_label(widget)
    if state and label.endswith(state):
        label = label[:-len(state)]
    return label, states[state]
