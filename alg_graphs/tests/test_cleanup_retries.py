"""Exact owned-release failures, independent cleanup and terminal retry."""
import networkx as nx
import panel as pn
import param
import pytest
from bokeh.document import Document
from alg_graphs import GraphVisualizationGUI
from alg_graphs.lifecycle import parameter_watchers, unwatch_all
from alg_graphs.subscriptions import _Subscriptions


def gui_fixture():
    return GraphVisualizationGUI(nx.path_graph(3), pos={i:(float(i),0.,.2*i) for i in range(3)},force_3d=True)


@pytest.mark.parametrize("after", [False, True])
@pytest.mark.parametrize("mounted", [False, True])
@pytest.mark.parametrize("ledger_name", ["_subscriptions", "_pane_subscriptions"])
def test_r114_close_retries_exact_failure_and_releases_independent_handles(monkeypatch,after,mounted,ledger_name):
    gui=gui_fixture()
    if mounted:gui.view().get_root(Document())
    source=pn.widgets.TextInput();external=[];owned=[]
    source.param.watch(lambda e:external.append(e.new),'value')
    ledger=getattr(gui,ledger_name)
    first=ledger.watch(source,lambda e:owned.append('first'),'value')
    target=ledger.watch(source,lambda e:owned.append('target'),'value')
    original=param.parameterized.Parameters.unwatch;error=RuntimeError('exact release fault');calls=[]
    def fail(instance,watcher):
        if watcher is target:
            calls.append('fault')
            if after:original(instance,watcher)
            raise error
        return original(instance,watcher)
    monkeypatch.setattr(param.parameterized.Parameters,'unwatch',fail)
    with pytest.raises(RuntimeError) as caught:gui.close()
    assert caught.value is error
    assert gui.closed and gui.vis is None
    assert first not in parameter_watchers(source)
    assert len(ledger._disconnectors)==1
    assert not gui._closing
    other=gui._pane_subscriptions if ledger_name=='_subscriptions' else gui._subscriptions
    assert not other._disconnectors
    assert not gui._dependency_watchers
    assert gui._cleanup_retries.pending_count==1
    retries=[]
    def recover(instance,watcher):
        if watcher is target:retries.append(watcher)
        return original(instance,watcher)
    monkeypatch.setattr(param.parameterized.Parameters,'unwatch',recover)
    gui.close();gui.close()
    assert len(retries)==(0 if after else 1)
    assert not ledger._disconnectors and not ledger._callbacks
    assert not gui._cleanup_retries.pending_count
    source.value='survivor'
    assert external==['survivor'] and owned==[]


def test_r114_ledger_multiple_faults_reentry_and_exact_error_identity():
    ledger=_Subscriptions();events=[];armed=[True]
    errors=[RuntimeError('a'),ValueError('b')]
    def release(index):
        ledger.clear()
        if armed[0]:raise errors[index]
        events.append(index)
    ledger._disconnectors.extend([lambda:release(0),lambda:events.append('independent'),lambda:release(1)])
    with pytest.raises(ExceptionGroup) as caught:ledger.clear()
    assert caught.value.exceptions==(errors[1],errors[0])
    assert events==['independent'] and len(ledger._disconnectors)==2
    armed[0]=False;ledger.clear();ledger.clear()
    assert events==['independent',1,0] and not ledger._disconnectors


@pytest.mark.parametrize('after',[False,True])
def test_r114_dependency_release_is_independent_and_handles_after_effect(monkeypatch,after):
    source=pn.widgets.TextInput();events=[]
    watchers=[source.param.watch(lambda e:events.append(e.new),'value') for _ in range(3)]
    target=watchers[1];first=watchers[0];last=watchers[2]
    original=param.parameterized.Parameters.unwatch;error=RuntimeError('dependency fault')
    def fail(instance,watcher):
        if watcher is target:
            if after:original(instance,watcher)
            raise error
        return original(instance,watcher)
    monkeypatch.setattr(param.parameterized.Parameters,'unwatch',fail)
    with pytest.raises(RuntimeError) as caught:unwatch_all(watchers)
    assert caught.value is error
    assert watchers==[target]
    assert all(w is not first and w is not last for w in parameter_watchers(source))
    monkeypatch.setattr(param.parameterized.Parameters,'unwatch',original)
    unwatch_all(watchers);assert not watchers
    source.value='done';assert events==[]


@pytest.mark.parametrize('after',[False,True])
def test_r114_slider_service_retains_failed_release_after_model_cleanup(monkeypatch,after):
    gui=gui_fixture();layout=gui.view();layout.get_root(Document());layout.get_root(Document())
    service=gui._camera_slider_commits;initializers=list(service._initializers.values())
    # Identify our exact callback, rather than a Panel dependency handle.
    target=next(w for w in parameter_watchers(initializers[0]) if w.parameter_names==('commit',))
    original=param.parameterized.Parameters.unwatch;error=RuntimeError('slider fault')
    def fail(instance,watcher):
        if watcher is target:
            if after:original(instance,watcher)
            raise error
        return original(instance,watcher)
    monkeypatch.setattr(param.parameterized.Parameters,'unwatch',fail)
    with pytest.raises(RuntimeError) as caught:gui.close()
    assert caught.value is error
    assert gui.closed and gui._camera_slider_commits is None
    assert all(item.disposed and not item._models for item in initializers)
    assert not service._models
    assert len(service._subscriptions)==1
    assert gui._cleanup_retries.pending_count==1
    monkeypatch.setattr(param.parameterized.Parameters,'unwatch',original)
    gui.close();gui.close()
    assert not service._subscriptions and not service._roots and not service._initializers
    assert not gui._cleanup_retries.pending_count


def test_r114_failed_install_retains_both_errors_and_blocks_duplicate_install(monkeypatch):
    gui=gui_fixture();gui._disconnect_watchers()
    source=pn.widgets.TextInput();target=None
    original_install=gui._install_owned_watchers
    setup=ValueError('setup');cleanup=RuntimeError('rollback')
    def install():
        nonlocal target
        target=gui._subscriptions.watch(source,lambda e:None,'value')
        raise setup
    monkeypatch.setattr(gui,'_install_owned_watchers',install)
    original=param.parameterized.Parameters.unwatch
    def fail(instance,watcher):
        if watcher is target:raise cleanup
        return original(instance,watcher)
    monkeypatch.setattr(param.parameterized.Parameters,'unwatch',fail)
    with pytest.raises(BaseExceptionGroup) as caught:gui._install_watchers()
    assert caught.value.exceptions==(setup,cleanup)
    assert len(gui._subscriptions._disconnectors)==1
    monkeypatch.setattr(gui,'_install_owned_watchers',original_install)
    with pytest.raises(RuntimeError) as caught:gui._install_watchers()
    assert caught.value is cleanup and len(gui._subscriptions._disconnectors)==1
    monkeypatch.setattr(param.parameterized.Parameters,'unwatch',original)
    gui._install_watchers();gui._install_watchers()
    assert gui._watchers_installed and not gui._cleanup_retries.pending_count
    gui.close()


@pytest.mark.parametrize('after',[False,True])
def test_r114_param_binding_release_survives_detachment(monkeypatch,after):
    gui=gui_fixture()
    pane=next(c for c in gui.controls.select() if isinstance(c,pn.Param) and c._internal_callbacks)
    target=pane._internal_callbacks[-1];original=param.parameterized.Parameters.unwatch
    error=RuntimeError('binding release fault')
    def fail(instance,watcher):
        if watcher is target:
            if after:original(instance,watcher)
            raise error
        return original(instance,watcher)
    monkeypatch.setattr(param.parameterized.Parameters,'unwatch',fail)
    with pytest.raises(RuntimeError) as caught:gui.close()
    assert caught.value is error
    assert pane.object is None and not pane._widgets
    assert pane._internal_callbacks==[target]
    assert gui._cleanup_retries.pending_count==1
    monkeypatch.setattr(param.parameterized.Parameters,'unwatch',original)
    gui.close();gui.close()
    assert not pane._internal_callbacks and not gui._cleanup_retries.pending_count


@pytest.mark.parametrize('after',[False,True])
@pytest.mark.parametrize('names',[('layout',),('reset_layout',),('camera_r','camera_azimuth','camera_elevation'),('height','width')])
def test_r114_gui_dependency_release_retries_after_terminal_close(monkeypatch,after,names):
    gui=gui_fixture();target=next(w for w in gui._dependency_watchers if w.parameter_names==names)
    original=param.parameterized.Parameters.unwatch;error=RuntimeError('owned dependency fault')
    def fail(instance,watcher):
        if watcher is target:
            if after:original(instance,watcher)
            raise error
        return original(instance,watcher)
    monkeypatch.setattr(param.parameterized.Parameters,'unwatch',fail)
    with pytest.raises(RuntimeError) as caught:gui.close()
    assert caught.value is error
    assert gui._dependency_watchers==[target]
    gui.param.trigger(*names)
    assert gui.pos is None and gui.vis is None and not gui._gui_pending
    assert not gui._subscriptions._disconnectors and not gui._pane_subscriptions._disconnectors
    monkeypatch.setattr(param.parameterized.Parameters,'unwatch',original)
    gui.close();gui.close()
    assert not gui._dependency_watchers and not gui._cleanup_retries.pending_count


