const {test} = require('node:test');
const assert = require('node:assert/strict');
const {readFileSync} = require('node:fs');
const {join} = require('node:path');
const vm = require('node:vm');
const code = readFileSync(join(__dirname, '../alg_graphs/viewport.js'), 'utf8');
function fixture() {
  const calls = [], reports = [], microtasks = [], state = {removed:0};
  const original = function() {throw Error('wrong viewport target');};
  const remove = function() {state.removed++; this.is_destroyed=true; this.abort_signal.aborted=true;};
  const target = {is_destroyed:false,abort_signal:{aborted:false},plot(){state.plots=(state.plots??0)+1;return Promise.resolve();},resize_layout(){state.resizes=(state.resizes??0)+1;},_updateViewportProperty(){state.observations=(state.observations??0)+1;},_install_callbacks(){state.installs=(state.installs??0)+1;},_apply_pending_updates(){state.pending=(state.pending??0)+1;return Promise.resolve();},container:{_fullLayout:{xaxis:{range:[0,1]}}},
    model:{layout:{},viewport:{'xaxis.range':[2,4]}}, _plot_promise:Promise.resolve(), _updateViewportFromProperty:original, remove};
  const data = {target:target.model,disposed:false};
  const context = vm.createContext({structuredClone,queueMicrotask:fn=>microtasks.push(fn),window:{Plotly:{relayout:async (element, values)=>calls.push([element,values])}},
    view:{parent:{_child_views:new Map([[data.target,target]])}},data});
  const run = vm.compileFunction(code,[],{parsingContext:context});
  const install = () => run();
  return {calls,state,original,remove,target,data,context,install,reports,flushErrors(){for(const fn of microtasks.splice(0)){try{fn();}catch(error){reports.push(error);}}}};
}
test('shared viewport applies to the owned Plotly container without mutating the model',async()=>{
  const f=fixture();f.install();await f.target._updateViewportFromProperty();
  assert.equal(f.calls[0][0],f.target.container);
  assert.deepEqual(JSON.parse(JSON.stringify(f.calls[0][1])),{'xaxis.range':[2,4],_update_from_property:true});
  assert.deepEqual(f.target.model.viewport,{'xaxis.range':[2,4]});
  assert.equal(f.target._settingViewport,false);
});
for(const state of ['setting','equal']) test(`viewport skips ${state} observations`,async()=>{
  const f=fixture();f.install();
  if(state==='setting')f.target._settingViewport=true;
  if(state==='equal')f.target.model.viewport={'xaxis.range':[0,1]};
  await f.target._updateViewportFromProperty();assert.equal(f.calls.length,0);
});
test('viewport failures propagate and reset the setting flag',async()=>{
  const f=fixture(),error=Error('relayout failed');f.install();
  f.context.window.Plotly.relayout=async()=>{throw error;};
  await assert.rejects(f.target._updateViewportFromProperty(),e=>e===error);
  assert.equal(f.target._settingViewport,false);
});
test('viewport install is idempotent and final removal restores exact methods',()=>{
  const f=fixture();f.install();const update=f.target._updateViewportFromProperty;f.install();
  assert.equal(f.target._updateViewportFromProperty,update);f.target.remove();
  assert.equal(f.target._updateViewportFromProperty,f.original);assert.equal(f.target.remove,f.remove);
  assert.equal(f.state.removed,1);assert.equal(f.target._alg_graphs_dispose_viewport,undefined);
});
test('explicit disposal before layout restores viewport bindings without removing caller view',()=>{
  const f=fixture();f.install();f.data.disposed=true;f.install();f.install();
  assert.equal(f.target._updateViewportFromProperty,f.original);assert.equal(f.target.remove,f.remove);
  assert.equal(f.state.removed,0);
});

test('viewport disposal preserves methods subsequently owned by a caller',()=>{
  const f=fixture();f.install();const update=()=>{},remove=()=>{};
  f.target._updateViewportFromProperty=update;f.target.remove=remove;
  f.data.disposed=true;f.install();
  assert.equal(f.target._updateViewportFromProperty,update);assert.equal(f.target.remove,remove);
});

test('scene viewport requests keep the adapter but do not relayout axes',async()=>{
  const f=fixture();f.data.target.layout.scene={};f.install();
  assert.notEqual(f.target._updateViewportFromProperty,f.original);
  await f.target._updateViewportFromProperty();assert.equal(f.calls.length,0);
  f.data.disposed=true;f.install();assert.equal(f.target._updateViewportFromProperty,f.original);
});

function deferred(){let resolve,reject;const promise=new Promise((yes,no)=>{resolve=yes;reject=no;});return{promise,resolve,reject};}
for(const initial of ['rendering','uninitialized']) test(`latest viewport waits for ${initial} native work`,async()=>{
  const f=fixture(),render=deferred();f.install();f.target._plot_promise=render.promise;
  f.target._reacting=true;if(initial==='uninitialized')delete f.target.container._fullLayout;
  const result=f.target._updateViewportFromProperty();await Promise.resolve();assert.equal(f.calls.length,0);
  f.target._reacting=false;f.target.container._fullLayout={xaxis:{range:[0,1]}};render.resolve();
  await result;assert.equal(f.calls.length,1);
});
test('overlapping viewport requests serialize and coalesce the latest pending range',async()=>{
  const f=fixture(),entered=deferred(),finish=deferred();f.install();let active=0,max=0;
  f.context.window.Plotly.relayout=async(el,values)=>{
    active++;max=Math.max(max,active);f.calls.push(values);
    if(f.calls.length===1){entered.resolve();await finish.promise;}
    el._fullLayout.xaxis.range=values['xaxis.range'];active--;
  };
  f.target.model.viewport={'xaxis.range':[1,3]};const first=f.target._updateViewportFromProperty();await entered.promise;
  f.target.model.viewport={'xaxis.range':[2,4]};const second=f.target._updateViewportFromProperty();
  f.target.model.viewport={'xaxis.range':[4,6]};const last=f.target._updateViewportFromProperty();finish.resolve();
  await Promise.all([first,second,last]);assert.equal(max,1);assert.equal(f.calls.length,2);
  assert.deepEqual(Array.from(f.target.container._fullLayout.xaxis.range),[4,6]);
});
test('a viewport arriving after a queued render executes after that render',async()=>{
  const f=fixture(),finish=deferred(),entered=deferred(),events=[];f.install();
  f.context.window.Plotly.relayout=async(el,values)=>{events.push(values['xaxis.range'][0]);if(events.length===1){entered.resolve();await finish.promise;}};
  f.target.model.viewport={'xaxis.range':[1,3]};const first=f.target._updateViewportFromProperty();await entered.promise;
  f.target._plot_promise=f.target._plot_promise.then(()=>events.push('render'));
  f.target.model.viewport={'xaxis.range':[4,6]};const last=f.target._updateViewportFromProperty();finish.resolve();
  await Promise.all([first,last]);assert.deepEqual(events,[1,'render',4]);
});
test('a newer post-render viewport supersedes an unstarted request',async()=>{
  const f=fixture(),render=deferred();f.install();f.target._plot_promise=render.promise;
  const first=f.target._updateViewportFromProperty();
  f.target._plot_promise=f.target._plot_promise.then(()=>{});
  f.target.model.viewport={'xaxis.range':[4,6]};const last=f.target._updateViewportFromProperty();render.resolve();
  await Promise.all([first,last]);assert.equal(f.calls.length,1);assert.deepEqual(Array.from(f.calls[0][1]['xaxis.range']),[4,6]);
  assert.deepEqual(Array.from(f.target.model.viewport['xaxis.range']),[4,6]);
});
test('relayout rejection remains observable and the native chain supports recovery',async()=>{
  const f=fixture(),error=Error('viewport rejected');f.install();
  f.context.window.Plotly.relayout=async()=>{throw error;};
  await assert.rejects(f.target._updateViewportFromProperty(),e=>e===error);
  await f.target._plot_promise;
  f.context.window.Plotly.relayout=async(el,values)=>f.calls.push(values);
  await f.target._updateViewportFromProperty();assert.equal(f.calls.length,1);assert.equal(f.target._settingViewport,false);
});
test('disposal cancels queued viewport work while an active operation finishes',async()=>{
  const f=fixture(),entered=deferred(),finish=deferred();f.install();
  f.context.window.Plotly.relayout=async(el,values)=>{f.calls.push(values);entered.resolve();await finish.promise;};
  const first=f.target._updateViewportFromProperty();await entered.promise;
  f.target.model.viewport={'xaxis.range':[4,6]};const last=f.target._updateViewportFromProperty();
  f.data.disposed=true;f.install();finish.resolve();await Promise.all([first,last]);
  assert.equal(f.calls.length,1);assert.equal(f.target._settingViewport,false);assert.equal(f.target._updateViewportFromProperty,f.original);
});
for(const alreadyApplied of [false,true]) test(`native self-observation preserves a queued request (already applied: ${alreadyApplied})`,async()=>{
  const f=fixture(),render=deferred();f.install();f.target._plot_promise=render.promise;
  f.target.model.viewport={'xaxis.range':[4,6]};const last=f.target._updateViewportFromProperty();
  f.target._settingViewport=true;f.target.model.viewport={'xaxis.range':[0,1]};await f.target._updateViewportFromProperty();
  f.target._settingViewport=false;if(alreadyApplied)f.target.container._fullLayout.xaxis.range=[4,6];
  render.resolve();await last;assert.equal(f.calls.length,alreadyApplied?0:1);
  assert.deepEqual(Array.from(f.target.model.viewport['xaxis.range']),[4,6]);
});

test('a scheduled native render publishes its actual promise only after the preceding viewport',async()=>{
  const f=fixture(),entered=deferred(),finish=deferred(),render=deferred(),renderEntered=deferred(),events=[];f.install();
  f.context.window.Plotly.relayout=async(el,values)=>{events.push(values['xaxis.range'][0]);if(events.length===1){entered.resolve();await finish.promise;}};
  f.target.model.viewport={'xaxis.range':[1,3]};const first=f.target._updateViewportFromProperty();await entered.promise;
  f.target._plot_scheduled=true;
  f.target._plot_promise.then(()=>{f.target._plot_scheduled=false;f.target._reacting=true;events.push('render');f.target._plot_promise=render.promise.then(()=>{f.target._reacting=false;});renderEntered.resolve();});
  f.target.model.viewport={'xaxis.range':[2,4]};const second=f.target._updateViewportFromProperty();
  f.target.model.viewport={'xaxis.range':[4,6]};const last=f.target._updateViewportFromProperty();finish.resolve();await renderEntered.promise;
  await Promise.resolve();assert.deepEqual(events,[1,'render']);render.resolve();await Promise.all([first,second,last]);
  assert.deepEqual(events,[1,'render',4]);
});

for(const startScene of [false,true]) test(`dimensional cycles keep one working viewport adapter (initial scene: ${startScene})`,async()=>{
  const f=fixture();if(startScene)f.target.model.layout.scene={};f.install();const update=f.target._updateViewportFromProperty;
  let expected=0;
  for(const scene of [startScene,!startScene,startScene,!startScene]){
    f.target.model.layout=scene?{scene:{}}:{};
    f.target.model.viewport={'xaxis.range':[2,4]};await f.target._updateViewportFromProperty();
    if(!scene)expected++;
    assert.equal(f.calls.length,expected);assert.equal(f.target._updateViewportFromProperty,update);
  }
});
test('a Cartesian request queued before a scene transition cannot replay stale axes',async()=>{
  const f=fixture(),render=deferred();f.install();f.target._plot_promise=render.promise;
  const pending=f.target._updateViewportFromProperty();f.target.model.layout={scene:{}};render.resolve();await pending;
  assert.equal(f.calls.length,0);
  f.target.model.layout={};f.target.model.viewport={'xaxis.range':[4,6]};await f.target._updateViewportFromProperty();
  assert.equal(f.calls.length,1);assert.deepEqual(Array.from(f.calls[0][1]['xaxis.range']),[4,6]);
});

test('a shared immutable relayout envelope is delivered once to each scene view',async()=>{
  const a=fixture(),b=fixture();for(const f of [a,b]){f.target.model.layout={scene:{}};f.install();}
  const request={sequence:1,payload:{'scene.camera.eye.x':3.5}};
  for(const f of [a,b]){f.data.id='shared-initializer';f.data.relayout_request=request;f.install();}
  await Promise.all([a.target._plot_promise,b.target._plot_promise]);
  for(const f of [a,b]){f.install();await f.target._plot_promise;assert.equal(f.calls.length,1);assert.equal(f.calls[0][1]['scene.camera.eye.x'],3.5);assert.equal(f.calls[0][1]._update_from_property,undefined);}
  assert.deepEqual(request,{sequence:1,payload:{'scene.camera.eye.x':3.5}});
});
test('camera delivery and viewport delivery share one serial native work chain',async()=>{
  const f=fixture(),entered=deferred(),finish=deferred(),events=[];f.install();
  f.context.window.Plotly.relayout=async(el,values)=>{events.push(values['xaxis.range']?.[0]??'camera');if(events.length===1){entered.resolve();await finish.promise;}};
  f.target.model.viewport={'xaxis.range':[1,3]};const first=f.target._updateViewportFromProperty();await entered.promise;
  const camera=f.target._alg_graphs_submit_relayout({'scene.camera.eye.x':3.5},{source:'owner',sequence:1});
  f.target.model.viewport={'xaxis.range':[4,6]};const last=f.target._updateViewportFromProperty();finish.resolve();
  await Promise.all([first,camera,last]);assert.deepEqual(events,[1,'camera',4]);
});
test('retirement cancels pending immutable camera delivery',async()=>{
  const f=fixture(),render=deferred();f.install();f.target._plot_promise=render.promise;
  const pending=f.target._alg_graphs_submit_relayout({'scene.camera.eye.x':3.5},{source:'owner',sequence:1});
  f.data.disposed=true;f.install();render.resolve();await pending;assert.equal(f.calls.length,0);
  assert.equal(f.target._alg_graphs_submit_relayout,undefined);
});

for (const camera of [false,true]) test(`retired queued generations settle before live replacement (camera: ${camera})`, {timeout:1500}, async()=>{
  const f=fixture(),render=deferred();f.install();f.target._plot_promise=render.promise;
  const pending=[];
  for(let i=0;i<3;i++){
    pending.push(camera?f.target._alg_graphs_submit_relayout({'scene.camera.eye.x':i+2},{source:'owner',sequence:i+1}):f.target._updateViewportFromProperty());
    f.data.disposed=true;f.install();f.data.disposed=false;f.install();
  }
  f.target.model.viewport={'xaxis.range':[4,6]};const live=f.target._updateViewportFromProperty();
  render.resolve();await Promise.all([...pending,live]);
  assert.equal(f.calls.length,1);assert.deepEqual(Array.from(f.calls[0][1]['xaxis.range']),[4,6]);
  f.target.model.viewport={'xaxis.range':[7,9]};await f.target._updateViewportFromProperty();
  assert.equal(f.calls.length,2);
});

test('an active rejected generation cannot strand queued replacement work', {timeout:1500}, async()=>{
  const f=fixture(),entered=deferred(),finish=deferred(),error=Error('retired relayout failed');f.install();
  f.context.window.Plotly.relayout=async(el,values)=>{f.calls.push(values);if(f.calls.length===1){entered.resolve();await finish.promise;throw error;}};
  const active=f.target._updateViewportFromProperty();const rejection=assert.rejects(active,e=>e===error);await entered.promise;
  f.target.model.viewport={'xaxis.range':[3,5]};const queued=f.target._updateViewportFromProperty();
  f.data.disposed=true;f.install();f.data.disposed=false;f.install();
  const live=f.target._alg_graphs_submit_relayout({'scene.camera.eye.x':8},{source:'live',sequence:1});
  finish.resolve();await Promise.all([rejection,queued,live]);
  assert.equal(f.calls.length,2);assert.equal(f.calls[1]['scene.camera.eye.x'],8);
});


test('viewer camera bursts retain one pending promise and merge bounded scalar intent',async()=>{
  const f=fixture(),render=deferred();f.install();f.target._plot_promise=render.promise;
  const work=[];
  for(let i=1;i<=100;i++)work.push(f.target._alg_graphs_submit_relayout({'scene.camera.eye.x':i,'scene.uirevision':`r${i}`},{source:'owner',sequence:i,coalesce_camera:true}));
  work.push(f.target._alg_graphs_submit_relayout({'scene.camera.center.z':2},{source:'owner',sequence:101,coalesce_camera:true}));
  assert.equal(new Set(work).size,1);render.resolve();await Promise.all(work);
  assert.equal(f.calls.length,1);assert.equal(f.calls[0][1]['scene.camera.eye.x'],100);
  assert.equal(f.calls[0][1]['scene.camera.center.z'],2);assert.equal(f.calls[0][1]['scene.uirevision'],'r100');
});

for(const barrier of ['generic','render','viewport']) test(`camera coalescing preserves the ${barrier} boundary`,async()=>{
  const f=fixture(),render=deferred(),events=[];f.install();f.target._plot_promise=render.promise;
  f.context.window.Plotly.relayout=async(el,values)=>events.push(values['scene.camera.eye.x']??(values['xaxis.range']?'viewport':'generic'));
  const first=f.target._alg_graphs_submit_relayout({'scene.camera.eye.x':1},{source:'owner',sequence:1,coalesce_camera:true});
  let middle;
  if(barrier==='generic')middle=f.target._alg_graphs_submit_relayout({'annotations[0]':{text:'keep'}},{source:'owner',sequence:2});
  else if(barrier==='render')f.target._plot_promise=f.target._plot_promise.then(()=>events.push('render'));
  else middle=f.target._updateViewportFromProperty();
  const last=f.target._alg_graphs_submit_relayout({'scene.camera.eye.x':3},{source:'owner',sequence:3,coalesce_camera:true});
  render.resolve();await Promise.all([first,middle,last]);assert.deepEqual(events,[1,barrier,3]);
});

