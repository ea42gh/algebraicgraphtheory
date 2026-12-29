import param
from alg_graphs.widget_compat import set_widget_label

def commit_size(widget,value):
    with param.edit_constant(widget):widget.value_throttled=value

import panel as pn
if 'r168' in pn.state.session_args:
    import json,networkx as nx
    from html import escape
    from pathlib import Path
    from types import MethodType
    import importlib
    from alg_graphs import GraphVisualizationGUI
    pn.extension('plotly')
    dimension=int(pn.state.session_args.get('dimension',[b'2'])[0])
    field=pn.state.session_args.get('field',[b'height'])[0].decode()
    boundary=pn.state.session_args.get('boundary',[b'object'])[0].decode()
    gui=GraphVisualizationGUI(nx.path_graph(3),pos={i:(float(i),float(i%2),.2*i)[:dimension] for i in range(3)},force_3d=dimension==3,height=500,width=620)
    original_size=int(getattr(gui,field));foreign=[];failed=[False];capture=[0]
    pane=next(p for p in gui.view().select(pn.pane.Plotly) if p.object is gui.vis.fig)
    state=pn.pane.HTML('')
    def report(event=None):
        packet=dict(dimension=dimension,parameter=getattr(gui,field),figure=getattr(gui.vis.fig.layout,field),pane=getattr(pane,field),cache=gui._last_size[0 if field=='height' else 1],sequence=max(gui._slider_interactions.values(),default=0),pending=gui._gui_publish_pending,ready=bool(foreign),failed=failed[0],capture=capture[0])
        state.object='<pre data-r168-state data-viewer-state>'+escape(json.dumps(packet))+'</pre>'
    action=pn.widgets.Button(name='Fail one publication')
    def fail_size(event):
        primary=RuntimeError('controlled public pane observer')
        def fail(event):raise primary
        watched,parameter=(pane,'object') if boundary=='object' else (getattr(gui,'_'+field+'_widget'),'value')
        watcher=watched.param.watch(fail,parameter)
        try:
            try:setattr(gui,field,original_size+1)
            except RuntimeError as error:
                if error is not primary:raise
                failed[0]=True
            else:raise AssertionError('Expected observer failure')
        finally:watched.param.unwatch(watcher)
        report()
    action.on_click(fail_size);gui._tab_general.append(action)
    snapshot=pn.widgets.Button(name='Capture size state')
    def snapshot_size(event):capture[0]+=1;report()
    snapshot.on_click(snapshot_size);gui._tab_general.append(snapshot)
    def installed():
        for initializer in gui._camera_slider_commits._initializers.values():foreign.append((initializer,initializer.param.watch(report,'commit')))
        report()
    pn.state.onload(installed)
    def cleanup(context,foreign=foreign,gui=gui):
        for obj,watcher in foreign:obj.param.unwatch(watcher)
        gui.close()
    pn.state.curdoc.on_session_destroyed(cleanup)
    pn.Column(gui.view(),state).servable()
elif 'r166' in pn.state.session_args:
    import json,networkx as nx
    from html import escape
    from alg_graphs import GraphVisualizationGUI
    pn.extension('plotly')
    dimension=int(pn.state.session_args.get('dimension',[b'2'])[0])
    field=pn.state.session_args.get('field',[b'height'])[0].decode()
    gui=GraphVisualizationGUI(nx.path_graph(3),pos={i:(float(i),float(i%2),.2*i)[:dimension] for i in range(3)},force_3d=dimension==3,height=500,width=620)
    original_size=int(getattr(gui,field));armed=[True];foreign=[]
    state=pn.pane.HTML('')
    def report(event=None):
        packet=dict(parameter=getattr(gui,field),figure=getattr(gui.vis.fig.layout,field),pane=getattr(gui._pane,field),last_size=list(gui._last_size),sequence=max(gui._slider_interactions.values(),default=0),ready=bool(foreign))
        state.object='<pre data-r166-state data-viewer-state>'+escape(json.dumps(packet))+'</pre>'
    def caller(event):
        if armed[0]:armed[0]=False;setattr(gui,field,original_size+2)
    watched_pane=next(p for p in gui.view().select(pn.pane.Plotly) if p.object is gui.vis.fig)
    watched=watched_pane.param.watch(caller,'object')
    action=pn.widgets.Button(name='Resize with observer')
    def resize(event):setattr(gui,field,original_size+1);report()
    action.on_click(resize);gui._tab_general.append(action)
    def installed():
        for initializer in gui._camera_slider_commits._initializers.values():foreign.append((initializer,initializer.param.watch(report,'commit')))
        report()
    pn.state.onload(installed)
    def cleanup(context,foreign=foreign,gui=gui,watched=watched,pane=watched_pane):
        for obj,watcher in foreign:obj.param.unwatch(watcher)
        pane.param.unwatch(watched);gui.close()
    pn.state.curdoc.on_session_destroyed(cleanup)
    pn.Column(gui.view(),state).servable()
elif 'retirement_probe' in pn.state.session_args:
    import json
    from html import escape
    import networkx as nx
    import panel as pn
    import pytest
    from alg_graphs import GraphVisualizationGUI
    pn.extension('plotly')
    args=pn.state.session_args
    def arg(name,default):return args.get(name,[default.encode()])[0].decode()
    probe=arg('probe','callback');dimension=int(arg('dimension','3'));after=arg('after','0')=='1';cancel=arg('cancel','0')=='1';boundary=arg('boundary','layout-mount')
    owner=GraphVisualizationGUI(nx.path_graph(3),pos={i:(float(i),float(i%2),.2*i)[:dimension] for i in range(3)},force_3d=dimension==3,height=350)
    renderer=owner.vis;linked=renderer.view();layout=owner.view();host=pn.Column(layout,linked)
    caller=pn.widgets.TextInput(label='Independent review caller',value='caller');echo=pn.pane.HTML('<pre data-review-caller>caller</pre>')
    caller.param.watch(lambda e:setattr(echo,'object','<pre data-review-caller>'+escape(e.new)+'</pre>'),'value')
    state=pn.pane.HTML('<pre data-review-state>ready</pre>');run=pn.widgets.Button(label='Run review case')
    foreign=lambda context:None
    pn.state.curdoc.on_session_destroyed(foreign)
    pn.state.curdoc.on_session_destroyed(lambda context, owned=owner:owned.close())
    def leaves(error):return [leaf for child in error.exceptions for leaf in leaves(child)] if isinstance(error,BaseExceptionGroup) else [error]
    def publish(packet):state.object='<pre data-review-state>'+escape(json.dumps(packet))+'</pre>'
    def action(event):
     primary=KeyboardInterrupt('expected review cancellation') if cancel else RuntimeError('expected review release')
     release_calls=[]
     if probe=='callback':
      root,doc,owned=next(iter(linked._mounts.roots.values()));native=type(doc).__setattr__
      def release(instance,name,value):
       if instance is doc and name=='session_destroyed_callbacks' and owned in doc.session_destroyed_callbacks and owned not in value:
        release_calls.append('release')
        if after:native(instance,name,value)
        raise primary
       return native(instance,name,value)
      with pytest.MonkeyPatch.context() as patch:
       patch.setattr(type(doc),'__setattr__',release)
       try:owner.close()
       except BaseException as error:
        callback_errors=leaves(error);assert all(e is primary for e in callback_errors)
       else:raise AssertionError('Expected callback release failure')
      first=owner._cleanup_retries.pending_count;owner.close();owner.close()
      packet=dict(case='callback',calls=len(release_calls),leaves=len(callback_errors),after=after,cancel=cancel,owned=owned in doc.session_destroyed_callbacks,foreign=foreign in doc.session_destroyed_callbacks,
                  first=first,pending=owner._cleanup_retries.pending_count,complete=linked._cleanup_complete,models=len(linked._models))
      assert owned not in doc.session_destroyed_callbacks and foreign in doc.session_destroyed_callbacks
     else:
      target,name=(layout._mounts,'dispose') if boundary=='layout-mount' else (layout,'_release_accessibility')
      native=getattr(target,name);calls=[]
      def release(*args,**kwargs):
       calls.append('failed')
       if after:native(*args,**kwargs)
       raise primary
      with pytest.MonkeyPatch.context() as patch:
       patch.setattr(target,name,release)
       try:owner.close()
       except BaseException as error:assert all(e is primary for e in leaves(error))
       else:raise AssertionError('Expected layout provider failure')
      first=owner._cleanup_retries.pending_count;failures=len(calls)
      owner.close();owner.close()
      assert len(calls)==failures and not owner._cleanup_retries.pending_count
      packet=dict(case='provider',boundary=boundary,after=after,cancel=cancel,first=first,pending=owner._cleanup_retries.pending_count,models=len(layout._models),
                  mounts=len(layout._mounts.roots),accessibility=len(layout._accessibility_initializers),watchers=len(layout._accessibility_watchers))
     publish(packet);run.disabled=True
    run.on_click(action)
    pn.Column(caller,echo,run,state,host).servable()
elif 'disconnect_probe' in pn.state.session_args:
    import json
    # Test-only barrier: close the real transport after callback entry, before publication.
    import time
    from pathlib import Path
    from uuid import UUID
    kind = pn.state.session_args['disconnect_probe'][0].decode()
    token = str(UUID(pn.state.session_args['token'][0].decode()))
    audit = Path('build/browser-proof') / ('inflight-' + token)
    audit.parent.mkdir(parents=True,exist_ok=True)
    trigger = pn.widgets.Button(name='Publish after disconnect')
    if kind == 'plain':
        target = pn.pane.Markdown('Ready')
        def publish(target=target):
            target.object = 'updated ' * 25000
            return dict(kind='plain', length=len(target.object))
        content = target
    else:
        import networkx as nx
        from alg_graphs import GraphVisualizationGUI
        dimension = int(kind)
        pn.extension('plotly')
        owner = GraphVisualizationGUI(nx.path_graph(3),pos={i:(float(i),float(i%2),.2*i)[:dimension] for i in range(3)},force_3d=dimension==3,height=400)
        pn.state.curdoc.on_session_destroyed(lambda context,owner=owner:owner.close())
        import numpy as np
        def publish(owner=owner, dimension=dimension, asarray=np.asarray):
            owner._node_size_widget.value = 26
            trace = next(trace for trace in owner.vis.fig.data if trace.meta['alg_graphs']['layer']=='nodes')
            assert bool((asarray(trace.marker.size)==26).all())
            return dict(kind='viewer', dimension=dimension, node_size=float(owner.vis.node_size), trace_size=26)
        content = owner.view()
    def update(event, audit=audit, publish=publish, clock=time, serialize=json.dumps):
        audit.with_suffix('.started').write_text('callback entered',encoding='utf-8')
        deadline = clock.monotonic() + 10
        while not audit.with_suffix('.release').exists():
            if clock.monotonic() >= deadline:
                raise TimeoutError('Disconnect probe was not released')
            clock.sleep(.005)
        packet = publish()
        temporary = audit.with_suffix('.publication.tmp')
        temporary.write_text(serialize(packet),encoding='utf-8')
        temporary.replace(audit.with_suffix('.published'))
    trigger.on_click(update)
    pn.Column(trigger,content).servable()
