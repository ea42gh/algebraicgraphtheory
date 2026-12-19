"""Localize the Plotly scene-camera compatibility boundary for renderer panes."""

from copy import deepcopy
from importlib.resources import files

from bokeh.model import Model
from bokeh.models import Column
import numpy as np
import panel as pn
import param


from .lifecycle import CleanupErrors, _Mounts, _dispose_initializer, _reactive_data, _RootAcquisitionMixin


_VIEWPORT_LAYOUT = files(__package__).joinpath("viewport.js").read_text(encoding="utf-8")


_CAMERA_LAYOUT = files(__package__).joinpath("camera_pane.js").read_text(encoding="utf-8")


def _copy_json_containers(value):
    """Detach mutable wire containers while preserving NumPy buffer identity."""
    if isinstance(value, dict):
        return {key: _copy_json_containers(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_copy_json_containers(item) for item in value]
    return value


class CameraInitializer(pn.reactive.ReactiveHTML):
    target = param.ClassSelector(class_=Model)
    disposed = param.Boolean(default=False)
    relayout_request = param.Dict(default=None, allow_None=True)
    camera_revision_only = param.Boolean(default=False)
    camera_sequence = param.Integer(default=0, bounds=(0, None))
    _template = '<div id="camera_init"></div>'
    _scripts = {"render": _VIEWPORT_LAYOUT, "relayout_request": _VIEWPORT_LAYOUT, "after_layout": """
const plot = data.target;
const sequence_state = data;
if (!plot) return;
const dispose_camera = data.disposed;
const revision_camera = data.camera_revision_only;
const plot_view = view.parent?._child_views?.get(plot);
const initial_camera = JSON.stringify(plot.layout.scene?.camera ?? null);
const initial_revision = plot.layout.scene?.uirevision ?? plot.layout.uirevision ?? null;
""" + _CAMERA_LAYOUT + _VIEWPORT_LAYOUT, "disposed": """
const plot = data.target;
const sequence_state = data;
if (!plot) return;
const plot_view = view.parent?._child_views?.get(plot);
const dispose_camera = data.disposed;
const revision_camera = data.camera_revision_only;
const initial_camera = "null";
const initial_revision = null;
""" + _CAMERA_LAYOUT + _VIEWPORT_LAYOUT}


class CameraPreservingPlotly(_RootAcquisitionMixin, pn.pane.Plotly):
    """Keep frontend camera edits when publishing a style-only scene update.

    A zero-size lifecycle component initializes the view-owned adapter before
    interaction, including in notebook embeds without DocumentReady events.
    No permanent polling, global camera store or Python relayout delivery is required.
    """

    camera_revision_only = param.Boolean(default=False)
    _rename = {**pn.pane.Plotly._rename, "camera_revision_only": None}

    @classmethod
    def _plotly_json_wrapper(cls, figure):
        payload = super()._plotly_json_wrapper(figure)
        # Panel extracts arrays by popping nested trace keys. Detach containers
        # without copying the numeric buffers or mutating the committed figure.
        payload["data"] = _copy_json_containers(payload["data"])
        # Nested layout dictionaries must also be independent for camera edits.
        payload["layout"] = deepcopy(payload["layout"])
        return payload

    def _update_data_sources(self, cds, trace):
        """Keep equal float buffers, including line gaps, out of Bokeh patches.

        Panel's elementwise comparison treats NaN separators as edits. Preserve
        its trace-array extraction/removal contract, but compare matching wire
        dtypes and shapes with equal-NaN semantics for real floating arrays.
        """
        arrays = {}
        self._get_sources_for_trace(trace, arrays)
        changed = False
        for key, (new,) in arrays.items():
            try:
                old = cds.data[key][0]
                equal = (type(old) is type(new) and old.dtype == new.dtype
                         and np.array_equal(old, new, equal_nan=new.dtype.kind == "f"))
            except (KeyError, IndexError, AttributeError, TypeError, ValueError):
                equal = False
            if not equal:
                cds.data[key] = [new]
                changed = True
        for key in list(cds.data):
            if key not in arrays:
                del cds.data[key]
                changed = True
        return changed

    def __init__(self, object=None, **params):
        self._camera_initializers = {}
        self._camera_wrappers = {}
        self._plot_models = {}
        self._disposed = False
        self._relayout_sequence = 0
        self._figure_links = []
        self._mounts = _Mounts()
        super().__init__(object, **params)

    def _require_live(self):
        if self._disposed or self._mounts.disposing:
            raise RuntimeError("Plot pane closed during construction")
        owner = self._mounts.owner()
        if owner is not None:
            owner._require_open()

    def _link_props(self, model, properties, doc, root, comm=None):
        attempt = self._pending_model_acquisition(root)
        if attempt is not None:
            # PaneBase has just cached the inner model. Stage the stable public
            # wrapper before linking can invoke caller observers/cache reuse.
            attempt["plot_model"] = model
            self._plot_models[root.id] = (model, attempt["model"])
            self._models[root.id] = (attempt["model"], attempt["parent"])
        return super()._link_props(model, properties, doc, root, comm)

    def _get_model(self, doc, root=None, parent=None, comm=None):
        token = object()
        acquisition = self._claim_root_acquisition(token)
        self._require_model_root_available(root)
        wrapper = Column(spacing=0, margin=0, sizing_mode=self.sizing_mode)
        root = root or wrapper
        attempt = dict(root=root, parent=parent, released=False, model=wrapper, plot_model=None, initializer=None)
        self._mounts.pending[token] = attempt
        try:
            model = super()._get_model(doc, root, wrapper, comm)
            attempt["plot_model"] = model
            self._require_model_acquisition_live(attempt)
            initializer = CameraInitializer(target=model, camera_revision_only=self.camera_revision_only, relayout_request=attempt.get("relayout_request"), height=0, width=0, margin=0)
            attempt["initializer"] = initializer
            bootstrap = initializer._get_model(doc, root, wrapper, comm)
            self._require_model_acquisition_live(attempt)
            wrapper.children = [model, bootstrap]
            self._camera_initializers[root.id] = initializer
            self._camera_wrappers[root.id] = wrapper
            self._plot_models[root.id] = (model, wrapper)
            # Parent reuse sees the returned wrapper; events stay on the inner model.
            self._models[root.id] = (wrapper, parent)
            self._mounts.add(root, doc, self)
            self._require_model_acquisition_live(attempt)
            self._commit_root_acquisition(acquisition, token, root)
            return wrapper
        except BaseException as error:
            errors = CleanupErrors(catch=BaseException)
            errors.run(self._rollback_construction, root, children=())
            if errors.errors:
                raise BaseExceptionGroup("Plot pane construction and rollback failed", [error, *errors.errors]) from None
            raise
        finally:
            self._mounts.pending.pop(token, None)

    def _update(self, ref, model):
        inner = self._plot_models.get(ref, (model, None))[0]
        super()._update(ref, inner)

    def _update_model(self, events, msg, root, model, doc, comm):
        inner = self._plot_models.get(root.ref['id'], (model, None))[0]
        super()._update_model(events, msg, root, inner, doc, comm)
        wrapper = self._camera_wrappers.get(root.ref['id'])
        if wrapper is not None:
            wrapper.update(**{key: value for key, value in msg.items() if key in {'visible', 'sizing_mode'}})

    def _send_relayout_msg(self, relayout_data, source_view_id=None):
        if self._disposed:
            return
        if self.link_figure:
            return super()._send_relayout_msg(relayout_data, source_view_id)
        self._relayout_sequence += 1
        sequence = self._relayout_sequence
        payload = deepcopy(relayout_data)
        for key in self._plot_models.copy():
            initializer = self._camera_initializers.get(key)
            attempt = next((item for item in self._mounts.pending.values() if item["root"].id == key), None)
            if initializer is None and attempt is not None:
                initializer = attempt.get("initializer")
            previous = initializer.relayout_request if initializer is not None else (attempt or {}).get("relayout_request")
            if previous is not None and previous["sequence"] >= sequence:
                continue
            request = {"sequence": sequence, "payload": deepcopy(payload)}
            if initializer is not None:
                initializer.relayout_request = request
            elif attempt is not None:
                attempt["relayout_request"] = request

    def _cleanup_resources(self, root, *, catch=Exception):
        errors = CleanupErrors(catch=catch)
        keys = set(self._models) | set(self._camera_initializers) | set(self._camera_wrappers) | set(self._plot_models)
        keys.update(item["root"].id for item in self._mounts.pending.values())
        if root is not None:
            keys = {root.id}
        for key in keys:
            pending = [item for item in self._mounts.pending.values() if item["root"].id == key]
            model = self._plot_models.pop(key, (None,))[0]
            wrapper = self._camera_wrappers.pop(key, None)
            initializer = self._camera_initializers.pop(key, None)
            cached = self._models.get(key, (None,))[0]
            models = [model, *[item["plot_model"] for item in pending]]
            # A superclass can publish its exact-root cache before returning.
            if cached is not None and hasattr(cached, 'data_sources'):
                models.append(cached)
            for model in {id(item):item for item in models if item is not None}.values():
                for source in model.data_sources:
                    errors.run(setattr, source, "data", {})
                errors.run(model.update, data_sources=[], data=[], layout={})
                model._callbacks.clear()
                model._event_callbacks.clear()
            wrappers = [wrapper, *[item["model"] for item in pending]]
            for wrapper in {id(item):item for item in wrappers if item is not None}.values():
                for child in wrapper.children[1:]:
                    data = _reactive_data(child)
                    if data is not None:
                        errors.run(setattr, data, "target", None)
                errors.run(setattr, wrapper, "children", [])
            initializers = [initializer, *[item["initializer"] for item in pending]]
            for initializer in {id(item):item for item in initializers if item is not None}.values():
                for bootstrap, _ in list(initializer._models.values()):
                    data = _reactive_data(bootstrap)
                    if data is not None:
                        errors.run(setattr, data, "target", None)
                errors.run(_dispose_initializer, initializer)
                errors.run(initializer._cleanup, root)
                with param.parameterized.discard_events(initializer):
                    errors.run(setattr, initializer, "target", None)
                    errors.run(setattr, initializer, "relayout_request", None)
        errors.raise_if_any()

    def _rollback_construction(self, root, *, children):
        errors = CleanupErrors(catch=BaseException)
        errors.run(self._mounts.discard, root, self)
        errors.run(self._cleanup_resources, root, catch=BaseException)
        errors.run(super()._cleanup, root)
        errors.raise_if_any()

    def _cleanup(self, root=None):
        errors = CleanupErrors()
        errors.run(self._cleanup_resources, root)
        errors.run(super()._cleanup, root)
        errors.run(self._mounts.release, root, self)
        errors.raise_if_any()

    def _restore_figure_links(self):
        for figure, name, original, installed in self._figure_links:
            if getattr(figure, name) is installed:
                setattr(figure, name, original)
        self._figure_links.clear()
        self._figure = None

    @param.depends("object", "link_figure", watch=True)
    def _update_figure(self):
        if self._disposed:
            return
        if self.object is getattr(self, "_figure", None) and self.link_figure:
            return
        self._restore_figure_links()
        figure = self.object
        names = ("_send_addTraces_msg", "_send_deleteTraces_msg", "_send_moveTraces_msg",
                 "_send_restyle_msg", "_send_relayout_msg", "_send_update_msg", "_send_animate_msg")
        before = {name: getattr(figure, name) for name in names} if figure is not None and all(hasattr(figure, name) for name in names) else {}
        super()._update_figure()
        self._figure_links = [(figure, name, original, getattr(figure, name))
                              for name, original in before.items()
                              if getattr(figure, name) is not original]

    def close(self):
        """Release all owned models and figure hooks; safe to call repeatedly."""
        if self._disposed:
            return
        self._disposed = True
        errors = CleanupErrors()
        errors.run(self._restore_figure_links)
        for initializer in list(self._camera_initializers.values()):
            errors.run(_dispose_initializer, initializer)
        with param.parameterized.discard_events(self):
            self.object = None
            self.visible = False
        errors.run(self._mounts.dispose, self)
        errors.raise_if_any()