for(const payload of [{'annotations[0]':{text:'keep'}},{'scene.camera.eye':{x:1}},{'scene.camera.eye.x':Infinity}]) test(`generic relayout semantics survive camera opt-in (${JSON.stringify(payload)})`,async()=>{
  const f=fixture(),render=deferred();f.install();f.target._plot_promise=render.promise;
  const a=f.target._alg_graphs_submit_relayout(payload,{source:'owner',sequence:1,coalesce_camera:true});
  const b=f.target._alg_graphs_submit_relayout(payload,{source:'owner',sequence:2,coalesce_camera:true});
  assert.notEqual(a,b);render.resolve();await Promise.all([a,b]);assert.equal(f.calls.length,2);
});

test('generic absolute camera commands are ordered unless explicitly opted in',async()=>{
  const f=fixture(),render=deferred();f.install();f.target._plot_promise=render.promise;
  const work=[];for(let i=1;i<=10;i++)work.push(f.target._alg_graphs_submit_relayout({'scene.camera.eye.x':i},{source:'owner',sequence:i}));
  assert.equal(new Set(work).size,10);render.resolve();await Promise.all(work);assert.equal(f.calls.length,10);
});

test('active camera failure is observable while one pending latest camera recovers',async()=>{
  const f=fixture(),entered=deferred(),finish=deferred(),error=Error('active camera failed');f.install();
  f.context.window.Plotly.relayout=async(el,values)=>{f.calls.push(values);if(f.calls.length===1){entered.resolve();await finish.promise;throw error;}};
  const submit=i=>f.target._alg_graphs_submit_relayout({'scene.camera.eye.x':i},{source:'owner',sequence:i,coalesce_camera:true});
  const first=submit(1),rejection=assert.rejects(first,e=>e===error);await entered.promise;
  const work=[];for(let i=2;i<=100;i++)work.push(submit(i));assert.equal(new Set(work).size,1);
  finish.resolve();await Promise.all([rejection,...work]);assert.equal(f.calls.length,2);assert.equal(f.calls[1]['scene.camera.eye.x'],100);
});


test('retirement cancels coalesced camera intent without replay in a new generation',async()=>{
  const f=fixture(),render=deferred();f.install();f.target._plot_promise=render.promise;
  const work=[];for(let i=1;i<=100;i++)work.push(f.target._alg_graphs_submit_relayout({'scene.camera.eye.x':i},{source:'owner',sequence:i,coalesce_camera:true}));
  f.data.disposed=true;f.install();f.data.disposed=false;f.install();
  const live=f.target._alg_graphs_submit_relayout({'scene.camera.eye.x':200},{source:'live',sequence:1,coalesce_camera:true});
  render.resolve();await Promise.all([...work,live]);assert.equal(f.calls.length,1);assert.equal(f.calls[0][1]['scene.camera.eye.x'],200);
});


for (const stage of ['_updateViewportFromProperty','remove','_alg_graphs_submit_relayout','_alg_graphs_dispose_viewport']) {
  for (const afterEffect of [false,true]) test(`viewport cleanup attempts independent stages and retries ${stage} (after effect: ${afterEffect})`,()=>{
    const f=fixture(),error=Error(`restore ${stage} failed`);let armed=false;
    const target=f.target;
    f.target=new Proxy(target,{
      set(t,key,value){if(armed&&key===stage){armed=false;if(afterEffect)Reflect.set(t,key,value);throw error;}return Reflect.set(t,key,value);},
      deleteProperty(t,key){if(armed&&key===stage){armed=false;if(afterEffect)Reflect.deleteProperty(t,key);throw error;}return Reflect.deleteProperty(t,key);}
    });
    f.context.view.parent._child_views.set(f.data.target,f.target);f.install();
    const retire=f.target._alg_graphs_dispose_viewport;armed=true;
    assert.doesNotThrow(()=>f.target.remove());f.flushErrors();assert.equal(f.reports.at(-1),error);assert.equal(f.state.removed,1);
    if(stage!=='_alg_graphs_submit_relayout'||afterEffect)assert.equal(f.target._alg_graphs_submit_relayout,undefined);
    retire();retire();assert.equal(f.target._updateViewportFromProperty,f.original);assert.equal(f.target.remove,f.remove);
    assert.equal(f.target._alg_graphs_submit_relayout,undefined);assert.equal(f.target._alg_graphs_dispose_viewport,undefined);
    assert.equal(f.state.removed,1);
  });
}

test('viewport retirement and native removal failures are both reported',()=>{
  const f=fixture(),cleanup=Error('cleanup failed'),native=Error('native failed');let current;
  f.target.remove=()=>{f.state.removed++;throw native;};f.install();current=f.target._updateViewportFromProperty;
  Object.defineProperty(f.target,'_updateViewportFromProperty',{configurable:true,get:()=>current,set:value=>{current=value;throw cleanup;}});
  assert.doesNotThrow(()=>f.target.remove());f.flushErrors();assert.equal(f.reports.length,1);assert.deepEqual(Array.from(f.reports[0].errors),[cleanup,native]);
  assert.equal(f.state.removed,1);assert.equal(f.target._alg_graphs_submit_relayout,undefined);
});

test('incomplete viewport retirement cannot overwrite a successor owner on retry',()=>{
  const f=fixture(),error=Error('restore failed');f.install();let current=f.target._updateViewportFromProperty;
  const retire=f.target._alg_graphs_dispose_viewport;
  Object.defineProperty(f.target,'_updateViewportFromProperty',{configurable:true,get:()=>current,set:value=>{current=value;throw error;}});
  assert.throws(retire,e=>e===error);
  Object.defineProperty(f.target,'_updateViewportFromProperty',{value:current,writable:true,configurable:true});
  delete f.target._alg_graphs_dispose_viewport;f.install();const update=f.target._updateViewportFromProperty,remove=f.target.remove,submit=f.target._alg_graphs_submit_relayout;
  retire();assert.equal(f.target._updateViewportFromProperty,update);assert.equal(f.target.remove,remove);assert.equal(f.target._alg_graphs_submit_relayout,submit);
  assert.notEqual(f.target._alg_graphs_dispose_viewport,retire);
});

test('retiring an active axis generation releases its setting flag for successor intent',async()=>{
  const f=fixture(),entered=deferred(),finish=deferred();f.install();
  f.context.window.Plotly.relayout=async(el,values)=>{f.calls.push(values);if(f.calls.length===1){entered.resolve();await finish.promise;}};
  const active=f.target._updateViewportFromProperty();await entered.promise;
  f.data.disposed=true;f.install();assert.equal(f.target._settingViewport,false);
  f.data.disposed=false;f.install();f.target.model.viewport={'xaxis.range':[7,9]};const live=f.target._updateViewportFromProperty();
  finish.resolve();await Promise.all([active,live]);assert.equal(f.calls.length,2);assert.deepEqual(Array.from(f.calls[1]['xaxis.range']),[7,9]);
});


test('adapter retirement keeps a live renderer but terminal removal invalidates native resize state',()=>{
  const f=fixture();f.target._rendered=true;f.install();
  f.data.disposed=true;f.install();assert.equal(f.target._rendered,true);
  f.data.disposed=false;f.install();f.target.remove();assert.equal(f.target._rendered,false);
});

test('native removal still runs when terminal render-state invalidation fails',()=>{
  const f=fixture(),error=Error('render flag failed');f.install();
  Object.defineProperty(f.target,'_rendered',{set(){throw error;}});
  assert.doesNotThrow(()=>f.target.remove());f.flushErrors();assert.equal(f.reports.at(-1),error);assert.equal(f.state.removed,1);
});


for(const method of ['plot','resize_layout','_updateViewportProperty','_install_callbacks','_apply_pending_updates']) test(`native ${method} work stops after adapter retirement and real removal`,async()=>{
  const f=fixture();f.install();const guard=f.target[method];f.data.disposed=true;f.install();
  await f.target[method]();const before={...f.state};assert.equal(f.target[method],guard);
  f.target.remove();await f.target[method]();await guard.call(f.target);
  for(const name of ['plots','resizes','observations','installs','pending'])assert.equal(f.state[name],before[name]);
});

test('native guards keep exact identity across live adapter generations and caller remove replacement',async()=>{
  const f=fixture();f.install();const plot=f.target.plot,resize=f.target.resize_layout;
  f.data.disposed=true;f.install();f.data.disposed=false;f.install();
  assert.equal(f.target.plot,plot);assert.equal(f.target.resize_layout,resize);await f.target.plot();assert.equal(f.state.plots,1);
  f.target.remove=f.remove;f.target.remove();await f.target.plot();f.target.resize_layout();assert.equal(f.state.plots,1);assert.equal(f.state.resizes,undefined);
});

test('terminal native removal blocks scheduled work even if native removal fails',async()=>{
  const f=fixture(),error=Error('native failed');f.target.remove=()=>{throw error;};f.install();
  assert.doesNotThrow(()=>f.target.remove());f.flushErrors();assert.equal(f.reports.at(-1),error);await f.target.plot();f.target.resize_layout();
  assert.equal(f.state.plots,undefined);assert.equal(f.state.resizes,undefined);
});


test('native cleanup errors remain observable after independent parent work completes',()=>{
  const f=fixture(),error=Error('restoration failed');f.install();let current=f.target._updateViewportFromProperty;
  Object.defineProperty(f.target,'_updateViewportFromProperty',{get:()=>current,set:value=>{current=value;throw error;}});
  let siblingRemoved=false,callerBuilt=false;const storage=new Map([[f.data.target,f.target],['sibling',{remove(){siblingRemoved=true;}}]]);
  assert.doesNotThrow(()=>{for(const [key,view] of storage){storage.delete(key);view.remove();}callerBuilt=true;});
  assert.equal(storage.size,0);assert.ok(siblingRemoved&&callerBuilt);assert.equal(f.state.removed,1);assert.equal(f.reports.length,0);
  f.flushErrors();assert.deepEqual(f.reports,[error]);
});

test('native disposed events report failures without interrupting the framework signal',()=>{
  const f=fixture(),error=Error('event restoration failed');f.install();let current=f.target._updateViewportFromProperty;
  Object.defineProperty(f.target,'_updateViewportFromProperty',{get:()=>current,set:value=>{current=value;throw error;}});
  f.data.disposed=true;assert.doesNotThrow(f.install);assert.equal(f.reports.length,0);
  f.flushErrors();assert.deepEqual(f.reports,[error]);
});

test('explicit adapter disposal keeps a synchronous error and retry contract',()=>{
  const f=fixture(),error=Error('explicit restoration failed');f.install();let current=f.target._updateViewportFromProperty;
  Object.defineProperty(f.target,'_updateViewportFromProperty',{get:()=>current,set:value=>{current=value;throw error;}});
  const dispose=f.target._alg_graphs_dispose_viewport;
  assert.throws(dispose,e=>e===error);dispose();assert.equal(f.target._alg_graphs_dispose_viewport,undefined);f.flushErrors();assert.deepEqual(f.reports,[]);
});


for(const changed of [false,true]) test(`commit-phase replacement accepts successor viewport (native change: ${changed})`,async()=>{
  const f=fixture();f.install();let viewport={'xaxis.range':[1,3]},successor,committed=false;
  if(!changed)f.target.container._fullLayout.xaxis.range=[1,3];
  f.context.window.Plotly.relayout=async(el,payload)=>{f.calls.push(payload);el._fullLayout.xaxis.range=payload['xaxis.range'];};
  Object.defineProperty(f.target.model,'viewport',{configurable:true,get:()=>viewport,set:value=>{
    viewport=value;
    if(!committed&&f.target._settingViewport){
      committed=true;f.target._alg_graphs_dispose_viewport();f.install();
      f.target.model.viewport={'xaxis.range':[7,9]};successor=f.target._updateViewportFromProperty();
    }
  }});
  const first=f.target._updateViewportFromProperty();await first;await successor;await f.target._plot_promise;
  assert.ok(committed);assert.deepEqual(Array.from(f.target.container._fullLayout.xaxis.range),[7,9]);
  assert.deepEqual(Array.from(f.target.model.viewport['xaxis.range']),[7,9]);assert.equal(f.target._settingViewport,false);
  assert.equal(f.calls.length,changed?2:1);
  f.target.model.viewport={'xaxis.range':[9,11]};await f.target._updateViewportFromProperty();
  assert.deepEqual(Array.from(f.target.container._fullLayout.xaxis.range),[9,11]);
});


test('retired commit completion cannot clear a later native setting owner',async()=>{
  const f=fixture();f.install();let value=f.target.model.viewport,committed=false;
  Object.defineProperty(f.target.model,'viewport',{get:()=>value,set:next=>{
    value=next;if(committed)return;committed=true;
    f.target._alg_graphs_dispose_viewport();f.install();f.target._settingViewport=true;
  }});
  await f.target._updateViewportFromProperty();assert.equal(f.target._settingViewport,true);
  f.target._settingViewport=false;f.target.model.viewport={'xaxis.range':[7,9]};
  await f.target._updateViewportFromProperty();assert.equal(f.target._settingViewport,false);
});


for(const ending of ['live','remove','abort'])for(const kind of ['relayout','restyle','mixed'])test(`native active ${kind} drain preserves live work and cancels ${ending}`,async()=>{
  const f=fixture(),entered=deferred(),finish=deferred(),controller=new AbortController();
  f.target.abort_signal=controller.signal;
  const batch=[{kind:kind==='restyle'?'restyle':'relayout',data:{first:1}},{kind:kind==='relayout'?'relayout':'restyle',data:{second:2}}];
  f.target._pending_updates=batch;let nativePromise;
  f.target._apply_pending_updates=function(){nativePromise=(async()=>{const pending=this._pending_updates;this._pending_updates=[];
    for(let i=0;i<pending.length;i++){f.calls.push(pending[i]);if(i===0){entered.resolve();await finish.promise;}}
  })();return nativePromise;};
  f.install();const result=f.target._apply_pending_updates();assert.notEqual(result,nativePromise);await entered.promise;
  if(ending==='remove')f.target._alg_graphs_native_lifecycle.terminate();
  if(ending==='abort')controller.abort();
  finish.resolve();await result;assert.equal(f.calls.length,ending==='live'?2:1);
  if(ending==='live'){f.target._alg_graphs_native_lifecycle.terminate();assert.equal(batch.length,2);}
  else assert.equal(batch.length,0);
});

test('native drain rejection remains exact and releases the completed batch lease',async()=>{
  const f=fixture(),error=Error('native pending failure'),batch=[{kind:'relayout',data:{x:1}}];f.target._pending_updates=batch;
  f.target._apply_pending_updates=function(){this._pending_updates=[];return Promise.reject(error);};f.install();
  await assert.rejects(f.target._apply_pending_updates(),e=>e===error);
  f.target._alg_graphs_native_lifecycle.terminate();assert.equal(batch.length,1);
});


test('ignored native drain failures remain unhandled rather than consumed by lease cleanup',()=>{
  const {spawnSync}=require('node:child_process');
  const prefix=readFileSync(__filename,'utf8').split('\ntest(')[0];
  const probe=prefix+`\nconst error=Error('expected native drain rejection');
    process.on('unhandledRejection',observed=>{process.stdout.write(observed===error?'observed exact rejection':'wrong rejection');process.exit(observed===error?0:2);});
    const f=fixture();f.target._pending_updates=[];f.target._apply_pending_updates=()=>Promise.reject(error);f.install();f.target._apply_pending_updates();setTimeout(()=>process.exit(3),1000);`;
  const result=spawnSync(process.execPath,['-e',probe],{cwd:__dirname,encoding:'utf8'});
  assert.equal(result.status,0,result.stderr);assert.equal(result.stdout,'observed exact rejection');
});


for(const changed of [false,true])for(const nested of [false,true])for(const mutation of [false,true])test(`same-generation final publication preserves newer viewport (changed: ${changed}, nested: ${nested}, mutation: ${mutation})`,async()=>{
  const f=fixture();f.install();let value={'xaxis.range':[1,3]},seen=false,next;const latest=nested?[11,13]:[7,9];
  if(!changed)f.target.container._fullLayout.xaxis.range=[1,3];
  f.context.window.Plotly.relayout=async(el,payload)=>{f.calls.push(payload);el._fullLayout.xaxis.range=payload['xaxis.range'];};
  Object.defineProperty(f.target.model,'viewport',{get:()=>value,set:v=>{value=v;
    next=f.target._updateViewportFromProperty();
    if(!seen&&f.target._settingViewport){seen=true;if(mutation){value['xaxis.range']=[7,9];next=f.target._updateViewportFromProperty();if(nested){value['xaxis.range']=latest;next=f.target._updateViewportFromProperty();}}else{f.target.model.viewport={'xaxis.range':[7,9]};if(nested)f.target.model.viewport={'xaxis.range':latest};}}
  }});
  const first=f.target._updateViewportFromProperty();await first;await next;await f.target._plot_promise;
  assert.deepEqual(Array.from(f.target.container._fullLayout.xaxis.range),latest);
  assert.deepEqual(Array.from(f.target.model.viewport['xaxis.range']),latest);assert.equal(f.target._settingViewport,false);
  assert.equal(f.calls.length,changed?2:1);
});

for (const policy of ['continuous','mouseup','throttle']) test(`native ${policy} publication accepts distinct intent and restores flags after errors`,async()=>{
  const f=fixture();f.target.model.viewport_update_policy=policy;
  f.target.model.viewport_update_throttle=10;
  f.target._updateSetViewportFunction=()=>{};
  f.install();
  let value=f.target.model.viewport, once=true;
  const error=Error('native observer');
  Object.defineProperty(f.target.model,'viewport',{configurable:true,get:()=>value,set(next){
    value=next;f.target._updateViewportFromProperty();
    if(once){once=false;value={'xaxis.range':[7,9]};f.target._updateViewportFromProperty();throw error;}
  }});
  assert.throws(()=>f.target._setViewport({'xaxis.range':[1,3]}),e=>e===error);
  assert.equal(f.target._settingViewport,undefined);
  await f.target._plot_promise;
  assert.deepEqual(Array.from(f.calls.at(-1)[1]['xaxis.range']),[7,9]);
  assert.equal(f.target._settingViewport,false);
});
test('native throttle cancels its timer and released callbacks stay inert after termination',()=>{
  const f=fixture(),timers=[],cancelled=[];
  f.context.window.setTimeout=(fn,delay)=>{timers.push(fn);return timers.length;};
  f.context.window.clearTimeout=id=>cancelled.push(id);
  f.target.model.viewport_update_policy='throttle';f.target.model.viewport_update_throttle=10000;
  f.target._updateSetViewportFunction=()=>{};f.install();
  f.target._setViewport({'xaxis.range':[1,3]});
  f.target._setViewport({'xaxis.range':[7,9]});
  assert.equal(timers.length,1);
  f.target._alg_graphs_native_lifecycle.terminate();
  assert.deepEqual(cancelled,[1]);timers[0]();
  assert.deepEqual(Array.from(f.target.model.viewport['xaxis.range']),[1,3]);
});

