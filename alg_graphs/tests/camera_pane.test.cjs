const {test} = require("node:test");
const assert = require("node:assert/strict");
const {readFileSync} = require("node:fs");
const {join} = require("node:path");
const vm = require("node:vm");
const code = readFileSync(join(__dirname, "../alg_graphs/camera_pane.js"), "utf8");
const viewportCode = readFileSync(join(__dirname, "../alg_graphs/viewport.js"), "utf8");
const initial = {up: {x: 0, y: 0, z: 1}, center: {x: 0, y: 0, z: 0},
  eye: {x: 1, y: 1, z: 0.8}, projection: {type: "orthographic"}};
const dragged = {...initial, eye: {x: -2, y: 0.5, z: 1.7}};

function fixture({legacy = false, threeD = true, available = true, direct = false, revisionOnly = false, withViewport = false, intercept = null} = {}) {
  const pending = new Map(),reports=[],microtasks=[];
  let frame = 0;
  const context = vm.createContext({structuredClone,queueMicrotask:fn=>microtasks.push(fn),
    requestAnimationFrame: fn => {pending.set(++frame, fn); return frame;},
    cancelAnimationFrame: id => pending.delete(id)});
  const run = vm.compileFunction(code, ["Bokeh", "plot", "initial_camera", "initial_revision", "plot_view", "dispose_camera", "revision_camera", "sequence_state"],
    {parsingContext: context});
  const listeners = new Map();
  const state = {camera: structuredClone(initial), removed: 0, reads: 0, camera_sequence: 0};
  const container = {
    _fullLayout: available ? {scene: {_scene: {getCamera() {state.reads++; return state.camera;}}}} : {},
    on(event, fn) {this.addEventListener(event, fn);},
    removeListener(event, fn) {this.removeEventListener(event, fn);},
    addEventListener(event, fn) {if (!listeners.has(event)) listeners.set(event, new Set()); listeners.get(event).add(fn);},
    removeEventListener(event, fn) {listeners.get(event)?.delete(fn);},
  };
  const plot = {layout: {uirevision: "lock", ...(threeD ? {scene: {camera: structuredClone(initial)}} : {})}};
  let view = {model: plot, container, _layout_data: () => structuredClone(plot.layout),
    remove: () => ++state.removed};
  if(intercept)view=intercept(view);
  const Bokeh = {index: legacy ? {root: {children: () => [view]}} : {find: () => [view]}};
  const originalLayout=view._layout_data,originalRemove=view.remove;
  const viewportData={target:plot,disposed:false};
  const viewportView={parent:{_child_views:new Map([[plot,view]])}};
  const viewportRun=vm.compileFunction(viewportCode,["view","data","window"],{parsingContext:context});
  const runViewport=()=>viewportRun(viewportView,viewportData,{Plotly:{relayout:async()=>{}}});
  const install = () => {
    if(withViewport){viewportData.disposed=false;runViewport();}
    return run(Bokeh, plot, JSON.stringify(threeD ? initial : null), "lock", direct ? view : undefined, false, revisionOnly, state);
  };
  const emit = (event, payload) => {for (const fn of listeners.get(event) ?? []) fn(payload);};
  const flush = () => {const work = [...pending.values()]; pending.clear(); for (const fn of work) fn();};
  const cameraDispose = () => run(Bokeh, plot, "null", null, direct ? view : undefined, true, false, state);
  const dispose = () => {if(withViewport){viewportData.disposed=true;return runViewport();}return cameraDispose();};
  return {plot, view, state, listeners, pending, context, Bokeh, install, dispose, cameraDispose, emit, flush, originalLayout, originalRemove,reports,flushErrors(){for(const fn of microtasks.splice(0)){try{fn();}catch(error){reports.push(error);}}}};
}

test("first mouse drag survives later layout construction without relayout delivery", () => {
  const f = fixture(); f.install(); f.state.camera = dragged; f.emit("mouseup");
  f.state.camera = initial; // A programmatic redraw can already have reset the WebGL scene.
  const layout = f.view._layout_data();
  assert.deepEqual(layout.scene.camera, dragged);
  assert.deepEqual(f.plot.layout.scene.camera, initial); // Backend request is not mutated.
  layout.scene.camera.eye.x = 99;
  assert.deepEqual(f.view._layout_data().scene.camera, dragged);
});

test("repeated visibility and signal changes retain the captured camera", () => {
  const f = fixture(); f.install(); f.state.camera = dragged; f.emit("pointerup"); f.flush();
  for (const visible of [false, true, false, true]) {
    f.plot.layout.scene.zaxis = {range: visible ? [-3, 3] : [-1, 1]};
    f.state.camera = initial;
    assert.deepEqual(f.view._layout_data().scene.camera, dragged);
  }
});

test("explicit camera requests take precedence and clear a stale drag snapshot", () => {
  const f = fixture(); f.install(); f.state.camera = dragged; f.emit("mouseup"); f.flush();
  const explicit = {...initial, eye: {x: 3, y: -2, z: 1}};
  f.plot.layout.scene.camera = explicit;
  assert.deepEqual(f.view._layout_data().scene.camera, explicit);
  assert.deepEqual(f.view._layout_data().scene.camera, explicit);
});

test("changing scene revision deliberately resets to the unchanged requested camera", () => {
  const f = fixture(); f.install(); f.state.camera = dragged; f.emit("mouseup"); f.flush();
  f.plot.layout.scene.uirevision = "reset-1";
  assert.deepEqual(f.view._layout_data().scene.camera, initial);
});

test("camera dictionary key ordering is not an explicit camera change", () => {
  const f = fixture(); f.install(); f.state.camera = dragged; f.emit("mouseup"); f.flush();
  f.plot.layout.scene.camera = Object.fromEntries(Object.entries(initial).reverse());
  assert.deepEqual(f.view._layout_data().scene.camera, dragged);
});

