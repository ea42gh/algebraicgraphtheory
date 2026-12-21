"""Localize the Plotly scene-camera compatibility boundary for renderer panes."""

from copy import deepcopy
from importlib.resources import files

from bokeh.model import Model
from bokeh.models import Column
import numpy as np
import panel as pn
import param


from .lifecycle import CleanupErrors, CleanupRetries, _Mounts, _dispose_initializer, _reactive_data, _RootAcquisitionMixin, cleanup_pass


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
""" + _CAMERA_LAYOUT + _VIEWPORT_LAYOUT, "disposed": _VIEWPORT_LAYOUT}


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
        self._closing = False
        self._cleanup_retries = CleanupRetries()
        self._resource_retries = {}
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

    def _send_relayout_msg(self, relayout_data, source_view_id=None, *, coalesce_camera=False):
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
            request = {"sequence": sequence, "payload": deepcopy(payload), "coalesce_camera": coalesce_camera}
            if initializer is not None:
                initializer.relayout_request = request
            elif attempt is not None:
                attempt["relayout_request"] = request

    @staticmethod
    def _clear_source(source):
        if source.data:
            source.data = {}

    @staticmethod
    def _clear_plot_model(model):
        if model.data_sources or model.data or model.layout:
            model.update(data_sources=[], data=[], layout={})

    @staticmethod
    def _retire_initializer(initializer):
        _dispose_initializer(initializer)

    def _cleanup_resources(self, root, *, catch=BaseException):
        errors = CleanupErrors(catch=catch)
        registries = (self._plot_models, self._camera_wrappers, self._camera_initializers)
        keys = set(self._models) | set(self._resource_retries)
        keys.update(key for registry in registries for key in registry)
        keys.update(item["root"].id for item in self._mounts.pending.values())
        if root is not None:
            keys = {root.id}
        for key in keys:
            if key not in self._resource_retries:
                journal = CleanupRetries()
                entries = tuple(registry.get(key) for registry in registries)
                model = entries[0][0] if entries[0] is not None else None
                wrapper, initializer = entries[1:]
                pending = [item for item in self._mounts.pending.values() if item["root"].id == key]
                cached = self._models.get(key, (None,))[0]
                models = [model, *[item["plot_model"] for item in pending]]
                if cached is not None and hasattr(cached, "data_sources"):
                    models.append(cached)
                for model in {id(item):item for item in models if item is not None}.values():
                    for source in list(model.data_sources):
                        journal.add(self._clear_source, source)
                    journal.add(self._clear_plot_model, model)
                    journal.add_method(model._callbacks, "clear")
                    journal.add_method(model._event_callbacks, "clear")
                wrappers = [wrapper, *[item["model"] for item in pending]]
                for wrapper in {id(item):item for item in wrappers if item is not None}.values():
                    for child in list(wrapper.children[1:]):
                        data = _reactive_data(child)
                        if data is not None:
                            journal.add(journal.set_attribute, data, "target", None)
                    journal.add(journal.set_attribute, wrapper, "children", [])
                initializers = [initializer, *[item["initializer"] for item in pending]]
                for initializer in {id(item):item for item in initializers if item is not None}.values():
                    for bootstrap, _ in list(initializer._models.values()):
                        data = _reactive_data(bootstrap)
                        if data is not None:
                            journal.add(journal.set_attribute, data, "target", None)
                    journal.add(self._retire_initializer, initializer)
                    journal.add_method(initializer, "_cleanup", root)
                    journal.add(journal.set_parameter, initializer, "target", None)
                    journal.add(journal.set_parameter, initializer, "relayout_request", None)
                self._resource_retries[key] = (journal, entries)
            journal, entries = self._resource_retries[key]
            journal.retry(errors)
            if not journal.pending_count:
                for registry, entry in zip(registries, entries):
                    if registry.get(key) is entry:
                        registry.pop(key, None)
                self._resource_retries.pop(key)
        errors.raise_if_any()
        unfinished = bool(self._resource_retries) if root is None else root.id in self._resource_retries
        if unfinished:
            return CleanupRetries._DEFERRED

    def _rollback_construction(self, root, *, children):
        errors = CleanupErrors(catch=BaseException)
        errors.run(self._mounts.discard, root, self)
        errors.run(self._cleanup_resources, root, catch=BaseException)
        errors.run(super()._cleanup, root)
        errors.raise_if_any()

    def _cleanup(self, root=None):
        errors = CleanupErrors(catch=BaseException)
        errors.run(self._cleanup_resources, root)
        errors.run(super()._cleanup, root)
        mount_result = errors.run(self._mounts.release, root, self)
        errors.raise_if_any()
        unfinished = bool(self._resource_retries) if root is None else root.id in self._resource_retries
        if unfinished or mount_result is CleanupRetries._DEFERRED:
            return CleanupRetries._DEFERRED

    def _restore_figure_links(self):
        errors = CleanupErrors(catch=BaseException)
        for entry in list(self._figure_links):
            def release(entry=entry):
                figure, name, original, installed = entry
                if getattr(figure, name) is installed:
                    setattr(figure, name, original)
                self._figure_links[:] = [item for item in self._figure_links if item is not entry]
            errors.run(release)
        if not self._figure_links:
            self._figure = None
        errors.raise_if_any()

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

    @property
    def _cleanup_complete(self):
        return (self._disposed and not self._cleanup_retries.pending_count
                and not self._resource_retries and not self._figure_links
                and not self._models and not self._plot_models
                and not self._camera_wrappers and not self._camera_initializers
                and not self._mounts.roots and not self._mounts.pending
                and not self._mounts._dispose_retries.pending_count
                and not self._mounts._callback_retries.pending_count)

    @cleanup_pass()
    def close(self):
        """Close permanently; repeat to resume unfinished physical releases."""
        if self._closing:
            return
        self._closing = True
        errors = CleanupErrors(catch=BaseException)
        try:
            if not self._disposed:
                journal = self._cleanup_retries
                journal.add_method(self, "_restore_figure_links")
                for initializer in list(self._camera_initializers.values()):
                    journal.add(self._retire_initializer, initializer)
                journal.add(journal.set_parameter, self, "object", None)
                journal.add(journal.set_parameter, self, "visible", False)
                if self._resource_retries:
                    journal.add_method(self, "_cleanup_resources", None)
                journal.add_method(self._mounts, "dispose", self)
                self._disposed = True
            self._cleanup_retries.retry(errors)
            errors.raise_if_any()
        finally:
            self._closing = False