for(const transition of ['flush','reconfigure','abort']) test(`native latest trailing publication obeys ${transition} ownership`,()=>{
  const f=fixture(),timers=new Map(),cancelled=[];let id=0;
  const controller=new AbortController();f.target.abort_signal=controller.signal;
  f.context.window.setTimeout=fn=>{timers.set(++id,fn);return id;};
  f.context.window.clearTimeout=id=>{cancelled.push(id);};
  f.target.model.viewport_update_policy='throttle';f.target.model.viewport_update_throttle=10000;
  f.target._updateSetViewportFunction=()=>{};f.install();
  f.target._setViewport({'xaxis.range':[1,3]});
  f.target._setViewport({'xaxis.range':[3,5]});
  f.target._setViewport({'xaxis.range':[7,9]});
  assert.deepEqual(cancelled,[1]);
  if(transition==='reconfigure'){f.target.model.viewport_update_policy='continuous';f.target._updateSetViewportFunction();}
  if(transition==='abort')controller.abort();
  timers.get(2)();
  assert.deepEqual(Array.from(f.target.model.viewport['xaxis.range']),transition==='abort'?[1,3]:[7,9]);
  if(transition!=='flush')assert.deepEqual(cancelled,[1,2]);
});

test('a finishing native publisher cannot release a newer setting writer',()=>{
  const f=fixture();f.target._updateSetViewportFunction=()=>{};f.install();
  let value=f.target.model.viewport,newer;
  Object.defineProperty(f.target.model,'viewport',{get:()=>value,set(next){value=next;newer=f.target._alg_graphs_native_lifecycle.claimSetting(false);}});
  f.target._setViewport({'xaxis.range':[1,3]});
  assert.equal(f.target._settingViewport,true);
  f.target._alg_graphs_native_lifecycle.releaseSetting(newer);
  assert.equal(f.target._settingViewport,undefined);
});

for(const scene of [false,true]) for(const name of ['_updateViewportFromProperty','remove'])
for(const timing of ['none','before','after']) test(`viewport cleanup joins ${name} ${timing} failure (scene=${scene})`,()=>{
  const f=fixture();if(scene)f.target.model.layout.scene={};f.install();
  const retire=f.target._alg_graphs_dispose_viewport,error=Error('restore failed');
  let value=f.target[name],calls=0,armed=true;
  Object.defineProperty(f.target,name,{configurable:true,get:()=>value,set(next){
    calls++;if(calls>10)throw Error('unjoined recursion');retire();
    if(armed&&timing==='before'){armed=false;throw error;}
    value=next;if(armed&&timing==='after'){armed=false;throw error;}
  }});
  if(timing==='none')retire();else assert.throws(retire,e=>e===error);
  assert.equal(calls,1);retire();retire();
  assert.equal(calls,timing==='before'?2:1);
  assert.equal(f.target._alg_graphs_dispose_viewport,undefined);
  Object.defineProperty(f.target,name,{value,writable:true,configurable:true});
  f.install();const successor=f.target._alg_graphs_dispose_viewport;retire();
  assert.equal(f.target._alg_graphs_dispose_viewport,successor);
});

for(const name of ['_alg_graphs_submit_relayout','_alg_graphs_dispose_viewport'])
for(const timing of ['none','before','after']) test(`viewport ${name} deletion joins ${timing} cleanup reentry`,()=>{
  const f=fixture(),error=Error('delete failed');let retire,calls=0,armed=true;
  const proxy=new Proxy(f.target,{deleteProperty(object,key){
    if(key!==name)return Reflect.deleteProperty(object,key);
    calls++;if(calls>10)throw Error('unjoined deletion');retire();
    if(armed&&timing==='before'){armed=false;throw error;}
    const result=Reflect.deleteProperty(object,key);
    if(armed&&timing==='after'){armed=false;throw error;}return result;
  }});
  f.context.view.parent._child_views.set(f.target.model,proxy);f.install();retire=proxy._alg_graphs_dispose_viewport;
  if(timing==='none')retire();else assert.throws(retire,e=>e===error);
  assert.equal(calls,1);retire();retire();assert.equal(calls,timing==='before'?2:1);
  assert.equal(proxy._alg_graphs_dispose_viewport,undefined);
});

for(const kind of ['viewport','native'])
for(const timing of ['before','after','retire_before','retire_after']) test(`${kind} installation rolls back ${timing} acquisition`,()=>{
  const f=fixture(),error=Error('acquisition failed');
  let registrations=0,removals=0;const controller=new AbortController();f.target.abort_signal=controller.signal;
  const add=controller.signal.addEventListener.bind(controller.signal),remove=controller.signal.removeEventListener.bind(controller.signal);
  controller.signal.addEventListener=(...args)=>{registrations++;return add(...args);};
  controller.signal.removeEventListener=(...args)=>{removals++;return remove(...args);};
  if(kind==='viewport'){f.install();f.target._alg_graphs_dispose_viewport();}
  const nativePlot=f.target.plot,name=kind==='viewport'?'remove':'resize_layout',original=f.target[name];
  const update=f.target._updateViewportFromProperty;let value=original,armed=true;
  Object.defineProperty(f.target,name,{configurable:true,get:()=>value,set(next){
    if(!armed){value=next;return;}armed=false;
    if(timing.endsWith('after'))value=next;
    if(timing.startsWith('retire')){
      if(kind==='viewport')f.target._alg_graphs_dispose_viewport();else f.target._alg_graphs_native_lifecycle.rollback();
      if(timing.endsWith('before'))value=next;
    }else throw error;
  }});
  assert.throws(f.install,e=>timing.startsWith('retire')?e.message.includes('retired during installation'):e===error);
  assert.equal(value,original);assert.equal(f.target._updateViewportFromProperty,update);
  assert.equal(f.target.plot,nativePlot);
  assert.equal(f.target._alg_graphs_dispose_viewport,undefined);
  if(kind==='native'){assert.equal(f.target._alg_graphs_native_lifecycle,undefined);assert.equal(registrations,removals);}
  Object.defineProperty(f.target,name,{value,writable:true,configurable:true});
  f.install();assert.equal(typeof f.target._alg_graphs_dispose_viewport,'function');
  f.target._alg_graphs_dispose_viewport();assert.equal(f.target._updateViewportFromProperty,update);
});
for(const kind of ['viewport','native']) test(`${kind} rollback retains exact faults, blocks replacement and retries without stacking`,()=>{
  const f=fixture(),setup=Error('setup'),rollback=Error('rollback');
  if(kind==='viewport'){f.install();f.target._alg_graphs_dispose_viewport();}
  const first=kind==='viewport'?'_updateViewportFromProperty':'plot',second=kind==='viewport'?'remove':'resize_layout';
  const original=f.target[first];let value=original,failRestore=true,failSetup=true;
  Object.defineProperty(f.target,first,{configurable:true,get:()=>value,set(next){if(next===original&&failRestore){failRestore=false;throw rollback;}value=next;}});
  const next=f.target[second];Object.defineProperty(f.target,second,{configurable:true,get:()=>next,set(){if(failSetup){failSetup=false;throw setup;}}});
  assert.throws(f.install,e=>e.errors?.[0]===setup&&e.errors?.[1]===rollback);
  const pending=kind==='viewport'?f.target._alg_graphs_dispose_viewport:f.target._alg_graphs_native_lifecycle;
  assert.ok(pending);f.install();assert.equal(kind==='viewport'?f.target._alg_graphs_dispose_viewport:f.target._alg_graphs_native_lifecycle,pending);
  Object.defineProperty(f.target,second,{value:next,writable:true,configurable:true});
  if(kind==='viewport')pending();else pending.rollback();
  assert.equal(f.target[first],original);f.install();assert.notEqual(kind==='viewport'?f.target._alg_graphs_dispose_viewport:f.target._alg_graphs_native_lifecycle,pending);
});

for(const kind of ['viewport','native'])
for(const name of (kind==='viewport'?['_updateViewportFromProperty','remove','_alg_graphs_submit_relayout','_alg_graphs_dispose_viewport']:['plot','resize_layout','_updateSetViewportFunction','_setViewport','_alg_graphs_native_lifecycle']))
for(const timing of ['before','after']) test(`${kind} attempted ${name} binding rolls back ${timing} provider failure`,async()=>{
  const f=fixture(),error=Error('binding failure');f.target._updateSetViewportFunction=()=>{};f.target._setViewport=()=>{};
  const controller=new AbortController(),listeners=new Set();f.target.abort_signal=controller.signal;
  const add=controller.signal.addEventListener.bind(controller.signal),remove=controller.signal.removeEventListener.bind(controller.signal);
  controller.signal.addEventListener=(event,fn,...args)=>{listeners.add(fn);return add(event,fn,...args);};
  controller.signal.removeEventListener=(event,fn,...args)=>{listeners.delete(fn);return remove(event,fn,...args);};
  if(kind==='viewport'){f.install();f.target._alg_graphs_dispose_viewport();}
  const names=['plot','resize_layout','_updateSetViewportFunction','_setViewport','_updateViewportFromProperty','remove','_alg_graphs_submit_relayout'];
  const originals=new Map(names.map(key=>[key,f.target[key]]));
  let value=f.target[name],armed=true,saved;
  Object.defineProperty(f.target,name,{configurable:true,get:()=>value,set(next){
    if(!armed){value=next;return;}saved=next;armed=false;if(timing==='after')value=next;throw error;
  }});
  assert.throws(f.install,e=>e===error);
  for(const [key,original] of originals)assert.equal(f.target[key],original,key);
  assert.equal(f.target._alg_graphs_dispose_viewport,undefined);
  if(kind==='native'){assert.equal(f.target._alg_graphs_native_lifecycle,undefined);assert.equal(listeners.size,0);}
  if(['plot','_updateSetViewportFunction','_setViewport','_updateViewportFromProperty','_alg_graphs_submit_relayout'].includes(name)&&typeof saved==='function'){
    await saved.call(f.target,{'xaxis.range':[7,9]});assert.equal(f.calls.length,0);
    for(const [key,original] of originals)assert.equal(f.target[key],original,key);
  }
  Object.defineProperty(f.target,name,{value:f.target[name],writable:true,configurable:true});f.install();
  assert.equal(typeof f.target._alg_graphs_dispose_viewport,'function');
});
for(const timing of ['before','after','retire_before','retire_after']) test(`native abort-listener acquisition rolls back ${timing}`,()=>{
  const f=fixture(),controller=new AbortController(),listeners=new Set(),error=Error('listener registration');
  f.target.abort_signal=controller.signal;const signal=controller.signal,add=signal.addEventListener.bind(signal),remove=signal.removeEventListener.bind(signal);
  signal.addEventListener=(event,fn,...args)=>{
    if(timing.endsWith('after')){listeners.add(fn);add(event,fn,...args);}
    if(!timing.startsWith('retire'))throw error;
    f.target._alg_graphs_native_lifecycle.rollback();
    if(timing.endsWith('before')){listeners.add(fn);add(event,fn,...args);}
  };
  signal.removeEventListener=(event,fn,...args)=>{listeners.delete(fn);return remove(event,fn,...args);};
  const plot=f.target.plot;assert.throws(f.install,e=>timing.startsWith('retire')?e.message.includes('retired during installation'):e===error);
  assert.equal(listeners.size,0);assert.equal(f.target.plot,plot);assert.equal(f.target._alg_graphs_native_lifecycle,undefined);
});
test('native listener rollback failure retains ownership and a later retry detaches once',()=>{
  const f=fixture(),controller=new AbortController(),listeners=new Set(),setup=Error('setup'),rollback=Error('detach');f.target.abort_signal=controller.signal;
  const signal=controller.signal,add=signal.addEventListener.bind(signal),remove=signal.removeEventListener.bind(signal);let fail=true,removals=0;
  signal.addEventListener=(event,fn,...args)=>{listeners.add(fn);return add(event,fn,...args);};
  signal.removeEventListener=(event,fn,...args)=>{removals++;if(fail){fail=false;throw rollback;}listeners.delete(fn);return remove(event,fn,...args);};
  let resize=f.target.resize_layout;Object.defineProperty(f.target,'resize_layout',{configurable:true,get:()=>resize,set(){throw setup;}});
  assert.throws(f.install,e=>e.errors?.[0]===setup&&e.errors?.[1]===rollback);
  const pending=f.target._alg_graphs_native_lifecycle;f.install();assert.equal(f.target._alg_graphs_native_lifecycle,pending);assert.equal(listeners.size,1);
  pending.rollback();pending.rollback();assert.equal(listeners.size,0);assert.equal(removals,2);
  Object.defineProperty(f.target,'resize_layout',{value:resize,writable:true,configurable:true});f.install();assert.equal(listeners.size,1);
});
test('viewport acquisition preserves an existing submit owner across normal retirement',()=>{
  const f=fixture(),submit=()=>{};f.target._alg_graphs_submit_relayout=submit;f.install();
  f.target._alg_graphs_dispose_viewport();assert.equal(f.target._alg_graphs_submit_relayout,submit);
});

test('repeated failed native installations leave no stacked guards or abort registrations',async()=>{
  const f=fixture(),controller=new AbortController(),listeners=new Set(),error=Error('resize binding');f.target.abort_signal=controller.signal;
  const add=controller.signal.addEventListener.bind(controller.signal),remove=controller.signal.removeEventListener.bind(controller.signal);
  controller.signal.addEventListener=(event,fn,...args)=>{listeners.add(fn);return add(event,fn,...args);};
  controller.signal.removeEventListener=(event,fn,...args)=>{listeners.delete(fn);return remove(event,fn,...args);};
  const plot=f.target.plot,resize=f.target.resize_layout;let saved;
  Object.defineProperty(f.target,'resize_layout',{configurable:true,get:()=>resize,set(){saved=f.target.plot;throw error;}});
  for(let i=0;i<2;i++){assert.throws(f.install,e=>e===error);assert.equal(f.target.plot,plot);assert.equal(listeners.size,0);await saved();assert.equal(f.state.plots,undefined);}
  Object.defineProperty(f.target,'resize_layout',{value:resize,writable:true,configurable:true});f.install();assert.equal(listeners.size,1);
});
for(const kind of ['viewport','native']) test(`${kind} rollback preserves a later binding owner`,()=>{
  const f=fixture(),error=Error('setup'),later=()=>{};if(kind==='viewport'){f.install();f.target._alg_graphs_dispose_viewport();}
  const first=kind==='viewport'?'_updateViewportFromProperty':'plot',second=kind==='viewport'?'remove':'resize_layout',original=f.target[second];
  Object.defineProperty(f.target,second,{configurable:true,get:()=>original,set(){f.target[first]=later;throw error;}});
  assert.throws(f.install,e=>e===error);assert.equal(f.target[first],later);
});
test('native abort during acquisition restores attempted methods and blocks saved guards',async()=>{
  const f=fixture(),controller=new AbortController();f.target.abort_signal=controller.signal;
  const resize=f.target.resize_layout,plot=f.target.plot;let value=resize,saved;
  Object.defineProperty(f.target,'resize_layout',{configurable:true,get:()=>value,set(next){value=next;if(next!==resize){saved=f.target.plot;controller.abort();}}});
  assert.throws(f.install,e=>e.message==='Native adapter retired during installation');
  assert.equal(f.target.plot,plot);assert.equal(f.target.resize_layout,resize);assert.equal(f.target._alg_graphs_native_lifecycle,undefined);
  await saved();assert.equal(f.state.plots,undefined);
});
for(const mode of ['reenter','retire']) test(`viewport original-method getter can ${mode} after ownership is published`,()=>{
  const f=fixture();f.install();f.target._alg_graphs_dispose_viewport();const original=f.target._updateViewportFromProperty;let value=original,armed=true,calls=0;
  Object.defineProperty(f.target,'_updateViewportFromProperty',{configurable:true,get(){
    if(armed){if(++calls>10)throw Error('getter recursion');armed=false;if(mode==='retire')f.target._alg_graphs_dispose_viewport();else f.install();}return value;
  },set(next){value=next;}});
  if(mode==='retire')assert.throws(f.install,e=>e.message==='Viewport adapter retired during installation');else f.install();
  assert.equal(calls,1);f.target._alg_graphs_dispose_viewport?.();assert.equal(value,original);
});

for(const kind of ['viewport','native']) test(`${kind} incomplete installation never forwards initializer requests to a prior submit owner`,()=>{
  const f=fixture();let forwarded=0;f.target._alg_graphs_submit_relayout=()=>{forwarded++;};
  if(kind==='viewport'){f.install();f.target._alg_graphs_dispose_viewport();}
  const first=kind==='viewport'?'_updateViewportFromProperty':'plot',second=kind==='viewport'?'remove':'resize_layout';
  const original=f.target[first],other=f.target[second];let value=original;
  Object.defineProperty(f.target,first,{configurable:true,get:()=>value,set(next){if(next===original)throw Error('rollback');value=next;}});
  Object.defineProperty(f.target,second,{configurable:true,get:()=>other,set(){throw Error('setup');}});
  f.data.relayout_request={sequence:901,payload:{}};assert.throws(f.install);
  f.install();assert.equal(forwarded,0);
});