def test_r114_gui_recursive_close_joins_active_attempt():
    gui=gui_fixture();events=[]
    gui._subscriptions._disconnectors.append(lambda:(events.append('joined'),gui.close()))
    gui.close();gui.close()
    assert events==['joined'] and not gui._closing and not gui._cleanup_retries.pending_count


@pytest.mark.parametrize('after',[False,True])
@pytest.mark.parametrize('phase',['model','subscription'])
@pytest.mark.parametrize('error_type',[ValueError,KeyboardInterrupt])
def test_r117_staged_slider_acquisition_rolls_back_and_remounts(monkeypatch,after,phase,error_type):
    """Staged native models and commit handles remain owned before construction can fail."""
    from alg_graphs.slider_commits import SliderCommitInitializer
    gui=gui_fixture();service=gui._camera_slider_commits;surface=gui.view()
    surface.get_root(Document());healthy=list(service._initializers.values())
    build=SliderCommitInitializer._get_model;watch=_Subscriptions.watch
    captured=[];primary=error_type('staged slider acquisition');fired=False
    def fail_model(initializer,*args,**kwargs):
        nonlocal fired
        if fired:return build(initializer,*args,**kwargs)
        fired=True;captured.append(initializer)
        if after:build(initializer,*args,**kwargs)
        raise primary
    def fail_watch(ledger,source,*args,**kwargs):
        nonlocal fired
        if not isinstance(source,SliderCommitInitializer) or fired:return watch(ledger,source,*args,**kwargs)
        fired=True;captured.append(source)
        if after:watch(ledger,source,*args,**kwargs)
        raise primary
    with monkeypatch.context() as scoped:
        scoped.setattr(SliderCommitInitializer,'_get_model',fail_model) if phase=='model' else scoped.setattr(_Subscriptions,'watch',fail_watch)
        with pytest.raises(error_type) as caught:surface.get_root(Document())
    assert caught.value is primary and len(captured)==1
    orphan=captured[0]
    assert orphan.disposed and not orphan._models
    assert not any(w.parameter_names==('commit',) for w in parameter_watchers(orphan))
    assert len(service._models)==len(service._roots)==1
    assert all(not item.disposed and item._models for item in healthy)
    surface.get_root(Document())
    assert len(service._models)==2
    gui.close();gui.close()
    assert not service._models and not service._roots and not service._subscriptions
    assert not gui._cleanup_retries.pending_count


@pytest.mark.parametrize('after',[False,True])
def test_r117_slider_construction_reentrant_close_drains_late_effects(monkeypatch,after):
    """A provider returning after terminal close cannot publish or orphan its staged model."""
    from alg_graphs.slider_commits import SliderCommitInitializer
    gui=gui_fixture();service=gui._camera_slider_commits;original=SliderCommitInitializer._get_model;captured=[]
    def build(initializer,*args,**kwargs):
        captured.append(initializer)
        if not after:gui.close()
        model=original(initializer,*args,**kwargs)
        if after:gui.close()
        return model
    with monkeypatch.context() as scoped:
        scoped.setattr(SliderCommitInitializer,'_get_model',build)
        with pytest.raises(RuntimeError,match='closed|released'):gui.view().get_root(Document())
    assert gui.closed and captured
    assert all(i.disposed and not i._models for i in captured)
    assert not service._models and not service._roots and not service._subscriptions
    gui.close();assert not gui._cleanup_retries.pending_count


@pytest.mark.parametrize('after',[False,True])
def test_r117_slider_acquisition_retains_cleanup_fault_for_public_retry(monkeypatch,after):
    """Primary acquisition and exact cleanup errors survive independently, including after effects."""
    from alg_graphs.slider_commits import SliderCommitInitializer
    gui=gui_fixture();service=gui._camera_slider_commits
    original=SliderCommitInitializer._get_model;unwatch=param.parameterized.Parameters.unwatch
    primary=ValueError('initializer acquisition');cleanup=RuntimeError('initializer rollback');target=None;captured=[]
    def build(initializer,*args,**kwargs):
        nonlocal target
        original(initializer,*args,**kwargs);captured.append(initializer)
        target=next(w for w in parameter_watchers(initializer) if w.parameter_names==('commit',))
        raise primary
    def fail(instance,watcher):
        if watcher is target:
            if after:unwatch(instance,watcher)
            raise cleanup
        return unwatch(instance,watcher)
    def leaves(error):
        return [leaf for child in error.exceptions for leaf in leaves(child)] if isinstance(error,BaseExceptionGroup) else [error]
    with monkeypatch.context() as scoped:
        scoped.setattr(SliderCommitInitializer,'_get_model',build)
        scoped.setattr(param.parameterized.Parameters,'unwatch',fail)
        with pytest.raises(BaseExceptionGroup) as caught:gui.view().get_root(Document())
    errors=leaves(caught.value)
    assert primary in errors and cleanup in errors and all(e is primary or e is cleanup for e in errors)
    gui.close();gui.close()
    assert all(i.disposed and not i._models for i in captured)
    assert not service._models and not service._roots and not service._subscriptions
    assert not gui._cleanup_retries.pending_count


@pytest.mark.parametrize('after',[False,True])
def test_r117_late_model_rollback_failure_remains_owned_after_reentrant_close(monkeypatch,after):
    """Terminal close before a provider's late effect still owns failed rollback for public retry."""
    from alg_graphs.slider_commits import SliderCommitInitializer
    gui=gui_fixture();service=gui._camera_slider_commits;build=SliderCommitInitializer._get_model
    cleanup=SliderCommitInitializer._cleanup;failure=RuntimeError('late initializer rollback');captured=[];armed=True
    def construct(initializer,*args,**kwargs):
        captured.append(initializer);gui.close()
        return build(initializer,*args,**kwargs)
    def fail(initializer,*args,**kwargs):
        if armed and initializer in captured and initializer._models:
            if after:cleanup(initializer,*args,**kwargs)
            raise failure
        return cleanup(initializer,*args,**kwargs)
    with monkeypatch.context() as scoped:
        scoped.setattr(SliderCommitInitializer,'_get_model',construct)
        scoped.setattr(SliderCommitInitializer,'_cleanup',fail)
        with pytest.raises(BaseExceptionGroup):gui.view().get_root(Document())
    assert gui.closed and gui._cleanup_retries.pending_count
    armed=False
    gui.close();gui.close()
    assert all(i.disposed and not i._models for i in captured)
    assert not service._models and not service._roots and not service._subscriptions
    assert not gui._cleanup_retries.pending_count



def test_r117_pending_root_retry_handles_reentrant_close_of_sibling_roots(monkeypatch):
    """Retry snapshots may contain siblings already released by a reentrant terminal close."""
    from alg_graphs.slider_commits import SliderCommitInitializer
    gui=gui_fixture();surface=gui.view();surface.get_root(Document());surface.get_root(Document())
    service=gui._camera_slider_commits;original=SliderCommitInitializer._cleanup;armed=True
    def cleanup(initializer,*args,**kwargs):
        if armed:raise ValueError('deferred model cleanup')
        gui.close()
        return original(initializer,*args,**kwargs)
    with monkeypatch.context() as scoped:
        scoped.setattr(SliderCommitInitializer,'_cleanup',cleanup)
        with pytest.raises(ExceptionGroup):service._cleanup()
        armed=False
        with pytest.raises(RuntimeError,match='closed|released'):surface.get_root(Document())
    gui.close()
    assert gui.closed and not service._models and not service._roots and not service._subscriptions
    assert not gui._cleanup_retries.pending_count


@pytest.mark.parametrize('nested_failure',[False,True])
def test_r118_recursive_retry_joins_original_entries_once_per_pass(nested_failure):
    """A recursive pass cannot recreate a completed sibling or retry a failed sibling twice."""
    from alg_graphs.lifecycle import CleanupErrors,CleanupRetries
    queue=CleanupRetries();initial=CleanupErrors();armed=True;events=[];failure=RuntimeError('nested sibling')
    errors=CleanupErrors();nested_armed=nested_failure
    def first():
        if armed:raise ValueError('initial first')
        queue.retry(errors);events.append('first')
    def second():
        if armed:raise ValueError('initial second')
        if nested_armed:events.append('second failed');raise failure
        events.append('second')
    queue.run(initial,first);queue.run(initial,second)
    assert queue.pending_count==2
    armed=False;queue.retry(errors)
    if nested_failure:
        assert events==['second failed','first']
        assert errors.errors==[failure] and queue.pending_count==1
        nested_armed=False;errors=CleanupErrors();queue.retry(errors)
        assert events==['second failed','first','second']
    else:assert events==['second','first']
    errors.raise_if_any();queue.retry(errors);assert queue.pending_count==0