elif 'shared_tabs' in pn.state.session_args:
    import networkx as nx
    from alg_graphs import GraphVisualizationGUI
    pn.extension('plotly')
    owners = [GraphVisualizationGUI(nx.path_graph(3), pos={i:(float(i),float(i%2),.2*i) for i in range(3)},force_3d=True,height=400) for _ in range(2)]
    rows = [owner.view() for owner in owners]
    for row,name in zip(rows,('scope-a','scope-b')):
        row.tags = [name]
    host = pn.Tabs(('A',rows[0]),('B',rows[1]),('Away',pn.pane.Markdown('Away content')),dynamic=True,active=2)
    close = pn.widgets.Button(name='Close A')
    def close_a(event,owner=owners[0],button=close):
        owner.close();button.disabled=True
    close.on_click(close_a)
    pn.state.curdoc.on_session_destroyed(lambda context,resources=tuple(owners): [owner.close() for owner in resources])
    append=pn.widgets.Button(name='Append caller')
    def append_caller(event,container=host,button=append):
        container.append(('Caller',pn.pane.Markdown('Caller added')))
        button.disabled=True
    append.on_click(append_caller)
    close_b=pn.widgets.Button(name='Close B')
    def close_b_viewer(event,owner=owners[1],button=close_b):
        owner.close();button.disabled=True
    close_b.on_click(close_b_viewer)
    surface=pn.Column(host,close,close_b,append)
    remove_host=pn.widgets.Button(name='Remove caller host')
    def remove_caller_host(event,container=surface,item=host,button=remove_host):
        container.remove(item);button.disabled=True
    remove_host.on_click(remove_caller_host)
    surface.append(remove_host)
    surface.servable()
elif 'recovery_step' in pn.state.session_args:
    import json,networkx as nx
    from html import escape
    from bokeh.document import Document
    from alg_graphs import GraphVisualizationGUI
    from alg_graphs.slider_commits import SliderCommitInitializer
    from alg_graphs.lifecycle import parameter_watchers
    pn.extension('plotly')
    step=pn.state.session_args['recovery_step'][0].decode()
    dimension=int(pn.state.session_args.get('dimension',[b'3'])[0])
    after=pn.state.session_args.get('after',[b'0'])[0]==b'1'
    cancel=pn.state.session_args.get('cancel',[b'0'])[0]==b'1'
    owner=GraphVisualizationGUI(nx.path_graph(3),pos={i:(float(i),float(i%2),.2*i)[:dimension] for i in range(3)},force_3d=dimension==3,height=350)
    host=pn.Column()
    initially_mounted=(step in ('r119','r124','r125','r130')
                       or step=='r121' and pn.state.session_args.get('phase',[b'mount'])[0]==b'close'
                       or step=='r123' and pn.state.session_args.get('phase',[b'watch'])[0]!=b'inflight')
    if initially_mounted:host.append(owner.view())
    if step=='r130':
        linked=owner.vis.view()
        host.append(linked)
    caller=pn.widgets.TextInput(label='Independent recovery caller',value='caller')
    echo=pn.pane.HTML('<pre data-recovery-caller>caller</pre>')
    caller.param.watch(lambda event:setattr(echo,'object','<pre data-recovery-caller>'+escape(event.new)+'</pre>'),'value')
    state=pn.pane.HTML('<pre data-recovery-state>ready</pre>')
    trigger=pn.widgets.Button(label='Run recovery case')
    close=pn.widgets.Button(label='Close recovered viewer',disabled=True)
    def publish(payload):state.object='<pre data-recovery-state>'+escape(json.dumps(payload))+'</pre>'
    def recover(event):
        if step=='r130':
            boundary=pn.state.session_args.get('boundary',[b'native-hook'])[0].decode()
            child=owner._pane if boundary=='reentrant-owned' else linked
            renderer=owner.vis;figure=renderer.fig;calls=[];reentered=False
            def reenter_parent():
                nonlocal reentered
                if boundary.startswith('reentrant-') and not reentered:
                    reentered=True;owner.close()
            primary=KeyboardInterrupt('expected nested release cancellation') if cancel else RuntimeError('expected nested release failure')
            if boundary=='completed-observer':
                native_close=child.close
                def close_child():
                    calls.append('observer');native_close();raise primary
                child.close=close_child
                restore=lambda:setattr(child,'close',native_close)
            else:
                if boundary in ('native-hook','reentrant-native'):
                    target,name,original,installed=child._figure_links[0]
                    native=type(figure).__setattr__
                    def release(instance,key,value):
                        if instance is target and key==name and value is original:
                            if after:native(instance,key,value)
                            reenter_parent()
                            raise primary
                        return native(instance,key,value)
                    target_type=type(figure)
                else:
                    model=next(iter(child._plot_models.values()))[0]
                    source=next(item for item in model.data_sources if item.data)
                    native=type(source).__setattr__
                    def release(instance,key,value):
                        if instance is source and key=='data' and not value:
                            if after:native(instance,key,value)
                            reenter_parent()
                            raise primary
                        return native(instance,key,value)
                    target_type=type(source)
                target_type.__setattr__=release
                restore=lambda:setattr(target_type,'__setattr__',native)
            try:
                try:
                    if boundary.startswith('reentrant-'):child.close()
                    else:owner.close()
                except BaseException as error:
                    def leaves(error):return [leaf for child in error.exceptions for leaf in leaves(child)] if isinstance(error,BaseExceptionGroup) else [error]
                    assert all(e is primary for e in leaves(error))
                else:raise AssertionError('Expected nested release failure')
                pending=owner._cleanup_retries.pending_count
                if boundary!='completed-observer':restore()
                owner.close();owner.close()
                if boundary=='completed-observer':assert calls==['observer']
            finally:restore()
            assert not child._figure_links and child._figure is None and not child._models and not child._resource_retries
            assert not child._mounts._dispose_retries.pending_count and not child._cleanup_retries.pending_count
            if boundary in ('source','reentrant-owned'):assert not source.data and not model.data_sources
            publish(dict(phase='closed',pending=owner._cleanup_retries.pending_count,first_pending=pending,
                         hooks=0,models=0,renderer_closed=renderer.closed,disposed=child._disposed,visible=child.visible))
            trigger.disabled=True
            return
        if step=='r125':
            phase=pn.state.session_args['phase'][0].decode()
            renderer=owner.vis;pane=owner._pane;layout=owner._view_layout;controls=owner.controls
            if phase in ('constant','readonly'):
                widget=next(w for w in controls.select(pn.widgets.Widget) if getattr(w,'label',None)=='Node size')
                previous=getattr(widget.param.disabled,phase);setattr(widget.param.disabled,phase,True)
                restore=lambda:setattr(widget.param.disabled,phase,previous)
                primary=None
            else:
                native=type(controls).select
                primary=KeyboardInterrupt('expected discovery cancellation') if cancel else RuntimeError('expected discovery failure')
                def discover(component,*args,**kwargs):
                    if component is controls:
                        if after:native(component,*args,**kwargs)
                        raise primary
                    return native(component,*args,**kwargs)
                type(controls).select=discover
                restore=lambda:setattr(type(controls),'select',native)
            def leaves(error):return [leaf for child in error.exceptions for leaf in leaves(child)] if isinstance(error,BaseExceptionGroup) else [error]
            try:
                try:owner.close()
                except BaseException as error:
                    faults=leaves(error)
                    if primary:assert all(e is primary for e in faults)
                    else:assert len(faults)==1 and isinstance(faults[0],TypeError)
                else:raise AssertionError('Expected independent cleanup error')
            finally:restore()
            assert owner.closed and renderer.closed and owner.vis is None and owner._cleanup_retries.pending_count>0
            owner.close();owner.close();host.clear()
            assert not owner._cleanup_retries.pending_count and not pane._models and not layout._models and not controls._models
            publish(dict(phase='closed',pending=0,renderer_closed=True,models=0));trigger.disabled=True
            return
        if step=='r124':
            import param
            owner._disconnect_watchers();source=owner._color_text_widgets['node_color'];before=owner.vis.node_color;captured=[];foreign=[]
            source.param.watch(lambda e:foreign.append(e.new),'value')
            watch=param.parameterized.Parameters.watch;unwatch=param.parameterized.Parameters.unwatch
            primary=KeyboardInterrupt('expected registration cancellation') if cancel else ValueError('expected registration failure')
            cleanup=RuntimeError('expected rollback failure')
            def acquire(parameters,*args,**kwargs):
                if parameters.self is source:
                    captured.append(watch(parameters,*args,**kwargs));source.value='#123456';raise primary
                return watch(parameters,*args,**kwargs)
            def release(parameters,watcher):
                if any(watcher is w for w in captured):raise cleanup
                return unwatch(parameters,watcher)
            def leaves(error):return [leaf for child in error.exceptions for leaf in leaves(child)] if isinstance(error,BaseExceptionGroup) else [error]
            param.parameterized.Parameters.watch=acquire;param.parameterized.Parameters.unwatch=release
            try:
                try:owner._install_watchers()
                except BaseExceptionGroup as error:
                    faults=leaves(error);assert primary in faults and cleanup in faults
                    assert all(e is primary or e is cleanup for e in faults)
                else:raise AssertionError('Expected acquisition and rollback failure')
            finally:param.parameterized.Parameters.watch=watch;param.parameterized.Parameters.unwatch=unwatch
            assert not owner._watchers_installed and owner._cleanup_retries.pending_count==1
            source.value='#234567';assert owner.vis.node_color==before and foreign==['#123456','#234567']
            owner._install_watchers();source.value='#345678'
            assert owner.vis.node_color=='#345678' and not owner._cleanup_retries.pending_count
            publish(dict(phase='recovered',retired=True,pending=0));trigger.disabled=True;close.disabled=False
            return
        if step=='r123':
            import param
            phase=pn.state.session_args['phase'][0].decode()
            ledger=owner._subscriptions if pn.state.session_args.get('ledger',[b'gui'])[0]==b'gui' else owner._pane_subscriptions
            owner._disconnect_watchers();original=param.parameterized.Parameters.watch if phase=='inflight' else param.parameterized.Parameters.unwatch
            rejected=[];primary=KeyboardInterrupt('expected outer release cancellation') if cancel else None
            if phase=='inflight':
                def provider(parameters,*args,**kwargs):
                    if parameters.self is caller:
                        if after:result=original(parameters,*args,**kwargs)
                        ledger.clear()
                        if not after:result=original(parameters,*args,**kwargs)
                        return result
                    return original(parameters,*args,**kwargs)
                attribute='watch'
            else:
                target=ledger.watch(caller,lambda event:None,'value');button=owner._force3d_button;size_widget=owner._height_widget
                def provider(parameters,watcher):
                    if watcher is target:
                        if after:original(parameters,watcher)
                        try:
                            if phase=='watch':ledger.watch(caller,lambda event:None,'value')
                            elif phase=='click':ledger.click(button,lambda event:None)
                            else:ledger.watch(size_widget,lambda event:None,'value_throttled')
                        except RuntimeError as error:
                            assert 'releasing' in str(error);rejected.append(error)
                        else:raise AssertionError('Release accepted a new owned route')
                        owner.close()
                        if primary:raise primary
                        if not after:return original(parameters,watcher)
                        return
                    return original(parameters,watcher)
                attribute='unwatch'
            setattr(param.parameterized.Parameters,attribute,provider)
            try:
                try:
                    if phase=='inflight':ledger.watch(caller,lambda event:None,'value')
                    else:owner._install_watchers()
                except BaseException as error:
                    if primary:assert error is primary
                    else:assert isinstance(error,RuntimeError) and ('released during registration' if phase=='inflight' else 'closed') in str(error)
                else:raise AssertionError('Invalidated operation did not stop')
            finally:setattr(param.parameterized.Parameters,attribute,original)
            if phase=='inflight':
                assert not ledger._disconnectors and not ledger._callbacks
                owner._install_watchers();host.append(owner.view())
                publish(dict(phase='recovered',drained=True));close.disabled=False
            else:
                assert len(rejected)==1
                if primary:assert owner._cleanup_retries.pending_count==1
                owner.close();owner.close();host.clear()
                assert not owner._subscriptions._disconnectors and not owner._pane_subscriptions._disconnectors
                assert not owner._cleanup_retries.pending_count and not any(w is target for w in parameter_watchers(caller))
                publish(dict(phase='closed',pending=0,rejected=1,drained=True,error='KeyboardInterrupt' if primary else 'RuntimeError'))
            trigger.disabled=True
            return
        if step=='r121':
            import param
            phase=pn.state.session_args['phase'][0].decode()
            service=owner._camera_slider_commits;renderer=owner.vis;pane=owner._pane
            captured=[];target=None;build=SliderCommitInitializer._get_model;unwatch=param.parameterized.Parameters.unwatch
            primary=ValueError('expected model acquisition')
            cleanup=KeyboardInterrupt('expected cleanup cancellation') if cancel else RuntimeError('expected cleanup failure')
            def acquire(initializer,*args,**kwargs):
                nonlocal target
                build(initializer,*args,**kwargs);captured.append(initializer)
                target=next(w for w in parameter_watchers(initializer) if w.parameter_names==('commit',))
                raise primary
            def release(parameters,watcher):
                if watcher is target:
                    if after:unwatch(parameters,watcher)
                    raise cleanup
                return unwatch(parameters,watcher)
            def leaves(error):
                return [leaf for child in error.exceptions for leaf in leaves(child)] if isinstance(error,BaseExceptionGroup) else [error]
            if phase=='mount':SliderCommitInitializer._get_model=acquire
            else:
                initializer=next(iter(service._initializers.values()));captured.append(initializer)
                target=next(w for w in parameter_watchers(initializer) if w.parameter_names==('commit',))
            param.parameterized.Parameters.unwatch=release
            try:
                try:
                    if phase=='mount':owner.view().get_root(Document())
                    else:owner.close()
                except BaseException as error:
                    faults=leaves(error)
                    assert cleanup in faults and (phase!='mount' or primary in faults)
                    assert all(e is primary or e is cleanup for e in faults)
                else:raise AssertionError('Cleanup fault was not reported')
            finally:
                SliderCommitInitializer._get_model=build;param.parameterized.Parameters.unwatch=unwatch
            assert captured and all(i.disposed and not i._models for i in captured) and not service._models
            if phase=='mount':
                host.append(owner.view());publish(dict(phase='recovered',drained=True,error=type(cleanup).__name__))
                close.disabled=False
            else:
                assert renderer.closed and not pane._models
                owner.close();owner.close();host.clear()
                assert not owner._cleanup_retries.pending_count and not service._roots
                publish(dict(phase='closed',pending=0,drained=True,error=type(cleanup).__name__))
            trigger.disabled=True
            return
        if step=='r120':
            import param
            mode=pn.state.session_args['phase'][0].decode()
            owner._disconnect_watchers();captured=[];foreign=[]
            primary=KeyboardInterrupt('expected native registration') if cancel else ValueError('expected native registration')
            if mode in ('watch','click','change'):
                source={'watch':owner._color_text_widgets['node_color'],'click':owner._force3d_button,'change':owner._height_widget}[mode]
                source.param.watch(lambda e:foreign.append(e.new),{'watch':'value','click':'clicks','change':'value_throttled'}[mode])
                target=param.parameterized.Parameters;attribute='watch';original=target.watch
                def provider(parameters,*args,**kwargs):
                    if parameters.self is source:
                        if after:captured.append(original(parameters,*args,**kwargs))
                        raise primary
                    return original(parameters,*args,**kwargs)
            setattr(target,attribute,provider)
            try:
                try:owner._install_watchers()
                except BaseException as error:
                    if error is not primary:raise
                else:raise AssertionError('Native registration did not fail')
            finally:setattr(target,attribute,original)
            assert not owner._subscriptions._disconnectors and not owner._subscriptions._callbacks
            if mode=='watch':
                before=owner.vis.node_color;source.value='#123456';assert owner.vis.node_color==before
            elif mode=='click':
                before=owner.force_3d;source.clicks+=1;assert owner.force_3d==before
            else:
                before=owner.height;commit_size(source,source.value+10);assert owner.height==before
            assert len(foreign)==1
            owner._install_watchers();host.append(owner.view())
            publish(dict(phase='recovered',drained=True,error=type(primary).__name__))
            trigger.disabled=True;close.disabled=False
            return
        if step=='r119':
            import param
            from alg_graphs.lifecycle import CleanupErrors
            phase=pn.state.session_args['phase'][0].decode()
            pane=owner._pane;service=owner._camera_slider_commits
            owner._disconnect_watchers();restores=[]
            if phase.startswith('release-'):
                ledger=owner._subscriptions if phase=='release-gui' else owner._pane_subscriptions
                target=ledger.watch(caller,lambda event:None,'value');original=param.parameterized.Parameters.unwatch
                def provider(parameters,watcher):
                    if watcher is target:
                        if not after:owner.close()
                        result=original(parameters,watcher)
                        if after:owner.close()
                        return result
                    return original(parameters,watcher)
                param.parameterized.Parameters.unwatch=provider
                restores.append(lambda:setattr(param.parameterized.Parameters,'unwatch',original))
            elif phase in ('watch','change'):
                source=next(iter(owner._color_text_widgets.values())) if phase=='watch' else owner._height_widget
                original=param.parameterized.Parameters.watch
                def provider(parameters,*args,**kwargs):
                    if parameters.self is source:
                        if not after:owner.close()
                        result=original(parameters,*args,**kwargs)
                        if after:owner.close()
                        return result
                    return original(parameters,*args,**kwargs)
                param.parameterized.Parameters.watch=provider
                restores.append(lambda:setattr(param.parameterized.Parameters,'watch',original))
            elif phase=='click':
                source=owner._force3d_button
                attribute='on_click';original=getattr(source,attribute)
                def provider(*args,**kwargs):
                    if not after:owner.close()
                    result=original(*args,**kwargs)
                    if after:owner.close()
                    return result
                setattr(source,attribute,provider)
                restores.append(lambda:setattr(source,attribute,original))
            elif phase=='retry':
                armed=True
                def release():
                    if armed:raise ValueError('pending reconnect release')
                    owner.close()
                owner._cleanup_retries.run(CleanupErrors(),release);armed=False
            elif phase=='commit':
                original=owner._install_owned_watchers
                def provider():
                    if not after:owner.close()
                    original()
                    if after:owner.close()
                owner._install_owned_watchers=provider
                restores.append(lambda:setattr(owner,'_install_owned_watchers',original))
            else:raise ValueError('Unknown terminal phase')
            try:
                try:owner._install_watchers()
                except RuntimeError as error:
                    if 'closed' not in str(error):raise
                else:raise AssertionError('Terminal install did not stop')
            finally:
                for restore in reversed(restores):restore()
            owner.close();owner.close();host.clear()
            assert owner.closed and not owner._watchers_installed
            assert not owner._subscriptions._disconnectors and not owner._pane_subscriptions._disconnectors
            assert not owner._cleanup_retries.pending_count and not pane._models and not service._models
            publish(dict(phase='closed',installed=False,pending=0,native_drained=True))
            trigger.disabled=True
            return
        if step=='r118':
            from alg_graphs.lifecycle import CleanupErrors,CleanupRetries
            queue=CleanupRetries();initial=CleanupErrors();errors=CleanupErrors();events=[];armed=True;nested_fault=after
            expected=RuntimeError('expected nested sibling release')
            def first():
                if armed:raise ValueError('initial first release')
                queue.retry(errors);events.append('first')
            def second():
                if armed:raise ValueError('initial second release')
                if nested_fault:events.append('second failed');raise expected
                events.append('second')
            queue.run(initial,first);queue.run(initial,second);armed=False;queue.retry(errors)
            if after:
                assert errors.errors==[expected] and queue.pending_count==1 and events==['second failed','first']
                nested_fault=False;errors=CleanupErrors();queue.retry(errors)
            else:assert not errors.errors and events==['second','first']
            queue.retry(errors);errors.raise_if_any();assert queue.pending_count==0
            host.append(owner.view());publish(dict(phase='recovered',events=events,pending=queue.pending_count))
            trigger.disabled=True;close.disabled=False
            return
        if step!='r117':raise ValueError('Unknown recovery step')
        service=owner._camera_slider_commits;captured=[];original=SliderCommitInitializer._get_model
        primary=KeyboardInterrupt('expected staged cancellation') if cancel else ValueError('expected staged model failure')
        def fail(initializer,*args,**kwargs):
            captured.append(initializer)
            if after:original(initializer,*args,**kwargs)
            raise primary
        SliderCommitInitializer._get_model=fail
        try:
            try:owner.view().get_root(Document())
            except BaseException as error:
                if error is not primary:raise
            else:raise AssertionError('Staged failure was not reported')
        finally:SliderCommitInitializer._get_model=original
        assert captured and all(i.disposed and not i._models for i in captured)
        assert all(not any(w.parameter_names==('commit',) for w in parameter_watchers(i)) for i in captured)
        assert not service._models and not service._roots and not service._subscriptions
        host.append(owner.view())
        publish(dict(phase='recovered',drained=True,models=len(service._models),error=type(primary).__name__))
        trigger.disabled=True;close.disabled=False
    def dispose(event):
        owner.close();owner.close();host.clear()
        assert not owner._cleanup_retries.pending_count
        publish(dict(phase='closed',pending=0));close.disabled=True
    trigger.on_click(recover);close.on_click(dispose)
    pn.state.curdoc.on_session_destroyed(lambda context,owner=owner:owner.close())
    pn.Column(caller,echo,trigger,close,state,host).servable()