test("separate views cannot inherit another view's drag", () => {
  const a = fixture(), b = fixture(); a.install(); b.install();
  a.state.camera = dragged; a.emit("mouseup"); a.flush();
  assert.deepEqual(a.view._layout_data().scene.camera, dragged);
  assert.deepEqual(b.view._layout_data().scene.camera, initial);
});

test("installation is idempotent and removes listeners and scheduled frames with the view", () => {
  const f = fixture(); f.install(); const layout = f.view._layout_data, remove = f.view.remove;
  f.install(); assert.equal(f.view._layout_data, layout); assert.equal(f.view.remove, remove);
  for (const callbacks of f.listeners.values()) assert.equal(callbacks.size, 1);
  f.state.camera = dragged; f.emit("mouseup"); assert.equal(f.pending.size, 1);
  assert.equal(f.view.remove(), 1); assert.equal(f.pending.size, 0);
  for (const callbacks of f.listeners.values()) assert.equal(callbacks.size, 0);
  const reads = f.state.reads; f.emit("mouseup"); assert.equal(f.state.reads, reads);
});

test("wheel captures the final camera on the next animation frame", () => {
  const f = fixture(); f.install(); f.emit("wheel");
  f.state.camera = dragged; f.flush();
  assert.deepEqual(f.view._layout_data().scene.camera, dragged);
});

test("legacy root-view traversal installs on the matching child", () => {
  const f = fixture({legacy: true}); f.install(); f.state.camera = dragged; f.emit("mouseup"); f.flush();
  assert.deepEqual(f.view._layout_data().scene.camera, dragged);
});

test("a 2D view remains 2D", () => {
  const f = fixture({threeD: false}); f.install(); f.emit("mouseup"); f.flush();
  assert.equal(f.view._layout_data().scene, undefined);
});

test("absence of a live WebGL scene leaves the requested camera intact", () => {
  const f = fixture({available: false}); f.install(); f.emit("mouseup"); f.flush();
  assert.deepEqual(f.view._layout_data().scene.camera, initial);
});

test("a callback before view creation can retry after the view is available", () => {
  const f = fixture(); f.Bokeh.index.find = () => []; f.install();
  assert.equal(f.view._alg_graphs_camera_layout, undefined);
  f.Bokeh.index.find = () => [f.view]; f.install();
  f.state.camera=dragged;f.emit("mouseup");assert.deepEqual(f.view._layout_data().scene.camera,dragged);
});


test("lazy installation snapshots a drag made before the first backend refresh", () => {
  const f = fixture(); f.state.camera = dragged; f.install();
  f.state.camera = initial;
  assert.deepEqual(f.view._layout_data().scene.camera, dragged);
});

test("legacy child maps and cycles are traversed without sharing camera state", () => {
  const f = fixture({legacy: true});
  const root = {_child_views: new Map([["plot", f.view]])};
  root._child_views.set("cycle", root);
  f.Bokeh.index = {root}; f.install(); f.state.camera = dragged; f.emit("mouseup"); f.flush();
  assert.deepEqual(f.view._layout_data().scene.camera, dragged);
});


test("render lifecycle can initialize its child before registration in the global view index", () => {
  const f = fixture({direct: true}); f.Bokeh.index.find = () => []; f.install();
  f.state.camera = dragged; f.emit("mouseup"); f.flush();
  assert.deepEqual(f.view._layout_data().scene.camera, dragged);
});


for (const threeD of [false, true]) {
  test(`explicit disposal restores methods and cancels listeners/frames (${threeD ? "3D" : "2D"})`, () => {
    const f = fixture({threeD});
    const originalLayout = f.view._layout_data, originalRemove = f.view.remove;
    f.install(); f.emit("mouseup");
    assert.equal(f.pending.size, 1);
    f.dispose(); f.dispose();
    assert.equal(f.pending.size, 0);
    assert.equal(f.view._layout_data, originalLayout);
    assert.equal(f.view.remove, originalRemove);
    assert.equal(f.view._alg_graphs_dispose, undefined);
    const reads = f.state.reads;
    f.emit("mouseup"); f.flush();
    assert.equal(f.state.reads, reads);
    for (const callbacks of f.listeners.values()) assert.equal(callbacks.size, 0);
    assert.equal(f.view.remove(), 1);
  });
}

test("explicit disposal affects only the matching view", () => {
  const a = fixture(), b = fixture();
  a.install(); b.install(); a.dispose();
  b.state.camera = dragged; b.emit("mouseup"); b.flush();
  assert.deepEqual(b.view._layout_data().scene.camera, dragged);
  assert.equal(a.view._alg_graphs_camera_layout, undefined);
});


test("late orbit camera events replace the release snapshot before a style redraw", () => {
  const f = fixture(); f.install(); f.state.camera = dragged; f.emit("mouseup"); f.flush();
  const settled = {...dragged, eye: {x: -2.2, y: .7, z: 1.8}};
  f.state.camera = settled;
  f.emit("plotly_relayouting", {"scene.camera": settled});
  f.emit("plotly_relayout", {"scene.camera": settled});
  f.flush(); f.state.camera = initial;
  assert.deepEqual(f.view._layout_data().scene.camera, settled);
  f.dispose();
  for (const callbacks of f.listeners.values()) assert.equal(callbacks.size, 0);
});

test('camera settling beyond the first frame is captured without a permanent task', () => {
  const f=fixture();f.install();f.emit('pointerup');f.flush();
  f.state.camera=dragged;f.flush();
  assert.deepEqual(f.view._layout_data().scene.camera,dragged);
  for(let i=0;i<5;i++) f.flush();
  assert.equal(f.pending.size,0);
  assert.deepEqual(f.view.model.relayout_data["scene.camera"],dragged);
  f.dispose();
});