def test_r118_retry_cancellation_releases_pass_state_for_next_attempt():
    """An uncaught cancellation leaves the exact entry pending and a later pass can repair it."""
    from alg_graphs.lifecycle import CleanupErrors,CleanupRetries
    queue=CleanupRetries();initial=CleanupErrors(catch=BaseException);armed=True;error=KeyboardInterrupt('release cancelled');events=[]
    def release():
        if armed:raise error
        events.append('released')
    queue.run(initial,release)
    with pytest.raises(KeyboardInterrupt) as caught:queue.retry(CleanupErrors())
    assert caught.value is error and queue.pending_count==1 and not queue._running
    armed=False;errors=CleanupErrors();queue.retry(errors);errors.raise_if_any();queue.retry(errors)
    assert events==['released'] and not queue.pending_count


@pytest.mark.parametrize('ledger_name',['_subscriptions','_pane_subscriptions'])
@pytest.mark.parametrize('after',[False,True])
def test_r119_reconnect_stops_after_release_reentrantly_closes_owner(monkeypatch,ledger_name,after):
    """Releasing an old exact handle may close the owner; installation must stop at that boundary."""
    gui=gui_fixture();gui._disconnect_watchers();source=pn.widgets.TextInput();external=[]
    source.param.watch(lambda e:external.append(e.new),'value')
    target=getattr(gui,ledger_name).watch(source,lambda e:None,'value')
    original=param.parameterized.Parameters.unwatch
    def unwatch(instance,watcher):
        if watcher is target:
            if not after:gui.close()
            result=original(instance,watcher)
            if after:gui.close()
            return result
        return original(instance,watcher)
    with monkeypatch.context() as scoped:
        scoped.setattr(param.parameterized.Parameters,'unwatch',unwatch)
        with pytest.raises(RuntimeError,match='closed'):gui._install_watchers()
    assert gui.closed and not gui._watchers_installed
    assert not gui._subscriptions._disconnectors and not gui._pane_subscriptions._disconnectors
    gui.close();assert not gui._cleanup_retries.pending_count
    source.value='caller';assert external==['caller']


@pytest.mark.parametrize('phase',['watch','click','change','commit'])
@pytest.mark.parametrize('after',[False,True])
def test_r119_install_rolls_back_handles_acquired_across_terminal_close(monkeypatch,phase,after):
    """A returned provider handle is owned before the terminal liveness check and rollback."""
    gui=gui_fixture();gui._disconnect_watchers();external=[]
    if phase=='watch':
        source=next(iter(gui._color_text_widgets.values()))
        source.param.watch(lambda e:external.append(e.new),'value')
        original=param.parameterized.Parameters.watch
        def acquire(parameters,*args,**kwargs):
            if parameters.self is source:
                if not after:gui.close()
                result=original(parameters,*args,**kwargs)
                if after:gui.close()
                return result
            return original(parameters,*args,**kwargs)
        target=param.parameterized.Parameters;attribute='watch'
    elif phase=='click':
        source=gui._force3d_button;source.on_click(lambda e:external.append('clicked'));original=source.on_click
        def acquire(*args,**kwargs):
            if not after:gui.close()
            result=original(*args,**kwargs)
            if after:gui.close()
            return result
        target=source;attribute='on_click'
    elif phase=='change':
        pane=gui._height_pane;source=pane.object;source.on_change('value',lambda attr,old,new:external.append(new));original=pane.watch_change
        def acquire(*args,**kwargs):
            if not after:gui.close()
            result=original(*args,**kwargs)
            if after:gui.close()
            return result
        target=pane;attribute='watch_change'
    else:
        original=gui._install_owned_watchers
        def acquire():
            if not after:gui.close()
            original()
            if after:gui.close()
        target=gui;attribute='_install_owned_watchers'
    with monkeypatch.context() as scoped:
        scoped.setattr(target,attribute,acquire)
        with pytest.raises(RuntimeError,match='closed'):gui._install_watchers()
    assert gui.closed and not gui._watchers_installed
    assert not gui._subscriptions._disconnectors and not gui._pane_subscriptions._disconnectors
    gui.close();assert not gui._cleanup_retries.pending_count
    if phase=='watch':source.value='caller';assert external==['caller']
    elif phase=='click':source.clicks+=1;assert external==['clicked']
    elif phase=='change':source.value+=1;assert len(external)==1


def test_r119_reconnect_rechecks_liveness_after_pending_retry():
    """A pending release that closes the GUI must not resume the installation transaction."""
    from alg_graphs.lifecycle import CleanupErrors
    gui=gui_fixture();gui._disconnect_watchers();armed=True
    def release():
        if armed:raise ValueError('pending release')
        gui.close()
    gui._cleanup_retries.run(CleanupErrors(),release);armed=False
    with pytest.raises(RuntimeError,match='closed'):gui._install_watchers()
    assert gui.closed and not gui._watchers_installed
    gui.close();assert not gui._cleanup_retries.pending_count


@pytest.mark.parametrize('mode',['watch','click','change'])
@pytest.mark.parametrize('after',[False,True])
@pytest.mark.parametrize('error_type',[ValueError,KeyboardInterrupt])
def test_r120_native_registration_failure_drains_only_prepared_callback(monkeypatch,mode,after,error_type):
    """Native registration may throw after effect; failed installation must leave no active owned route."""
    gui=gui_fixture();gui.view().get_root(Document());gui._disconnect_watchers();captured=[]
    primary=error_type('native registration');foreign=[]
    if mode in ('watch','click'):
        source=gui._color_text_widgets['node_color'] if mode=='watch' else gui._force3d_button
        parameter='value' if mode=='watch' else 'clicks'
        source.param.watch(lambda e:foreign.append(e.new),parameter)
        original=param.parameterized.Parameters.watch
        def acquire(parameters,*args,**kwargs):
            if parameters.self is source:
                if after:captured.append(original(parameters,*args,**kwargs))
                raise primary
            return original(parameters,*args,**kwargs)
        target=param.parameterized.Parameters;attribute='watch'
    else:
        source=gui._height_pane.object;source.on_change('value_throttled',lambda a,o,n:foreign.append(n));original=type(source).on_change
        def acquire(model,attribute,*callbacks):
            if model is source and attribute=='value_throttled':
                if after:original(model,attribute,*callbacks);captured.extend(callbacks)
                raise primary
            return original(model,attribute,*callbacks)
        target=type(source);attribute='on_change'
    with monkeypatch.context() as scoped:
        scoped.setattr(target,attribute,acquire)
        with pytest.raises(error_type) as caught:gui._install_watchers()
    assert caught.value is primary and not gui._watchers_installed
    assert not gui._subscriptions._disconnectors and not gui._subscriptions._callbacks
    if mode=='watch':
        before=gui.vis.node_color;source.value='#123456';assert gui.vis.node_color==before
    elif mode=='click':
        before=gui.force_3d;source.clicks+=1;assert gui.force_3d==before
    else:
        before=gui.height;source.trigger('value_throttled',source.value,source.value+10);assert gui.height==before
    assert len(foreign)==1
    gui._install_watchers();gui.close();gui.close()
    if mode!='change':assert all(not any(w is c for w in parameter_watchers(source)) for c in captured)
    else:assert all(not any(w is c for w in source._callbacks.get('value_throttled',[])) for c in captured)


@pytest.mark.parametrize('after',[False,True])
def test_r120_public_slider_native_watch_failure_releases_orphan(monkeypatch,after):
    """Staged slider rollback must release a watcher whose native provider never returns its handle."""
    from alg_graphs.slider_commits import SliderCommitInitializer
    gui=gui_fixture();service=gui._camera_slider_commits;captured=[];original=param.parameterized.Parameters.watch
    primary=ValueError('native commit watch')
    def acquire(parameters,*args,**kwargs):
        if isinstance(parameters.self,SliderCommitInitializer) and args[1]=='commit':
            captured.append(parameters.self)
            if after:original(parameters,*args,**kwargs)
            raise primary
        return original(parameters,*args,**kwargs)
    with monkeypatch.context() as scoped:
        scoped.setattr(param.parameterized.Parameters,'watch',acquire)
        with pytest.raises(ValueError) as caught:gui.view().get_root(Document())
    assert caught.value is primary and captured
    assert all(i.disposed and not i._models and not any(w.parameter_names==('commit',) for w in parameter_watchers(i)) for i in captured)
    gui.view().get_root(Document());gui.close();gui.close()
    assert not service._models and not service._subscriptions