elif 'ownership_probe' in pn.state.session_args:
    import json,networkx as nx
    from html import escape
    from alg_graphs import GraphVisualization,GraphVisualizationGUI
    from alg_graphs.camera_pane import CameraInitializer
    pn.extension('plotly')
    mode=pn.state.session_args['ownership_probe'][0].decode()
    if mode in ('r90','r91','r92','r95','r111'):
        if mode in ('r91','r92','r95','r111'):
            initial=int(pn.state.session_args.get('dimension',[b'3'])[0])
            owner=GraphVisualizationGUI(nx.path_graph(3),pos={i:(float(i),float(i%2),.2*i)[:initial] for i in range(3)},force_3d=initial==3,height=350,width=600)
            surface=owner.view();pane=owner._pane
            pane.param.update(width=600,height=300,sizing_mode='fixed')
            plots=[pn.Column(surface,width=1050,height=400,css_classes=['dimension-main']),pn.Column(pane,width=650,height=400)]
            if mode=='r111':
                plots.append(pn.Column(pane,width=650,height=400))
                if pn.state.session_args.get('single',[b'0'])[0]==b'1':plots=plots[:1]
        else:
            owner=GraphVisualization(nx.path_graph(3),pos={i:(float(i),float(i%2)) for i in range(3)})
            pane=owner.view();pane.param.update(width=600,height=300,sizing_mode='fixed')
            shared=pn.state.session_args.get('shared',[b'0'])[0]==b'1'
            plots=[pn.Column(pane,width=650,height=350)]
            if shared:plots.append(pn.Column(pane,width=650,height=350))
        state=pn.pane.HTML('<pre data-viewport-state>ready</pre>')
        refresh=pn.widgets.Button(label='Refresh viewport graph');close=pn.widgets.Button(label='Close viewport graph')
        caller=pn.widgets.TextInput(label='Independent viewport caller',value='caller')
        def refresh_graph(event,owner=owner,state=state,mode=mode):
            if mode in ('r91','r92','r95','r111'):owner._node_size_widget.value=29
            else:owner.node_size=29;owner.update()
            state.object='<pre data-viewport-state>refreshed</pre>'
        fault_result=pn.pane.HTML('')
        caller_changes=pn.pane.HTML('<pre data-caller-changes>caller</pre>')
        def caller_changed(event):caller_changes.object='<pre data-caller-changes>'+escape(event.new)+'</pre>'
        caller.param.watch(caller_changed,'value')
        def close_graph(event,owner=owner,state=state,pane=pane,refresh=refresh,close=close):
            fault=pn.state.session_args.get('close_fault',[b''])[0].decode()
            if fault:
                import param
                from alg_graphs.lifecycle import parameter_watchers
                service=owner._camera_slider_commits
                initializers=list(service._initializers.values())
                if fault=='gui':
                    target=owner._subscriptions.watch(caller,lambda event:None,'value')
                elif fault=='dependency':
                    target=next(w for w in owner._dependency_watchers if w.parameter_names==('layout',))
                else:
                    target=next(w for w in parameter_watchers(initializers[0]) if w.parameter_names==('commit',))
                after=pn.state.session_args.get('close_timing',[b'before'])[0]==b'after'
                original=param.parameterized.Parameters.unwatch
                expected=RuntimeError('expected exact release failure')
                attempts=[];retries=[]
                def fail(instance,watcher):
                    if watcher is target:
                        attempts.append(1)
                        if after:original(instance,watcher)
                        raise expected
                    return original(instance,watcher)
                def recover(instance,watcher):
                    if watcher is target:retries.append(1)
                    return original(instance,watcher)
                param.parameterized.Parameters.unwatch=fail
                try:
                    try:owner.close()
                    except RuntimeError as error:
                        if error is not expected:raise
                    else:raise AssertionError('release fault was not reported')
                    assert owner.closed and owner.vis is None
                    if fault=='dependency':owner.param.trigger('layout')
                    assert not owner._pane_subscriptions._disconnectors
                    assert all(item.disposed and not item._models for item in initializers)
                    assert not service._models
                    first_pending=owner._cleanup_retries.pending_count
                    assert first_pending==1
                    param.parameterized.Parameters.unwatch=recover
                    owner.close();owner.close()
                    assert not owner._cleanup_retries.pending_count
                    assert not owner._subscriptions._disconnectors
                    assert not service._subscriptions
                    assert len(attempts)==1 and len(retries)==(0 if after else 1)
                    fault_result.object='<pre data-close-fault>'+escape(json.dumps(dict(error=str(expected),first_pending=first_pending,retries=len(retries),pending=owner._cleanup_retries.pending_count)))+'</pre>'
                finally:param.parameterized.Parameters.unwatch=original
            else:owner.close();owner.close()
            refresh.disabled=True;close.disabled=True
            assert not pane._models
            state.object='<pre data-viewport-state>closed</pre>'
        refresh.on_click(refresh_graph);close.on_click(close_graph)
        burst=pn.widgets.Button(label='Emit viewer camera burst')
        async def camera_burst(event,owner=owner,state=state):
            import asyncio
            for i in range(10):
                owner._camera_r_widget.value=3+.1*i
                await asyncio.sleep(.005)
            state.object='<pre data-viewport-state>burst sent</pre>'
        if mode=='r95':burst.on_click(camera_burst)
        else:burst.visible=False
        pn.state.curdoc.on_session_destroyed(lambda context,owner=owner:owner.close())
        pn.Column(pn.Row(refresh,close,burst),caller,caller_changes,fault_result,state,pn.Row(*plots,width=1750 if mode!='r90' else 1400,height=400),width=1800 if mode!='r90' else 1450,height=550).servable()
    else:
        dimension=int(pn.state.session_args.get('dimension',[b'2'])[0])
        gui_probe=pn.state.session_args.get('pane_kind',[b'standalone'])[0]==b'gui'
        owner=(GraphVisualizationGUI if gui_probe else GraphVisualization)(nx.path_graph(3),pos={i:(float(i),float(i%2),.2*i)[:dimension] for i in range(3)},**({'force_3d':dimension==3,'height':300} if gui_probe else {}))
        surface=owner.view();pane=owner._pane if gui_probe else surface
        if not gui_probe:surface.param.update(width=650,height=300,sizing_mode='fixed')
        container=pn.state.session_args.get('container',[b'Column'])[0].decode()
        holder=getattr(pn,container)(height=350,sizing_mode='stretch_width',css_classes=['v2-holder'])
        def add(item,holder=holder,container=container):
            if container=='Tabs':holder.append(('Graph' if item is surface else 'Caller',item))
            elif container=='GridSpec':holder[0 if item is surface else 1,0]=item
            else:holder.append(item)
        state=pn.pane.HTML('');caller=pn.widgets.TextInput(label='Caller added during construction',value='caller')
        construct=pn.widgets.Button(label='Construct with caller edit')
        edit=pn.widgets.Button(label='Edit reconciled graph',disabled=True)
        close=pn.widgets.Button(label='Close reconciled graph',disabled=True)
        def report(phase,owner=owner,surface=surface,pane=pane,holder=holder,state=state,serialize=json.dumps,escape=escape):
            packet=dict(phase=phase,closed=owner.closed,objects=len(holder.objects),pending_drained=not surface._mounts.pending and not pane._mounts.pending)
            if not owner.closed:
                key=next(iter(surface._models));model=holder._models[key][0]
                children=getattr(model,'children',getattr(model,'tabs',[]))
                packet['children']=sum(len(v) for v in children.values()) if isinstance(children,dict) else len(children)
            state.object='<pre data-v2-state>'+escape(serialize(packet))+'</pre>'
        def build_with_caller(event):
            phase=pn.state.session_args.get('phase',[b'bootstrap'])[0].decode()
            outcome=pn.state.session_args.get('outcome',[b'success'])[0].decode()
            build=CameraInitializer._get_model;link=pn.pane.Plotly._link_props
            original=KeyboardInterrupt('primary cancelled') if outcome=='cancel' else ValueError('primary failed')
            fired=False
            def mutate():
                nonlocal fired
                if fired:return
                fired=True;add(caller)
                if outcome!='success':raise original
            def bootstrap(initializer,*args,**kwargs):
                model=build(initializer,*args,**kwargs)
                if phase=='bootstrap':mutate()
                return model
            def linking(instance,*args,**kwargs):
                value=link(instance,*args,**kwargs)
                if instance is pane and phase=='linking':mutate()
                return value
            CameraInitializer._get_model=bootstrap;pn.pane.Plotly._link_props=linking
            try:
                try:add(surface)
                except BaseException as error:
                    if mode=='r94' and container=='FlexBox' and isinstance(error,RuntimeError) and 'ReactiveHTML' in str(error):
                        state.object='expected reentry rejection'
                    else:
                        if outcome=='success' or error is not original:raise
                        holder.remove(surface)
            finally:CameraInitializer._get_model=build;pn.pane.Plotly._link_props=link
            if mode=='r94' and container=='FlexBox':holder.param.trigger('objects')
            elif outcome!='success':add(surface)
            assert fired
            construct.disabled=True;edit.disabled=False;close.disabled=False;report('constructed')
        def edit_graph(event,owner=owner,gui_probe=gui_probe,report=report):
            if gui_probe:owner._node_size_widget.value=29
            else:owner.node_size=29;owner.update()
            report('edited')
        def close_graph(event,owner=owner,report=report,edit=edit,close=close):
            owner.close();owner.close();edit.disabled=True;close.disabled=True;report('closed')
        construct.on_click(build_with_caller);edit.on_click(edit_graph);close.on_click(close_graph)
        pn.state.curdoc.on_session_destroyed(lambda context,owner=owner:owner.close())
        pn.Column(pn.Row(construct,edit,close),state,holder,height=500,sizing_mode='stretch_width').servable()