test('GUI passive camera adoption cannot override live state; explicit revision can', () => {
  const f=fixture({revisionOnly:true});f.install();f.state.camera=dragged;f.emit('mouseup');f.flush();
  f.plot.layout.scene.camera={...initial,eye:{x:1.9,y:.2,z:.3}};
  assert.deepEqual(f.view._layout_data().scene.camera,dragged);
  f.plot.layout.scene.uirevision='command-1';
  assert.deepEqual(f.view._layout_data().scene.camera,f.plot.layout.scene.camera);
  f.dispose();
});


for (const revisionOnly of [false, true]) {
  test(`new command invalidates pending and already dequeued capture (${revisionOnly})`, () => {
    const f = fixture({revisionOnly}); f.install();
    f.state.camera = dragged; f.emit('pointerup'); f.flush();
    const obsolete = [...f.pending.values()];
    const explicit = {...initial, eye: {x: 4, y: 0, z: 2}};
    f.plot.layout.scene.camera = explicit;
    f.plot.layout.scene.uirevision = 'new-command';
    assert.deepEqual(f.view._layout_data().scene.camera, explicit);
    assert.equal(f.pending.size, 0);
    for (const callback of obsolete) callback();
    assert.equal(f.pending.size, 0);
    assert.equal(f.plot.relayout_data, undefined);
    assert.deepEqual(f.view._layout_data().scene.camera, explicit);
    // The next real interaction remains functional after cancellation.
    f.state.camera = dragged; f.emit('pointerup');
    for (let i=0; i<4; i++) f.flush();
    assert.deepEqual(f.view._layout_data().scene.camera, dragged);
    assert.deepEqual(f.plot.relayout_data['scene.camera'], dragged);
    f.view.remove(); assert.equal(f.pending.size, 0);
  });
}


test('settled real interactions carry source revision and monotonic intent', () => {
  const f=fixture({revisionOnly:true}); f.plot.id='plot-one'; f.install();
  f.emit('pointerdown'); f.state.camera=dragged; f.emit('pointerup');
  for(let i=0;i<4;i++) f.flush();
  assert.deepEqual(JSON.parse(JSON.stringify(f.plot.relayout_data._alg_graphs_camera)), {source:'plot-one', revision:'lock', sequence:1});
  f.emit('pointerdown'); f.emit('pointerup'); for(let i=0;i<4;i++) f.flush();
  assert.equal(f.plot.relayout_data._alg_graphs_camera.sequence,2);
});


test('camera sequence survives view disposal and reinstallation for the same model', () => {
  const f=fixture({revisionOnly:true});f.plot.id='retained-model';f.install();
  for(let i=0;i<3;i++){f.emit('pointerdown');f.state.camera=dragged;f.emit('pointerup');for(let j=0;j<4;j++)f.flush();}
  const previous=f.plot.relayout_data._alg_graphs_camera.sequence;
  f.dispose();assert.equal(f.pending.size,0);
  for(const callbacks of f.listeners.values())assert.equal(callbacks.size,0);
  f.install();f.emit('pointerdown');f.emit('pointerup');for(let j=0;j<4;j++)f.flush();
  assert.equal(f.plot.relayout_data._alg_graphs_camera.sequence,previous+1);
  f.dispose();
});

test('two views of one model allocate distinct sequences without sharing listeners', () => {
  const a=fixture({direct:true,revisionOnly:true}),b=fixture({direct:true,revisionOnly:true});
  a.plot.id='shared-model';b.view.model=a.plot;a.install();b.install();
  a.emit('pointerdown');a.state.camera=dragged;a.emit('pointerup');for(let j=0;j<4;j++)a.flush();
  const previous=a.plot.relayout_data._alg_graphs_camera.sequence;
  b.emit('pointerdown');b.state.camera=dragged;b.emit('pointerup');for(let j=0;j<4;j++)b.flush();
  assert.equal(a.plot.relayout_data._alg_graphs_camera.sequence,previous+1);
  a.dispose();assert.equal(a.pending.size,0);
  b.emit('pointerdown');b.emit('pointerup');for(let j=0;j<4;j++)b.flush();
  assert.equal(a.plot.relayout_data._alg_graphs_camera.sequence,previous+2);
  b.dispose();
});


test('owned initializer restores the sequence after the JS model is recreated', () => {
  const f=fixture({revisionOnly:true});f.install();
  f.emit('pointerdown');f.state.camera=dragged;f.emit('pointerup');for(let j=0;j<4;j++)f.flush();
  const previous=f.plot.relayout_data._alg_graphs_camera.sequence;
  f.dispose();delete f.plot._alg_graphs_camera_sequence;f.install();
  f.emit('pointerdown');f.emit('pointerup');for(let j=0;j<4;j++)f.flush();
  assert.equal(f.plot.relayout_data._alg_graphs_camera.sequence,previous+1);
  assert.equal(f.state.camera_sequence,previous+1);f.dispose();
});


test('later settled observations in one gesture have fresh sequences and the original revision', () => {
  const f=fixture({revisionOnly:true});f.install();
  f.emit('pointerdown');f.state.camera=dragged;f.emit('plotly_relayouting',{'scene.camera':dragged});
  for(let i=0;i<4;i++)f.flush();
  const first=f.plot.relayout_data._alg_graphs_camera;
  f.state.camera={...dragged,eye:{x:4,y:2,z:1}};
  f.emit('pointerup');for(let i=0;i<4;i++)f.flush();
  const last=f.plot.relayout_data._alg_graphs_camera;
  assert.equal(last.sequence,first.sequence+1);
  assert.equal(last.revision,first.revision);
  assert.deepEqual(JSON.parse(JSON.stringify(f.plot.relayout_data['scene.camera'])),f.state.camera);
  f.dispose();
});