def test_r120_registration_rollback_preserves_foreign_reentry_and_cleanup_errors(monkeypatch):
    """Prepared callback identity must preserve foreign additions and retain a failed exact rollback."""
    gui=gui_fixture();gui._disconnect_watchers();source=gui._color_text_widgets['node_color'];foreign=[];owned=None
    watch=param.parameterized.Parameters.watch;unwatch=param.parameterized.Parameters.unwatch
    primary=ValueError('acquire');cleanup=RuntimeError('rollback');armed=True
    def acquire(parameters,*args,**kwargs):
        nonlocal owned
        if parameters.self is source:
            owned=watch(parameters,*args,**kwargs)
            watch(parameters,lambda e:foreign.append(e.new),'value')
            raise primary
        return watch(parameters,*args,**kwargs)
    def release(parameters,watcher):
        if watcher is owned and armed:raise cleanup
        return unwatch(parameters,watcher)
    def leaves(error):
        return [leaf for child in error.exceptions for leaf in leaves(child)] if isinstance(error,BaseExceptionGroup) else [error]
    with monkeypatch.context() as scoped:
        scoped.setattr(param.parameterized.Parameters,'watch',acquire);scoped.setattr(param.parameterized.Parameters,'unwatch',release)
        with pytest.raises(BaseExceptionGroup) as caught:gui._install_watchers()
    faults=leaves(caught.value);assert primary in faults and cleanup in faults
    assert all(e is primary or e is cleanup for e in faults)
    armed=False;gui.close();gui.close()
    assert not any(w is owned for w in parameter_watchers(source))
    source.value='#234567';assert foreign==['#234567']


@pytest.mark.parametrize('after',[False,True])
@pytest.mark.parametrize('error_type',[RuntimeError,KeyboardInterrupt])
@pytest.mark.parametrize('existing_root',[False,True])
def test_r121_slider_rollback_enrolls_every_stage_before_cancellation(monkeypatch,after,error_type,existing_root):
    """A cancelled exact unwatch must not strand the initializer and wrapper stages."""
    from alg_graphs.slider_commits import SliderCommitInitializer
    gui=gui_fixture();service=gui._camera_slider_commits
    if existing_root:gui.view().get_root(Document())
    preserved=dict(service._models);captured=[];target=None
    build=SliderCommitInitializer._get_model;unwatch=param.parameterized.Parameters.unwatch
    primary=ValueError('model acquisition');cleanup=error_type('exact unwatch')
    def acquire(initializer,*args,**kwargs):
        nonlocal target
        result=build(initializer,*args,**kwargs)
        captured.append(initializer);target=next(w for w in parameter_watchers(initializer) if w.parameter_names==('commit',))
        raise primary
    def release(parameters,watcher):
        if watcher is target:
            if after:unwatch(parameters,watcher)
            raise cleanup
        return unwatch(parameters,watcher)
    def leaves(error):
        return [leaf for child in error.exceptions for leaf in leaves(child)] if isinstance(error,BaseExceptionGroup) else [error]
    with monkeypatch.context() as scoped:
        scoped.setattr(SliderCommitInitializer,'_get_model',acquire)
        scoped.setattr(param.parameterized.Parameters,'unwatch',release)
        with pytest.raises(BaseExceptionGroup) as caught:gui.view().get_root(Document())
    faults=leaves(caught.value)
    assert primary in faults and cleanup in faults and all(e is primary or e is cleanup for e in faults)
    assert captured and all(i.disposed and not i._models for i in captured)
    assert service._models==preserved
    gui.close();gui.close()
    assert not service._models and not service._initializers and not service._roots and not service._subscriptions and not service._cleanup_attempts
    assert not gui._cleanup_retries.pending_count
    assert all(not any(w.parameter_names==('commit',) for w in parameter_watchers(i)) for i in captured)


@pytest.mark.parametrize('after',[False,True])
def test_r121_public_close_finishes_independent_stages_after_cancellation(monkeypatch,after):
    """Public close retains the cancelled release and still retires renderer and model resources."""
    gui=gui_fixture();gui.view().get_root(Document());service=gui._camera_slider_commits;renderer=gui.vis;pane=gui._pane
    initializer=next(iter(service._initializers.values()))
    target=next(w for w in parameter_watchers(initializer) if w.parameter_names==('commit',))
    unwatch=param.parameterized.Parameters.unwatch;primary=KeyboardInterrupt('public close cancellation')
    def release(parameters,watcher):
        if watcher is target:
            if after:unwatch(parameters,watcher)
            raise primary
        return unwatch(parameters,watcher)
    with monkeypatch.context() as scoped:
        scoped.setattr(param.parameterized.Parameters,'unwatch',release)
        with pytest.raises(KeyboardInterrupt) as caught:gui.close()
    assert caught.value is primary
    assert gui.closed and renderer.closed and not pane._models
    assert initializer.disposed and not initializer._models and not service._models
    assert gui._cleanup_retries.pending_count==1
    gui.close();gui.close()
    assert not gui._cleanup_retries.pending_count and not service._roots


def test_r121_cleanup_inventory_is_enrolled_without_effect_and_deduplicates():
    from alg_graphs.lifecycle import CleanupErrors,CleanupRetries
    queue=CleanupRetries();events=[]
    class Resource:
        def release(self):events.append('released')
    resource=Resource()
    first=queue.add(resource.release)
    assert queue.add(resource.release) is first and not events and queue.pending_count==1
    errors=CleanupErrors();queue.retry(errors);queue.retry(errors);errors.raise_if_any()
    assert events==['released'] and not queue.pending_count


@pytest.mark.parametrize('ledger_name',['_subscriptions','_pane_subscriptions'])
@pytest.mark.parametrize('mode',['watch','click','change'])
@pytest.mark.parametrize('after',[False,True])
def test_r123_release_rejects_new_registration_before_native_effect(monkeypatch,ledger_name,mode,after):
    """A release provider cannot add a different owned route behind the clear snapshot."""
    gui=gui_fixture();gui._disconnect_watchers();ledger=getattr(gui,ledger_name)
    source=pn.widgets.TextInput();foreign=[];source.param.watch(lambda e:foreign.append(e.new),'value')
    button=gui._force3d_button;pane=gui._height_pane;model=pane.object
    before_watchers=list(parameter_watchers(source));before_clicks=list(parameter_watchers(button));before_changes=list(model._callbacks.get('value_throttled',[]))
    target=ledger.watch(source,lambda event:None,'value');unwatch=param.parameterized.Parameters.unwatch;rejected=[]
    def release(parameters,watcher):
        if watcher is target:
            if after:unwatch(parameters,watcher)
            try:
                if mode=='watch':ledger.watch(source,lambda event:None,'value')
                elif mode=='click':ledger.click(button,lambda event:None)
                else:ledger.change(pane,'value_throttled',lambda *args:None)
            except RuntimeError as error:
                assert 'releasing' in str(error);rejected.append(error)
            else:raise AssertionError('Release accepted a new owned registration')
            gui.close()
            if not after:return unwatch(parameters,watcher)
            return
        return unwatch(parameters,watcher)
    with monkeypatch.context() as scoped:
        scoped.setattr(param.parameterized.Parameters,'unwatch',release)
        with pytest.raises(RuntimeError,match='closed'):gui._install_watchers()
    gui.close();gui.close()
    assert len(rejected)==1 and gui.closed and not gui._watchers_installed
    assert not ledger._disconnectors and not ledger._callbacks and not gui._cleanup_retries.pending_count
    assert parameter_watchers(source)==before_watchers
    assert parameter_watchers(button)==before_clicks
    assert model._callbacks.get('value_throttled',[])==before_changes
    source.value='caller after close';assert foreign==['caller after close']


@pytest.mark.parametrize('close',[False,True])
@pytest.mark.parametrize('after',[False,True])
@pytest.mark.parametrize('error_type',[None,ValueError,KeyboardInterrupt])
def test_r123_inflight_registration_crossing_clear_is_rolled_back(monkeypatch,close,after,error_type):
    """Even without terminal close, clear invalidates an acquisition still inside its provider."""
    gui=gui_fixture();gui._disconnect_watchers();ledger=gui._subscriptions;source=pn.widgets.TextInput()
    watch=param.parameterized.Parameters.watch;captured=[];baseline=list(parameter_watchers(source))
    primary=error_type('late acquisition') if error_type else None
    def acquire(parameters,*args,**kwargs):
        if parameters.self is source:
            if after:captured.append(watch(parameters,*args,**kwargs))
            if close:gui.close()
            else:ledger.clear()
            if not after:captured.append(watch(parameters,*args,**kwargs))
            if primary:raise primary
            return captured[-1]
        return watch(parameters,*args,**kwargs)
    with monkeypatch.context() as scoped:
        scoped.setattr(param.parameterized.Parameters,'watch',acquire)
        with pytest.raises(error_type or RuntimeError) as caught:
            ledger.watch(source,lambda event:None,'value')
        if primary:assert caught.value is primary
        else:assert ('closed' if close else 'released during registration') in str(caught.value)
    assert not ledger._disconnectors and not ledger._callbacks and parameter_watchers(source)==baseline
    gui.close();gui.close();assert not gui._cleanup_retries.pending_count