elif 'remediation' in pn.state.session_args:
    import json
    import networkx as nx
    import numpy as np
    from html import escape
    from alg_graphs import GraphVisualizationGUI
    pn.extension('plotly')
    mode = pn.state.session_args['remediation'][0].decode()
    dimension = int(pn.state.session_args.get('dimension',[b'2'])[0])
    gui = GraphVisualizationGUI(nx.path_graph(3),pos={i:(float(i),float(i%2),.2*i)[:dimension] for i in range(3)},force_3d=dimension==3,height=500)
    result = pn.pane.HTML('')
    action = pn.widgets.Button(name='Check remediation')
    extra_views = []
    if mode in ('r79', 'r82', 'r83', 'r86'):
        nested_state={}
        nested_caller=pn.widgets.TextInput(name='Caller after nested rollback',value='caller',css_classes=['r79-caller'])
        nested_holder=pn.Column(css_classes=['r79-inner'])
        nested_close=pn.widgets.Button(name='Close nested viewer',disabled=True)
        def close_nested(event,state=nested_state,button=nested_close):
            if 'owner' in state:state['owner'].close()
            button.disabled=True
        nested_close.on_click(close_nested)
        pn.state.curdoc.on_session_destroyed(lambda context,state=nested_state:state.get('owner') and state['owner'].close())
        gui.view().css_classes=['r79-main']
        extra_views=[nested_caller,nested_close,nested_holder] if mode=='r86' else [nested_caller,nested_holder,nested_close]
    if mode == 'r87':
        shared_state={}
        shared_left=pn.Column(height=350,sizing_mode='stretch_width',css_classes=['r87-left'])
        shared_right=pn.Column(height=350,sizing_mode='stretch_width',css_classes=['r87-right'])
        shared_caller=pn.widgets.TextInput(label='Shared caller control',value='caller')
        remove_left=pn.widgets.Button(label='Remove first parent',disabled=True)
        edit_shared=pn.widgets.Button(label='Edit remaining graph',disabled=True)
        remove_right=pn.widgets.Button(label='Remove final parent',disabled=True)
        def publish_shared(phase,state=shared_state,result=result,serialize=json.dumps,escape=escape):
            surface,pane=state['surface'],state['pane'];key=state['key']
            packet=dict(phase=phase,closed=state['owner'].closed,models=len(surface._models),mounts=len(surface._mounts.roots),
                        parents=len(surface._model_parents.get(key,[])),pending_drained=not surface._mounts.pending and not pane._mounts.pending)
            result.object='<pre data-shared-state>'+escape(serialize(packet))+'</pre>'
        def release_left(event,state=shared_state,left=shared_left,publish=publish_shared):
            left.clear();publish('one-parent')
        def change_shared(event,state=shared_state,publish=publish_shared):
            owner=state['owner']
            if state['gui']:owner._node_size_widget.value=29
            else:owner.node_size=29;owner.update()
            publish('edited')
        def release_right(event,state=shared_state,right=shared_right,publish=publish_shared):
            right.clear();publish('removed')
        remove_left.on_click(release_left);edit_shared.on_click(change_shared);remove_right.on_click(release_right)
        pn.state.curdoc.on_session_destroyed(lambda context,state=shared_state:state.get('owner') and state['owner'].close())
        gui.view().css_classes=['r87-main']
        extra_views=[shared_caller,pn.Row(remove_left,edit_shared,remove_right),pn.Row(shared_left,shared_right,height=350,sizing_mode='stretch_width')]
    if mode == 'r74':
        pending_caller=pn.widgets.TextInput(name='Caller after rollback',value='caller',css_classes=['r74-caller'])
        extra_views=[pending_caller]
    if mode == 'r70':
        reentrant_victim=GraphVisualizationGUI(nx.path_graph(3),pos={i:(float(i),float(i%2),.2*i)[:dimension] for i in range(3)},force_3d=dimension==3,height=300)
        reentrant_row=reentrant_victim.view()
        extra_views=[reentrant_row]
        pn.state.curdoc.on_session_destroyed(lambda context,owner=reentrant_victim:owner.close())
    if mode == 'r59':
        import gc
        from weakref import ref
        from alg_graphs.widget_compat import make_widget
        nested_boxes = [pn.FlexBox(),pn.GridBox(ncols=1),pn.Accordion(),pn.GridSpec()]
        nested_names = ['FlexBox','GridBox','Accordion','GridSpec']
        gui._tab_signal.append(pn.Column(*nested_boxes))
        nested_row = gui.view()
        nested_state = {'references':[], 'edits':set()}
        def add_nested_controls():
            for box,name in zip(nested_boxes,nested_names):
                widget=make_widget(pn.widgets.TextInput,'Nested '+name,value='ready')
                def edited(event,key=name):
                    nested_state['edits'].add(key)
                widget.param.watch(edited,'value')
                nested_state['references'].append(ref(widget))
                if isinstance(box,pn.GridSpec):box[0,0]=widget
                else:box.append((name,widget) if isinstance(box,pn.Accordion) else widget)
                if isinstance(box,pn.Accordion):
                    box.active=[0]
        remove_nested = pn.widgets.Button(name='Remove nested controls')
        collect_nested = pn.widgets.Button(name='Check nested collection')
        def remove_nested_controls(event):
            for box in nested_boxes:
                if isinstance(box,pn.GridSpec):del box[0,0]
                else:box.clear()
            result.object='<pre data-remediation-state>'+escape(json.dumps({'removed':True}))+'</pre>'
        def check_nested_collection(event):
            gc.collect()
            payload=dict(collected=sum(reference() is None for reference in nested_state['references']),
                         owned_remaining=sum(reference() in nested_row._accessibility_watchers for reference in nested_state['references'] if reference() is not None),
                         edits=sorted(nested_state['edits']))
            result.object='<pre data-remediation-state>'+escape(json.dumps(payload))+'</pre>'
        remove_nested.on_click(remove_nested_controls)
        collect_nested.on_click(check_nested_collection)
        extra_views = [remove_nested,collect_nested]
    if mode == 'r58':
        from alg_graphs.widget_compat import SemanticLiteralInput
        typed_literal = SemanticLiteralInput(value={},type=dict,**({'label':'Object (invalid)'} if 'label' in SemanticLiteralInput.param else {'name':'Object (invalid)'}))
        gui._tab_signal.append(typed_literal)
        clear_labels = pn.widgets.Button(name='Clear review labels')
        def clear_review_labels(event):
            from alg_graphs.widget_compat import set_widget_label,displayed_param_widgets
            set_widget_label(gui._node_size_widget,'')
            set_widget_label(displayed_param_widgets(gui.tab_signal_vis)['signal_node_color'],'')
            set_widget_label(gui._height_widget,'')
        clear_labels.on_click(clear_review_labels)
        extra_views = [clear_labels]
    if mode == 'r57':
        from pathlib import Path
        from uuid import UUID
        from hashlib import sha256
        from matplotlib import colormaps
        from matplotlib.colors import LinearSegmentedColormap
        from alg_graphs import GraphVisualization
        token = UUID(pn.state.session_args['cleanup_audit'][0].decode()).hex
        cleanup_session_key = sha256(pn.state.curdoc.session_context.id.encode()).hexdigest()[:16]
        resource_key = token+'_'+cleanup_session_key
        audit_path = Path(__file__).resolve().parents[2] / 'build' / 'browser-lifecycle' / (token+'.'+cleanup_session_key+'.json')
        audit_path.parent.mkdir(parents=True,exist_ok=True)
        caller_path = audit_path.with_suffix('.caller.json')
        renderer = GraphVisualization(nx.path_graph(3),pos={i:(float(i),float(i%2),.2*i)[:dimension] for i in range(3)})
        victim = GraphVisualizationGUI(nx.path_graph(3),pos={i:(float(i),float(i%2),.2*i)[:dimension] for i in range(3)},force_3d=dimension==3,height=400)
        gui_row, renderer_pane, victim_row = gui.view(), renderer.view(), victim.view()
        extra_views = [renderer_pane,victim_row]
        owned_name,caller_name = 'session_owned_'+resource_key,'session_caller_'+resource_key
        colormaps.register(LinearSegmentedColormap.from_list(owned_name,['red','blue']))
        colormaps.register(LinearSegmentedColormap.from_list(caller_name,['black','white']))
        def finish_session(context,owners=(gui,renderer,victim),views=(gui_row,renderer_pane,victim_row),
                           registry=colormaps,owned=owned_name,caller=caller_name,path=audit_path,serialize=json.dumps):
            for owner in owners:
                owner.close()
            if owned in registry:
                registry.unregister(owned)
            result=dict(closed=all(owner.closed for owner in owners),
                        roots_released=not views[0]._mounts.roots and not views[1]._models and not views[2]._mounts.roots,
                        owned_palette_removed=owned not in registry,caller_palette_preserved=caller in registry)
            path.write_text(serialize(result),encoding='utf-8')
        def caller_callback(context,path=caller_path):
            path.write_text('{"caller_callback_ran": true}',encoding='utf-8')
        pn.state.curdoc.on_session_destroyed(finish_session)
        pn.state.curdoc.on_session_destroyed(caller_callback)
    def verify_remediation(event):
        if mode == 'r87':
            from alg_graphs import GraphVisualization
            from alg_graphs.camera_pane import CameraInitializer
            gui_probe=pn.state.session_args.get('pane_kind',[b'standalone'])[0]==b'gui'
            outcome=pn.state.session_args.get('outcome',[b'recover'])[0].decode()
            victim=(GraphVisualizationGUI if gui_probe else GraphVisualization)(nx.path_graph(3),pos={i:(float(i),float(i%2),.2*i)[:dimension] for i in range(3)},**({'force_3d':dimension==3,'height':300} if gui_probe else {}))
            surface=victim.view();pane=victim._pane if gui_probe else surface
            shared_state.update(owner=victim,surface=surface,pane=pane,gui=gui_probe)
            build=CameraInitializer._get_model;original=KeyboardInterrupt('bootstrap cancelled');rejected=False
            def bootstrap(initializer,*args,**kwargs):
                nonlocal rejected
                model=build(initializer,*args,**kwargs)
                try:shared_right.append(surface)
                except RuntimeError as error:
                    if 'already being constructed' not in str(error):raise
                    rejected=True
                else:raise AssertionError('Pending root reuse was accepted')
                shared_right.clear()
                if outcome=='cancel':raise original
                if outcome=='remove':shared_left.clear()
                return model
            CameraInitializer._get_model=bootstrap
            try:
                try:shared_left.append(surface)
                except BaseException as error:
                    expected=outcome=='cancel' and error is original or outcome=='remove' and isinstance(error,RuntimeError) and 'released' in str(error)
                    if not expected:raise
                    preserved=True
                else:preserved=outcome=='recover'
            finally:CameraInitializer._get_model=build
            if outcome!='recover':
                shared_left.clear();shared_right.clear();shared_left.append(surface)
            shared_right.append(surface)
            key=next(iter(surface._models));shared_state['key']=key
            model=surface._models[key][0]
            packet=dict(rejected=rejected,error_preserved=preserved,wrapper_shared=shared_left._models[key][0].children[0] is model and shared_right._models[key][0].children[0] is model,
                        parents=len(surface._model_parents[key]),pending_drained=not surface._mounts.pending and not pane._mounts.pending,open=not victim.closed)
            remove_left.disabled=False;edit_shared.disabled=False;remove_right.disabled=False
            result.object='<pre data-remediation-state>'+escape(json.dumps(packet))+'</pre>'
            return
        if mode == 'r86':
            from alg_graphs import GraphVisualization
            gui_probe=pn.state.session_args.get('pane_kind',[b'standalone'])[0]==b'gui'
            victim=(GraphVisualizationGUI if gui_probe else GraphVisualization)(nx.path_graph(3),pos={i:(float(i),float(i%2),.2*i)[:dimension] for i in range(3)},**({'force_3d':dimension==3,'height':300} if gui_probe else {}))
            nested_state['owner']=victim
            surface=victim.view();pane=victim._pane if gui_probe else surface
            caller_input=pn.widgets.TextInput(label='Nested parent caller',value='caller')
            host=pn.Column(caller_input,surface,height=400,sizing_mode='stretch_width')
            kind=pn.state.session_args.get('nested_action',[b'error'])[0].decode()
            phase=pn.state.session_args.get('phase',[b'preprocess'])[0].decode()
            original=KeyboardInterrupt('outer cancelled') if kind=='cancel' else ValueError('outer failed')
            doc=pn.state.curdoc;before_callbacks=set(doc.session_destroyed_callbacks)
            prewarm=victim._prewarm_pane if gui_probe else None
            owned_components=tuple(component for component in (surface,pane,prewarm) if component is not None)
            preprocess=surface._preprocess;register=doc.on_session_destroyed;inner=[];fired=False
            def nested():
                nonlocal fired
                if fired:return
                fired=True;inner.append(host.get_root(doc))
                if kind=='close':victim.close()
                else:raise original
            if phase=='preprocess':
                def finalize(*args,**kwargs):preprocess(*args,**kwargs);nested()
                surface._preprocess=finalize
            else:
                def registration(callback):register(callback);nested()
                doc.on_session_destroyed=registration
            try:
                try:surface.get_root(doc)
                except BaseException as error:
                    expected=set() if kind=='close' else {inner[0].id}
                    owned={entry[2] for component in owned_components for entry in component._mounts.roots.values()}
                    payload=dict(error_type=type(error).__name__,error_preserved=kind=='close' or error is original,
                                 exact_roots=set(surface._models)==set(pane._models)==set(surface._mounts.roots)==expected,
                                 callbacks_exact=set(doc.session_destroyed_callbacks)==before_callbacks|owned,
                                 prewarm_roots_exact=prewarm is None or set(prewarm._models)==set(prewarm._mounts.roots)==expected,
                                 public_drained=not surface._root_acquisitions,pending_drained=not surface._mounts.pending and not pane._mounts.pending)
            finally:surface._preprocess=preprocess;doc.on_session_destroyed=register
            caller_input.value='caller after indirect rollback';nested_caller.value='caller after indirect rollback'
            payload['caller_live']=caller_input._models[inner[0].id][0].value==caller_input.value
            if kind=='close':host.remove(surface)
            nested_holder.append(host)
            if kind!='close':
                nested_close.disabled=False
                update_probe=pn.widgets.Button(name='Update retained graph')
                def update_retained(event,owner=victim,is_gui=gui_probe):
                    if is_gui:owner._node_size_widget.value=29
                    else:owner.node_size=29;owner.update()
                update_probe.on_click(update_retained);nested_holder.insert(0,update_probe)
            result.object='<pre data-remediation-state>'+escape(json.dumps(payload))+'</pre>'
            return
        if mode == 'r83':
            from alg_graphs import GraphVisualization
            from alg_graphs.camera_pane import CameraInitializer
            gui_probe=pn.state.session_args.get('pane_kind',[b'standalone'])[0]==b'gui'
            victim=(GraphVisualizationGUI if gui_probe else GraphVisualization)(nx.path_graph(3),pos={i:(float(i),float(i%2),.2*i)[:dimension] for i in range(3)},**({'force_3d':dimension==3,'height':300} if gui_probe else {}))
            nested_state['owner']=victim
            surface=victim.view();pane=victim._pane if gui_probe else surface
            doc=pn.state.curdoc;prior=surface.get_root(doc)
            kind=pn.state.session_args.get('nested_action',[b'error'])[0].decode()
            original=KeyboardInterrupt('bootstrap cancelled') if kind=='cancel' else ValueError('bootstrap failed')
            build=CameraInitializer._get_model;captured=[]
            def interrupted(initializer,*args,**kwargs):
                model=build(initializer,*args,**kwargs);captured.append((initializer,model))
                if kind=='close':victim.close();return model
                raise original
            CameraInitializer._get_model=interrupted
            try:
                try:surface.get_root(doc)
                except BaseException as error:
                    expected=set() if kind=='close' else {prior.id}
                    payload=dict(error_type=type(error).__name__,error_preserved=kind=='close' or error is original,
                                 exact_roots=set(pane._models)==set(pane._plot_models)==set(pane._mounts.roots)==expected,
                                 pending_drained=not pane._mounts.pending,closed=victim.closed,
                                 bootstrap_released=all(not item._models and model.data.target is None for item,model in captured))
            finally:CameraInitializer._get_model=build
            nested_caller.value='caller after pane rollback';payload['caller_preserved']=bool(nested_caller._models)
            if kind!='close':
                nested_holder.append(surface);nested_close.disabled=False
                update_probe=pn.widgets.Button(name='Update probe style')
                def change_probe(event,owner=victim,is_gui=gui_probe):
                    if is_gui:owner._node_size_widget.value=29
                    else:owner.node_size=29;owner.update()
                update_probe.on_click(change_probe);nested_holder.append(update_probe)
            result.object='<pre data-remediation-state>'+escape(json.dumps(payload))+'</pre>'
            return
        if mode == 'r82':
            victim=GraphVisualizationGUI(nx.path_graph(3),pos={i:(float(i),float(i%2),.2*i)[:dimension] for i in range(3)},force_3d=dimension==3,height=300)
            nested_state['owner']=victim
            row=victim.view();service=row._accessibility_service;widget=victim._node_size_widget
            kind=pn.state.session_args.get('nested_action',[b'error'])[0].decode()
            original=KeyboardInterrupt('final refresh cancelled') if kind=='cancel' else ValueError('final refresh failed')
            doc=pn.state.curdoc;inner=[row.get_root(doc)];entered=0
            def final_refresh(event):
                nonlocal entered
                entered+=1
                if entered!=2:return
                inner.append(row.get_root(doc))
                if kind=='close':victim.close()
                else:raise original
            watcher=service.param.watch(final_refresh,'labels',onlychanged=False)
            try:
                try:row.get_root(doc)
                except BaseException as error:
                    expected=set() if kind=='close' else {model.id for model in inner}
                    payload=dict(error_type=type(error).__name__,error_preserved=kind=='close' or error is original,
                                 exact_roots=set(row._models)==set(widget._models)==set(row._mounts.roots)==set(row._tab_header_lifetimes)==expected,
                                 inner_count=len(inner),pending_drained=not row._mounts.pending,closed=victim.closed)
            finally:service.param.unwatch(watcher)
            nested_caller.value='caller after nested rollback'
            payload['caller_preserved']=bool(nested_caller._models)
            if kind!='close':
                widget.value=29
                payload['inner_models_live']=all(model.value==29 for model,_ in widget._models.values())
                nested_holder.append(row);nested_close.disabled=False
            else:payload['inner_models_live']=True
            result.object='<pre data-remediation-state>'+escape(json.dumps(payload))+'</pre>'
            return
        if mode == 'r79':
            victim=GraphVisualizationGUI(nx.path_graph(3),pos={i:(float(i),float(i%2),.2*i)[:dimension] for i in range(3)},force_3d=dimension==3,height=300)
            nested_state['owner']=victim
            row=victim.view();service=row._accessibility_service;widget=victim._node_size_widget
            kind=pn.state.session_args.get('nested_action',[b'error'])[0].decode()
            original=KeyboardInterrupt('outer cancelled') if kind=='cancel' else ValueError('outer failed')
            entered=0;inner=[];doc=pn.state.curdoc
            def acquire_inner(event):
                nonlocal entered
                if entered>=2:return
                entered+=1;level=entered
                inner.append(row.get_root(doc))
                if level==1:
                    if kind=='close':victim.close()
                    else:raise original
            watcher=service.param.watch(acquire_inner,'labels')
            try:
                try:row.get_root(doc)
                except BaseException as error:
                    expected=set() if kind=='close' else {model.id for model in inner}
                    payload=dict(error_type=type(error).__name__,error_preserved=kind=='close' or error is original,
                                 exact_roots=set(row._models)==set(widget._models)==set(row._mounts.roots)==set(row._tab_header_lifetimes)==expected,
                                 inner_count=len(inner),pending_drained=not row._mounts.pending,closed=victim.closed)
            finally:service.param.unwatch(watcher)
            nested_caller.value='caller after nested rollback'
            payload['caller_preserved']=bool(nested_caller._models)
            if kind!='close':
                widget.value=29
                payload['inner_models_live']=all(model.value==29 for model,_ in widget._models.values())
                nested_holder.append(row);nested_close.disabled=False
            else:payload['inner_models_live']=True
            result.object='<pre data-remediation-state>'+escape(json.dumps(payload))+'</pre>'
            return
        if mode == 'r74':
            from bokeh.document import Document
            victim=GraphVisualizationGUI(nx.path_graph(3),pos={i:(float(i),float(i%2),.2*i)[:dimension] for i in range(3)},force_3d=dimension==3,height=300)
            row=victim.view();service=row._accessibility_service;widget=victim._node_size_widget
            caller=pending_caller
            doc=pn.state.curdoc;root=doc.get_model_by_id(next(iter(caller._models)))
            kind=pn.state.session_args.get('refresh_action',[b'close'])[0].decode()
            original=KeyboardInterrupt('refresh cancelled') if kind=='cancel' else ValueError('refresh failed')
            components=tuple(row.select())
            fired=False
            def during_refresh(event):
                nonlocal fired
                if fired:return
                fired=True
                if kind=='close':victim.close()
                else:raise original
            build=widget._get_model
            def close_after_child(*args,**kwargs):
                model=build(*args,**kwargs);victim.close();return model
            watcher=service.param.watch(during_refresh,'labels') if kind!='child' else None
            if kind=='child':widget._get_model=close_after_child
            try:
                try:row._get_model(doc,root,root)
                except BaseException as error:
                    payload=dict(error_type=type(error).__name__,error_preserved=kind in ('close','child') or error is original,
                                 models_drained=all(not getattr(component,'_models',{}) for component in components),pending_drained=not row._mounts.pending,
                                 lifetime_drained=not row._tab_header_lifetimes,closed=victim.closed)
                caller.value='caller after refresh failure'
                payload['caller_preserved']=caller._models[root.id][0].value==caller.value
                if kind not in ('close','child'):
                    retry=row.get_root(doc);widget.value=29
                    payload['recovered']=not service.disposed and victim.vis.node_size==29 and retry.id in widget._models
                else:payload['recovered']=True
                victim.close();victim.close()
                payload['final_models_drained']=not row._models and not widget._models
                payload['main_open']=not gui.closed
                result.object='<pre data-remediation-state>'+escape(json.dumps(payload))+'</pre>'
            finally:
                if watcher is not None:service.param.unwatch(watcher)
                widget._get_model=build
                victim.close()
            return
        if mode == 'r70':
            from bokeh.document import Document
            from bokeh.models import Row,CustomJS
            from bokeh.events import DocumentReady
            from alg_graphs.tab_headers import TabHeaderLifetime
            root=Row();doc=Document();doc.add_root(root)
            caller=CustomJS(code='void 0');root.js_on_event(DocumentReady,caller)
            signals=[life.signal for life in reentrant_row._tab_header_lifetimes.values()]
            original_register=TabHeaderLifetime.register
            def close_on_root(attr,old,new):
                owned=[cb for cb in new.get('document_ready',[]) if cb is not caller]
                if owned:
                    signals.extend(cb.args['lifetime'] for cb in owned);reentrant_victim.close()
            def close_on_source(life):
                signals.append(life.signal)
                life.signal.on_change('js_property_callbacks',lambda attr,old,new:reentrant_victim.close())
                return original_register(life)
            stage=pn.state.session_args.get('close_stage',[b'root'])[0]
            if stage==b'root':root.on_change('js_event_callbacks',close_on_root)
            else:TabHeaderLifetime.register=close_on_source
            try:
                reentrant_row._accessibility_service._get_model(doc,root,root)
            except RuntimeError as error:
                payload=dict(error=str(error),signals_closed=bool(signals) and all(signal.data['closed'][0] for signal in signals),
                             victim_closed=reentrant_victim.closed,ownership_drained=not reentrant_row._tab_header_lifetimes and not reentrant_row._accessibility_initializers,
                             models_drained=not reentrant_row._accessibility_service._models,
                             caller_preserved=root.js_event_callbacks=={'document_ready':[caller]},main_open=not gui.closed)
            finally:
                TabHeaderLifetime.register=original_register
                if stage==b'root':root.remove_on_change('js_event_callbacks',close_on_root)
            reentrant_victim.close()
            result.object='<pre data-remediation-state>'+escape(json.dumps(payload))+'</pre>'
            return
        if mode in ('r63','r69'):
            from bokeh.models import Row,CustomJS
            from bokeh.events import DocumentReady
            from alg_graphs.tab_headers import TabHeaderLifetime
            root=Row();caller=CustomJS(code='void 0');root.js_on_event(DocumentReady,caller)
            acquired=[]
            def fail(attr,old,new):
                owned=[callback for callback in new.get('document_ready',[]) if callback is not caller]
                if owned:
                    acquired.extend(owned)
                    kind=pn.state.session_args.get('interrupt',[b'keyboard'])[0]
                    error_type=(SystemExit if kind==b'exit' else KeyboardInterrupt) if mode=='r69' else RuntimeError
                    raise error_type('registration observer')
            root.on_change('js_event_callbacks',fail)
            try:
                TabHeaderLifetime(root,root)
            except BaseException as error:
                payload=dict(error=str(error),error_type=type(error).__name__,signals_closed=all(callback.args['lifetime'].data['closed'][0] for callback in acquired),caller_preserved=root.js_event_callbacks=={'document_ready':[caller]})
            finally:root.remove_on_change('js_event_callbacks',fail)
            gui._node_size_widget.value=26.
            payload['node_size']=gui.vis.node_size
            result.object='<pre data-remediation-state>'+escape(json.dumps(payload))+'</pre>'
            return
        if mode == 'r50':
            gui.vis.set_signal([1.,2.,3.])
            accepted = gui.vis.signal_values
            before = gui.vis.fig.to_json()
            try:
                gui.vis.set_signal(np.ma.array([1.,999.,3.],mask=[False,True,False]))
            except ValueError:
                preserved = gui.vis.signal_values is accepted and gui.vis.fig.to_json()==before
            else:
                preserved = False
            gui.vis.set_signal([2.,4.,6.])
            gui.update()
            payload = dict(rejected_and_preserved=preserved,recovered=gui.vis.signal_values.tolist())
        elif mode == 'r51':
            from alg_graphs.widget_compat import set_widget_label, displayed_param_widgets
            set_widget_label(gui._node_size_widget,'Radius (mm)')
            set_widget_label(displayed_param_widgets(gui.tab_signal_vis)['signal_node_color'],'Stem tint')
            set_widget_label(gui._height_widget,'Plot height (px)')
            payload = dict(renamed=True)
        elif mode == 'r52':
            from alg_graphs import compute_shortest_paths
            graph=nx.Graph();graph.add_edge(0,1,cost=2);graph.add_node(2)
            before=compute_shortest_paths(graph,0,weight='cost')
            graph.add_nodes_from(range(3,14))
            after=compute_shortest_paths(graph,0,weight='cost')
            reverse=compute_shortest_paths(nx.DiGraph([(0,1,{'cost':2})]),1,weight='cost',reverse=True)
            payload=dict(reachable=sorted(before),unchanged=before==after,reverse_distance=reverse[0])
        elif mode == 'r53':
            from alg_graphs import compute_graph_diameter
            before=gui.vis.fig.to_json()
            bad=gui.G.copy();nx.set_edge_attributes(bad,float('nan'),'cost')
            try:
                compute_graph_diameter(bad,weight='cost')
            except ValueError:
                rejected=True
            else:
                rejected=False
            good=gui.G.copy();nx.set_edge_attributes(good,2,'cost')
            payload=dict(rejected=rejected,figure_preserved=before==gui.vis.fig.to_json(),valid_diameter=compute_graph_diameter(good,weight='cost'))
        elif mode == 'r59':
            add_nested_controls()
            payload=dict(added=4)
        elif mode == 'r58':
            from alg_graphs.widget_compat import set_widget_label,displayed_param_widgets
            set_widget_label(gui._node_size_widget,'Gain (invalid) channel')
            set_widget_label(displayed_param_widgets(gui.tab_signal_vis)['signal_node_color'],'Motor (invalid)')
            payload=dict(renamed=True)
        elif mode == 'r57':
            payload=dict(owners=3,expires_on_disconnect=True,session_key=cleanup_session_key)
        elif mode == 'r56':
            from alg_graphs import compute_shortest_paths
            route=nx.DiGraph();route.add_edge(0,1,cost=np.int64(2**62));route.add_edge(1,2,cost=np.int64(2**62))
            before=gui.vis.fig.to_json()
            distance=compute_shortest_paths(route,0,weight='cost')[2]
            overflow=nx.path_graph(3);nx.set_edge_attributes(overflow,1e308,'cost')
            try:
                compute_shortest_paths(overflow,0,weight='cost')
            except ValueError:
                rejected=True
            else:
                rejected=False
            payload=dict(distance=str(distance),exact_integer=type(distance) is int,
                         overflow_rejected=rejected,figure_preserved=before==gui.vis.fig.to_json(),
                         caller_cost_preserved=isinstance(route[0][1]['cost'],np.int64))
        elif mode == 'r55':
            with gui.transaction():
                gui.vis.node_color=np.array([0.,.5,1.])
                gui.vis.node_color_mode='numeric'
                gui.vis.node_cmap='plotly:Viridis'
                gui.update()
            uids=tuple(t.uid for t in gui.vis.fig.data)
            camera=gui.vis.fig.layout.scene.camera.to_plotly_json()
            values=gui.vis._color_channels['node_color'].values
            gui.vis.node_cmap='PLOTLY:VIRIDIS_R'
            gui.update()
            payload=dict(uids_preserved=uids==tuple(t.uid for t in gui.vis.fig.data),
                         camera_preserved=camera==gui.vis.fig.layout.scene.camera.to_plotly_json(),
                         values_preserved=values is gui.vis._color_channels['node_color'].values)
        else:
            raise ValueError('Unknown remediation mode')
        result.object = '<pre data-remediation-state>'+escape(json.dumps(payload))+'</pre>'
    action.on_click(verify_remediation)
    pn.state.curdoc.on_session_destroyed(lambda context,gui=gui:gui.close())
    pn.Column(gui.view(),*extra_views,action,result).servable(title='Remediation verification')