for(const threeD of [false,true]) for(const wrapped of [false,true]) test(`composed retirement preserves later caller methods (${threeD?'3D':'2D'}, ${wrapped?'wrapper':'replacement'})`,()=>{
  const f=fixture({threeD,withViewport:true});f.install();
  const ownedRemove=f.view.remove,ownedLayout=f.view._layout_data;
  const callerRemove=function(...args){return (wrapped?ownedRemove:f.originalRemove).apply(this,args);};
  const callerLayout=function(...args){return (wrapped?ownedLayout:f.originalLayout).apply(this,args);};
  f.view.remove=callerRemove;f.view._layout_data=callerLayout;
  f.cameraDispose();f.dispose();f.dispose();
  assert.equal(f.view.remove,callerRemove);assert.equal(f.view._layout_data,callerLayout);
  for(const entries of f.listeners.values())assert.equal(entries.size,0);
  assert.equal(f.view._alg_graphs_submit_relayout,undefined);
  f.view.remove();assert.equal(f.state.removed,1);assert.equal(f.view.remove,callerRemove);assert.equal(f.view._layout_data,callerLayout);
});
for(const threeD of [false,true]) test(`retired camera handles cannot clobber a new adapter lifetime (${threeD?'3D':'2D'})`,()=>{
  const f=fixture({threeD,withViewport:true});f.install();const camera=f.view._alg_graphs_dispose,viewport=f.view._alg_graphs_dispose_viewport;
  f.dispose();f.install();const nextRemove=f.view.remove,nextLayout=f.view._layout_data,nextDispose=f.view._alg_graphs_dispose;
  camera();viewport();assert.equal(f.view.remove,nextRemove);assert.equal(f.view._layout_data,nextLayout);assert.equal(f.view._alg_graphs_dispose,nextDispose);
  f.dispose();for(const entries of f.listeners.values())assert.equal(entries.size,0);
});
for(const threeD of [false,true]) test(`composed disposal reports independent failures after removing owned resources (${threeD?'3D':'2D'})`,()=>{
  const f=fixture({threeD,withViewport:true});f.install();f.emit('pointerup');assert.equal(f.pending.size,1);
  const errors=[Error('wheel cleanup failed'),Error('pointer cleanup failed')],remove=f.view.container.removeEventListener.bind(f.view.container);
  f.view.container.removeEventListener=(event,callback)=>{remove(event,callback);if(event==='wheel')throw errors[0];if(event==='pointerdown')throw errors[1];};
  assert.doesNotThrow(()=>f.dispose());f.flushErrors();assert.deepEqual(Array.from(f.reports[0].errors),errors);
  assert.equal(f.pending.size,0);for(const entries of f.listeners.values())assert.equal(entries.size,0);
  assert.equal(f.view.remove,f.originalRemove);assert.equal(f.view._layout_data,f.originalLayout);
  assert.equal(f.view._alg_graphs_dispose_viewport,undefined);assert.equal(f.view._alg_graphs_submit_relayout,undefined);
});
for(const threeD of [false,true]) test(`native removal still runs when camera cleanup fails (${threeD?'3D':'2D'})`,()=>{
  const f=fixture({threeD}),cameraError=Error('camera cleanup'),nativeError=Error('native removal');
  f.view.remove=()=>{f.state.removed++;throw nativeError;};f.install();
  const remove=f.view.container.removeEventListener.bind(f.view.container);
  f.view.container.removeEventListener=(event,callback)=>{remove(event,callback);if(event==='wheel')throw cameraError;};
  assert.throws(()=>f.view.remove(),error=>error.errors?.[0]===cameraError&&error.errors?.[1]===nativeError);
  assert.equal(f.state.removed,1);for(const entries of f.listeners.values())assert.equal(entries.size,0);
});
for(const threeD of [false,true]) test(`camera listener cleanup uses the original container (${threeD?'3D':'2D'})`,()=>{
  const f=fixture({threeD});f.install();const original=f.view.container;
  f.view.container={removeEventListener(){},removeListener(){}};f.dispose();
  for(const entries of f.listeners.values())assert.equal(entries.size,0);f.view.container=original;
});


for(const cameraFault of [false,true]) test(`composed removal completes native work after viewport restoration failure (camera fault: ${cameraFault})`,()=>{
  const f=fixture({direct:true,withViewport:true});f.install();
  const viewportError=Error('viewport restore failed'),cameraError=Error('camera listener failed');let current=f.view._updateViewportFromProperty,armed=true;
  Object.defineProperty(f.view,'_updateViewportFromProperty',{configurable:true,get:()=>current,set:value=>{current=value;if(armed){armed=false;throw viewportError;}}});
  if(cameraFault){const remove=f.view.container.removeEventListener;f.view.container.removeEventListener=function(event,...args){remove.call(this,event,...args);if(event==='wheel')throw cameraError;};}
  assert.doesNotThrow(()=>f.view.remove());f.flushErrors();assert.equal(f.reports.length,1);
  if(cameraFault)assert.deepEqual(Array.from(f.reports[0].errors),[cameraError,viewportError]);else assert.equal(f.reports[0],viewportError);
  assert.equal(f.state.removed,1);assert.equal(f.view._alg_graphs_submit_relayout,undefined);
  f.view._alg_graphs_dispose_viewport();assert.equal(f.view._alg_graphs_dispose_viewport,undefined);
  assert.ok([...f.listeners.values()].every(items=>items.size===0));assert.equal(f.pending.size,0);
});


test('composed native removal aggregates all stages once without throwing through the parent',()=>{
  const f=fixture({direct:true,withViewport:true}),cameraError=Error('camera failed'),viewportError=Error('viewport failed'),nativeError=Error('native failed');
  f.view.remove=()=>{f.state.removed++;throw nativeError;};f.install();
  const remove=f.view.container.removeEventListener;f.view.container.removeEventListener=function(event,...args){remove.call(this,event,...args);if(event==='wheel')throw cameraError;};
  let current=f.view._updateViewportFromProperty;Object.defineProperty(f.view,'_updateViewportFromProperty',{get:()=>current,set:value=>{current=value;throw viewportError;}});
  assert.doesNotThrow(()=>f.view.remove());assert.equal(f.state.removed,1);assert.equal(f.reports.length,0);
  f.flushErrors();assert.equal(f.reports.length,1);assert.deepEqual(Array.from(f.reports[0].errors),[cameraError,viewportError,nativeError]);
});


