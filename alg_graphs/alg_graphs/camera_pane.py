"""Localize the Plotly scene-camera compatibility boundary for renderer panes."""

from copy import deepcopy
from importlib.resources import files

from bokeh.model import Model
from bokeh.models import Column
import panel as pn
import param


_CAMERA_LAYOUT = files(__package__).joinpath("camera_pane.js").read_text(encoding="utf-8")


class CameraInitializer(pn.reactive.ReactiveHTML):
    target = param.ClassSelector(class_=Model)
    _template = '<div id="camera_init"></div>'
    _scripts = {"after_layout": """
const plot = data.target;
const plot_view = view.parent?._child_views?.get(plot);
const initial_camera = JSON.stringify(plot.layout.scene?.camera ?? null);
const initial_revision = plot.layout.scene?.uirevision ?? plot.layout.uirevision ?? null;
""" + _CAMERA_LAYOUT}


class CameraPreservingPlotly(pn.pane.Plotly):
    """Keep frontend camera edits when publishing a style-only scene update.

    A zero-size lifecycle component initializes the view-owned adapter before
    interaction, including in notebook embeds without DocumentReady events.
    No polling, global camera store or Python relayout delivery is required.
    """

    @classmethod
    def _plotly_json_wrapper(cls, figure):
        payload = super()._plotly_json_wrapper(figure)
        # Panel's shallow layout copy aliases nested scene dictionaries. Keep the
        # published snapshot independent so explicit camera/range edits compare.
        payload["layout"] = deepcopy(payload["layout"])
        return payload

    def __init__(self, object=None, **params):
        self._camera_initializers = {}
        super().__init__(object, **params)

    def _get_model(self, doc, root=None, parent=None, comm=None):
        wrapper = Column(spacing=0, margin=0, sizing_mode=self.sizing_mode)
        root = root or wrapper
        model = super()._get_model(doc, root, wrapper, comm)
        initializer = CameraInitializer(target=model, height=0, width=0, margin=0)
        bootstrap = initializer._get_model(doc, root, wrapper, comm)
        wrapper.children = [model, bootstrap]
        self._camera_initializers[root.ref["id"]] = initializer
        return wrapper

    def _send_relayout_msg(self, relayout_data, source_view_id=None):
        if self.link_figure:
            return super()._send_relayout_msg(relayout_data, source_view_id)
        for ref, (model, _) in self._models.copy().items():
            self._apply_update([], {"relayout": dict(relayout_data)}, model, ref)

    def _cleanup(self, root=None):
        keys = list(self._camera_initializers) if root is None else [root.ref["id"]]
        for key in keys:
            initializer = self._camera_initializers.pop(key, None)
            if initializer is not None:
                initializer._cleanup(root)
        super()._cleanup(root)