test('publisher reconfiguration keeps one timer, guard layer and abort subscription per native view',()=>{
  const {getEventListeners}=require('node:events');
  const f=fixture(),controller=new AbortController(),timers=new Map();let id=0;
  f.context.Date={now:()=>100000};
  f.target.abort_signal=controller.signal;f.target._updateSetViewportFunction=()=>{};
  f.target.model.viewport_update_policy='throttle';f.target.model.viewport_update_throttle=10000;
  f.context.window.setTimeout=fn=>{timers.set(++id,fn);return id;};f.context.window.clearTimeout=id=>timers.delete(id);
  f.install();const helper=f.target._alg_graphs_native_lifecycle,plot=f.target.plot;
  for(let i=0;i<50;i++){
    f.target._updateSetViewportFunction();f.target._setViewport({'xaxis.range':[i,i+1]});f.target._setViewport({'xaxis.range':[i+2,i+3]});f.install();
    assert.equal(timers.size,1);assert.equal(f.target.plot,plot);assert.equal(helper.bindings.size,6);
    assert.equal(getEventListeners(controller.signal,'abort').length,1);
  }
  controller.abort();assert.equal(timers.size,0);assert.equal(getEventListeners(controller.signal,'abort').length,0);
});

function viewportOrderFixture(policy='throttle',controller=null) {
  const f=fixture();if(controller)f.target.abort_signal=controller.signal;f.target._updateSetViewportFunction=()=>{};f.context.Date={now:()=>100000};
  f.target.model.viewport_update_policy=policy;f.target.model.viewport_update_throttle=10000;
  f.timers=new Map();let id=0;f.context.window.setTimeout=fn=>{f.timers.set(++id,fn);return id;};f.context.window.clearTimeout=id=>f.timers.delete(id);
  f.install();let value=f.target.model.viewport;
  Object.defineProperty(f.target.model,'viewport',{configurable:true,get:()=>value,set(next){value=next;f.target._updateViewportFromProperty();}});
  f.context.window.Plotly.relayout=async(el,payload)=>{f.calls.push(payload);el._fullLayout.xaxis.range=payload['xaxis.range'];};
  f.native=range=>{f.target.container._fullLayout.xaxis.range=range;f.target._setViewport({'xaxis.range':range});};
  f.flush=()=>{for(const [id,fn] of [...f.timers]){f.timers.delete(id);fn();}};
  return f;
}
for(const replacement of [false,true]) test(`older native trailing input cannot overwrite newer owned intent (replacement=${replacement})`,async()=>{
  const f=viewportOrderFixture();f.native([1,3]);f.native([7,9]);const callback=[...f.timers.values()][0];
  if(replacement){f.target._alg_graphs_dispose_viewport();f.install();}
  f.target.model.viewport={'xaxis.range':[11,13]};await f.target._plot_promise;callback();await f.target._plot_promise;
  assert.deepEqual(Array.from(f.target.model.viewport['xaxis.range']),[11,13]);assert.deepEqual(Array.from(f.target.container._fullLayout.xaxis.range),[11,13]);
});
for(const policy of ['continuous','mouseup','throttle']) for(const lateEffect of [false,true]) for(const replacement of [false,true])
test(`new native input survives owned work (${policy},late=${lateEffect},replacement=${replacement})`,async()=>{
  const f=viewportOrderFixture(policy),entered=deferred(),done=deferred();f.native([0,1]);let held=false;
  f.context.window.Plotly.relayout=async(el,payload)=>{f.calls.push(payload);el._fullLayout.xaxis.range=payload['xaxis.range'];
    if(!held){held=true;entered.resolve();await done.promise;if(lateEffect)el._fullLayout.xaxis.range=payload['xaxis.range'];}
  };
  f.target.model.viewport={'xaxis.range':[1,3]};const first=f.target._plot_promise;await entered.promise;
  if(replacement){f.target._alg_graphs_dispose_viewport();f.install();}
  f.native([7,9]);f.flush();done.resolve();await first;await f.target._plot_promise;
  assert.deepEqual(Array.from(f.target.model.viewport['xaxis.range']),[7,9]);assert.deepEqual(Array.from(f.target.container._fullLayout.xaxis.range),[7,9]);assert.equal(f.target._settingViewport,false);
});

test('render completion snapshots do not supersede queued owned viewport requests',async()=>{
  const f=viewportOrderFixture('mouseup'),render=deferred();f.target._reacting=true;f.target._plot_promise=render.promise;
  f.target.model.viewport={'xaxis.range':[11,13]};f.native([1,3]);f.target._reacting=false;render.resolve();await f.target._plot_promise;
  assert.deepEqual(Array.from(f.target.model.viewport['xaxis.range']),[11,13]);assert.deepEqual(Array.from(f.target.container._fullLayout.xaxis.range),[11,13]);
});
for(const policy of ['continuous','mouseup','throttle']) test(`real input during native rendering retains order (${policy})`,async()=>{
  const f=fixture(),listeners=new Map(),render=deferred();f.target._updateSetViewportFunction=()=>{};f.target.model.viewport_update_policy=policy;f.target.model.viewport_update_throttle=10000;
  f.target.container.on=(event,fn)=>{if(!listeners.has(event))listeners.set(event,new Set());listeners.get(event).add(fn);};
  f.target.container.removeListener=(event,fn)=>listeners.get(event)?.delete(fn);
  f.target._updateViewportProperty=function(){this._setViewport({'xaxis.range':this.container._fullLayout.xaxis.range});};
  f.target._install_callbacks=function(){this.container.on('plotly_relayout',event=>{if(!event._update_from_property)this._updateViewportProperty();});};
  f.install();f.target._install_callbacks();let value=f.target.model.viewport;
  Object.defineProperty(f.target.model,'viewport',{configurable:true,get:()=>value,set(next){value=next;f.target._updateViewportFromProperty();}});
  f.context.window.Plotly.relayout=async(el,payload)=>{el._fullLayout.xaxis.range=payload['xaxis.range'];};
  f.target._reacting=true;f.target._plot_promise=render.promise;f.target.model.viewport={'xaxis.range':[1,3]};
  f.target.container._fullLayout.xaxis.range=[7,9];for(const fn of listeners.get('plotly_relayout'))fn({'xaxis.range':[7,9]});
  f.target.container._fullLayout.xaxis.range=[1,3];f.target._updateViewportProperty();f.target._reacting=false;render.resolve();await f.target._plot_promise;
  assert.deepEqual(Array.from(value['xaxis.range']),[7,9]);assert.deepEqual(Array.from(f.target.container._fullLayout.xaxis.range),[7,9]);
  f.target._alg_graphs_native_lifecycle.terminate();assert.equal([...listeners.get('plotly_relayout')].length,1);
});

for(const event of ['plotly_relayout','plotly_relayouting']) for(const timing of ['before','after'])
test(`native viewport input registration rolls back ${event} ${timing} effect`,()=>{
  const f=fixture(),listeners=new Map(),saved=[],error=Error('input registration');let armed=true;
  f.target._updateSetViewportFunction=()=>{};
  const add=(name,fn)=>{if(!listeners.has(name))listeners.set(name,new Set());listeners.get(name).add(fn);};
  f.target.container.on=(name,fn)=>{saved.push(fn);if(armed&&name===event){armed=false;if(timing==='after')add(name,fn);throw error;}add(name,fn);};
  f.target.container.removeListener=(name,fn)=>listeners.get(name)?.delete(fn);
  f.install();assert.throws(()=>f.target._install_callbacks(),e=>e===error);
  assert.equal([...listeners.values()].reduce((n,set)=>n+set.size,0),0);assert.equal(f.state.installs,undefined);
  f.target._reacting=true;f.target._alg_graphs_native_lifecycle.beginAxis();for(const fn of saved)fn({});f.target._alg_graphs_native_lifecycle.endAxis();f.target._reacting=false;
  assert.equal(f.calls.length,0);f.target._install_callbacks();assert.equal(f.state.installs,1);
  assert.equal([...listeners.values()].reduce((n,set)=>n+set.size,0),2);
  f.target._alg_graphs_native_lifecycle.terminate();assert.equal([...listeners.values()].reduce((n,set)=>n+set.size,0),0);
});

for(const purged of [false,true]) test(`input cleanup distinguishes purged Plotly from a broken live provider (purged=${purged})`,()=>{
  const f=fixture(),listeners=new Map();f.target.container.on=(event,fn)=>{if(!listeners.has(event))listeners.set(event,new Set());listeners.get(event).add(fn);};
  const remove=(event,fn)=>listeners.get(event)?.delete(fn);f.target.container.removeListener=remove;f.install();f.target._install_callbacks();
  delete f.target.container.removeListener;
  if(purged){listeners.clear();delete f.target.container._fullLayout;delete f.target.container.on;f.target.abort_signal.aborted=true;f.target.is_destroyed=true;f.target._alg_graphs_native_lifecycle.terminate();}
  else{assert.throws(()=>f.target._alg_graphs_native_lifecycle.terminate(),e=>e.errors?.length===2);f.target.container.removeListener=remove;f.target._alg_graphs_native_lifecycle.terminate();}
  assert.equal([...listeners.values()].reduce((n,set)=>n+set.size,0),0);
});

test('input capture preserves native relayout-data processing before viewport observers',async()=>{
  const f=fixture(),listeners=new Map(),events=[],render=deferred();f.target._updateSetViewportFunction=()=>{};f.target.model.viewport_update_policy='mouseup';
  f.target.container.on=(name,fn)=>{if(!listeners.has(name))listeners.set(name,[]);listeners.get(name).push(fn);};f.target.container.removeListener=()=>{};
  f.target._updateViewportProperty=function(){this._setViewport({'xaxis.range':this.container._fullLayout.xaxis.range});};
  f.target._install_callbacks=function(){this.container.on('plotly_relayout',()=>{events.push('native data');this._updateViewportProperty();});};
  f.install();f.target._install_callbacks();let value=f.target.model.viewport;
  Object.defineProperty(f.target.model,'viewport',{get:()=>value,set(next){value=next;events.push('viewport');f.target._updateViewportFromProperty();}});
  f.target._reacting=true;f.target._plot_promise=render.promise;f.target.model.viewport={'xaxis.range':[1,3]};events.length=0;
  f.target.container._fullLayout.xaxis.range=[7,9];for(const fn of listeners.get('plotly_relayout'))fn({'xaxis.range':[7,9]});
  assert.deepEqual(events,['native data','viewport']);f.target._reacting=false;render.resolve();await f.target._plot_promise;
});

test('shared-root render projections cannot revoke another root pending intent',async()=>{
  const a=viewportOrderFixture('mouseup'),b=fixture(),render=deferred();b.target._updateSetViewportFunction=()=>{};b.target.model=a.target.model;b.data.target=a.target.model;
  b.context.view.parent._child_views=new Map([[b.data.target,b.target]]);b.install();
  b.context.window.Plotly.relayout=async(el,payload)=>{el._fullLayout.xaxis.range=payload['xaxis.range'];};
  let value=a.target.model.viewport,redirect=false;
  Object.defineProperty(a.target.model,'viewport',{configurable:true,get:()=>value,set(next){if(JSON.stringify(value)===JSON.stringify(next))return;value=next;a.target._updateViewportFromProperty();b.target._updateViewportFromProperty();
    if(redirect&&a.target._settingViewport&&JSON.stringify(value['xaxis.range'])==='[1,3]'){redirect=false;a.target.model.viewport={'xaxis.range':[7,9]};}
  }});
  a.target._reacting=true;a.target._plot_promise=render.promise;a.target.model.viewport={'xaxis.range':[1,3]};await b.target._plot_promise;
  redirect=true;a.target.container._fullLayout.xaxis.range=[1,3];a.target._setViewport({'xaxis.range':[1,3],'yaxis.range':[0,1]});await b.target._plot_promise;
  b.target._reacting=true;b.target.container._fullLayout.xaxis.range=[1,3];b.target._setViewport({'xaxis.range':[1,3]});b.target._reacting=false;
  a.target._reacting=false;render.resolve();await a.target._plot_promise;await b.target._plot_promise;
  assert.deepEqual(Array.from(value['xaxis.range']),[7,9]);assert.deepEqual(Array.from(a.target.container._fullLayout.xaxis.range),[7,9]);assert.deepEqual(Array.from(b.target.container._fullLayout.xaxis.range),[7,9]);
  assert.equal(a.target.model._alg_graphs_viewport_state.pendingAxes,0);
});

for(const axisInput of [false,true]) test(`resize projection and axis input have distinct capture order (axis=${axisInput})`,async()=>{
  const f=viewportOrderFixture('mouseup'),listeners=new Map(),entered=deferred(),done=deferred();
  f.target.container.on=(event,fn)=>{if(!listeners.has(event))listeners.set(event,[]);listeners.get(event).push(fn);};f.target.container.removeListener=()=>{};f.target._install_callbacks();
  let held=false;f.context.window.Plotly.relayout=async(el,payload)=>{el._fullLayout.xaxis.range=payload['xaxis.range'];if(!held){held=true;entered.resolve();await done.promise;el._fullLayout.xaxis.range=payload['xaxis.range'];}};
  f.target.model.viewport={'xaxis.range':[1,3]};const first=f.target._plot_promise;await entered.promise;f.target.model.viewport={'xaxis.range':[7,9]};
  if(axisInput)f.target.container._fullLayout.xaxis.range=[11,13];
  for(const fn of listeners.get('plotly_relayout'))fn(axisInput?{'xaxis.range':[11,13]}:{width:600,height:300});
  f.target._setViewport({'xaxis.range':f.target.container._fullLayout.xaxis.range});done.resolve();await first;await f.target._plot_promise;
  assert.deepEqual(Array.from(f.target.model.viewport['xaxis.range']),axisInput?[11,13]:[7,9]);assert.deepEqual(Array.from(f.target.container._fullLayout.xaxis.range),axisInput?[11,13]:[7,9]);
});
test('equal-model native input supersedes older work even when native property notification is a no-op',async()=>{
  const f=viewportOrderFixture('mouseup'),listeners=new Map(),entered=deferred(),done=deferred();
  f.target.container.on=(event,fn)=>{if(!listeners.has(event))listeners.set(event,[]);listeners.get(event).push(fn);};f.target.container.removeListener=()=>{};f.target._install_callbacks();let held=false;
  f.context.window.Plotly.relayout=async(el,payload)=>{el._fullLayout.xaxis.range=payload['xaxis.range'];if(!held){held=true;entered.resolve();await done.promise;el._fullLayout.xaxis.range=payload['xaxis.range'];}};
  f.target.model.viewport={'xaxis.range':[1,3]};const first=f.target._plot_promise;await entered.promise;
  f.target._reacting=true;f.target.container._fullLayout.xaxis.range=[7,9];f.target._setViewport({'xaxis.range':[7,9]});f.target._reacting=false;
  for(const fn of listeners.get('plotly_relayout'))fn({'xaxis.range':[7,9]});
  done.resolve();await first;await f.target._plot_promise;f.flushErrors();
  assert.deepEqual(Array.from(f.target.model.viewport['xaxis.range']),[7,9]);assert.deepEqual(Array.from(f.target.container._fullLayout.xaxis.range),[7,9]);
});


for(const policy of ['continuous','mouseup','throttle']) for(const timing of ['before','after'])
test(`publisher configuration preserves the active publisher after ${timing} assignment failure (${policy})`,async()=>{
  const f=viewportOrderFixture(policy),helper=f.target._alg_graphs_native_lifecycle,plot=f.target.plot;
  f.native([1,3]);const old=f.target._setViewport,error=Error('candidate assignment');let value=old,armed=true;
  Object.defineProperty(f.target,'_setViewport',{configurable:true,get:()=>value,set(next){if(armed){armed=false;if(timing==='after')value=next;throw error;}value=next;}});
  assert.throws(()=>f.target._updateSetViewportFunction(),e=>e===error);
  assert.equal(f.target._setViewport,old);assert.equal(f.target.plot,plot);
  f.native([7,9]);f.flush();await f.target._plot_promise;
  assert.deepEqual(Array.from(f.target.model.viewport['xaxis.range']),[7,9]);assert.equal(helper.publisherReady,true);
  helper.retryPublisherConfiguration();helper.retryPublisherConfiguration();assert.equal(helper.publisherReady,true);
});
test('publisher configuration retains failed rollback for explicit retry',()=>{
  const f=viewportOrderFixture('continuous'),helper=f.target._alg_graphs_native_lifecycle,old=f.target._setViewport;
  const setup=Error('setup'),rollback=Error('rollback');let value=old,phase=0;
  Object.defineProperty(f.target,'_setViewport',{configurable:true,get:()=>value,set(next){
    if(phase++===0){value=next;throw setup;}if(next===old&&phase===2)throw rollback;value=next;
  }});
  assert.throws(()=>f.target._updateSetViewportFunction(),e=>e.errors?.[0]===setup&&e.errors?.[1]===rollback);
  assert.equal(helper.ready,true);assert.equal(helper.publisherReady,false);
  helper.retryPublisherConfiguration();helper.retryPublisherConfiguration();assert.equal(f.target._setViewport,old);assert.equal(helper.publisherReady,true);
  f.native([7,9]);assert.deepEqual(Array.from(f.target.model.viewport['xaxis.range']),[7,9]);
});
test('publisher configuration commits before retirement errors and retries exact timer cancellation',()=>{
  const f=viewportOrderFixture(),helper=f.target._alg_graphs_native_lifecycle;f.native([1,3]);f.native([7,9]);
  const old=f.target._setViewport,callback=[...f.timers.values()][0],error=Error('timer cancellation'),clear=f.context.window.clearTimeout;
  f.context.window.clearTimeout=()=>{throw error;};f.target.model.viewport_update_policy='continuous';
  assert.throws(()=>f.target._updateSetViewportFunction(),e=>e===error);
  assert.notEqual(f.target._setViewport,old);assert.equal(helper.publisherReady,true);
  f.native([11,13]);
  f.context.window.clearTimeout=clear;helper.retryPublisherConfiguration();assert.equal(f.timers.size,0);callback();
  assert.deepEqual(Array.from(f.target.model.viewport['xaxis.range']),[11,13]);
});
test('publisher configuration carries only still-current pending native input',()=>{
  const f=viewportOrderFixture();f.native([1,3]);f.native([7,9]);f.target.model.viewport_update_policy='mouseup';f.target._updateSetViewportFunction();
  assert.deepEqual(Array.from(f.target.model.viewport['xaxis.range']),[7,9]);assert.equal(f.timers.size,0);
});
test('publisher configuration joins reentry and preserves a later binding owner',()=>{
  const f=viewportOrderFixture('continuous'),helper=f.target._alg_graphs_native_lifecycle,later=()=>{},old=f.target._setViewport;
  let value=old,calls=0;
  Object.defineProperty(f.target,'_setViewport',{configurable:true,get:()=>value,set(next){calls++;f.target._updateSetViewportFunction();value=later;}});
  assert.throws(()=>f.target._updateSetViewportFunction(),/binding changed/);assert.equal(calls,1);assert.equal(value,later);
  helper.retryPublisherConfiguration();assert.equal(value,later);assert.equal(helper.publisherReady,false);
});