for(const stage of ['wheel','plotly_relayout','frame','_layout_data','remove','_alg_graphs_dispose','_alg_graphs_camera_layout'])for(const afterEffect of [false,true])test(`camera retirement retries ${stage} and leaves callbacks inert (after effect: ${afterEffect})`,()=>{
  const error=Error(`failed ${stage}`);let armed=false;
  const f=fixture({direct:true,intercept:target=>new Proxy(target,{
    set(t,key,value){if(armed&&key===stage){armed=false;if(afterEffect)Reflect.set(t,key,value);throw error;}return Reflect.set(t,key,value);},
    deleteProperty(t,key){if(armed&&key===stage){armed=false;if(afterEffect)Reflect.deleteProperty(t,key);throw error;}return Reflect.deleteProperty(t,key);}
  })});f.install();
  const retire=f.view._alg_graphs_dispose,staleWheel=[...f.listeners.get('wheel')][0];
  if(stage==='wheel'||stage==='plotly_relayout'){
    const name=stage==='wheel'?'removeEventListener':'removeListener',remove=f.view.container[name];
    f.view.container[name]=function(event,...args){if(armed&&event===stage){armed=false;if(afterEffect)remove.call(this,event,...args);throw error;}return remove.call(this,event,...args);};
  }
  if(stage==='frame'){
    f.emit('pointerup');const cancel=f.context.cancelAnimationFrame;
    f.context.cancelAnimationFrame=id=>{if(armed){armed=false;if(afterEffect)cancel(id);throw error;}return cancel(id);};
  }
  armed=true;assert.throws(retire,e=>e===error);
  const before=f.plot.relayout_data;staleWheel();for(let i=0;i<4;i++)f.flush();
  assert.equal(f.plot.relayout_data,before);assert.equal(f.pending.size,0);
  retire();retire();for(const entries of f.listeners.values())assert.equal(entries.size,0);
  assert.equal(f.view._alg_graphs_dispose,undefined);assert.equal(f.view._alg_graphs_camera_layout,undefined);
  assert.equal(f.view._layout_data,f.originalLayout);assert.equal(f.view.remove,f.originalRemove);
});

test('a failed camera lifetime cannot install a replacement until retry completes',()=>{
  const f=fixture({direct:true,revisionOnly:true});f.install();const retire=f.view._alg_graphs_dispose,wheel=[...f.listeners.get('wheel')][0];
  const remove=f.view.container.removeEventListener;let armed=true;
  f.view.container.removeEventListener=function(event,...args){if(event==='wheel'&&armed){armed=false;throw Error('before detach');}return remove.call(this,event,...args);};
  assert.throws(retire,/before detach/);f.install();assert.equal(f.view._alg_graphs_dispose,retire);
  retire();f.install();const fresh=f.view._alg_graphs_dispose,layout=f.view._layout_data;assert.notEqual(fresh,retire);
  retire();wheel();f.flush();assert.equal(f.view._alg_graphs_dispose,fresh);assert.equal(f.view._layout_data,layout);
  assert.equal(f.plot.relayout_data,undefined);
  f.emit('pointerdown');f.emit('pointerup');for(let i=0;i<4;i++)f.flush();assert.ok(f.plot.relayout_data['scene.camera']);f.dispose();
});


for(const key of ['pointerdown','mousedown','keydown','wheel','mouseup','pointerup','plotly_relayouting','plotly_relayout','_alg_graphs_dispose','remove','_layout_data','_alg_graphs_camera_layout'])for(const after of [false,true])test(`camera installation rolls back ${key} (after effect: ${after})`,()=>{
  const error=Error('camera setup failed');let armed=false;const captured=new Set();
  const f=fixture({direct:true,intercept:t=>new Proxy(t,{set(target,name,value){if(armed&&name===key){armed=false;if(after)Reflect.set(target,name,value);throw error;}return Reflect.set(target,name,value);}})});
  const method=key.startsWith('plotly_')?'on':'addEventListener',original=f.view.container[method];
  f.view.container[method]=function(event,fn,...args){captured.add(fn);if(armed&&event===key){armed=false;if(after)original.call(this,event,fn,...args);throw error;}return original.call(this,event,fn,...args);};
  armed=true;assert.throws(f.install,e=>e===error);
  for(const entries of f.listeners.values())assert.equal(entries.size,0);
  assert.equal(f.view._alg_graphs_dispose,undefined);assert.equal(f.view._alg_graphs_camera_layout,undefined);
  assert.equal(f.view._layout_data,f.originalLayout);assert.equal(f.view.remove,f.originalRemove);
  for(const callback of captured)callback({'scene.camera':dragged});for(let i=0;i<4;i++)f.flush();
  assert.equal(f.plot.relayout_data,undefined);assert.equal(f.pending.size,0);
  f.install();f.dispose();for(const entries of f.listeners.values())assert.equal(entries.size,0);
});

test('camera setup retains inert rollback ownership and both errors when detaching fails',()=>{
  const f=fixture({direct:true}),setup=Error('setup failed'),cleanup=Error('rollback failed');
  const on=f.view.container.on,remove=f.view.container.removeEventListener;let failSetup=true,failCleanup=true;
  f.view.container.on=function(...args){on.apply(this,args);if(failSetup){failSetup=false;throw setup;}};
  f.view.container.removeEventListener=function(event,...args){if(event==='wheel'&&failCleanup){failCleanup=false;throw cleanup;}return remove.call(this,event,...args);};
  assert.throws(f.install,e=>e.errors?.[0]===setup&&e.errors?.[1]===cleanup);
  const retire=f.view._alg_graphs_dispose;assert.equal(typeof retire,'function');f.install();assert.equal(f.view._alg_graphs_dispose,retire);
  f.emit('wheel');f.flush();assert.equal(f.pending.size,0);assert.equal(f.plot.relayout_data,undefined);
  retire();f.install();f.dispose();for(const entries of f.listeners.values())assert.equal(entries.size,0);
});