elif pn.state.session_args.get('standalone', [b'0'])[0] == b'1':
    import networkx as nx
    from alg_graphs import GraphVisualization
    pn.extension('plotly')
    dimension = int(pn.state.session_args.get('dimension',[b'3'])[0])
    renderer = GraphVisualization(nx.path_graph(3),pos={i:(float(i),float(i%2),.2*i)[:dimension] for i in range(3)},fig_size=(500,620))
    renderer_owners = {'renderer':renderer}
    pane = renderer.view()
    host = pn.Column(pane)
    append = pn.widgets.Button(name='Append renderer legend')
    replace = pn.widgets.Button(name='Replace renderer legend')
    remove = pn.widgets.Button(name='Remove renderer legend')
    edit = pn.widgets.Button(name='Publish renderer edit')
    close = pn.widgets.Button(name='Close renderer')
    recreate = pn.widgets.Button(name='Recreate after closed edits')
    def recreate_after_close(event):
        global renderer
        renderer.close()
        renderer.node_textfont['size'] = 77
        renderer.arrow_params['style'] = 5
        renderer = GraphVisualization(nx.path_graph(3),pos={i:(float(i),float(i%2),.2*i)[:dimension] for i in range(3)},fig_size=(500,620))
        renderer_owners['renderer'] = renderer
        renderer.node_size = 26.
        host[0] = renderer.view()
    recreate.on_click(recreate_after_close)
    append.on_click(lambda event: host.append(pn.pane.Markdown('Renderer application legend')))
    replace.on_click(lambda event: host.__setitem__(-1,pn.pane.Markdown('Replacement renderer legend')))
    remove.on_click(lambda event: host.pop(-1))
    def publish(event):
        renderer.node_size = 24.
        renderer.update(nodes=True,edges=False,arrows=False,signal=False,refresh=True)
    edit.on_click(publish)
    close.on_click(lambda event: renderer.close())
    pn.state.curdoc.on_session_destroyed(lambda context,owners=renderer_owners: owners['renderer'].close())
    pn.Column(pn.Row(append,replace,remove,edit,close,recreate),host).servable()
