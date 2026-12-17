"""Per-mount native slider commit identity, separate from numeric value state."""
from importlib.resources import files
from weakref import ref
from bokeh.models import Column
import panel as pn
import param
from .lifecycle import _dispose_initializer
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
        super().__init__(height=0,width=0,margin=0)

    def _get_model(self,doc,root=None,parent=None,comm=None):
        if self._disposed:raise RuntimeError('Camera slider service is closed')
        owner=self._owner()
        wrapper=Column(height=0,width=0,margin=0,spacing=0)
        root=root or wrapper
        targets={widget._models[root.id][0].id:axis for axis,widget in owner._camera_widgets().items()}
        initializer=SliderCommitInitializer(targets=targets,revision=self._revision,height=0,width=0,margin=0)
        subscriptions=_Subscriptions(owner)
        subscriptions.watch(initializer,owner._on_camera_slider_commit,'commit')
        wrapper.children=[initializer._get_model(doc,root,wrapper,comm)]
        self._models[root.id]=(wrapper,parent)
        self._roots[root.id]=root
        self._initializers[root.id]=initializer
        self._subscriptions[root.id]=subscriptions
        return wrapper

    def set_revision(self,revision):
        self._revision=revision
        for initializer in self._initializers.values():initializer.revision=revision

    def _cleanup(self,root=None):
        keys=list(self._roots) if root is None else [root.id]
        for key in keys:
            mounted=self._roots.pop(key,None)
            if mounted is None:continue
            self._subscriptions.pop(key).clear()
            initializer=self._initializers.pop(key)
            _dispose_initializer(initializer)
            initializer._cleanup(mounted)
            # The parent owns removal of this wrapper. Mutating its children
            # during cleanup can enqueue a patch after the parent detached it.
            # Releasing our cached model is sufficient; the remove script owns
            # frontend handler disposal, and the initializer is already stopped.
            super()._cleanup(mounted)

    def close(self):
        if self._disposed:return
        self._disposed=True
        self._cleanup()
        self._owner=lambda:None