for(const after of [false,true])test(`camera installation defers reentrant retirement until acquisition returns (after effect: ${after})`,()=>{
  const f=fixture({direct:true}),add=f.view.container.addEventListener;let armed=true;
  f.view.container.addEventListener=function(event,...args){if(armed&&event==='wheel'){armed=false;if(after)add.call(this,event,...args);f.view._alg_graphs_dispose?.();if(!after)add.call(this,event,...args);return;}return add.call(this,event,...args);};
  assert.throws(f.install,/retired during installation/);for(const entries of f.listeners.values())assert.equal(entries.size,0);
  assert.equal(f.view._alg_graphs_dispose,undefined);f.install();f.dispose();
});

test('initial camera snapshot failure rolls back its published cleanup owner',()=>{
  const f=fixture({direct:true}),scene=f.view.container._fullLayout.scene._scene,get=scene.getCamera;let armed=true;
  scene.getCamera=function(){if(armed){armed=false;throw Error('camera snapshot failed');}return get.call(this);};
  assert.throws(f.install,/camera snapshot failed/);assert.equal(f.view._alg_graphs_dispose,undefined);
  f.install();f.dispose();for(const entries of f.listeners.values())assert.equal(entries.size,0);
});


for(const key of ['wheel','plotly_relayout','frame','_layout_data','remove','_alg_graphs_camera_layout','_alg_graphs_dispose'])for(const timing of ['none','before','after'])test(`camera cleanup joins reentrant ${key} while retaining ${timing} fault retry`,()=>{
  const error=Error('reentrant cleanup fault');let active=false,failed=false,calls=0,retire;
  const action=operation=>{
    if(++calls>10)throw Error('unexpected recursive cleanup');
    retire();
    if(timing==='before'&&!failed){failed=true;throw error;}
    const result=operation();
    if(timing==='after'&&!failed){failed=true;throw error;}
    return result;
  };
  const f=fixture({direct:true,intercept:t=>new Proxy(t,{
    set(target,name,value){return active&&name===key?action(()=>Reflect.set(target,name,value)):Reflect.set(target,name,value);},
    deleteProperty(target,name){return active&&name===key?action(()=>Reflect.deleteProperty(target,name)):Reflect.deleteProperty(target,name);}
  })});f.install();retire=f.view._alg_graphs_dispose;
  if(key==='wheel'||key==='plotly_relayout'){
    const method=key==='wheel'?'removeEventListener':'removeListener',original=f.view.container[method];
    f.view.container[method]=function(event,...args){return active&&event===key?action(()=>original.call(this,event,...args)):original.call(this,event,...args);};
  }
  f.emit('pointerup');
  if(key==='frame'){const cancel=f.context.cancelAnimationFrame;f.context.cancelAnimationFrame=id=>active?action(()=>cancel(id)):cancel(id);}
  active=true;
  if(timing==='none')assert.doesNotThrow(retire);else assert.throws(retire,e=>e===error);
  f.flush();assert.equal(f.plot.relayout_data,undefined);
  retire();retire();assert.equal(calls,timing==='none'||(timing==='after'&&['_layout_data','remove','_alg_graphs_camera_layout','_alg_graphs_dispose'].includes(key))?1:2);
  assert.equal(f.pending.size,0);for(const entries of f.listeners.values())assert.equal(entries.size,0);
  active=false;f.install();const fresh=f.view._alg_graphs_dispose;retire();assert.equal(f.view._alg_graphs_dispose,fresh);f.dispose();
});


test('reentrant metadata release preserves a replacement installed by its later owner',()=>{
  let active=false,retire,f;
  f=fixture({direct:true,intercept:target=>new Proxy(target,{deleteProperty(t,key){
    const result=Reflect.deleteProperty(t,key);
    if(active&&key==='_alg_graphs_dispose'){active=false;retire();f.install();}
    return result;
  }})});f.install();retire=f.view._alg_graphs_dispose;active=true;retire();
  const fresh=f.view._alg_graphs_dispose,layout=f.view._layout_data;
  assert.equal(typeof fresh,'function');assert.notEqual(fresh,retire);assert.notEqual(layout,f.originalLayout);
  retire();assert.equal(f.view._alg_graphs_dispose,fresh);assert.equal(f.view._layout_data,layout);f.dispose();
});


test('R154 camera observer bounds history and retires only owned signal handlers', () => {
  const vm = require('node:vm');
  const fs = require('node:fs');
  const source = fs.readFileSync(require('node:path').join(__dirname,'../../tests/browser/camera_diagnostics.js'),'utf8');
  const callbacks = new Set();
  const caller = () => {};
  callbacks.add(caller);
  const model = {id:'camera',commit:{},revision:0,properties:{}};
  const signal = () => ({connect:fn=>callbacks.add(fn),disconnect:fn=>callbacks.delete(fn)});
  model.properties.commit={change:signal()};model.properties.revision={change:signal()};
  const root={querySelectorAll:()=>[]};
  const observe=vm.runInNewContext('('+source+')()', {window:{crypto:require('node:crypto'),Bokeh:{documents:[{_all_models:new Map([['camera',model]])}],index:{}}},document:root,performance:{now:()=>1},JSON,Map,Set});
  observe.attach();
  for(let i=0;i<200;i++){model.commit={sequence:i,value:4.2};for(const fn of callbacks)fn();}
  const snapshot=observe.snapshot();
  assert.equal(snapshot.events.length,128);assert.ok(snapshot.dropped>0);assert.equal(snapshot.errors.length,0);
  observe.dispose();observe.dispose();assert.equal(callbacks.size,1);assert.ok(callbacks.has(caller));
});