@pytest.mark.parametrize('ledger_name',['_subscriptions','_pane_subscriptions'])
@pytest.mark.parametrize('after',[False,True])
@pytest.mark.parametrize('error_type',[ValueError,KeyboardInterrupt])
def test_r123_terminal_join_retains_outer_release_failure(monkeypatch,ledger_name,after,error_type):
    """A close joined inside clear must not forget a later failure in that still-running clear."""
    gui=gui_fixture();gui._disconnect_watchers();ledger=getattr(gui,ledger_name)
    source=pn.widgets.TextInput();foreign=[];source.param.watch(lambda e:foreign.append(e.new),'value')
    target=ledger.watch(source,lambda event:None,'value')
    unwatch=param.parameterized.Parameters.unwatch;primary=error_type('outer exact release')
    def release(parameters,watcher):
        if watcher is target:
            if after:unwatch(parameters,watcher)
            gui.close()
            raise primary
        return unwatch(parameters,watcher)
    with monkeypatch.context() as scoped:
        scoped.setattr(param.parameterized.Parameters,'unwatch',release)
        with pytest.raises(error_type) as caught:gui._install_watchers()
    assert caught.value is primary and gui.closed and ledger._disconnectors
    assert gui._cleanup_retries.pending_count==1
    gui.close();gui.close()
    assert not ledger._disconnectors and not ledger._callbacks and not gui._cleanup_retries.pending_count
    assert not any(w is target for w in parameter_watchers(source))
    source.value='caller after joined failure';assert foreign==['caller after joined failure']


@pytest.mark.parametrize('mode',['watch','click','change'])
@pytest.mark.parametrize('error_type',[ValueError,KeyboardInterrupt])
@pytest.mark.parametrize('release_after',[False,True])
def test_r124_failed_registration_is_inert_before_physical_release(monkeypatch,mode,error_type,release_after):
    """Failed registration stays retired while exact unwatch is pending and after provider repair."""
    gui=gui_fixture();gui._disconnect_watchers();captured=[];foreign=[]
    primary=error_type('registration');cleanup=RuntimeError('release')
    if mode in ('watch','click'):
        source=gui._color_text_widgets['node_color'] if mode=='watch' else gui._force3d_button
        parameter='value' if mode=='watch' else 'clicks'
        source.param.watch(lambda e:foreign.append(e.new),parameter)
        register=param.parameterized.Parameters.watch;unregister=param.parameterized.Parameters.unwatch
        def emit(value):
            if mode=='watch':source.value=value
            else:source.clicks+=1
        def acquire(parameters,*args,**kwargs):
            if parameters.self is source:
                captured.append(register(parameters,*args,**kwargs));emit('#123456');raise primary
            return register(parameters,*args,**kwargs)
        def release(parameters,watcher):
            if any(watcher is w for w in captured):
                if release_after:unregister(parameters,watcher)
                raise cleanup
            return unregister(parameters,watcher)
        target=param.parameterized.Parameters;add='watch';remove='unwatch'
    else:
        source=gui._height_pane.object
        source.on_change('value_throttled',lambda a,o,n:foreign.append(n))
        register=type(source).on_change;unregister=type(source).remove_on_change
        def emit(value):source.trigger('value_throttled',source.value,source.value+10)
        def acquire(model,name,*callbacks):
            if model is source and name=='value_throttled':
                register(model,name,*callbacks);captured.extend(callbacks);emit(None);raise primary
            return register(model,name,*callbacks)
        def release(model,name,*callbacks):
            if model is source and any(any(c is owned for owned in captured) for c in callbacks):
                if release_after:unregister(model,name,*callbacks)
                raise cleanup
            return unregister(model,name,*callbacks)
        target=type(source);add='on_change';remove='remove_on_change'
    before=(gui.vis.node_color,gui.force_3d,gui.height)
    def leaves(error):return [leaf for child in error.exceptions for leaf in leaves(child)] if isinstance(error,BaseExceptionGroup) else [error]
    with monkeypatch.context() as scoped:
        scoped.setattr(target,add,acquire);scoped.setattr(target,remove,release)
        with pytest.raises(BaseExceptionGroup) as caught:gui._install_watchers()
    faults=leaves(caught.value);assert primary in faults and cleanup in faults
    assert all(e is primary or e is cleanup for e in faults)
    assert not gui._watchers_installed
    emit('#234567')
    assert (gui.vis.node_color,gui.force_3d,gui.height)==before and len(foreign)==2
    gui._install_watchers();emit('#345678')
    if mode=='watch':assert gui.vis.node_color=='#345678'
    elif mode=='click':assert gui.force_3d!=before[1]
    else:assert gui.height!=before[2]
    assert len(foreign)==3
    gui.close();gui.close();assert not gui._cleanup_retries.pending_count


@pytest.mark.parametrize('error_type',[RuntimeError,KeyboardInterrupt])
def test_r124_clear_retires_all_callbacks_before_first_release(monkeypatch,error_type):
    """A release provider cannot dispatch still-registered siblings or resurrect a failed route."""
    source=pn.widgets.TextInput();ledger=_Subscriptions();events=[];foreign=[]
    source.param.watch(lambda e:foreign.append(e.new),'value')
    ledger.watch(source,lambda e:events.append('first'),'value')
    last=ledger.watch(source,lambda e:events.append('last'),'value')
    source.value='active';assert events==['first','last'];events.clear()
    unwatch=param.parameterized.Parameters.unwatch;primary=error_type('release')
    def release(parameters,watcher):
        if watcher is last:source.value='during release';raise primary
        return unwatch(parameters,watcher)
    with monkeypatch.context() as scoped:
        scoped.setattr(param.parameterized.Parameters,'unwatch',release)
        with pytest.raises(error_type) as caught:ledger.clear()
    assert caught.value is primary
    source.value='after repair before retry';assert not events
    ledger.clear();ledger.clear();assert not ledger._disconnectors
    assert foreign==['active','during release','after repair before retry']


@pytest.mark.parametrize('mode',['watch','click','change'])
def test_r124_delivery_starts_only_after_registration_returns(monkeypatch,mode):
    """Acquisition-time events are ignored; a successful registration then delivers normally."""
    from alg_graphs.subscriptions import _OwnedBokeh
    from bokeh.models import Slider
    ledger=_Subscriptions();events=[]
    if mode=='watch':
        source=pn.widgets.TextInput();native=param.parameterized.Parameters.watch
        def acquire(parameters,*args,**kwargs):
            result=native(parameters,*args,**kwargs)
            if parameters.self is source:source.value='during'
            return result
        monkeypatch.setattr(param.parameterized.Parameters,'watch',acquire)
        ledger.watch(source,lambda e:events.append(e.new),'value');assert not events
        source.value='after'
    elif mode=='click':
        source=pn.widgets.Button();native=source.on_click
        def acquire(callback):
            result=native(callback);source.clicks+=1;return result
        monkeypatch.setattr(source,'on_click',acquire)
        ledger.click(source,lambda e:events.append('after'));assert not events
        source.clicks+=1
    else:
        source=Slider(start=0,end=10,value=1);pane=_OwnedBokeh(source);native=type(source).on_change
        def acquire(model,name,*callbacks):
            result=native(model,name,*callbacks)
            if model is source:source.trigger('value_throttled',1,2)
            return result
        monkeypatch.setattr(type(source),'on_change',acquire)
        ledger.change(pane,'value_throttled',lambda *e:events.append('after'));assert not events
        source.trigger('value_throttled',1,3)
    assert events==['after'];ledger.clear()


@pytest.mark.parametrize('mounted',[False,True])
@pytest.mark.parametrize('after',[False,True])
@pytest.mark.parametrize('error_type',[RuntimeError,KeyboardInterrupt])
def test_r125_close_discovery_failure_keeps_complete_retry_inventory(monkeypatch,mounted,after,error_type):
    """Discovery failure must leave independent graph retirement complete and public retry resumable."""
    gui=gui_fixture();layout=gui.view()
    if mounted:layout.get_root(Document())
    renderer=gui.vis;pane=gui._pane;controls=gui.controls;native=type(controls).select;primary=error_type('discovery')
    def discover(component,*args,**kwargs):
        if component is controls:
            if after:native(component,*args,**kwargs)
            raise primary
        return native(component,*args,**kwargs)
    def leaves(error):return [leaf for child in error.exceptions for leaf in leaves(child)] if isinstance(error,BaseExceptionGroup) else [error]
    with monkeypatch.context() as scoped:
        scoped.setattr(type(controls),'select',discover)
        with pytest.raises(BaseException) as caught:gui.close()
    assert all(error is primary for error in leaves(caught.value))
    assert gui.closed and renderer.closed and gui.vis is None
    assert gui._cleanup_retries.pending_count>0
    gui.close();gui.close()
    assert not gui._cleanup_retries.pending_count and not pane._models and not layout._models
    assert not controls._models


@pytest.mark.parametrize('metadata',['constant','readonly'])
@pytest.mark.parametrize('mounted',[False,True])
def test_r125_locked_widget_does_not_block_model_disposal(metadata,mounted):
    """Ordinary Param metadata must not strand the graph behind a terminal closed latch."""
    gui=gui_fixture();layout=gui.view()
    if mounted:layout.get_root(Document())
    renderer=gui.vis;pane=gui._pane
    widget=next(w for w in gui.controls.select(pn.widgets.Widget) if getattr(w,'label',None)=='Node size')
    previous=getattr(widget.param.disabled,metadata);setattr(widget.param.disabled,metadata,True)
    try:
        with pytest.raises(TypeError):gui.close()
        assert gui.closed and renderer.closed and not pane._models and not layout._models
        assert gui._cleanup_retries.pending_count==1
    finally:setattr(widget.param.disabled,metadata,previous)
    gui.close();gui.close()
    assert not gui._cleanup_retries.pending_count and widget.disabled