for(const timing of ['before','after']) test(`publisher configuration failure preserves pending native timer (${timing})`,()=>{
  const f=viewportOrderFixture();f.native([1,3]);f.native([7,9]);const old=f.target._setViewport,error=Error('setup');let value=old,armed=true;
  Object.defineProperty(f.target,'_setViewport',{configurable:true,get:()=>value,set(next){if(armed){armed=false;if(timing==='after')value=next;throw error;}value=next;}});
  assert.throws(()=>f.target._updateSetViewportFunction(),e=>e===error);assert.equal(f.timers.size,1);f.flush();
  assert.deepEqual(Array.from(f.target.model.viewport['xaxis.range']),[7,9]);
});
for(const terminal of ['terminate','abort']) test(`publisher configuration rolls back interrupted preparation (${terminal})`,()=>{
  const f=viewportOrderFixture('continuous'),helper=f.target._alg_graphs_native_lifecycle,old=f.target._setViewport;let value=old,armed=true;
  Object.defineProperty(f.target,'_setViewport',{configurable:true,get:()=>value,set(next){value=next;if(armed){armed=false;if(terminal==='abort')f.target.abort_signal.aborted=true;else helper.terminate();}}});
  assert.throws(()=>f.target._updateSetViewportFunction(),/retired during installation/);
  assert.equal(value,old);assert.equal(helper.publisherReady,false);value({'xaxis.range':[7,9]});
  assert.notDeepEqual(Array.from(f.target.model.viewport['xaxis.range']),[7,9]);
});
test('publisher configuration releases retired setter closures after healthy replacement',()=>{
  const {spawnSync}=require('node:child_process');
  const prefix=readFileSync(__filename,'utf8').split("test('shared viewport applies")[0]
    .replace(/const code = readFileSync\([^\n]+;/,()=> 'const code = '+JSON.stringify(code)+';');
  const result=spawnSync(process.execPath,['--expose-gc','-'],{input:'const __dirname='+JSON.stringify(__dirname)+';'+prefix+`
    (async()=>{
      const f=fixture();f.target._updateSetViewportFunction=()=>{};f.install();const refs=[];
      for(let i=0;i<50;i++){refs.push(new WeakRef(f.target._setViewport));f.target._updateSetViewportFunction();}
      for(let i=0;i<3;i++){await new Promise(setImmediate);global.gc();}
      assert.equal(refs.filter(ref=>ref.deref()).length,0);
      assert.equal(f.target._alg_graphs_native_lifecycle.ready,true);
    })().catch(error=>{console.error(error);process.exitCode=1;});
  `,encoding:'utf8',cwd:__dirname,env:{...process.env,NODE_TEST_CONTEXT:''}});
  assert.ifError(result.error);assert.equal(result.status,0,result.stderr||result.stdout);
});

for(const scene of [false,true]) for(const kind of ['relayout','restyle','mixed']) for(const ending of ['terminate','abort','remove'])
test(`native cancellation attempts active and current ${kind} queues despite timer failure (${ending},scene=${scene})`,async()=>{
  const f=fixture(),finish=deferred(),batches=[],error=Error('clear timer');let abort;
  f.target.abort_signal={aborted:false,addEventListener(name,fn){abort=fn;},removeEventListener(){}};
  f.target._updateSetViewportFunction=()=>{};if(scene)f.target.model.layout.scene={};
  f.context.Date={now:()=>100000};f.target.model.viewport_update_policy='throttle';f.target.model.viewport_update_throttle=10000;
  const timers=new Map();let id=0;f.context.window.setTimeout=fn=>{timers.set(++id,fn);return id;};
  f.context.window.clearTimeout=()=>{throw error;};
  f.target._apply_pending_updates=async function(){const pending=this._pending_updates;this._pending_updates=[];
    for(let i=0;i<pending.length;i++){f.calls.push(pending[i].kind);await finish.promise;}
  };
  f.install();const runs=[];
  for(let i=0;i<2;i++){
    const batch=[{kind:kind==='restyle'?'restyle':'relayout'},{kind:kind==='relayout'?'relayout':'restyle'}];batches.push(batch);
    f.target._pending_updates=batch;runs.push(f.target._apply_pending_updates());
  }
  const current=[{kind:'relayout'}];f.target._pending_updates=current;
  f.target._setViewport({'xaxis.range':[1,3]});f.target._setViewport({'xaxis.range':[7,9]});const callback=timers.get(1);
  if(ending==='remove'){f.target.remove();f.flushErrors();assert.deepEqual(f.reports,[error]);}
  else assert.throws(()=>{if(ending==='abort'){f.target.abort_signal.aborted=true;abort();}else f.target._alg_graphs_native_lifecycle.terminate();},e=>e===error);
  assert.deepEqual(batches.map(batch=>batch.length),[0,0]);assert.equal(current.length,0);
  f.context.window.clearTimeout=id=>timers.delete(id);f.target._alg_graphs_native_lifecycle.terminate();assert.equal(timers.size,0);
  callback();finish.resolve();await Promise.all(runs);assert.equal(f.calls.length,2);
  assert.deepEqual(Array.from(f.target.model.viewport['xaxis.range']),[1,3]);
});
test('native cancellation attempts every independent resource and preserves all error identities',async()=>{
  const f=fixture(),finish=deferred(),errors=['timer','input','queue','flag'].map(name=>Error(name));let fault=true;
  f.target._updateSetViewportFunction=()=>{};f.context.Date={now:()=>100000};
  f.target.model.viewport_update_policy='throttle';f.target.model.viewport_update_throttle=10000;
  const timers=new Map();f.context.window.setTimeout=fn=>{timers.set(1,fn);return 1;};f.context.window.clearTimeout=id=>{if(fault)throw errors[0];timers.delete(id);};
  const listeners=new Map();f.target.container.on=(name,fn)=>listeners.set(name,fn);f.target.container.removeListener=name=>{if(fault)throw errors[1];listeners.delete(name);};
  const batch=[1,2],queued=[3],current=new Proxy(queued,{set(target,key,value){if(key==='length'&&fault)throw errors[2];return Reflect.set(target,key,value);}});
  f.target._pending_updates=batch;f.target._apply_pending_updates=async function(){const pending=this._pending_updates;this._pending_updates=[];for(let i=0;i<pending.length;i++){f.calls.push(i);await finish.promise;}};
  f.install();f.target._install_callbacks();const run=f.target._apply_pending_updates();f.target._pending_updates=current;
  f.target._setViewport({'xaxis.range':[1,3]});f.target._setViewport({'xaxis.range':[7,9]});
  Object.defineProperty(f.target,'_rendered',{configurable:true,set(){if(fault)throw errors[3];}});
  const leaves=e=>e.errors?Array.from(e.errors).flatMap(leaves):[e];
  assert.throws(()=>f.target._alg_graphs_native_lifecycle.terminate(),e=>{
    const found=leaves(e);return errors.every(error=>found.includes(error))&&found.every(error=>errors.includes(error));
  });
  assert.equal(batch.length,0);assert.equal(queued.length,1);assert.equal(timers.size,1);
  fault=false;f.target._alg_graphs_native_lifecycle.terminate();f.target._alg_graphs_native_lifecycle.terminate();
  assert.equal(timers.size,0);assert.equal(listeners.size,0);assert.equal(queued.length,0);finish.resolve();await run;assert.equal(f.calls.length,1);
});


test('native cancellation continues after one active lease refuses truncation',async()=>{
  const f=fixture(),finish=deferred(),error=Error('active lease length');let armed=true;
  const first=new Proxy([1,2],{set(target,key,value){if(key==='length'&&armed)throw error;return Reflect.set(target,key,value);}}),second=[3,4],current=[5];
  f.target._apply_pending_updates=async function(){const pending=this._pending_updates;this._pending_updates=[];for(let i=0;i<pending.length;i++){f.calls.push(pending[i]);await finish.promise;}};
  f.install();f.target._pending_updates=first;const a=f.target._apply_pending_updates();f.target._pending_updates=second;const b=f.target._apply_pending_updates();f.target._pending_updates=current;
  assert.throws(()=>f.target._alg_graphs_native_lifecycle.terminate(),e=>e===error);
  assert.equal(first.length,2);assert.equal(second.length,0);assert.equal(current.length,0);
  armed=false;f.target._alg_graphs_native_lifecycle.terminate();assert.equal(first.length,0);finish.resolve();await Promise.all([a,b]);assert.deepEqual(f.calls,[1,3]);
});


for(const projection of ['resize','render']) test(`shared-root ${projection} cannot supersede unpublished native input`,async()=>{
  const a=viewportOrderFixture(),b=fixture(),listeners=new Map();
  b.target.model=a.target.model;b.data.target=a.target.model;b.context.view.parent._child_views=new Map([[b.data.target,b.target]]);
  b.context.Date={now:()=>100000};b.target._updateSetViewportFunction=()=>{};
  b.target.container.on=(name,fn)=>{if(!listeners.has(name))listeners.set(name,[]);listeners.get(name).push(fn);};b.target.container.removeListener=()=>{};
  b.install();b.target._install_callbacks();b.context.window.Plotly.relayout=async(el,payload)=>{el._fullLayout.xaxis.range=payload['xaxis.range'];};
  let value=a.target.model.viewport;Object.defineProperty(a.target.model,'viewport',{configurable:true,get:()=>value,set(next){if(JSON.stringify(value)===JSON.stringify(next))return;value=next;a.target._updateViewportFromProperty();b.target._updateViewportFromProperty();}});
  a.native([1,3]);await Promise.all([a.target._plot_promise,b.target._plot_promise]);a.native([7,9]);
  assert.equal(a.target.model._alg_graphs_viewport_state.pendingAxes,0);assert.equal(a.target.model._alg_graphs_viewport_state.published,false);
  if(projection==='resize')for(const fn of listeners.get('plotly_relayout'))fn({width:600,height:300});
  else b.target._reacting=true;
  b.target._setViewport({'xaxis.range':[1,3]});b.target._reacting=false;a.flush();
  await Promise.all([a.target._plot_promise,b.target._plot_promise]);
  assert.deepEqual(Array.from(value['xaxis.range']),[7,9]);assert.deepEqual(Array.from(b.target.container._fullLayout.xaxis.range),[7,9]);
});


function sharedIntentFixture() {
  const controller=new AbortController(),a=viewportOrderFixture('throttle',controller),roots=[a];a.controller=controller;
  for(let i=0;i<2;i++){
    const f=fixture();f.target.model=a.target.model;f.data.target=a.target.model;f.context.view.parent._child_views=new Map([[f.data.target,f.target]]);
    f.context.Date={now:()=>100000};f.target._updateSetViewportFunction=()=>{};
    f.timers=new Map();let id=0;f.context.window.setTimeout=fn=>{f.timers.set(++id,fn);return id;};f.context.window.clearTimeout=id=>f.timers.delete(id);
    f.context.window.Plotly.relayout=async(el,payload)=>{f.calls.push(payload);el._fullLayout.xaxis.range=payload['xaxis.range'];};
    f.controller=new AbortController();f.target.abort_signal=f.controller.signal;f.install();roots.push(f);
  }
  let value=a.target.model.viewport;
  Object.defineProperty(a.target.model,'viewport',{configurable:true,get:()=>value,set(next){if(JSON.stringify(value)===JSON.stringify(next))return;value=next;for(const f of roots)f.target._updateViewportFromProperty();}});
  return roots;
}
const settleIntent = async roots=>{for(let i=0;i<4;i++)await Promise.all(roots.map(f=>f.target._plot_promise));};
for(const owner of [false,true]) for(const published of [false,true]) for(const abort of [false,true])
test(`intent retirement preserves only current surviving ownership (owner=${owner},published=${published},abort=${abort})`,async()=>{
  const roots=sharedIntentFixture(),[a,b,c]=roots;a.native([1,3]);await settleIntent(roots);a.native([7,9]);
  if(published){a.flush();await settleIntent(roots);}
  const state=a.target.model._alg_graphs_viewport_state,sequence=state.sequence;
  if(owner){if(abort)a.controller.abort();else a.target._alg_graphs_native_lifecycle.terminate();}else if(abort)b.controller.abort();else b.target._alg_graphs_native_lifecycle.terminate();
  if(owner&&!published){assert.equal(state.published,true);assert.equal(state.origin,'retained');assert.ok(state.sequence>sequence);}
  else assert.equal(state.sequence,sequence);
  if(!owner&&!published){a.flush();await settleIntent(roots);}
  const live=owner?[b,c]:[a,c];
  if(owner&&!published){b.target.container._fullLayout.xaxis.range=[-5,-3];b.target._reacting=true;b.target._setViewport({'xaxis.range':[-5,-3]});b.target._reacting=false;}
  await settleIntent(live);const expected=owner&&!published?[-5,-3]:[7,9];
  assert.deepEqual(Array.from(a.target.model.viewport['xaxis.range']),expected);
  for(const f of live)assert.deepEqual(Array.from(f.target.container._fullLayout.xaxis.range),expected);
  assert.equal(state.pendingAxes,0);
});
test('intent retirement restores a displaced projection without losing an independent survivor',async()=>{
  const roots=sharedIntentFixture(),[a,b,c]=roots;a.native([1,3]);await settleIntent(roots);a.native([7,9]);
  const model=a.target.model,descriptor=Object.getOwnPropertyDescriptor(model,'viewport');let retired=false;
  Object.defineProperty(model,'viewport',{configurable:true,get:descriptor.get,set(next){descriptor.set(next);if(!retired&&next['xaxis.range'][0]===-5){retired=true;a.target._alg_graphs_native_lifecycle.terminate();}}});
  b.target.container._fullLayout.xaxis.range=[-5,-3];b.target._reacting=true;b.target._setViewport({'xaxis.range':[-5,-3]});b.target._reacting=false;
  await settleIntent([b,c]);assert.equal(retired,true);assert.deepEqual(Array.from(model.viewport['xaxis.range']),[1,3]);
  for(const f of [b,c])assert.deepEqual(Array.from(f.target.container._fullLayout.xaxis.range),[1,3]);
});
for(const fail of [false,true]) test(`intent retirement is independent of failed timer release and newer input (fault=${fail})`,async()=>{
  const roots=sharedIntentFixture(),[a,b,c]=roots;a.native([1,3]);await settleIntent(roots);a.native([7,9]);
  const error=Error('owned timer clear'),clear=a.context.window.clearTimeout;
  a.context.window.clearTimeout=id=>{c.target.container._fullLayout.xaxis.range=[11,13];c.target._setViewport({'xaxis.range':[11,13]});if(fail)throw error;clear(id);};
  if(fail)assert.throws(()=>a.target._alg_graphs_native_lifecycle.terminate(),e=>e===error);else a.target._alg_graphs_native_lifecycle.terminate();
  a.context.window.clearTimeout=clear;a.target._alg_graphs_native_lifecycle.terminate();await settleIntent([b,c]);
  assert.deepEqual(Array.from(a.target.model.viewport['xaxis.range']),[11,13]);assert.equal(a.timers.size,0);
});

function nativeRenderFixture(policy='continuous',late=true,fail=false,range=[1,3]) {
  const f=fixture(),gate=deferred(),listeners=new Map();f.target._updateSetViewportFunction=()=>{};f.target.model.viewport_update_policy=policy;f.target.model.viewport_update_throttle=10000;f.context.Date={now:()=>100000};
  f.timers=new Map();let id=0;f.context.window.setTimeout=fn=>{f.timers.set(++id,fn);return id;};f.context.window.clearTimeout=id=>f.timers.delete(id);
  f.target.container.on=(name,fn)=>{if(!listeners.has(name))listeners.set(name,[]);listeners.get(name).push(fn);};f.target.container.removeListener=(name,fn)=>{const list=listeners.get(name)??[];const at=list.indexOf(fn);if(at>=0)list.splice(at,1);};
  f.target._updateViewportProperty=function(){const viewport={'xaxis.range':this.container._fullLayout.xaxis.range};if(JSON.stringify(viewport)!==JSON.stringify(this.model.viewport))this._setViewport(viewport);};
  f.target._install_callbacks=function(){this.container.on('plotly_relayout',event=>{if(!event._update_from_property)this._updateViewportProperty();});};
  f.error=Error('native render failure');let failed=false;
  f.target.plot=async function(){this._reacting=true;try{
    if(!late)this.container._fullLayout.xaxis.range=range;await gate.promise;
    if(fail&&!failed){failed=true;throw f.error;}
    if(late)this.container._fullLayout.xaxis.range=range;this._updateSetViewportFunction();this._updateViewportProperty();return 42;
  }finally{this._reacting=false;}};
  f.install();f.target._install_callbacks();let value=f.target.model.viewport;
  Object.defineProperty(f.target.model,'viewport',{configurable:true,get:()=>value,set(next){if(JSON.stringify(value)===JSON.stringify(next))return;value=next;f.target._updateViewportFromProperty();}});
  f.context.window.Plotly.relayout=async(el,payload)=>{f.calls.push(payload);el._fullLayout.xaxis.range=payload['xaxis.range'];};
  f.input=(range,event={'xaxis.range':range})=>{f.target.container._fullLayout.xaxis.range=range;for(const fn of [...listeners.get('plotly_relayout')])fn(event);};
  f.flush=()=>{for(const [id,fn] of [...f.timers]){f.timers.delete(id);fn();}};f.release=gate.resolve;
  return f;
}
for(const policy of ['continuous','mouseup','throttle']) for(const late of [false,true]) for(const replacement of [false,true])
test(`native render preserves already-published later input (${policy},late=${late},replacement=${replacement})`,async()=>{
  const f=nativeRenderFixture(policy,late);f.input([1,3]);const render=f.target.plot();f.target._plot_promise=render;
  f.input([7,9]);f.flush();f.input([11,13]);f.flush();
  if(replacement){f.target._alg_graphs_dispose_viewport();f.install();}
  assert.deepEqual(Array.from(f.target.model.viewport['xaxis.range']),[11,13]);assert.equal(f.target.model._alg_graphs_viewport_state.pendingAxes,0);
  f.release();assert.equal(await render,42);await settleIntent([f]);
  assert.deepEqual(Array.from(f.target.model.viewport['xaxis.range']),[11,13]);assert.deepEqual(Array.from(f.target.container._fullLayout.xaxis.range),[11,13]);
  assert.equal((f.target._alg_graphs_native_lifecycle.rendersPending??0),0);
});
test('native render rejection preserves exact failure and supports a later valid render/input',async()=>{
  const f=nativeRenderFixture('continuous',true,true);f.input([1,3]);const render=f.target.plot();f.target._plot_promise=render;
  f.input([7,9]);const checked=assert.rejects(render,e=>e===f.error);f.release();await checked;
  assert.equal((f.target._alg_graphs_native_lifecycle.rendersPending??0),0);assert.equal(f.target._reacting,false);
  const recovered=f.target.plot();f.target._plot_promise=recovered;assert.equal(await recovered,42);f.input([17,19]);await settleIntent([f]);
  assert.deepEqual(Array.from(f.target.model.viewport['xaxis.range']),[17,19]);assert.deepEqual(Array.from(f.target.container._fullLayout.xaxis.range),[17,19]);
});
test('native render completion remains inert after terminal intent',async()=>{
  const f=nativeRenderFixture();f.input([1,3]);const render=f.target.plot();f.target._plot_promise=render;f.input([7,9]);
  f.target._alg_graphs_native_lifecycle.terminate();const before=JSON.stringify(f.target.model.viewport);f.release();await render;await settleIntent([f]);
  assert.equal(JSON.stringify(f.target.model.viewport),before);assert.equal((f.target._alg_graphs_native_lifecycle.rendersPending??0),0);assert.equal(f.calls.length,0);
});


test('native render accepts new layout axes without an intervening viewport input',async()=>{
  const f=nativeRenderFixture('continuous',true,false,[21,23]);f.input([7,9]);const render=f.target.plot();f.target._plot_promise=render;f.release();await render;await settleIntent([f]);
  assert.deepEqual(Array.from(f.target.model.viewport['xaxis.range']),[21,23]);assert.deepEqual(Array.from(f.target.container._fullLayout.xaxis.range),[21,23]);
});
test('native render reconciles the retained snapshot after its publishing peer aborts',async()=>{
  const b=nativeRenderFixture('throttle',true,false,[-5,-3]),a=fixture(),c=fixture(),roots=[a,b,c];
  for(const f of [a,c]){
    f.target.model=b.target.model;f.data.target=b.target.model;f.context.view.parent._child_views=new Map([[f.data.target,f.target]]);f.context.Date={now:()=>100000};f.target._updateSetViewportFunction=()=>{};
    f.timers=new Map();let id=0;f.context.window.setTimeout=fn=>{f.timers.set(++id,fn);return id;};f.context.window.clearTimeout=id=>f.timers.delete(id);
    f.context.window.Plotly.relayout=async(el,payload)=>{el._fullLayout.xaxis.range=payload['xaxis.range'];};f.install();
  }
  const model=b.target.model,descriptor=Object.getOwnPropertyDescriptor(model,'viewport');
  Object.defineProperty(model,'viewport',{configurable:true,get:descriptor.get,set(next){if(JSON.stringify(descriptor.get())===JSON.stringify(next))return;descriptor.set(next);a.target._updateViewportFromProperty();c.target._updateViewportFromProperty();}});
  a.target.container._fullLayout.xaxis.range=[1,3];a.target._setViewport({'xaxis.range':[1,3]});await settleIntent(roots);
  const render=b.target.plot();b.target._plot_promise=render;a.target.container._fullLayout.xaxis.range=[7,9];a.target._setViewport({'xaxis.range':[7,9]});a.target._alg_graphs_native_lifecycle.terminate();
  b.release();await render;await settleIntent([b,c]);assert.deepEqual(Array.from(model.viewport['xaxis.range']),[1,3]);
  for(const f of [b,c])assert.deepEqual(Array.from(f.target.container._fullLayout.xaxis.range),[1,3]);
});

const axisPatchForms = range => [
  ['flat',{'xaxis.range':range}],
  ['indexed',{'xaxis.range[0]':range[0],'xaxis.range[1]':range[1]}],
  ['nested',{xaxis:{range}}],
  ['flat-auto',{'xaxis.autorange':true}],
  ['nested-auto',{xaxis:{autorange:true}}],
  ['null-axis',{xaxis:null}],
  ['empty-axis',{xaxis:{}}],
  ['flat-reset',{'xaxis.range':null}],
];
for(const policy of ['continuous','mouseup','throttle']) for(const replacement of [false,true])
for(const [form,event] of axisPatchForms([7,9])) test(`axis input provenance preserves equivalent owned overlap (${policy},${form},replacement=${replacement})`,async()=>{
  const f=nativeRenderFixture(policy),entered=deferred(),gate=deferred(),original=f.context.window.Plotly.relayout;f.input([0,1]);let held=false;
  f.context.window.Plotly.relayout=async(...args)=>{await original(...args);if(!held){held=true;entered.resolve();await gate.promise;}};
  f.target.model.viewport={'xaxis.range':[1,3]};const first=f.target._plot_promise;await entered.promise;
  if(replacement){f.target._alg_graphs_dispose_viewport();f.install();}
  f.input([7,9],event);f.flush();gate.resolve();await first;await settleIntent([f]);
  assert.deepEqual(Array.from(f.target.model.viewport['xaxis.range']),[7,9]);assert.deepEqual(Array.from(f.target.container._fullLayout.xaxis.range),[7,9]);
  assert.deepEqual(Array.from(f.target.model._alg_graphs_viewport_state.viewport['xaxis.range']),[7,9]);
});
for(const [form,event] of axisPatchForms([9,7])) test(`axis input provenance preserves reversed later input during native render (${form})`,async()=>{
  const f=nativeRenderFixture();f.input([1,3]);const render=f.target.plot();f.target._plot_promise=render;f.input([3,5]);f.input([9,7],event);f.release();await render;await settleIntent([f]);
  assert.deepEqual(Array.from(f.target.model.viewport['xaxis.range']),[9,7]);assert.deepEqual(Array.from(f.target.container._fullLayout.xaxis.range),[9,7]);
});
for(const event of [{width:600,height:300},{xaxis:{tickfont:{size:18}}}]) test(`axis input provenance leaves non-range projections subordinate (${JSON.stringify(event)})`,async()=>{
  const f=nativeRenderFixture();f.input([1,3]);const render=f.target.plot();f.target._plot_promise=render;f.input([3,5]);const sequence=f.target.model._alg_graphs_viewport_state.sequence;
  f.input([7,9],event);f.release();await render;await settleIntent([f]);
  assert.equal(f.target.model._alg_graphs_viewport_state.sequence,sequence);assert.deepEqual(Array.from(f.target.model.viewport['xaxis.range']),[3,5]);assert.deepEqual(Array.from(f.target.container._fullLayout.xaxis.range),[3,5]);
});

// The specification tracks committed input and logical ownership only; it has
// no adapter, timer, model descriptor or asynchronous rendering implementation.
const retainedOracle = events => {
  let committed=null, accepted=null, owner=null;
  for(const event of events) {
    if(event.kind==='commit') {committed=event.range;accepted=event.range;owner=null;}
    if(event.kind==='input') {accepted=event.range;owner=event.owner;}
    if(event.kind==='retire' && owner===event.owner) {accepted=committed;owner=null;}
  }
  return accepted;
};
for(const after of [false,true]) for(const successor of ['none','retry','reentrant'])
test(`retained restoration retries exact writes without superseding newer intent (after=${after},successor=${successor})`,async()=>{
 const roots=sharedIntentFixture(),[a,b,c]=roots,events=[{kind:'commit',range:[1,3]},{kind:'input',owner:'a',range:[7,9]},{kind:'retire',owner:'a'}];
 a.native([1,3]);await settleIntent(roots);a.native([7,9]);
 const model=a.target.model,descriptor=Object.getOwnPropertyDescriptor(model,'viewport');
 model._alg_graphs_viewport_projection={viewport:{'xaxis.range':[-5,-3]}};model.viewport={'xaxis.range':[-5,-3]};delete model._alg_graphs_viewport_projection;
 const error=Error('exact retained restoration');let armed=true,writes=0;
 const newer=()=>{events.push({kind:'commit',range:[11,13]});model.viewport={'xaxis.range':[11,13]};};
 Object.defineProperty(model,'viewport',{configurable:true,get:descriptor.get,set(next){
   if(armed&&JSON.stringify(next['xaxis.range'])==='[1,3]') {
     writes++;if(after)descriptor.set(next);if(successor==='reentrant')newer();throw error;
   }return descriptor.set(next);
 }});
 assert.throws(()=>a.target._alg_graphs_native_lifecycle.terminate(),e=>e===error);
 assert.equal(a.timers.size,0);
 if(!after&&successor==='none')assert.equal(model._alg_graphs_viewport_state.published,false);
 assert.equal(a.target._alg_graphs_native_lifecycle.restorationPending,true);
 if(successor==='retry')newer();
 armed=false;a.target._alg_graphs_native_lifecycle.terminate();a.target._alg_graphs_native_lifecycle.terminate();
 await settleIntent([b,c]);
 const expected=retainedOracle(events),state=model._alg_graphs_viewport_state;
 assert.deepEqual(Array.from(model.viewport['xaxis.range']),expected);
 assert.deepEqual(Array.from(state.viewport['xaxis.range']),expected);assert.equal(state.published,true);
 assert.equal(a.target._alg_graphs_native_lifecycle.restorationPending,false);assert.equal(writes,1);
 for(const f of [b,c])assert.deepEqual(Array.from(f.target.container._fullLayout.xaxis.range),expected);
});

test('retained restoration getter reentry cannot overwrite newer accepted intent',async()=>{
 const roots=sharedIntentFixture(),[a,b,c]=roots;a.native([1,3]);await settleIntent(roots);a.native([7,9]);
 const model=a.target.model,descriptor=Object.getOwnPropertyDescriptor(model,'viewport');
 model._alg_graphs_viewport_projection={viewport:{'xaxis.range':[-5,-3]}};model.viewport={'xaxis.range':[-5,-3]};delete model._alg_graphs_viewport_projection;
 let armed=true;
 Object.defineProperty(model,'viewport',{configurable:true,get(){if(armed){armed=false;model.viewport={'xaxis.range':[11,13]};}return descriptor.get();},set:descriptor.set});
 a.target._alg_graphs_native_lifecycle.terminate();await settleIntent([b,c]);
 assert.deepEqual(Array.from(model.viewport['xaxis.range']),[11,13]);assert.equal(model._alg_graphs_viewport_state.published,true);
 assert.equal(a.target._alg_graphs_native_lifecycle.restorationPending,false);
 for(const f of [b,c])assert.deepEqual(Array.from(f.target.container._fullLayout.xaxis.range),[11,13]);
});

test('unfinished retained restoration keeps later native projections subordinate',async()=>{
 const roots=sharedIntentFixture(),[a,b,c]=roots;a.native([1,3]);await settleIntent(roots);a.native([7,9]);
 const model=a.target.model,descriptor=Object.getOwnPropertyDescriptor(model,'viewport');
 model._alg_graphs_viewport_projection={viewport:{'xaxis.range':[-5,-3]}};model.viewport={'xaxis.range':[-5,-3]};delete model._alg_graphs_viewport_projection;
 const error=Error('retained before-effect fault');let armed=true;
 Object.defineProperty(model,'viewport',{configurable:true,get:descriptor.get,set(next){if(armed&&JSON.stringify(next['xaxis.range'])==='[1,3]')throw error;return descriptor.set(next);}});
 assert.throws(()=>a.target._alg_graphs_native_lifecycle.terminate(),e=>e===error);
 b.target.container._fullLayout.xaxis.range=[-9,-7];b.target._reacting=true;b.target._setViewport({'xaxis.range':[-9,-7]});b.target._reacting=false;
 armed=false;a.target._alg_graphs_native_lifecycle.terminate();await settleIntent([b,c]);
 assert.deepEqual(Array.from(model.viewport['xaxis.range']),[1,3]);
 assert.deepEqual(Array.from(model._alg_graphs_viewport_state.viewport['xaxis.range']),[1,3]);
 for(const f of [b,c])assert.deepEqual(Array.from(f.target.container._fullLayout.xaxis.range),[1,3]);
});

for(const policy of ['continuous','throttle']) for(const after of [false,true]) for(const shared of [false,true]) for(const successor of ['none','owned','native'])
test(`R122 native publication commits physical effects (${policy},after=${after},shared=${shared},successor=${successor})`,async()=>{
 const roots=shared?sharedIntentFixture():[viewportOrderFixture()],a=roots[0],model=a.target.model;
 a.native([1,3]);await settleIntent(roots);
 model.viewport_update_policy=policy;a.target._updateSetViewportFunction();
 if(policy==='throttle'){a.native([2,4]);await settleIntent(roots);}
 const before=Array.from(model.viewport['xaxis.range']),descriptor=Object.getOwnPropertyDescriptor(model,'viewport'),error=Error('native publication');let armed=true;
 Object.defineProperty(model,'viewport',{configurable:true,get:descriptor.get,set(next){
   if(armed&&JSON.stringify(next['xaxis.range'])==='[7,9]'){
     armed=false;
     if(after)descriptor.set(next);
     if(successor==='owned')model.viewport={'xaxis.range':[11,13]};
     if(successor==='native'){a.native([11,13]);a.flush();}
     throw error;
   }return descriptor.set(next);
 }});
 assert.throws(()=>{a.native([7,9]);if(policy==='throttle')a.flush();},e=>e===error);
 const state=model._alg_graphs_viewport_state;
 const effective=successor!=='none'?[11,13]:after?[7,9]:before;
 // Independent effect oracle: only the provider effect (or later intent) can commit.
 assert.deepEqual(Array.from(state.committed['xaxis.range']),effective);
 assert.equal(state.published,successor!=='none'||after);
 a.target._alg_graphs_native_lifecycle.terminate();a.target._alg_graphs_native_lifecycle.terminate();
 await settleIntent(roots.slice(shared?1:0));
 assert.deepEqual(Array.from(model.viewport['xaxis.range']),effective);
 assert.deepEqual(Array.from(state.viewport['xaxis.range']),effective);
 assert.deepEqual(Array.from(state.committed['xaxis.range']),effective);
 assert.equal(state.published,true);
 for(const f of roots.slice(1))assert.deepEqual(Array.from(f.target.container._fullLayout.xaxis.range),effective);
});

for(const policy of ['continuous','throttle']) for(const after of [false,true]) for(const fail of [false,true])
test(`R122 native publication retirement observes physical write (${policy},after=${after},fail=${fail})`,async()=>{
 const roots=sharedIntentFixture(),[a,b,c]=roots,model=a.target.model;
 a.native([1,3]);await settleIntent(roots);model.viewport_update_policy=policy;a.target._updateSetViewportFunction();
 if(policy==='throttle'){a.native([2,4]);await settleIntent(roots);}
 const before=Array.from(model.viewport['xaxis.range']),descriptor=Object.getOwnPropertyDescriptor(model,'viewport'),error=Error('retiring publication');let armed=true;
 Object.defineProperty(model,'viewport',{configurable:true,get:descriptor.get,set(next){
  if(armed&&JSON.stringify(next['xaxis.range'])==='[7,9]'){
   armed=false;if(after)descriptor.set(next);
   a.target._alg_graphs_native_lifecycle.terminate();
   if(!after)descriptor.set(next);
   if(fail)throw error;
   return;
  }return descriptor.set(next);
 }});
 const publish=()=>{a.native([7,9]);if(policy==='throttle')a.flush();};
 if(fail)assert.throws(publish,e=>e===error);else publish();
 a.target._alg_graphs_native_lifecycle.terminate();await settleIntent([b,c]);
 const expected=after?[7,9]:before,state=model._alg_graphs_viewport_state;
 assert.deepEqual(Array.from(model.viewport['xaxis.range']),expected);
 assert.deepEqual(Array.from(state.committed['xaxis.range']),expected);
 assert.deepEqual(Array.from(state.viewport['xaxis.range']),expected);assert.equal(state.published,true);
 for(const f of [b,c])assert.deepEqual(Array.from(f.target.container._fullLayout.xaxis.range),expected);
});
for(const getterFault of [false,true])test(`R122 publication reconciliation reports getter errors and preserves getter reentry (fault=${getterFault})`,async()=>{
 const roots=sharedIntentFixture(),[a,b,c]=roots,model=a.target.model;
 a.native([1,3]);await settleIntent(roots);model.viewport_update_policy='continuous';a.target._updateSetViewportFunction();
 const descriptor=Object.getOwnPropertyDescriptor(model,'viewport'),primary=Error('setter failure'),secondary=Error('effect inspection');let armed=false,writing=true;
 Object.defineProperty(model,'viewport',{configurable:true,get(){
   const value=descriptor.get();if(armed){armed=false;if(getterFault)throw secondary;model.viewport={'xaxis.range':[11,13]};}return value;
 },set(next){
   if(writing&&JSON.stringify(next['xaxis.range'])==='[7,9]'){writing=false;descriptor.set(next);armed=true;throw primary;}
   return descriptor.set(next);
 }});
 if(getterFault)assert.throws(()=>a.native([7,9]),e=>e.name==='AggregateError'&&e.errors?.length===2&&e.errors[0]===primary&&e.errors[1]===secondary);
 else assert.throws(()=>a.native([7,9]),e=>e===primary);
 // A failed inspection cannot assert success. Explicit newer intent resolves it.
 if(getterFault)model.viewport={'xaxis.range':[11,13]};
 a.target._alg_graphs_native_lifecycle.terminate();await settleIntent([b,c]);
 assert.deepEqual(Array.from(model.viewport['xaxis.range']),[11,13]);
 assert.deepEqual(Array.from(model._alg_graphs_viewport_state.committed['xaxis.range']),[11,13]);
});


class EffectiveWriteOracle {
  constructor(initial) {this.requests=[{range:initial,written:true,cancelled:false}];this.accepted=this.requests[0];}
  request(range) {const entry={range,written:false,cancelled:false};this.requests.push(entry);this.accepted=entry;return entry;}
  effect(entry) {if(!entry.cancelled)entry.written=true;}
  get confirmed() {return this.requests.findLast(entry=>entry.written&&!entry.cancelled).range;}
  retire() {if(!this.accepted.written)this.accepted.cancelled=true;this.accepted=this.requests.findLast(entry=>entry.written&&!entry.cancelled);}
}
for(const policy of ['continuous','throttle'])for(const shared of [false,true])for(const effect of ['before','after','none'])for(const caught of [false,true])for(const during of [false,true])
test(`R126 effective history survives newer failure (${policy},shared=${shared},${effect},caught=${caught},during=${during})`,async()=>{
 const roots=shared?sharedIntentFixture():[viewportOrderFixture()],a=roots[0],model=a.target.model;
 a.native([1,3]);await settleIntent(roots);model.viewport_update_policy=policy;a.target._updateSetViewportFunction();
 const oracle=new EffectiveWriteOracle([1,3]),outer=oracle.request([7,9]),descriptor=Object.getOwnPropertyDescriptor(model,'viewport'),error=Error('nested write');
 let first=true,second=true,newer;
 Object.defineProperty(model,'viewport',{configurable:true,get:descriptor.get,set(next){
  const range=JSON.stringify(next['xaxis.range']);
  if(first&&range==='[7,9]'){
   first=false;oracle.effect(outer);descriptor.set(next);newer=oracle.request([11,13]);
   const publish=()=>{a.native(newer.range);a.flush();};
   if(caught){try{publish();}catch(e){if(e!==error)throw e;}}else publish();
   return;
  }
  if(second&&range==='[11,13]'){
   second=false;if(effect!=='before'){oracle.effect(newer);descriptor.set(next);}
   if(during){oracle.retire();a.target._alg_graphs_native_lifecycle.terminate();}
   if(effect!=='none')throw error;
   return;
  }return descriptor.set(next);
 }});
 const publish=()=>{a.native(outer.range);a.flush();};
 if(!caught&&effect!=='none')assert.throws(publish,e=>e===error);else publish();
 const state=model._alg_graphs_viewport_state;
 assert.deepEqual(Array.from(state.committed['xaxis.range']),oracle.confirmed);
 assert.deepEqual(Array.from(state.viewport['xaxis.range']),oracle.accepted.range);
 assert.equal(state.published,oracle.accepted.written);
 oracle.retire();a.target._alg_graphs_native_lifecycle.terminate();a.target._alg_graphs_native_lifecycle.terminate();await settleIntent(roots.slice(1));
 assert.deepEqual(Array.from(model.viewport['xaxis.range']),oracle.confirmed);
 assert.deepEqual(Array.from(state.committed['xaxis.range']),oracle.confirmed);
 for(const f of roots.slice(1))assert.deepEqual(Array.from(f.target.container._fullLayout.xaxis.range),oracle.confirmed);
});


for(const shared of [false,true])for(const setterError of [false,true])for(const action of ['repair','retire-unrepaired','repeat','supersede'])
test(`R127 unconfirmed input cancels to confirmed history (shared=${shared},setterError=${setterError},${action})`,async()=>{
 const roots=shared?sharedIntentFixture():[viewportOrderFixture('continuous')],a=roots[0],model=a.target.model;
 a.native([1,3]);await settleIntent(roots);model.viewport_update_policy='continuous';a.target._updateSetViewportFunction();
 const descriptor=Object.getOwnPropertyDescriptor(model,'viewport'),primary=Error('setter'),inspection=Error('inspection');let writing=true,remaining=0;
 Object.defineProperty(model,'viewport',{configurable:true,get(){if(remaining){remaining--;throw inspection;}return descriptor.get();},set(next){
  descriptor.set(next);
  if(writing&&JSON.stringify(next['xaxis.range'])==='[7,9]'){
   writing=false;remaining=shared?1:action==='repeat'?3:action==='retire-unrepaired'?2:1;
   if(setterError)throw primary;
  }
 }});
 assert.throws(()=>a.native([7,9]),e=>setterError?e.errors?.length===2&&e.errors[0]===primary&&e.errors[1]===inspection:e===inspection);
 const state=model._alg_graphs_viewport_state;
 assert.equal(state.published,shared);assert.deepEqual(Array.from(state.committed['xaxis.range']),shared?[7,9]:[1,3]);
 assert.equal(model._alg_graphs_native_publication,undefined);
 if(action==='supersede'){remaining=0;model.viewport={'xaxis.range':[11,13]};}
 const attempts=action==='repeat'?2:action==='retire-unrepaired'?1:0;
 for(let i=0;i<attempts;i++){
  if(shared)a.target._alg_graphs_native_lifecycle.terminate();
  else assert.throws(()=>a.target._alg_graphs_native_lifecycle.terminate(),e=>e===inspection);
 }
 remaining=0;a.target._alg_graphs_native_lifecycle.terminate();a.target._alg_graphs_native_lifecycle.terminate();await settleIntent(roots);
 const expected=action==='supersede'?[11,13]:shared?[7,9]:[1,3];
 assert.deepEqual(Array.from(model.viewport['xaxis.range']),expected);
 assert.deepEqual(Array.from(state.viewport['xaxis.range']),expected);assert.deepEqual(Array.from(state.committed['xaxis.range']),expected);
 assert.equal(state.published,true);assert.equal(a.target._alg_graphs_native_lifecycle.restorationPending,false);
 assert.equal(model._alg_graphs_native_publication,undefined);assert.ok(!a.target._settingViewport);
});
for(const shared of [false,true])test(`R127 acceptance read failure never inherits publication status (shared=${shared})`,async()=>{
 const roots=shared?sharedIntentFixture():[viewportOrderFixture('continuous')],a=roots[0],model=a.target.model;
 a.native([1,3]);await settleIntent(roots);model.viewport_update_policy='continuous';a.target._updateSetViewportFunction();
 const descriptor=Object.getOwnPropertyDescriptor(model,'viewport'),error=Error('acceptance inspection');let armed=true;
 Object.defineProperty(model,'viewport',{configurable:true,get(){if(armed){armed=false;throw error;}return descriptor.get();},set:descriptor.set});
 assert.throws(()=>a.native([7,9]),e=>e===error);
 assert.equal(model._alg_graphs_viewport_state.published,false);
 a.target._alg_graphs_native_lifecycle.terminate();await settleIntent(roots);
 assert.deepEqual(Array.from(model._alg_graphs_viewport_state.viewport['xaxis.range']),[1,3]);
 assert.deepEqual(Array.from(model.viewport['xaxis.range']),[1,3]);
});
for(const shared of [false,true])for(const kind of ['owned','native'])test(`R127 acceptance getter reentry preserves newer input (shared=${shared},${kind})`,async()=>{
 const roots=shared?sharedIntentFixture():[viewportOrderFixture('continuous')],a=roots[0],model=a.target.model;
 a.native([1,3]);await settleIntent(roots);model.viewport_update_policy='continuous';a.target._updateSetViewportFunction();
 const descriptor=Object.getOwnPropertyDescriptor(model,'viewport');let armed=true;
 Object.defineProperty(model,'viewport',{configurable:true,get(){const value=descriptor.get();if(armed){armed=false;if(kind==='owned')model.viewport={'xaxis.range':[11,13]};else a.native([11,13]);}return value;},set:descriptor.set});
 a.native([7,9]);await settleIntent(roots);
 assert.deepEqual(Array.from(model.viewport['xaxis.range']),[11,13]);
 assert.deepEqual(Array.from(model._alg_graphs_viewport_state.viewport['xaxis.range']),[11,13]);
 assert.equal(model._alg_graphs_viewport_state.published,true);
 a.target._alg_graphs_native_lifecycle.terminate();await settleIntent(roots);
 assert.deepEqual(Array.from(model.viewport['xaxis.range']),[11,13]);
});
test('R127 failed confirmation is not retried by reentrant lease retirement',()=>{
 const a=viewportOrderFixture('continuous'),model=a.target.model;a.native([1,3]);
 const descriptor=Object.getOwnPropertyDescriptor(model,'viewport'),error=Error('confirmation');let writing=true,inspect=false,retire=false,setting=a.target._settingViewport;
 Object.defineProperty(a.target,'_settingViewport',{configurable:true,get:()=>setting,set(next){setting=next;if(next!==true&&retire){retire=false;a.target._alg_graphs_native_lifecycle.terminate();}}});
 Object.defineProperty(model,'viewport',{configurable:true,get(){if(inspect){inspect=false;throw error;}return descriptor.get();},set(next){descriptor.set(next);if(writing&&JSON.stringify(next['xaxis.range'])==='[7,9]'){writing=false;inspect=true;retire=true;}}});
 assert.throws(()=>a.native([7,9]),e=>e===error);
 assert.deepEqual(Array.from(model.viewport['xaxis.range']),[1,3]);
 assert.equal(model._alg_graphs_native_publication,undefined);
});


const viewportRange = value => Array.from(value['xaxis.range']);
const nativeRange = (root, range) => {
  root.target.container._fullLayout.xaxis.range=range;
  root.target._setViewport({'xaxis.range':range});
};
const errorLeaves = error => error.errors ? Array.from(error.errors).flatMap(errorLeaves) : [error];
for(const kind of ['native','owned'])for(const equivalent of [false,true])for(const oldFailure of [false,true])for(const repairFailure of ['none','before','after'])
test(`R128 retired late effect repairs current confirmed input (${kind},equivalent=${equivalent},oldFailure=${oldFailure},repair=${repairFailure})`,async()=>{
  const roots=sharedIntentFixture(),[a,b,c]=roots,model=a.target.model;
  model.viewport_update_policy='continuous';for(const f of roots)f.target._updateSetViewportFunction();
  a.native(equivalent?[11,13]:[1,3]);await settleIntent(roots);c.target._alg_graphs_native_lifecycle.terminate();
  const descriptor=Object.getOwnPropertyDescriptor(model,'viewport'),oldError=Error('old write'),repairError=Error('repair write');
  let armed=true,repairArmed=false;
  Object.defineProperty(model,'viewport',{configurable:true,get:descriptor.get,set(next){
    if(armed&&next['xaxis.range'][0]===7){
      armed=false;a.target._alg_graphs_native_lifecycle.terminate();
      if(kind==='native')nativeRange(b,[11,13]);else model.viewport={'xaxis.range':[11,13]};
      descriptor.set(next);repairArmed=true;if(oldFailure)throw oldError;return;
    }
    if(repairArmed&&repairFailure!=='none'&&next['xaxis.range'][0]===11){
      if(repairFailure==='after')descriptor.set(next);throw repairError;
    }
    descriptor.set(next);
  }});
  const expected=[...(oldFailure?[oldError]:[]),...(repairFailure!=='none'?[repairError]:[])];
  if(expected.length)assert.throws(()=>a.native([7,9]),error=>{
    const leaves=errorLeaves(error);return expected.every(e=>leaves.includes(e))&&leaves.every(e=>expected.includes(e));
  });else a.native([7,9]);
  assert.equal(a.target._alg_graphs_native_lifecycle.restorationPending,repairFailure!=='none');
  repairArmed=false;a.target._alg_graphs_native_lifecycle.terminate();a.target._alg_graphs_native_lifecycle.terminate();await settleIntent(roots);
  const state=model._alg_graphs_viewport_state;
  assert.deepEqual(viewportRange(model.viewport),[11,13]);assert.deepEqual(viewportRange(state.viewport),[11,13]);
  assert.deepEqual(viewportRange(state.committed),[11,13]);assert.equal(state.published,true);
  assert.deepEqual(Array.from(b.target.container._fullLayout.xaxis.range),[11,13]);
  assert.equal(a.target._alg_graphs_native_lifecycle.restorationPending,false);
  assert.equal(model._alg_graphs_native_publication,undefined);assert.equal(model._alg_graphs_viewport_projection,undefined);assert.ok(!a.target._settingViewport);
});
for(const oldFailure of [false,true])
test(`R128 late repair preserves newer unpublished native input (oldFailure=${oldFailure})`,async()=>{
  const roots=sharedIntentFixture(),[a,b,c]=roots,model=a.target.model;
  model.viewport_update_policy='continuous';for(const f of roots)f.target._updateSetViewportFunction();a.native([1,3]);await settleIntent(roots);
  c.target._alg_graphs_native_lifecycle.terminate();model.viewport_update_policy='throttle';b.target._updateSetViewportFunction();
  const descriptor=Object.getOwnPropertyDescriptor(model,'viewport'),error=Error('late old write');let armed=true;
  Object.defineProperty(model,'viewport',{configurable:true,get:descriptor.get,set(next){
    if(armed&&next['xaxis.range'][0]===7){armed=false;a.target._alg_graphs_native_lifecycle.terminate();nativeRange(b,[2,4]);nativeRange(b,[11,13]);descriptor.set(next);if(oldFailure)throw error;return;}
    descriptor.set(next);
  }});
  if(oldFailure)assert.throws(()=>a.native([7,9]),e=>e===error);else a.native([7,9]);
  const state=model._alg_graphs_viewport_state;
  assert.deepEqual(viewportRange(model.viewport),[2,4]);assert.deepEqual(viewportRange(state.committed),[2,4]);
  assert.deepEqual(viewportRange(state.viewport),[11,13]);assert.equal(state.published,false);
  for(const [id,callback] of [...b.timers]){b.timers.delete(id);callback();}
  await settleIntent(roots);assert.deepEqual(viewportRange(model.viewport),[11,13]);
  assert.equal(state.published,true);assert.equal(state.pendingAxes,0);
});


for(const boundary of ['model-read','snapshot-read'])for(const kind of ['owned','native'])for(const shared of [false,true])for(const policy of ['continuous','throttle'])
test(`R129 owned capture rejects stale work after successor inspection (${boundary},${kind},shared=${shared},${policy})`,async()=>{
  const roots=shared?sharedIntentFixture():[viewportOrderFixture('continuous')],a=roots[0],model=a.target.model;
  a.native([1,3]);await settleIntent(roots);model.viewport_update_policy=policy;for(const f of roots)f.target._updateSetViewportFunction();
  const descriptor=Object.getOwnPropertyDescriptor(model,'viewport');let armed=true,active=0,triggered=false;
  const successor=()=>{armed=false;triggered=true;if(kind==='owned')model.viewport={'xaxis.range':[11,13]};else nativeRange(a,[11,13]);};
  for(const f of roots){const update=f.target._updateViewportFromProperty;f.target._updateViewportFromProperty=function(){active++;try{return update.call(this);}finally{active--;}};}
  const input={};Object.defineProperty(input,'xaxis.range',{enumerable:true,get(){if(boundary==='snapshot-read'&&armed&&active)successor();return [7,9];}});
  Object.defineProperty(model,'viewport',{configurable:true,get(){const value=descriptor.get();if(boundary==='model-read'&&value===input&&armed&&active)successor();return value;},set:descriptor.set});
  model.viewport=input;await settleIntent(roots);
  assert.equal(triggered,true);const state=model._alg_graphs_viewport_state;
  assert.deepEqual(viewportRange(model.viewport),[11,13]);assert.deepEqual(viewportRange(state.viewport),[11,13]);
  assert.deepEqual(viewportRange(state.committed),[11,13]);assert.equal(state.published,true);
  for(const f of roots)assert.deepEqual(Array.from(f.target.container._fullLayout.xaxis.range),[11,13]);
  assert.equal(state.pendingAxes,0);assert.ok(!a.target._settingViewport);
});


// Independent protocol reference: physical writes occur even after cancellation.
// Logical confirmation and per-root rendering are distinct observations.
class PhysicalViewportReference {
  constructor(live) {
    this.requests=[];this.confirmed={value:1,owner:null,written:true,order:0,retired:false};
    this.accepted=this.confirmed;this.physical=1;this.repairPending=false;
    this.rendered=new Map(live.map(root=>[root,1]));
  }
  request(value,owner,written=false) {
    if(owner==='owned'&&value===this.physical)return null; // No model-change signal.
    const entry={value,owner,written:false,order:this.requests.length+1,retired:false};
    this.requests.push(entry);this.accepted=entry;
    if(owner==='b')this.rendered.set('b',value);
    if(written)this.effect(entry);
    return entry;
  }
  effect(entry) {
    this.physical=entry.value;
    if(!entry.retired&&entry.order>=this.confirmed.order){entry.written=true;this.confirmed=entry;}
  }
  retire(owner) {
    for(const request of this.requests)if(request.owner===owner)request.retired=true;
    if(this.accepted.owner===owner&&!this.accepted.written){this.accepted=this.confirmed;this.physical=this.confirmed.value;}
  }
  repair(failure='none') {
    const changed=this.physical!==this.confirmed.value;
    this.repairPending=changed&&failure!=='none';
    if(!changed||failure!=='before')this.physical=this.confirmed.value;
  }
  capture(value, inspect) {
    const boundary=this.requests.length;
    inspect();
    if(this.requests.length!==boundary)return false;
    this.request(value,'captured-owned',true);
    return true;
  }
  render() {if(this.accepted.written)for(const root of this.rendered.keys())this.rendered.set(root,this.accepted.value);}
}
function* boundedRetirementPrograms(state={retired:false,successor:null,effect:false},prefix=[]) {
  if(prefix.length>3)throw Error('Protocol bound exceeded');
  if(state.effect){yield [...prefix,'finish','retry',...(state.successor==='pending'?['flush']:[]),'settle'];return;}
  if(!state.retired)yield* boundedRetirementPrograms({...state,retired:true},[...prefix,'retire']);
  if(!state.successor)for(const kind of ['owned','native','pending'])yield* boundedRetirementPrograms({...state,successor:kind},[...prefix,'accept:'+kind]);
  if(state.retired)yield* boundedRetirementPrograms({...state,effect:true},[...prefix,'effect']);
}
const retirementPrograms=[...boundedRetirementPrograms()];
test('R131 bounded physical grammar has seven unique legal programs',()=>{
  assert.equal(retirementPrograms.length,7);assert.equal(new Set(retirementPrograms.map(JSON.stringify)).size,7);
  for(const program of retirementPrograms){assert.ok(program.length<=7);assert.ok(program.indexOf('retire')<program.indexOf('effect'));assert.equal(program.at(-1),'settle');}
});
for(const program of retirementPrograms)for(const value of [1,11])for(const extraRoot of [false,true])for(const failure of ['none','before','after'])for(const oldFailure of [false,true])
test(`R131 physical protocol ${program.join('/')} (value=${value},extraRoot=${extraRoot},repair=${failure},oldFailure=${oldFailure})`,async()=>{
  const roots=sharedIntentFixture(),[a,b,c]=roots,model=a.target.model;
  model.viewport_update_policy='continuous';for(const root of roots)root.target._updateSetViewportFunction();a.native([1,3]);await settleIntent(roots);
  if(!extraRoot)c.target._alg_graphs_native_lifecycle.terminate();
  const oracle=new PhysicalViewportReference(extraRoot?['b','c']:['b']);
  const descriptor=Object.getOwnPropertyDescriptor(model,'viewport'),oldError=Error('late effect'),repairError=Error('physical repair');
  let armed=true,repairArmed=false;
  const check=phase=>{
    const state=model._alg_graphs_viewport_state;
    assert.equal(descriptor.get()['xaxis.range'][0],oracle.physical,phase+': physical');
    assert.equal(state.viewport['xaxis.range'][0],oracle.accepted.value,phase+': accepted');
    assert.equal(state.committed['xaxis.range'][0],oracle.confirmed.value,phase+': confirmed');
    assert.equal(state.published,oracle.accepted.written,phase+': published');
  };
  const old=oracle.request(7,'a');
  Object.defineProperty(model,'viewport',{configurable:true,get:descriptor.get,set(next){
    if(armed&&next['xaxis.range'][0]===7){
      armed=false;
      for(const action of program.slice(0,program.indexOf('finish'))){
        if(action==='retire'){oracle.retire('a');a.target._alg_graphs_native_lifecycle.terminate();}
        else if(action==='effect'){oracle.effect(old);descriptor.set(next);}
        else if(action==='accept:owned'){oracle.request(value,'owned',true);model.viewport={'xaxis.range':[value,value+2]};}
        else if(action==='accept:native'){oracle.request(value,'b',true);nativeRange(b,[value,value+2]);}
        else if(action==='accept:pending'){
          model.viewport_update_policy='throttle';b.target._updateSetViewportFunction();
          oracle.request(2,'b',true);nativeRange(b,[2,4]);oracle.request(value,'b');nativeRange(b,[value,value+2]);
        }
        check(action);
      }
      repairArmed=true;if(oldFailure)throw oldError;return;
    }
    if(repairArmed&&failure!=='none'&&next['xaxis.range'][0]===oracle.confirmed.value){
      if(failure==='after')descriptor.set(next);throw repairError;
    }
    descriptor.set(next);
  }});
  try {
    const expected=[...(oldFailure?[oldError]:[]),...(failure!=='none'?[repairError]:[])];
    if(expected.length)assert.throws(()=>a.native([7,9]),error=>{
      const found=errorLeaves(error);return expected.every(e=>found.includes(e))&&found.every(e=>expected.includes(e));
    });else a.native([7,9]);
    oracle.repair(failure);check('finish');assert.equal(a.target._alg_graphs_native_lifecycle.restorationPending,oracle.repairPending);
    repairArmed=false;oracle.repair();a.target._alg_graphs_native_lifecycle.terminate();check('retry');
    assert.equal(a.target._alg_graphs_native_lifecycle.restorationPending,false);
    if(program.includes('flush')){
      oracle.effect(oracle.accepted);for(const [id,callback] of [...b.timers]){b.timers.delete(id);callback();}check('flush');
    }
    await settleIntent(roots);oracle.render();check('settle');
    for(const [name,expected] of oracle.rendered)assert.equal((name==='b'?b:c).target.container._fullLayout.xaxis.range[0],expected,'rendered '+name);
    assert.equal(model._alg_graphs_native_publication,undefined);assert.equal(model._alg_graphs_viewport_projection,undefined);
    assert.equal(model._alg_graphs_viewport_state.pendingAxes,0);
  }finally{Object.defineProperty(model,'viewport',descriptor);}
});


for(const boundary of ['none','model-read','snapshot-read'])for(const kind of ['owned','native'])for(const shared of [false,true])for(const subsequent of [false,true])
test(`R131 owned read program ${boundary}/${kind}/settle${subsequent?'/owned/settle':''} (shared=${shared})`,async()=>{
  const roots=shared?sharedIntentFixture():[viewportOrderFixture('continuous')],a=roots[0],model=a.target.model;
  a.native([1,3]);await settleIntent(roots);model.viewport_update_policy='continuous';for(const f of roots)f.target._updateSetViewportFunction();
  const oracle=new PhysicalViewportReference(roots.map((_,i)=>String(i)));oracle.physical=7;
  const captured=oracle.capture(7,()=>{if(boundary!=='none')oracle.request(11,kind,true);});
  assert.equal(captured,boundary==='none');
  const descriptor=Object.getOwnPropertyDescriptor(model,'viewport');let armed=true,active=0;
  const successor=()=>{armed=false;if(kind==='owned')model.viewport={'xaxis.range':[11,13]};else nativeRange(a,[11,13]);};
  for(const f of roots){const update=f.target._updateViewportFromProperty;f.target._updateViewportFromProperty=function(){active++;try{return update.call(this);}finally{active--;}};}
  const input={};Object.defineProperty(input,'xaxis.range',{enumerable:true,get(){if(boundary==='snapshot-read'&&armed&&active)successor();return [7,9];}});
  Object.defineProperty(model,'viewport',{configurable:true,get(){const value=descriptor.get();if(boundary==='model-read'&&value===input&&armed&&active)successor();return value;},set:descriptor.set});
  const check=()=>{
    oracle.render();const state=model._alg_graphs_viewport_state;
    assert.equal(model.viewport['xaxis.range'][0],oracle.physical);
    assert.equal(state.viewport['xaxis.range'][0],oracle.accepted.value);assert.equal(state.committed['xaxis.range'][0],oracle.confirmed.value);
    for(const [root,value] of oracle.rendered)assert.equal(roots[Number(root)].target.container._fullLayout.xaxis.range[0],value);
    assert.equal(state.pendingAxes,0);
  };
  try{
    model.viewport=input;await settleIntent(roots);check();
    if(subsequent){oracle.request(17,'owned',true);model.viewport={'xaxis.range':[17,19]};await settleIntent(roots);check();}
  }finally{Object.defineProperty(model,'viewport',descriptor);}
});


for(const field of ['_plot_promise','_plot_scheduled'])for(const shared of [false,true])for(const reenter of [false,true])
test(`R133 coalescing inspection cannot erase newer input (${field},shared=${shared},reenter=${reenter})`,async()=>{
 const roots=shared?sharedIntentFixture():[viewportOrderFixture('continuous')],a=roots[0],model=a.target.model;
 a.native([1,3]);await settleIntent(roots);
 model.viewport_update_policy='continuous';for(const f of roots)f.target._updateSetViewportFunction();
 const gate=deferred();a.target._plot_promise=gate.promise;
 model.viewport={'xaxis.range':[5,6]};
 const descriptor=Object.getOwnPropertyDescriptor(a.target,field);let pointer=a.target[field],armed=true,triggered=false;
 Object.defineProperty(a.target,field,{configurable:true,get(){const snapshot=pointer;if(armed){armed=false;if(reenter){triggered=true;model.viewport={'xaxis.range':[11,13]};}}return snapshot;},set(value){pointer=value;}});
 model.viewport={'xaxis.range':[7,9]};
 if(descriptor)Object.defineProperty(a.target,field,{...descriptor,value:pointer});else delete a.target[field];
 gate.resolve();await settleIntent(roots);
 const state=model._alg_graphs_viewport_state;
 const expected=reenter?[11,13]:[7,9];
 assert.equal(triggered,reenter);
 assert.deepEqual(viewportRange(model.viewport),expected);assert.deepEqual(viewportRange(state.viewport),expected);
 for(const f of roots)assert.deepEqual(Array.from(f.target.container._fullLayout.xaxis.range),expected);
});


test('R133 scheduled inspection captures a newly published native barrier before owned work',async()=>{
  const f=viewportOrderFixture('continuous');f.native([1,3]);await settleIntent([f]);
  const gate=deferred();let armed=true;
  Object.defineProperty(f.target,'_plot_scheduled',{configurable:true,get(){
    if(armed){armed=false;f.target._plot_promise=gate.promise;}
    return false;
  }});
  try {
    f.target.model.viewport={'xaxis.range':[7,9]};
    for(let i=0;i<8;i++)await Promise.resolve();
    assert.deepEqual(Array.from(f.target.container._fullLayout.xaxis.range),[1,3]);
  } finally {gate.resolve();delete f.target._plot_scheduled;}
  await settleIntent([f]);
  assert.deepEqual(Array.from(f.target.container._fullLayout.xaxis.range),[7,9]);
});


class QueueCommitReference {
  constructor(roots) {
    this.physical=1;this.accepted=1;this.confirmed=1;this.released=false;
    this.rendered=new Map(roots.map((_,i)=>[i,1]));
  }
  write(value) {this.physical=value;this.accepted=value;this.confirmed=value;}
  settle() {if(this.released)for(const root of this.rendered.keys())this.rendered.set(root,this.accepted);}
}
function* boundedQueuePrograms() {
  for(const queued of [false,true])for(const successor of [false,true])for(const subsequent of [false,true])
    yield ['hold',...(queued?['queue:5']:[]),'capture:7',...(successor?['inspect:11']:[]),'release','settle',...(subsequent?['write:17','settle']:[])];
}
const queuePrograms=[...boundedQueuePrograms()];
test('R135 queue grammar has eight bounded legal commitment histories',()=>{
  assert.equal(queuePrograms.length,8);assert.equal(new Set(queuePrograms.map(JSON.stringify)).size,8);
  for(const program of queuePrograms){assert.equal(program[0],'hold');assert.ok(program.indexOf('capture:7')<program.indexOf('release'));assert.equal(program.at(-1),'settle');}
});
for(const program of queuePrograms)for(const field of ['_plot_promise','_plot_scheduled'])for(const shared of [false,true])
test(`R135 queue reference ${program.join('/')} (${field},shared=${shared})`,async()=>{
  const roots=shared?sharedIntentFixture():[viewportOrderFixture('continuous')],a=roots[0],model=a.target.model;
  a.native([1,3]);await settleIntent(roots);
  model.viewport_update_policy='continuous';for(const f of roots)f.target._updateSetViewportFunction();
  const reference=new QueueCommitReference(roots),gate=deferred();a.target._plot_promise=gate.promise;
  if(program.includes('queue:5')){reference.write(5);model.viewport={'xaxis.range':[5,7]};}
  const descriptor=Object.getOwnPropertyDescriptor(a.target,field);let pointer=a.target[field],armed=true;
  Object.defineProperty(a.target,field,{configurable:true,get(){const snapshot=pointer;if(armed){armed=false;if(program.includes('inspect:11')){reference.write(11);model.viewport={'xaxis.range':[11,13]};}}return snapshot;},set(value){pointer=value;}});
  const check=phase=>{
    const state=model._alg_graphs_viewport_state;
    assert.equal(model.viewport['xaxis.range'][0],reference.physical,phase+': physical');
    assert.equal(state.viewport['xaxis.range'][0],reference.accepted,phase+': accepted');
    assert.equal(state.committed['xaxis.range'][0],reference.confirmed,phase+': confirmed');
    assert.equal(state.published,true,phase+': publication');
    for(const [root,value] of reference.rendered)assert.equal(roots[root].target.container._fullLayout.xaxis.range[0],value,phase+': rendered '+root);
  };
  try {
    reference.write(7);model.viewport={'xaxis.range':[7,9]};check('capture');
  } finally {
    if(descriptor)Object.defineProperty(a.target,field,{...descriptor,value:pointer});else delete a.target[field];
    reference.released=true;gate.resolve();
  }
  await settleIntent(roots);reference.settle();check('settle');
  assert.equal(model._alg_graphs_viewport_state.pendingAxes,0);
  if(program.includes('write:17')){
    reference.write(17);model.viewport={'xaxis.range':[17,19]};await settleIntent(roots);reference.settle();check('subsequent');
    assert.equal(model._alg_graphs_viewport_state.pendingAxes,0);
  }
});


for(const field of ['_plot_promise','_plot_scheduled'])for(const overlap of [false,true])for(const reenter of [false,true])
test(`R136 camera scheduler inspection (${field},overlap=${overlap},reenter=${reenter})`,async()=>{
 const f=fixture(),gate=deferred();f.install();f.target._plot_promise=gate.promise;
 const submit=(payload,sequence)=>f.target._alg_graphs_submit_relayout(payload,{source:'owner',sequence,coalesce_camera:true});
 const work=[submit({'scene.camera.eye.x':5},1)];
 const descriptor=Object.getOwnPropertyDescriptor(f.target,field);let pointer=f.target[field],armed=true;
 Object.defineProperty(f.target,field,{configurable:true,get(){const snapshot=pointer;if(armed){armed=false;if(reenter)work.push(submit(overlap?{'scene.camera.eye.x':11}:{'scene.camera.center.z':11},3));}return snapshot;},set(value){pointer=value;}});
 work.push(submit({'scene.camera.eye.x':7},2));
 if(descriptor)Object.defineProperty(f.target,field,{...descriptor,value:pointer});else delete f.target[field];
 gate.resolve();await Promise.all(work);
 const payload=f.calls.at(-1)[1];
 assert.equal(payload['scene.camera.eye.x'],reenter&&overlap?11:7);
 if(reenter&&!overlap)assert.equal(payload['scene.camera.center.z'],11);
});


class CameraReceiptReference {
  constructor(initial) {this.accepted={...initial};this.rendered={...initial};this.sequence=0;}
  accept(payload,sequence) {
    if(sequence<=this.sequence)return false;
    this.sequence=sequence;Object.assign(this.accepted,payload);return true;
  }
  barrier(sequence) {assert.ok(sequence>this.sequence);this.sequence=sequence;}
  settle() {this.rendered={...this.accepted};}
}
function* boundedCameraPrograms() {
  for(const seeded of [false,true])for(const nested of [false,true])for(const barrier of [false,true])
    yield ['hold',...(seeded?['seed:1']:[]),'outer:2',...(nested?['inspect:3']:[]),...(barrier?['generic:4','camera:5']:[]),'release','settle','stale:2','fresh:6','settle'];
}
const cameraPrograms=[...boundedCameraPrograms()];
test('R138 camera grammar has eight bounded legal receipt/barrier histories',()=>{
 assert.equal(cameraPrograms.length,8);assert.equal(new Set(cameraPrograms.map(JSON.stringify)).size,8);
 for(const program of cameraPrograms){assert.ok(program.length<=12);assert.equal(program[0],'hold');assert.ok(program.indexOf('outer:2')<program.indexOf('release'));assert.equal(program.at(-1),'settle');}
});
for(const program of cameraPrograms)for(const boundary of ['_plot_promise','_plot_scheduled','payload'])for(const overlap of [false,true])
test(`R138 camera reference ${program.join('/')} (${boundary},overlap=${overlap})`,async()=>{
 const f=fixture(),gate=deferred();f.install();f.target._plot_promise=gate.promise;
 const camera={'scene.camera.eye.x':1,'scene.camera.center.z':0},reference=new CameraReceiptReference(camera),events=[],work=[];
 f.context.window.Plotly.relayout=async(el,payload)=>{
  if('annotations[0]' in payload)events.push('generic');
  else {Object.assign(camera,payload);events.push({...camera});}
 };
 const send=(payload,sequence)=>f.target._alg_graphs_submit_relayout(payload,{source:'owner',sequence,coalesce_camera:true});
 if(program.includes('seed:1')){reference.accept({'scene.camera.eye.x':5},1);work.push(send({'scene.camera.eye.x':5},1));}
 let armed=true;const inspect=()=>{if(!armed)return;armed=false;if(program.includes('inspect:3')){
  const payload=overlap?{'scene.camera.eye.x':11}:{'scene.camera.center.z':11};reference.accept(payload,3);work.push(send(payload,3));
 }};
 const descriptor=Object.getOwnPropertyDescriptor(f.target,boundary);let pointer=f.target[boundary];
 if(boundary!=='payload')Object.defineProperty(f.target,boundary,{configurable:true,get(){const snapshot=pointer;inspect();return snapshot;},set(value){pointer=value;}});
 const input={};Object.defineProperty(input,'scene.camera.eye.x',{enumerable:true,get(){if(boundary==='payload')inspect();return 7;}});
 let expectedFrames;
 try {
  reference.accept({'scene.camera.eye.x':7},2);work.push(send(input,2));
  assert.deepEqual(camera,reference.rendered);assert.equal(events.length,0);
  expectedFrames=[{...reference.accepted}];
 } finally {
  if(boundary!=='payload'){if(descriptor)Object.defineProperty(f.target,boundary,{...descriptor,value:pointer});else delete f.target[boundary];}
 }
 if(program.includes('generic:4')){
  reference.barrier(4);work.push(f.target._alg_graphs_submit_relayout({'annotations[0]':{text:'keep'}},{source:'owner',sequence:4}));
  reference.accept({'scene.camera.eye.x':17},5);work.push(send({'scene.camera.eye.x':17},5));
  expectedFrames.push('generic',{...reference.accepted});
 }
 assert.equal(new Set(work).size,program.includes('generic:4')?3:1);
 gate.resolve();await Promise.all(work);reference.settle();
 assert.deepEqual(events,expectedFrames);assert.deepEqual(camera,reference.rendered);
 assert.equal(reference.accept({'scene.camera.eye.x':999},2),false);
 await send({'scene.camera.eye.x':999},2);await f.target._plot_promise;
 assert.deepEqual(camera,reference.rendered);assert.equal(events.length,expectedFrames.length);
 reference.accept({'scene.camera.eye.x':19},6);await send({'scene.camera.eye.x':19},6);reference.settle();
 assert.deepEqual(camera,reference.rendered);assert.deepEqual(events.at(-1),reference.rendered);
});