test('R154 camera observer discovers root-index views through iterable children', () => {
  const vm=require('node:vm'),fs=require('node:fs');
  const source=fs.readFileSync(require('node:path').join(__dirname,'../../tests/browser/camera_diagnostics.js'),'utf8');
  const plot={getClientRects:()=>[{}],_fullLayout:{scene:{_scene:{getCamera:()=>({eye:{x:4,y:0,z:0}})}}},layout:{scene:{camera:{eye:{x:4,y:0,z:0}}}}};
  const view={container:plot,model:{id:'plot'},_plotInitialized:true,_plot_promise:{},_pending_updates:[{}],_alg_graphs_native_lifecycle:{axesPending:true}};
  const rootView={children:function*(){yield view;}};
  const document={querySelectorAll:selector=>selector==='.js-plotly-plot'?[plot]:[]};
  const observe=vm.runInNewContext('('+source+')()', {window:{crypto:require('node:crypto'),Bokeh:{documents:[],index:{roots:new Set([rootView])}}},document,performance:{now:()=>1},JSON,Map,Set});
  observe.attach();
  const packet=observe.snapshot();observe.dispose();
  assert.equal(packet.providers.length,1);assert.equal(packet.providers[0].model,'plot');
  assert.equal(packet.providers[0].pending_updates,1);assert.equal(packet.providers[0].axes_pending,true);
});


function diagnosticFixture() {
  const source=readFileSync(join(__dirname,'../../tests/browser/camera_diagnostics.js'),'utf8');
  const caller=()=>{},slots=[new Set([caller]),new Set([caller])],slider=new Map([['set.caller',caller]]);
  const faults={acquire:null,release:null},primary=Error('diagnostic acquire'),secondary=Error('diagnostic release');
  const exercise=(stage,kind,index,effect)=>{
    const fault=faults[stage];
    const hit=fault && fault.kind===kind && fault.index===index;
    if(hit&&!fault.after)throw stage==='acquire'?primary:secondary;
    const result=effect();
    if(hit&&fault.after)throw stage==='acquire'?primary:secondary;
    return result;
  };
  const signals=slots.map((set,index)=>({
    connect:fn=>exercise('acquire','signal',index,()=>set.add(fn)),
    disconnect:fn=>exercise('release','signal',index,()=>{assert.notEqual(fn,caller);return set.delete(fn);}),
  }));
  const api={on:(name,fn)=>exercise('acquire','slider',name.startsWith('change')?0:1,()=>slider.set(name,fn)),
    off:namespace=>exercise('release','slider',0,()=>{for(const key of slider.keys())if(key.endsWith(namespace))slider.delete(key);})};
  const target={noUiSlider:api},model={id:'camera',commit:{},revision:0,properties:{commit:{change:signals[0]},revision:{change:signals[1]}}};
  const document={querySelectorAll:selector=>selector==='.noUi-target'?[target]:[]};
  const context={window:{crypto:require('node:crypto'),Bokeh:{documents:[{_all_models:new Map([['camera',model]])}],index:{}}},document,performance:{now:()=>1},JSON,Map,Set};
  const create=()=>vm.runInNewContext('('+source+')()',context);
  return {create,slots,slider,model,faults,primary,secondary,caller,api,signals};
}

for(const kind of ['signal','slider'])for(const after of [false,true])test(`R157 diagnostic ${kind} acquisition rollback after=${after}`,()=>{
  const f=diagnosticFixture(),state=f.create();
  f.faults.acquire={kind,index:1,after};
  assert.throws(()=>state.attach(),error=>error===f.primary);
  assert.deepEqual(f.slots.map(set=>set.size),[1,1]);assert.equal(f.slider.size,1);
  assert.equal(state.snapshot().lifecycle.pending_releases,0);
  assert.throws(()=>state.attach(),/retired/);
  f.faults.acquire=null;const fresh=f.create();fresh.attach();fresh.dispose();
  assert.deepEqual(f.slots.map(set=>set.size),[1,1]);assert.equal(f.slider.size,1);
});

for(const kind of ['signal','slider'])for(const after of [false,true])test(`R157 diagnostic ${kind} independent release retry after=${after}`,()=>{
  const f=diagnosticFixture(),state=f.create();state.attach();
  f.faults.release={kind,index:0,after};
  assert.throws(()=>state.dispose(),error=>error.errors.length===1&&error.errors[0]===f.secondary);
  assert.equal(state.snapshot().lifecycle.pending_releases,1);
  assert.equal(state.snapshot().lifecycle.retired,true);
  assert.equal(f.slots[1].size,1);
  const count=state.snapshot().events.length;
  for(const set of f.slots)for(const fn of set)fn();
  assert.equal(state.snapshot().events.length,count);
  f.faults.release=null;state.dispose();state.dispose();
  assert.equal(state.snapshot().lifecycle.pending_releases,0);
  assert.deepEqual(f.slots.map(set=>set.size),[1,1]);assert.equal(f.slider.size,1);
});

test('R157 diagnostic acquisition preserves rollback error and retry ownership',()=>{
  const f=diagnosticFixture(),state=f.create();
  f.faults.acquire={kind:'signal',index:1,after:true};f.faults.release={kind:'signal',index:0,after:false};
  assert.throws(()=>state.attach(),error=>error.errors[0]===f.primary&&error.errors[1]===f.secondary);
  assert.equal(state.snapshot().lifecycle.pending_releases,1);
  f.faults.acquire=f.faults.release=null;state.dispose();
  assert.deepEqual(f.slots.map(set=>set.size),[1,1]);
});

