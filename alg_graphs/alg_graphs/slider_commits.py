"""Per-mount native slider commit identity, separate from numeric value state."""
from importlib.resources import files
from weakref import ref
from bokeh.models import Column
import panel as pn
import param
from .lifecycle import CleanupErrors, CleanupRetries, _dispose_initializer
from .subscriptions import _Subscriptions

_SCRIPT=files(__package__).joinpath('slider_commits.js').read_text(encoding='utf-8')


class SliderCommitInitializer(pn.reactive.ReactiveHTML):
    targets=param.Dict(default={})
    commit=param.Dict(default={})
    sequence=param.Integer(default=0,bounds=(0,None))
    revision=param.Integer(default=0,bounds=(0,None))
    disposed=param.Boolean(default=False)
    _template='<div id="slider_commits" aria-hidden="true"></div>'
    _scripts={'after_layout':_SCRIPT,'targets':'state.reconcile?.();',
              'disposed':'state.dispose?.();','remove':'state.dispose?.();'}


class _CameraSliderCommits(pn.pane.base.Pane):
    """Hidden owned service; native FloatSlider widgets keep their model identities."""
    _updates=True
    _rename={**pn.pane.base.Pane._rename,'object':None}

    @classmethod
    def applies(cls,object,**kwargs):
        return False

    def __init__(self,owner):
        self._owner=ref(owner)
        self._initializers={}
        self._subscriptions={}
        self._roots={}
        self._revision=0
        self._disposed=False
        self._cleanup_attempts={}
        self._acquiring=set()
        self._closing=False
        super().__init__(height=0,width=0,margin=0)

    def _get_model(self,doc,root=None,parent=None,comm=None):
        if self._disposed:raise RuntimeError('Camera slider service is closed')
        owner=self._owner()
        if owner is None or owner.closed:raise RuntimeError('Camera slider owner is closed')
        # Repair only unfinished roots, preserving independently committed mounts.
        for key in list(self._cleanup_attempts):
            mounted=self._roots.get(key)
            if mounted is not None:self._cleanup(mounted)
        if self._disposed or owner.closed:raise RuntimeError('Camera slider service is closed')
        wrapper=Column(height=0,width=0,margin=0,spacing=0)
        root=root or wrapper
        key=root.id
        if key in self._acquiring:raise RuntimeError('Camera slider root is already being acquired')
        targets={widget._models[key][0].id:axis for axis,widget in owner._camera_widgets().items()}
        initializer=SliderCommitInitializer(targets=targets,revision=self._revision,height=0,width=0,margin=0)
        subscriptions=_Subscriptions(owner)
        def claim():
            self._models[key]=(wrapper,parent)
            self._roots[key]=root
            self._initializers[key]=initializer
            self._subscriptions[key]=subscriptions
        def require_live():
            if self._disposed or owner.closed:
                raise RuntimeError('Camera slider service is closed')
            if self._initializers.get(key) is not initializer:
                raise RuntimeError('Camera slider acquisition was released during construction')
        self._acquiring.add(key)
        claim()
        try:
            subscriptions.watch(initializer,owner._on_camera_slider_commit,'commit')
            require_live()
            model=initializer._get_model(doc,root,wrapper,comm)
            require_live()
            wrapper.children=[model]
            require_live()
            return wrapper
        except BaseException as primary:
            # A reentrant close may have drained the published stage before its
            # provider returned a late effect. Reclaim those exact local owners.
            claim()
            errors=CleanupErrors(catch=BaseException)
            if owner.closed:
                owner._cleanup_retries.run(errors,self.close)
            else:
                owner._cleanup_retries.run(errors,self._cleanup,root)
            if errors.errors:
                raise BaseExceptionGroup('Slider acquisition and rollback failed',[primary,*errors.errors]) from None
            raise
        finally:
            self._acquiring.discard(key)

    def set_revision(self,revision):
        self._revision=revision
        for initializer in self._initializers.values():initializer.revision=revision

    def _cleanup(self,root=None):
        # Release all independent stages even when a native provider cancels.
        # Report cancellation after retaining the exact unfinished inventory.
        errors=CleanupErrors(catch=BaseException)
        keys=list(self._roots) if root is None else [root.id]
        for key in keys:
            mounted=self._roots.get(key)
            if mounted is None:continue
            journal=self._cleanup_attempts.get(key)
            if journal is None:
                journal=CleanupRetries()
                self._cleanup_attempts[key]=journal
                initializer=self._initializers[key]
                journal.add(self._subscriptions[key].clear)
                journal.add(_dispose_initializer,initializer)
                journal.add(initializer._cleanup,mounted)
                # The parent removes this wrapper. Changing children here can
                # enqueue a patch after detachment; release only our model cache.
                journal.add(super()._cleanup,mounted)
            elif self._disposed and not self._closing:
                # Parent/model retirement can revisit a terminal failure. Only
                # an explicit close retries that root's unfinished inventory.
                continue
            journal.retry(errors)
            if not journal.pending_count:
                self._cleanup_attempts.pop(key,None)
                self._subscriptions.pop(key,None)
                self._initializers.pop(key,None)
                self._roots.pop(key,None)
        errors.raise_if_any()

    def close(self):
        if self._closing:return
        self._disposed=True
        self._closing=True
        try:
            self._cleanup()
        finally:
            self._owner=lambda:None
            self._closing=False
