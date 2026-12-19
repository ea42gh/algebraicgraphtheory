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