test('R157 concurrent diagnostics release only their own exact namespace and signals',()=>{
  const f=diagnosticFixture(),first=f.create(),second=f.create();first.attach();second.attach();
  assert.equal(f.slider.size,5);first.dispose();assert.equal(f.slider.size,3);
  const before=second.snapshot().events.length;
  for(const fn of f.slots[0])fn();for(const [name,fn]of f.slider)if(name!=='set.caller')fn([],0,[4.2]);
  assert.ok(second.snapshot().events.length>before);
  second.dispose();assert.equal(f.slider.size,1);assert.deepEqual(f.slots.map(set=>set.size),[1,1]);
});


test('R157 diagnostic cleanup aggregates independent signal and slider failures',()=>{
  const f=diagnosticFixture(),state=f.create();state.attach();
  const off=f.api.off,other=Error('slider release');
  f.api.off=()=>{throw other;};f.faults.release={kind:'signal',index:0,after:false};
  assert.throws(()=>state.dispose(),error=>error.errors.length===2&&error.errors.includes(other)&&error.errors.includes(f.secondary));
  assert.equal(state.snapshot().lifecycle.pending_releases,2);assert.equal(f.slots[1].size,1);
  f.api.off=off;f.faults.release=null;state.dispose();
  assert.equal(f.slider.size,1);assert.deepEqual(f.slots.map(set=>set.size),[1,1]);
});

for(const after of [false,true])test(`R157 diagnostic reentrant retirement during acquisition after=${after}`,()=>{
  const f=diagnosticFixture(),state=f.create(),connect=f.signals[0].connect;
  f.signals[0].connect=fn=>{if(after)connect(fn);state.dispose();if(!after)connect(fn);};
  assert.throws(()=>state.attach(),/retired/);
  assert.equal(state.snapshot().lifecycle.pending_releases,0);
  assert.deepEqual(f.slots.map(set=>set.size),[1,1]);
});

test('R157 diagnostic release reentry joins the active cleanup pass',()=>{
  const f=diagnosticFixture(),state=f.create();state.attach();
  const disconnect=f.signals[0].disconnect;let attempts=0;
  f.signals[0].disconnect=fn=>{attempts++;state.dispose();return disconnect(fn);};
  state.dispose();assert.equal(attempts,1);assert.equal(state.snapshot().lifecycle.pending_releases,0);
  assert.deepEqual(f.slots.map(set=>set.size),[1,1]);
});


for(const count of [0,1,127,128,129,300])test(`R158 diagnostic error bounds and recovery count=${count}`,()=>{
  const f=diagnosticFixture(),state=f.create();state.attach();
  Object.defineProperty(f.model,'commit',{configurable:true,get(){throw Error('observation failure');}});
  for(let i=0;i<count;i++)for(const fn of f.slots[0])fn();
  const failed=state.snapshot();
  assert.equal(failed.errors.length,Math.min(count,128));assert.equal(failed.dropped_errors,Math.max(0,count-128));
  assert.ok(failed.errors.every(value=>typeof value==='string'));
  Object.defineProperty(f.model,'commit',{configurable:true,value:{recovered:true}});
  for(const fn of f.slots[0])fn();
  assert.equal(state.snapshot().events.at(-1).value.recovered,true);
  assert.equal(state.snapshot().errors.length+state.snapshot().dropped_errors,count);
  state.dispose();
});

test('R158 a serialization failure cannot evict successful camera history',()=>{
  const f=diagnosticFixture(),state=f.create();state.attach();
  for(let i=0;i<130;i++){f.model.commit={i};for(const fn of f.slots[0])fn();}
  const before=state.snapshot(),cycle={};cycle.self=cycle;f.model.commit=cycle;
  for(const fn of f.slots[0])fn();
  const failed=state.snapshot();
  assert.equal(JSON.stringify(failed.events),JSON.stringify(before.events));
  assert.equal(failed.dropped,before.dropped);assert.equal(failed.errors.length,1);
  state.dispose();
});

test('R158 retired observer does not read failing model properties',()=>{
  const f=diagnosticFixture(),state=f.create();state.attach();
  f.faults.release={kind:'signal',index:0,after:false};assert.throws(()=>state.dispose());
  let reads=0;Object.defineProperty(f.model,'commit',{get(){reads++;throw Error('retired read');}});
  for(const fn of f.slots[0])fn();
  assert.equal(reads,0);assert.equal(state.snapshot().errors.length,0);
  f.faults.release=null;state.dispose();
});


for(const result of ['throws','object'])test(`R162 unprintable observation errors remain bounded ${result}`,()=>{
  const f=diagnosticFixture(),state=f.create();state.attach();
  const foreign={toString(){if(result==='throws')throw Error('formatting failed');return {};}};
  Object.defineProperty(f.model,'commit',{configurable:true,get(){throw foreign;}});
  assert.doesNotThrow(()=>{for(let i=0;i<200;i++)for(const fn of f.slots[0])fn();});
  const failed=state.snapshot();assert.equal(failed.errors.length,128);assert.equal(failed.dropped_errors,72);
  assert.ok(failed.errors.every(message=>message==='Unprintable diagnostic error'));
  Object.defineProperty(f.model,'commit',{value:{recovered:true},configurable:true});
  for(const fn of f.slots[0])fn();assert.equal(state.snapshot().events.at(-1).value.recovered,true);
  state.dispose();
});


test('R163 camera readiness rejects held revision and retired observers without draining providers',()=>{
  const f=diagnosticFixture(),state=f.create();state.attach();
  assert.equal(state.revision_ready(1),false);
  assert.equal(state.revision_ready(0),true);
  f.model.revision=1;assert.equal(state.revision_ready(1),true);
  assert.equal(state.revision_ready(0),false);assert.equal(state.revision_ready(NaN),false);
  state.dispose();assert.equal(state.revision_ready(1),false);
});