@pytest.mark.parametrize('after',[False,True])
def test_r125_close_retains_later_owned_provider_failure(monkeypatch,after):
    """A completed GUI release must not drop a failed late owner before public retry."""
    gui=gui_fixture();layout=gui.view();layout.get_root(Document());pane=gui._pane;renderer=gui.vis
    native=pane.close;primary=RuntimeError('pane close');calls=[]
    def close():
        calls.append('failed')
        if after:native()
        raise primary
    with monkeypatch.context() as scoped:
        scoped.setattr(pane,'close',close)
        with pytest.raises(RuntimeError) as caught:gui.close()
    assert caught.value is primary and renderer.closed and gui.vis is None
    gui.close();gui.close()
    assert calls==['failed'] and pane._disposed and not pane._models and not layout._models
    assert not gui._cleanup_retries.pending_count



def _r130_resources(mode):
    from alg_graphs import GraphVisualization
    gui=gui_fixture() if mode=='gui' else None
    renderer=gui.vis if gui is not None else GraphVisualization(nx.path_graph(3),pos={i:(float(i),0.,.2*i) for i in range(3)})
    pane=renderer.view();pane.get_root(Document())
    if gui is not None:gui.view().get_root(Document())
    return (gui if gui is not None else renderer if mode=='renderer' else pane),renderer,pane


def _cleanup_error_leaves(error):
    return [leaf for child in error.exceptions for leaf in _cleanup_error_leaves(child)] if isinstance(error,BaseExceptionGroup) else [error]


@pytest.mark.parametrize('mode',['pane','renderer','gui'])
@pytest.mark.parametrize('boundary',['method','native-hook'])
@pytest.mark.parametrize('after',[False,True])
@pytest.mark.parametrize('error_type',[RuntimeError,KeyboardInterrupt])
def test_r130_nested_close_resumes_exact_figure_hook_release(monkeypatch,mode,boundary,after,error_type):
    """A terminal child retains unfinished figure hooks; repaired public close resumes exact ownership."""
    closer,renderer,pane=_r130_resources(mode);figure=renderer.fig;entries=list(pane._figure_links);assert len(entries)==7
    primary=error_type('figure release');calls=[]
    with monkeypatch.context() as scoped:
        if boundary=='method':
            native=pane._restore_figure_links
            def release():
                calls.append('effect')
                if after:native()
                raise primary
            scoped.setattr(pane,'_restore_figure_links',release)
        else:
            target,name,original,installed=entries[0];native=type(figure).__setattr__
            def release(instance,key,value):
                if instance is target and key==name and value is original:
                    calls.append('effect')
                    if after:native(instance,key,value)
                    raise primary
                return native(instance,key,value)
            scoped.setattr(type(figure),'__setattr__',release)
        with pytest.raises(BaseException) as caught:closer.close()
        assert all(e is primary for e in _cleanup_error_leaves(caught.value))
    assert pane._disposed and not pane.visible and pane.object is None and not pane._models
    if mode!='pane':assert renderer.closed and renderer.fig is None and renderer._builder is None
    # Preserve a caller replacement of an exact installed method after failure.
    caller=lambda *args,**kwargs:None
    setattr(figure,entries[-1][1],caller)
    closer.close();closer.close()
    assert not getattr(getattr(closer,"_cleanup_retries",None),"pending_count",0) and not getattr(getattr(pane,"_cleanup_retries",None),"pending_count",0)
    assert not pane._figure_links and pane._figure is None and not pane._models
    assert all(getattr(f,n) is not installed for f,n,original,installed in entries)
    assert getattr(figure,entries[-1][1]) is caller
    assert calls==['effect']
    renderer.close()


@pytest.mark.parametrize('mode',['pane','renderer','gui'])
@pytest.mark.parametrize('boundary',['mount','source'])
@pytest.mark.parametrize('after',[False,True])
@pytest.mark.parametrize('error_type',[RuntimeError,KeyboardInterrupt])
def test_r130_nested_close_retries_native_model_and_buffer_release(monkeypatch,mode,boundary,after,error_type):
    """Model-root ownership and source buffers survive provider failure even after independent release removes the mount."""
    closer,renderer,pane=_r130_resources(mode);model=next(iter(pane._plot_models.values()))[0]
    source=next(s for s in model.data_sources if s.data);primary=error_type('native model release')
    with monkeypatch.context() as scoped:
        if boundary=='mount':
            native=pane._mounts.dispose
            def release(component):
                if after:native(component)
                raise primary
            scoped.setattr(pane._mounts,'dispose',release)
        else:
            native=type(source).__setattr__
            def release(instance,name,value):
                if instance is source and name=='data' and not value:
                    if after:native(instance,name,value)
                    raise primary
                return native(instance,name,value)
            scoped.setattr(type(source),'__setattr__',release)
        with pytest.raises(BaseException) as caught:closer.close()
        assert all(e is primary for e in _cleanup_error_leaves(caught.value))
    assert pane._disposed and not pane.visible
    closer.close();closer.close()
    assert not pane._models and not pane._plot_models and not pane._camera_wrappers and not pane._camera_initializers
    assert not source.data and not model.data_sources and not model.data and not model.layout
    assert not getattr(getattr(closer,"_cleanup_retries",None),"pending_count",0) and not getattr(getattr(pane,"_cleanup_retries",None),"pending_count",0)
    renderer.close()


@pytest.mark.parametrize('mode',['renderer','gui'])
@pytest.mark.parametrize('metadata',['constant','readonly'])
def test_r130_renderer_parameter_reset_failure_retains_only_unfinished_state(mode,metadata):
    """A locked terminal renderer parameter cannot skip independent graph/model/buffer disposal."""
    closer,renderer,pane=_r130_resources(mode);renderer.node_color='#123456';parameter=renderer.param.node_color
    previous=getattr(parameter,metadata);setattr(parameter,metadata,True)
    try:
        with pytest.raises(TypeError):closer.close()
        assert renderer.closed and renderer.fig is None and renderer._builder is None and not pane._models
    finally:setattr(parameter,metadata,previous)
    closer.close();closer.close();assert renderer.node_color==type(renderer).param.node_color.default
    assert not getattr(getattr(closer,"_cleanup_retries",None),"pending_count",0)


@pytest.mark.parametrize('mode',['pane','renderer','gui'])
@pytest.mark.parametrize('error_type',[RuntimeError,KeyboardInterrupt])
def test_r130_repaired_close_collects_pane_while_caller_keeps_figure(monkeypatch,mode,error_type):
    """Released figure hooks no longer retain a disposed pane through a caller-owned Figure."""
    import gc,weakref
    def release_owner():
        closer,renderer,pane=_r130_resources(mode);figure=renderer.fig;target,name,original,installed=pane._figure_links[0]
        primary=error_type('native figure release');native=type(figure).__setattr__
        def release(instance,key,value):
            if instance is target and key==name and value is original:raise primary
            return native(instance,key,value)
        with monkeypatch.context() as scoped:
            scoped.setattr(type(figure),'__setattr__',release)
            with pytest.raises(BaseException):closer.close()
        closer.close();closer.close();renderer.close();primary.__traceback__=None
        return weakref.ref(pane),figure
    reference,figure=release_owner();gc.collect()
    assert reference() is None and len(figure.data)>0



class _PhysicalReleaseReference:
    """Track terminal state, physical effects and acknowledgement independently."""
    def __init__(self,resource,after):
        self.resource,self.after=resource,after
        self.terminal=False;self.released=dict(hooks=False,buffers=False,models=False,callbacks=False)
        self.acknowledged=False
        self.callback_attempts=0

    def close(self,broken):
        if self.resource=='callbacks' and not self.released['callbacks']:
            self.callback_attempts+=1
        self.terminal=True
        for name in self.released:
            if name!=self.resource:self.released[name]=True
        if self.released[self.resource] or not broken:
            self.released[self.resource]=True;self.acknowledged=True
            return False
        if self.after:self.released[self.resource]=True
        return True


def _bounded_release_programs(broken=True,attempts=0,completed_calls=0,prefix=()):
    if len(prefix)>5:raise AssertionError('Release protocol bound exceeded')
    if broken:
        if attempts<2:yield from _bounded_release_programs(True,attempts+1,0,(*prefix,'close'))
        if attempts:yield from _bounded_release_programs(False,attempts,0,(*prefix,'repair'))
    else:
        if completed_calls:yield prefix
        if completed_calls<2:yield from _bounded_release_programs(False,attempts,completed_calls+1,(*prefix,'close'))


_RELEASE_PROGRAMS=list(_bounded_release_programs())