else:
    """Local, seeded integration fixture using the production viewer and controls."""
    import json
    import param
    from html import escape
    import networkx as nx
    import numpy as np
    import panel as pn
    from alg_graphs import GraphVisualizationGUI

    if 'throttled' in pn.state.session_args:
        pn.config.throttled = pn.state.session_args['throttled'][0] == b'1'
    host_notifications = pn.state.session_args.get('notifications', [b'1'])[0] != b'0'
    pn.extension("plotly", notifications=host_notifications)
    dimension = int(pn.state.session_args.get("dimension", [b"2"])[0])
    graph = nx.DiGraph()
    nodes = ["left", 17, ("tuple", 0)]
    graph.add_nodes_from(nodes)
    graph.add_edges_from([(nodes[0], nodes[1]), (nodes[1], nodes[2]), (nodes[2], nodes[0])])
    geometry_mode=pn.state.session_args.get('geometry',[b'0'])[0]==b'1'
    if geometry_mode:
        graph.add_edges_from([(nodes[1],nodes[0]),(nodes[1],nodes[1])])
    scale=1e6 if geometry_mode else 1.
    positions = {node: tuple(scale*value for value in (float(i),float(i%2),.2*i)[:dimension]) for i,node in enumerate(nodes)}
    gui = GraphVisualizationGUI(graph, pos=positions, force_3d=dimension == 3,
                                width=620, height=int(pn.state.session_args.get("height", [b"500"])[0]), allow_signal=True,
                                node_signal_colorize=True)
    gui.show_signal(dict(zip(nodes, [-2., 0., 3.])))
    with gui.transaction():
        gui.vis.set_signal([-2., 0., 3.])
        gui.vis.node_showscale = True
        gui.vis.node_clim = (-3., 3.)
        gui.vis.node_colorbar_title = "Node signal (V)"
        gui.update(rebuild=True)
    # Test-only seeded backend alerts exercise identity routing where native inputs clamp.
    error_field = pn.state.session_args.get("error_field", [b""])[0].decode()
    if error_field in {"node_opacity", "node_line_width", "node_textfont.size", "node_textfont.family"}:
        gui._notify_help("Rejected test value for " + error_field, error=True, field=error_field)
    state = pn.pane.HTML("")
    publications = [0]
    camera_capture = [0]
    original_size = dict(height=int(gui.height), width=int(gui.width))
    restore_completions = [0]
    def report(event=None):
        if event is not None:
            publications[0] += 1
        payload = dict(restore_completions=restore_completions[0], camera_capture=camera_capture[0], camera_epoch=gui._camera_slider_epoch,
                       camera_parameters=dict(r=gui.camera_r,azimuth=gui.camera_azimuth,elevation=gui.camera_elevation),
                       camera_commands=[dict(commit=item.commit,revision=item.revision,sequence=item.sequence) for item in gui._camera_slider_commits._initializers.values()],
                       height=gui.height, width=gui.width, signal_edge_scalefactor=gui.vis.signal_edge_scalefactor, accepted_camera=gui.camera_params, camera_interactions=dict(gui._camera_interactions), last_relayout=gui._pane.relayout_data, global_notifications=pn.config.notifications, global_throttled=pn.config.throttled, dimension=3 if gui.force_3d else 2, publications=publications[0],
                       layout=getattr(gui.layout, "__name__", str(gui.layout)), node_signal_cmap=gui.node_signal_cmap,
                       node_size=(np.asarray(gui.vis.node_size,dtype=float).tolist() if isinstance(gui.vis.node_size,np.ndarray) else gui.vis.node_size), edge_width=gui.vis.edge_width,
                       edge_color_mode=gui.vis.edge_color_mode, node_cmap=gui.vis.node_cmap, show_nodes=gui.vis.show_nodes,
                       show_signal=gui.vis.show_signal, show_arrows=gui.vis.show_arrows,
                       dense_graph_mode=gui.vis.dense_graph_mode, dense_graph_node_size=gui.vis.dense_graph_node_size,
                       dense_graph_edge_stride=gui.vis.dense_graph_edge_stride)
        from alg_graphs.viewer_settings import _json_value
        state.object = '<details><summary>Test diagnostics</summary><pre data-viewer-state>' + escape(json.dumps(_json_value(payload))) + '</pre></details>'
    report()
    capture_camera = pn.widgets.Button(name='Capture camera diagnostics')
    def capture_camera_state(event):
        camera_capture[0] += 1
        report()
    capture_camera.on_click(capture_camera_state)
    if pn.state.session_args.get('size_releases',[b'0'])[0]==b'1':
        project_size = pn.widgets.Button(name='Project original size')
        def project_original_size(event):
            with gui.transaction():
                gui.param.update(**original_size)
        project_size.on_click(project_original_size)
        gui._tab_general.append(project_size)
    def restored_camera_state(event):
        if gui.closed:return
        restore_completions[0] += 1
        report()
    gui._restore_btn.on_click(restored_camera_state)
    watcher = gui._pane.param.watch(report, "object")
    gui._pane.param.watch(lambda event: report(), "relayout_data")
    gui.param.watch(lambda event: report(), "camera_r")
    def cleanup(context, gui=gui, watcher=watcher):
        gui._pane.param.unwatch(watcher) if gui._pane is not None else None
        gui.close()
    pn.state.curdoc.on_session_destroyed(cleanup)
    def command_and_stale(event):
        if not gui.force_3d:
            gui._on_force3d_button()
        gui.camera_r = 4.
        gui._arm_camera_relayout_guard(1., reason='test late transport')
        gui._pane.relayout_data = {'scene.camera': gui._normalize_camera({'eye': {'x': 1.8, 'y': 0., 'z': 0.}})}

    camera_history = pn.widgets.Button(name='Command camera then reject stale event')
    camera_history.on_click(command_and_stale)
    param_save = pn.widgets.Button(name='Param SAVE')
    param_restore = pn.widgets.Button(name='Param RESTORE')
    param_save.on_click(lambda event: gui.param.trigger('SAVE'))
    param_restore.on_click(lambda event: gui.param.trigger('RESTORE'))
    reject_wide = pn.widgets.Button(name='Reject wide signal')
    def reject_wide_signal(event):
        with np.errstate(over='ignore'):
            candidate = np.array(['1e400']*len(nodes), dtype=np.longdouble)
        try:
            gui.vis.set_signal(candidate)
        except ValueError as error:
            gui._notify_help(str(error), error=True, field='signal_values')
    reject_wide.on_click(reject_wide_signal)
    font_actions = []
    font_result = pn.pane.HTML('<details><summary>Font validation diagnostics</summary><pre data-font-validation>ready</pre></details>')
    for field, value in [('color','bad-color'), ('size',-3), ('family',{})]:
        action = pn.widgets.Button(name='Batch invalid font ' + field)
        def invalid_font(event, field=field, value=value):
            from alg_graphs.graphvisualization_helpers import _FontValidationError
            try:
                with gui.transaction():
                    with gui.transaction():
                        gui.vis.node_textfont = {field:value}
                        gui.update(nodes=True, edges=False, arrows=False, signal=False)
            except _FontValidationError as error:
                if error.field != 'node_textfont.'+field:raise
                font_result.object = '<details><summary>Font validation diagnostics</summary><pre data-font-validation>'+escape(json.dumps(dict(error_type=type(error).__name__,field=error.field)))+'</pre></details>'
            else:raise AssertionError('Invalid font did not report its validation failure')
        action.on_click(invalid_font)
        font_actions.append(action)
    legend = pn.pane.Markdown('Application legend')
    append_legend = pn.widgets.Button(name='Append application legend')
    replace_legend = pn.widgets.Button(name='Replace application legend')
    remove_legend = pn.widgets.Button(name='Remove application legend')
    append_legend.on_click(lambda event: gui.view().append(legend))
    def replace_application_legend(event):
        gui.view()[-1] = pn.pane.Markdown('Replacement legend')
    replace_legend.on_click(replace_application_legend)
    remove_legend.on_click(lambda event: gui.view().pop(-1))
    wide_settings = pn.widgets.Button(name='Prepare wider NumPy settings')
    def prepare_wide_settings(event):
        gui.vis.node_clim = (np.longdouble('-3'),np.longdouble('3'))
        gui.vis.node_size = np.array([12.,14.,16.],dtype=np.longdouble)
        gui.update(nodes=True,edges=False,arrows=False,signal=False)
    wide_settings.on_click(prepare_wide_settings)
    public_styles = pn.widgets.Button(name='Apply public renderer styles')
    mixed_styles = pn.widgets.Button(name='Apply mixed renderer styles')
    def apply_public_styles(event):
        gui.vis.node_size = 24.
        gui.vis.edge_width = 4.
        gui.vis.node_textfont = {'color':'red','size':24.,'family':'Verdana'}
        gui.update(nodes=True,edges=True,arrows=False,signal=False)
    def apply_mixed_styles(event):
        gui.vis.node_size = np.array([12.,16.,20.])
        gui.vis.node_color = np.array([0.,1.,2.])
        gui.vis.node_color_mode = 'numeric'
        gui.vis.node_textfont = {'color':['red','green','blue'],'size':[12.,14.,16.],'family':['Arial','Verdana','Arial']}
        gui.update(nodes=True,edges=False,arrows=False,signal=False)
    edge_actions=[]
    for mode in ('numeric','categorical'):
        action=pn.widgets.Button(name='Prepare '+mode+' edge source')
        def prepare_edge(event,mode=mode):
            gui.vis.edge_color_mode=mode
            gui.vis.edge_color=np.arange(len(gui.vis.edge_list),dtype=float) if mode=='numeric' else ['A','B','A']
            gui.vis.show_arrows=True
            gui.update(nodes=False,edges=True,arrows=True,signal=False)
        action.on_click(prepare_edge);edge_actions.append(action)
    linked_actions=[]
    for target in ('renderer','gui','other widget'):
        action=pn.widgets.Button(name='Project linked '+target)
        def project_link(event,target=target):
            if target=='renderer':gui.vis.dense_graph_mode=True
            widget=gui._node_size_widget
            def observed(event):
                if event.new!=23.:return
                if target=='renderer':gui.vis.dense_graph_node_size=4.
                elif target=='gui':gui.force_3d=not gui.force_3d
                else:gui._edge_width_widget.value=9.
            handle=widget.param.watch(observed,'value')
            try:
                with gui.transaction():
                    gui.vis.node_size=23.;gui.update()
            finally:widget.param.unwatch(handle)
        action.on_click(project_link);linked_actions.append(action)
    projection_actions=[]
    projection_result=pn.pane.HTML('')
    for route in ('camera','symbol','numeric','display'):
        action=pn.widgets.Button(name='Check failed projection '+route)
        def failed_projection(event,route=route):
            from types import SimpleNamespace
            from alg_graphs.widget_compat import displayed_param_widgets
            widget={'camera':gui._camera_r_widget,'symbol':gui._node_symbol_widget,
                    'numeric':gui._node_size_widget,
                    'display':displayed_param_widgets(gui._tab_display_perf)['cache_edge_traces']}[route]
            calls=[]
            def fail(event):
                calls.append(event.new)
                raise RuntimeError('external observer failed')
            watcher=widget.param.watch(fail,'value')
            outcome='swallowed'
            try:
                if route=='camera':gui._set_panel_slider_value(widget,3.)
                elif route=='symbol':
                    with param.parameterized.discard_events(gui.vis):gui.vis.node_symbol='diamond'
                    gui._sync_node_symbol_ui_state()
                elif route=='numeric':gui._on_node_size_change(SimpleNamespace(new=22.))
                else:
                    with param.parameterized.discard_events(gui.vis):gui.vis.cache_edge_traces=False
                    gui._sync_display_control_state_from_vis()
            except RuntimeError as error:
                outcome=str(error)
            finally:widget.param.unwatch(watcher)
            projection_result.object='<pre data-projection-result>'+escape(json.dumps({'outcome':outcome,'calls':len(calls),
                'scoped':getattr(gui,'_projecting_widget',None),'symbol_busy':gui._syncing_node_symbol_widget}))+'</pre>'
            # This application boundary observes the failure, then explicitly recovers.
            if route=='camera':gui._sync_camera_sliders_from_params()
            gui.update(rebuild=True)
        action.on_click(failed_projection);projection_actions.append(action)
    projection_tools=pn.Column(*projection_actions, projection_result,
        visible=pn.state.session_args.get('projection',[b'0'])[0]==b'1')
    extreme_widths=pn.widgets.Button(name='Prepare extreme edge signal')
    def prepare_extreme_widths(event):
        with gui.transaction():
            gui.param.update(allow_signal=True,signal_target='edge',edge_signal_enable=True,edge_signal_width=True)
            gui.show_signal(dict(zip(gui.vis.edge_list,[-1e308,0.,1e308])))
    extreme_widths.on_click(prepare_extreme_widths)
    public_styles.on_click(apply_public_styles)
    mixed_styles.on_click(apply_mixed_styles)
    from uuid import uuid4
    from matplotlib import colormaps
    from matplotlib.colors import LinearSegmentedColormap
    from alg_graphs.color_scales import get_palette
    runtime_name = 'viewer_runtime_' + uuid4().hex
    palette_result = pn.pane.HTML('')
    palette_actions = []
    def remove_runtime_palette(registry=colormaps,name=runtime_name):
        if name in registry:
            registry.unregister(name)
    pn.state.curdoc.on_session_destroyed(lambda context,remove=remove_runtime_palette: remove())
    for stage in ('Register', 'Replace', 'Remove'):
        action = pn.widgets.Button(name=stage+' runtime palette')
        def change_runtime_palette(event, stage=stage):
            get_palette('matplotlib:viridis')
            remove_runtime_palette()
            if stage != 'Remove':
                colors = ['red','blue'] if stage == 'Register' else ['green','yellow']
                colormaps.register(LinearSegmentedColormap.from_list(runtime_name, colors))
                with gui.transaction():
                    gui.allow_signal = False
                    gui.vis.node_color_mode = 'numeric'
                    gui.vis.node_color = np.linspace(0.,1.,len(nodes))
                    gui.vis.node_clim = (0.,1.)
                    gui.vis.node_cmap = 'matplotlib:'+runtime_name
                    gui.update(nodes=True,edges=False,arrows=False,signal=False)
                palette_result.object = '<p>Runtime palette '+stage.lower()+' complete</p>'
            else:
                try:
                    get_palette('matplotlib:'+runtime_name)
                except ValueError:
                    gui.vis.node_cmap = 'Viridis'
                    gui.update(nodes=True,edges=False,arrows=False,signal=False)
                    palette_result.object = '<p>Runtime palette removed; lookup rejected; recovered</p>'
                else:
                    raise AssertionError('Removed palette still resolves')
        action.on_click(change_runtime_palette)
        palette_actions.append(action)
    server_tab_actions = []
    for index, name in [(0,'General'), (1,'Signal')]:
        action = pn.widgets.Button(name='Activate '+name+' from Python')
        action.on_click(lambda event, index=index: setattr(gui.controls, 'active', index))
        server_tab_actions.append(action)
    diameter_check = pn.widgets.Button(name='Check weighted diameter')
    diameter_result = pn.pane.HTML('')
    def check_diameter(event):
        from alg_graphs import compute_graph_diameter
        graph = nx.complete_graph(5)
        graph.remove_edge(2, 3)
        nx.set_edge_attributes(graph, 10, 'weight')
        for u, v, value in [(0,1,100), (2,4,1), (3,4,1)]:
            graph[u][v]['weight'] = value
        diameter_result.object = f'<p>Weighted diameter: {compute_graph_diameter(graph, weight="weight")}</p>'
    diameter_check.on_click(check_diameter)
    cleanup_check = pn.widgets.Button(name='Check interrupted cleanup', disabled=True)
    cleanup_mount = pn.widgets.Button(name='Mount cleanup victim')
    cleanup_host = pn.Column()
    cleanup_victim = {}
    def mount_cleanup_victim(event):
        victim = GraphVisualizationGUI(nx.path_graph(3), pos={i:(float(i),0.) for i in range(3)})
        cleanup_victim['gui'] = victim
        cleanup_host.objects = [victim.view()]
        cleanup_check.disabled = False
        cleanup_mount.disabled = True
    cleanup_mount.on_click(mount_cleanup_victim)
    pn.state.curdoc.on_session_destroyed(lambda context,victims=cleanup_victim: victims.get('gui') and victims['gui'].close())
    cleanup_result = pn.pane.HTML('')
    def check_cleanup(event):
        victim = cleanup_victim.pop('gui')
        layout = victim.view()
        renderer = victim.vis
        def fail(event):
            raise RuntimeError('application cleanup observer')
        handle = layout.param.watch(fail, 'objects')
        try:
            victim.close()
        except RuntimeError as error:
            outcome = str(error)
        finally:
            layout.param.unwatch(handle)
        victim.close()
        cleanup_check.disabled = True
        cleanup_result.object = f'<p>Cleanup: {outcome}; released={victim.closed and renderer.closed and renderer.fig is None and victim.vis is None}</p>'
    cleanup_check.on_click(check_cleanup)
    extra_tab_checks=[]
    if pn.state.session_args.get('tab_reliability',[b'0'])[0]==b'1':
        close_main=pn.widgets.Button(name='Close main viewer')
        def close_main_viewer(event,owner=gui,button=close_main):
            owner.close();button.disabled=True
        close_main.on_click(close_main_viewer)
        extra_tab_checks.append(close_main)
    display=gui.view()
    if pn.state.session_args.get('dynamic',[b'0'])[0]==b'1':
        display=pn.Tabs(('Viewer',display),('Away',pn.pane.Markdown('Away content')),dynamic=True)
    pn.Column(pn.pane.Markdown("# Graph viewer verification"), display, *extra_tab_checks, capture_camera, camera_history, param_save, param_restore, append_legend, replace_legend, remove_legend, reject_wide, *font_actions, font_result, public_styles, mixed_styles, *edge_actions, *linked_actions, projection_tools, extreme_widths, wide_settings, *palette_actions, palette_result, *server_tab_actions, diameter_check, diameter_result, cleanup_mount, cleanup_check, cleanup_host, cleanup_result, state,
              sizing_mode="stretch_width").servable(title="Graph viewer verification")