def test_r131_release_grammar_has_four_unique_bounded_programs():
    """Generate legal fault/retry/repair histories rather than arbitrary invalid operation products."""
    assert len(_RELEASE_PROGRAMS)==len(set(_RELEASE_PROGRAMS))==4
    assert all(len(program)<=5 and program[0]=='close' and program[-1]=='close' for program in _RELEASE_PROGRAMS)


@pytest.mark.parametrize(('mode','resource'),
    [(mode,resource) for mode in ['pane','renderer','gui'] for resource in ['hooks','buffers','callbacks']]
    + [('gui-layout','callbacks')])
@pytest.mark.parametrize('after',[False,True])
@pytest.mark.parametrize('error_type',[RuntimeError,KeyboardInterrupt])
@pytest.mark.parametrize('program',_RELEASE_PROGRAMS,ids=lambda program:'/'.join(program))
def test_r131_physical_release_reference_matches_bounded_public_histories(monkeypatch,mode,resource,after,error_type,program):
    """Compare each public close boundary with physical resources, not only terminal flags or a drained parent journal."""
    closer,renderer,pane=_r130_resources('gui' if mode=='gui-layout' else mode);figure=renderer.fig;entries=list(pane._figure_links)
    model=next(iter(pane._plot_models.values()))[0];sources=list(model.data_sources)
    target,name,original,installed=entries[0]
    source=next(item for item in sources if item.data)
    surface=closer.view() if mode=='gui-layout' else pane
    root,doc,callback=next(iter(surface._mounts.roots.values()))
    foreign=lambda context:None;doc.on_session_destroyed(foreign)
    primary=error_type('bounded release');broken=True;callback_attempts=[]
    oracle=_PhysicalReleaseReference(resource,after)
    watched=figure if resource=='hooks' else doc if resource=='callbacks' else source
    native=type(watched).__setattr__
    def release(instance,key,value):
        if resource=='hooks':
            owned=instance is target and key==name and value is original
        elif resource=='callbacks':
            owned=instance is doc and key=='session_destroyed_callbacks' and callback in doc.session_destroyed_callbacks and callback not in value
        else:
            owned=instance is source and key=='data' and not value
        if resource=='callbacks' and owned:callback_attempts.append(callback)
        if owned and broken:
            if after:native(instance,key,value)
            raise primary
        return native(instance,key,value)
    with monkeypatch.context() as scoped:
        scoped.setattr(type(watched),'__setattr__',release)
        for action in program:
            if action=='repair':broken=False;continue
            failed=oracle.close(broken)
            if failed:
                with pytest.raises(BaseException) as caught:closer.close()
                assert all(e is primary for e in _cleanup_error_leaves(caught.value))
            else:closer.close()
            actual=dict(hooks=all(getattr(f,n) is not installed for f,n,original,installed in entries),
                        buffers=not any(item.data for item in sources),models=not pane._models,callbacks=callback not in doc.session_destroyed_callbacks)
            assert pane._disposed==oracle.terminal and actual==oracle.released,(program,action,actual)
            if resource=='callbacks':assert len(callback_attempts)==oracle.callback_attempts,(program,action,callback_attempts)
            if hasattr(closer,'_cleanup_retries'):
                assert bool(closer._cleanup_retries.pending_count)==(not oracle.acknowledged)
    assert oracle.acknowledged and all(oracle.released.values())
    assert not pane._figure_links and not pane._models and foreign in doc.session_destroyed_callbacks
    renderer.close()



@pytest.mark.parametrize('mode',['renderer','gui'])
@pytest.mark.parametrize('error_type',[RuntimeError,KeyboardInterrupt])
def test_r131_completed_child_acknowledgement_preserves_idempotent_parent_retry(monkeypatch,mode,error_type):
    """A failing observer after complete child close is reported once, while acknowledged physical release is not repeated."""
    closer,renderer,pane=_r130_resources(mode);native=pane.close;primary=error_type('after completed child');calls=[]
    def close():
        calls.append('observer');native();raise primary
    monkeypatch.setattr(pane,'close',close)
    with pytest.raises(error_type) as caught:closer.close()
    assert caught.value is primary
    assert renderer.closed and renderer.fig is None and not pane._models and not pane._figure_links
    subsequent_error=None
    try:closer.close();closer.close()
    except BaseException as error:subsequent_error=error
    assert subsequent_error is None, f'Replayed completed child: {subsequent_error!r}'
    assert calls==['observer'] and renderer._cleanup_complete and not closer._cleanup_retries.pending_count




@pytest.mark.parametrize('topology',['renderer','gui-linked','gui-owned'])
@pytest.mark.parametrize('after',[False,True])
@pytest.mark.parametrize('error_type',[RuntimeError,KeyboardInterrupt])
def test_r131_reentrant_parent_close_retains_child_until_acknowledged(monkeypatch,topology,after,error_type):
    """An in-flight child's no-op reentrant return cannot acknowledge unfinished release to its parent or GUI inventory."""
    closer,renderer,linked=_r130_resources('renderer' if topology=='renderer' else 'gui')
    pane=closer._pane if topology=='gui-owned' else linked
    figure=renderer.fig;primary=error_type('outer child release');armed=True;source_calls=[]
    if topology=='gui-owned':
        model=next(iter(pane._plot_models.values()))[0];source=next(item for item in model.data_sources if item.data)
        target=source;name='data';original=None;native=type(source).__setattr__
    else:
        target,name,original,installed=pane._figure_links[0];native=type(figure).__setattr__
    def release(instance,key,value):
        nonlocal armed
        owned=instance is target and key==name and (not value if topology=='gui-owned' else value is original)
        if owned and topology=='gui-owned':source_calls.append('source')
        if armed and owned:
            armed=False
            if after:native(instance,key,value)
            closer.close()
            raise primary
        return native(instance,key,value)
    with monkeypatch.context() as scoped:
        scoped.setattr(type(target),'__setattr__',release)
        with pytest.raises(error_type) as caught:pane.close()
        assert caught.value is primary
        if topology=='gui-owned':
            assert source_calls==['source']
            assert bool(source.data)==(not after)
    assert renderer.closed and pane._disposed
    closer.close();closer.close()
    assert not pane._figure_links and not pane._models
    if topology=='gui-owned':assert not source.data
    assert pane._cleanup_complete and renderer._cleanup_complete
    assert not closer._cleanup_retries.pending_count


@pytest.mark.parametrize('mode',['pane','renderer','gui'])
@pytest.mark.parametrize('after',[False,True])
@pytest.mark.parametrize('error_type',[RuntimeError,KeyboardInterrupt])
def test_r132_public_close_retries_exact_session_callback_removal(monkeypatch,mode,after,error_type):
    """Failed unregister keeps its exact callback owned until public retry observes removal."""
    closer,renderer,pane=_r130_resources(mode)
    root,doc,owned=next(iter(pane._mounts.roots.values()))
    foreign=lambda context:None
    doc.on_session_destroyed(foreign)
    native=type(doc).__setattr__;primary=error_type('session callback release')
    def release(instance,name,value):
        if instance is doc and name=='session_destroyed_callbacks' and owned not in value:
            if after:native(instance,name,value)
            raise primary
        return native(instance,name,value)
    with monkeypatch.context() as patch:
        patch.setattr(type(doc),'__setattr__',release)
        with pytest.raises(BaseException) as caught:closer.close()
        assert all(e is primary for e in _cleanup_error_leaves(caught.value))
        assert owned in doc.session_destroyed_callbacks if not after else owned not in doc.session_destroyed_callbacks
    closer.close();closer.close()
    assert owned not in doc.session_destroyed_callbacks
    assert foreign in doc.session_destroyed_callbacks
    assert pane._cleanup_complete and not closer._cleanup_retries.pending_count
    renderer.close()


@pytest.mark.parametrize(('late','registration_error'),[(False,True),(True,False),(True,True)])
@pytest.mark.parametrize('after',[False,True])
@pytest.mark.parametrize('error_type',[RuntimeError,KeyboardInterrupt])
def test_r132_registration_rollback_retains_exact_callback_until_repair(monkeypatch,late,registration_error,after,error_type):
    """Late registration after reentrant disposal and failed acquisition rollback retain unregister work."""
    from alg_graphs.lifecycle import _Mounts
    component=pn.Row();doc=Document();root=component.get_root(doc);mounts=_Mounts()
    foreign=lambda context:None;doc.on_session_destroyed(foreign)
    native_register=doc.on_session_destroyed;native_set=type(doc).__setattr__
    primary=error_type('registration');release_error=error_type('unregister');owned=[]
    def register(callback):
        owned.append(callback)
        if late:mounts.dispose(component)
        native_register(callback)
        if registration_error:raise primary
    def release(instance,name,value):
        if instance is doc and name=='session_destroyed_callbacks' and owned and owned[0] not in value:
            if after:native_set(instance,name,value)
            raise release_error
        return native_set(instance,name,value)
    with monkeypatch.context() as patch:
        patch.setattr(doc,'on_session_destroyed',register)
        patch.setattr(type(doc),'__setattr__',release)
        with pytest.raises(BaseException) as caught:mounts.add(root,doc,component)
        errors=_cleanup_error_leaves(caught.value)
        assert release_error in errors and (not registration_error or primary in errors)
    mounts.dispose(component);mounts.dispose(component)
    assert foreign in doc.session_destroyed_callbacks and owned[0] not in doc.session_destroyed_callbacks
    assert not mounts.roots and not mounts._callback_retries.pending_count and not mounts._dispose_retries.pending_count


@pytest.mark.parametrize('boundary',['layout-mount','accessibility'])
@pytest.mark.parametrize('mounted',[False,True])
@pytest.mark.parametrize('after',[False,True])
@pytest.mark.parametrize('error_type',[RuntimeError,KeyboardInterrupt])
@pytest.mark.parametrize('repair',['replacement','state'])
def test_r134_gui_close_resolves_repaired_owned_layout_methods(monkeypatch,boundary,mounted,after,error_type,repair):
    """Public GUI retry uses repaired current providers and drains completed ownership without journal edits."""
    owner=gui_fixture();layout=owner.view()
    if mounted:layout.get_root(Document())
    target,name=(layout._mounts,'dispose') if boundary=='layout-mount' else (layout,'_release_accessibility')
    native=getattr(target,name);primary=error_type('temporary layout provider');broken=True;failures=[]
    def release(*args,**kwargs):
        if broken:
            failures.append('error')
            if after:native(*args,**kwargs)
            raise primary
        return native(*args,**kwargs)
    monkeypatch.setattr(target,name,release)
    with pytest.raises(BaseException) as caught:owner.close()
    assert all(e is primary for e in _cleanup_error_leaves(caught.value))
    first=len(failures);assert first and owner.closed and owner._cleanup_retries.pending_count
    if repair=='replacement':monkeypatch.setattr(target,name,native)
    else:broken=False
    recovery_error=None
    try:owner.close();owner.close()
    except BaseException as error:recovery_error=error
    assert recovery_error is None, f'Replayed failed provider: {recovery_error!r}'
    assert len(failures)==first and not owner._cleanup_retries.pending_count
    assert not layout._models and not layout._mounts.roots and not layout._accessibility_initializers and not layout._accessibility_watchers


class _ProviderReleaseReference:
    """Physical accessibility release and stage acknowledgement are separate facts."""
    def __init__(self,after):
        self.after=after
        self.terminal=False
        self.physical=False
        self.acknowledged=False
        self.broken=True

    def close(self):
        self.terminal=True
        if self.acknowledged:return False
        if not self.broken:
            self.physical=True;self.acknowledged=True
            return False
        if self.after:self.physical=True
        return True

    def repair(self):
        self.broken=False


@pytest.mark.parametrize('after',[False,True])
@pytest.mark.parametrize('error_type',[RuntimeError,KeyboardInterrupt])
@pytest.mark.parametrize('repair',['replacement','state'])
@pytest.mark.parametrize('program',_RELEASE_PROGRAMS,ids=lambda program:'/'.join(program))
def test_r135_provider_reference_matches_public_retry_histories(monkeypatch,after,error_type,repair,program):
    """Bounded close/repair histories distinguish physical effects, method replacement and acknowledgement."""
    owner=gui_fixture();layout=owner.view();layout.get_root(Document())
    native=layout._release_accessibility;primary=error_type('bounded provider');broken=True
    reference=_ProviderReleaseReference(after)
    assert layout._accessibility_initializers and layout._accessibility_watchers
    def release(*args,**kwargs):
        if broken:
            if after:native(*args,**kwargs)
            raise primary
        return native(*args,**kwargs)
    monkeypatch.setattr(layout,'_release_accessibility',release)
    for action in program:
        if action=='repair':
            reference.repair()
            if repair=='replacement':monkeypatch.setattr(layout,'_release_accessibility',native)
            else:broken=False
            continue
        expected_failure=reference.close();error=None
        try:owner.close()
        except BaseException as caught:error=caught
        assert (error is not None)==expected_failure,(program,action,error)
        if error is not None:assert all(e is primary for e in _cleanup_error_leaves(error))
        physical=not layout._accessibility_initializers and not layout._accessibility_watchers
        assert physical==reference.physical and owner.closed==reference.terminal
        assert bool(owner._cleanup_retries.pending_count)==(not reference.acknowledged)
    assert reference.acknowledged and reference.physical
    assert not layout._models and not layout._mounts.roots


@pytest.mark.parametrize('mode',['pane','renderer','gui','gui-layout'])
@pytest.mark.parametrize('after',[False,True])
@pytest.mark.parametrize('error_type',[RuntimeError,KeyboardInterrupt])
def test_r137_callback_removal_has_one_physical_attempt_per_public_close(monkeypatch,mode,after,error_type):
    """Nested cleanup stages share one callback attempt, retain one error and resume only unfinished removal."""
    if mode=='gui-layout':
        closer=gui_fixture();renderer=closer.vis;surface=closer.view();surface.get_root(Document())
    else:
        closer,renderer,surface=_r130_resources(mode)
    root,doc,callback=next(iter(surface._mounts.roots.values()))
    foreign=lambda context:None;doc.on_session_destroyed(foreign)
    native=type(doc).__setattr__;primary=error_type('one physical release');calls=[]
    def release(instance,name,value):
        if instance is doc and name=='session_destroyed_callbacks' and callback in doc.session_destroyed_callbacks and callback not in value:
            calls.append(callback)
            if after:native(instance,name,value)
            raise primary
        return native(instance,name,value)
    with monkeypatch.context() as patch:
        patch.setattr(type(doc),'__setattr__',release)
        with pytest.raises(BaseException) as caught:closer.close()
        leaves=_cleanup_error_leaves(caught.value)
        assert all(e is primary for e in leaves)
    first_calls=len(calls)
    closer.close();closer.close()
    assert callback not in doc.session_destroyed_callbacks and foreign in doc.session_destroyed_callbacks
    assert not surface._models and not surface._mounts.roots and not closer._cleanup_retries.pending_count
    renderer.close()
    assert first_calls==1 and len(leaves)==1,(mode,after,first_calls,len(leaves))


@pytest.mark.parametrize('error_type',[RuntimeError,KeyboardInterrupt])
def test_r137_independent_callbacks_are_each_attempted_once_and_errors_preserved(monkeypatch,error_type):
    """A shared physical pass does not suppress independent callback errors or foreign callbacks."""
    owner=gui_fixture();renderer=owner.vis;layout=owner.view();doc=Document();layout.get_root(doc)
    callbacks=[next(iter(component._mounts.roots.values()))[2] for component in [layout,owner._pane]]
    assert len(set(callbacks))==2
    errors={callback:error_type(f'callback {i}') for i,callback in enumerate(callbacks)}
    calls={callback:0 for callback in callbacks};native=type(doc).__setattr__
    foreign=lambda context:None;doc.on_session_destroyed(foreign)
    def release(instance,name,value):
        if instance is doc and name=='session_destroyed_callbacks':
            for callback in callbacks:
                if callback in doc.session_destroyed_callbacks and callback not in value:
                    calls[callback]+=1
                    raise errors[callback]
        return native(instance,name,value)
    with monkeypatch.context() as patch:
        patch.setattr(type(doc),'__setattr__',release)
        with pytest.raises(BaseException) as caught:owner.close()
        leaves=_cleanup_error_leaves(caught.value)
    owner.close();owner.close()
    assert set(leaves)==set(errors.values()) and len(leaves)==2
    assert all(count==1 for count in calls.values())
    assert all(callback not in doc.session_destroyed_callbacks for callback in callbacks)
    assert foreign in doc.session_destroyed_callbacks and not owner._cleanup_retries.pending_count
    assert renderer.closed


@pytest.mark.parametrize('error_type',[RuntimeError,KeyboardInterrupt])
def test_r137_cleanup_pass_clears_attempts_and_restarts_in_inherited_context(error_type):
    """Cancellation clears physical-pass references; a delayed inherited context starts a fresh pass."""
    from contextvars import copy_context
    from alg_graphs.lifecycle import CleanupErrors, CleanupRetries, cleanup_pass, _active_cleanup_pass
    journal=CleanupRetries(once_per_cleanup=True);primary=error_type('release');calls=[]
    def release():calls.append('attempt');raise primary
    with pytest.raises(error_type):
        with cleanup_pass() as first:
            inherited=copy_context()
            with cleanup_pass() as nested:assert nested is first
            errors=CleanupErrors(catch=BaseException)
            assert journal.run(errors,release) is CleanupRetries._DEFERRED
            assert journal.run(errors,release) is CleanupRetries._DEFERRED
            errors.raise_if_any()
    assert calls==['attempt'] and not first.active and not first.attempted
    assert _active_cleanup_pass.get() is None
    def delayed():
        with cleanup_pass() as second:
            assert second is not first and second.active
            errors=CleanupErrors(catch=BaseException);journal.run(errors,release)
            assert errors.errors==[primary]
        assert not second.active and not second.attempted
    inherited.run(delayed)
    assert calls==['attempt','attempt'] and _active_cleanup_pass.get() is None
