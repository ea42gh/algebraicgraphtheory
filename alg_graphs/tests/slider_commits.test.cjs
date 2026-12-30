const {test}=require('node:test');
const assert=require('node:assert/strict');
const {readFileSync}=require('node:fs');
const {join}=require('node:path');
const vm=require('node:vm');
const code=readFileSync(join(__dirname,'../alg_graphs/slider_commits.js'),'utf8');
function add(handlers,name,fn){const callbacks=handlers.get(name)??[];callbacks.push(fn);handlers.set(name,callbacks);}
function count(handlers){return [...handlers.values()].flat().length;}
function fixture(hooks={}){
 const handlers=new Map(),frames=new Map();let frame=0,disconnects=0,observer;
 const api={on:(name,fn)=>add(handlers,name,fn),off:ns=>{for(const name of handlers.keys())if(name.endsWith(ns))handlers.delete(name);}};
 const root={querySelector:()=>({noUiSlider:api})};
 const slider={model:{id:'slider',disabled:false},el:root};
 const owner={el:{},children:()=>[slider]};
 const data={targets:{slider:'r'},revision:0,sequence:0,commit:{},disposed:false};
 const state={};const view={model:{id:'initializer'},parent:{parent:owner}};
 const context=vm.createContext({data,state,view,Object,Number,Map,Set,
   MutationObserver:class{constructor(notify){observer=this;this.notify=notify;this.observed=new Set();}observe(root){this.observed.add(root);}disconnect(){this.observed.clear();disconnects++;}},
   requestAnimationFrame:fn=>{const effect=()=>{frames.set(++frame,fn);return frame;};return hooks.request?hooks.request(fn,effect):effect();},cancelAnimationFrame:id=>{hooks.cancel?.(id);frames.delete(id);}});
 const install=()=>vm.runInContext('(function(){'+code+'})()',context);
 const emit=(event,value)=>{for(const [name,callbacks]of [...handlers])if(name.startsWith(event+'.'))for(const fn of [...callbacks])fn([String(value)],0,[value]);};
 return{data,state,view,owner,slider,handlers,frames,install,emit,get disconnects(){return disconnects;},get observer(){return observer;}};
}
test('native change preserves repeated targets as distinct release identities',()=>{
 const f=fixture();f.install();f.emit('change',2.2);const first=f.data.commit;
 f.emit('change',2.2);assert.equal(f.data.commit.value,2.2);assert.equal(f.data.commit.sequence,first.sequence+1);
 f.state.dispose();
});
test('live update and programmatic set do not produce commits',()=>{
 const f=fixture();f.install();f.emit('update',3);f.emit('set',3);assert.equal(f.data.sequence,0);
 f.emit('change',3);assert.equal(f.data.sequence,1);f.state.dispose();
});
test('pointer gesture keeps its starting revision while keyboard uses the current revision',()=>{
 const f=fixture();f.install();f.emit('start',2);f.data.revision=1;f.emit('change',3);
 assert.equal(f.data.commit.revision,0);f.emit('end',3);f.emit('change',4);
 assert.equal(f.data.commit.revision,1);f.state.dispose();
});
test('disposal retains caller handlers and rejects a dequeued old change',()=>{
 const f=fixture();const external=()=>{};f.handlers.set('change.caller',[external]);f.install();
 const obsolete=[...f.handlers].find(([name])=>name.startsWith('change.alg_graphs_'))[1].at(-1);
 f.state.dispose();obsolete(['3'],0,[3]);assert.equal(f.data.sequence,0);
 assert.deepEqual([...f.handlers.keys()],['change.caller']);assert.equal(f.disconnects,1);
});
test('reinstallation retains the synchronized sequence and installs one owned handler per event',()=>{
 const f=fixture();f.install();f.emit('change',3);f.install();f.emit('change',4);
 assert.equal(f.data.sequence,2);assert.equal(f.handlers.size,3);f.state.dispose();
});
test('disabled widgets and nonfinite values cannot emit commits',()=>{
 const f=fixture();f.install();f.slider.model.disabled=true;f.emit('change',3);
 f.slider.model.disabled=false;f.emit('change',Infinity);assert.equal(f.data.sequence,0);f.state.dispose();
});
test('removing a widget releases only the owned native bindings',()=>{
 const f=fixture();f.install();f.owner.children=()=>[];f.state.reconcile();assert.equal(f.handlers.size,0);f.state.dispose();
});


for(const field of ['height','width'])test(`R164 ${field} releases use integer pixel semantics without losing identity`,()=>{
 const f=fixture();f.data.targets.slider=field;f.install();
 f.emit('change',620.9999999999999);assert.equal(f.data.commit.value,621);
 f.emit('change',620.9999999999999);assert.equal(f.data.sequence,2);
 f.emit('set',620);assert.equal(f.data.sequence,2);
 f.emit('change',NaN);assert.equal(f.data.sequence,2);f.state.dispose();
});
test('R164 size normalization does not change camera precision',()=>{
 const f=fixture();f.install();f.emit('change',2.0999999999999996);
 assert.equal(f.data.commit.value,2.0999999999999996);f.state.dispose();
});


for(const stage of ['start','change','end'])for(const after of [false,true])
test(`R167 rolls back ${stage} acquisition ${after?'after':'before'} provider effect`,()=>{
 const f=fixture(),api=f.slider.el.querySelector().noUiSlider,on=api.on;
 const primary=Error('controlled registration');f.handlers.set('change.caller',[()=>{}]);
 api.on=(name,fn)=>{if(name.startsWith(stage+'.')){if(after)on(name,fn);throw primary;}return on(name,fn);};
 assert.throws(f.install,error=>error===primary);
 assert.deepEqual([...f.handlers.keys()],['change.caller']);
 api.on=on;f.state.dispose();f.install();f.emit('change',3);
 assert.equal(f.data.sequence,1);f.state.dispose();assert.equal(f.handlers.size,1);
});

for(const stage of ['start','change','end'])for(const after of [false,true])
test(`R167 reentrant disposal during ${stage} ${after?'after':'before'} provider effect`,()=>{
 const f=fixture(),api=f.slider.el.querySelector().noUiSlider,on=api.on;
 api.on=(name,fn)=>{if(name.startsWith(stage+'.')){if(after)on(name,fn);f.state.dispose();if(!after)on(name,fn);return;}return on(name,fn);};
 f.install();assert.equal(f.handlers.size,0);f.emit('change',3);assert.equal(f.data.sequence,0);
 f.state.dispose();
});

for(const after of [false,true])test(`R167 independent releases and repair ${after?'after':'before'} effect`,()=>{
 const f=fixture(),api=f.slider.el.querySelector().noUiSlider,off=api.off;
 const handlers=new Map();let attempts=0;
 const second={on:(n,fn)=>add(handlers,n,fn),off:ns=>{attempts++;for(const n of handlers.keys())if(n.endsWith(ns))handlers.delete(n);}};
 const child={model:{id:'size'},el:{querySelector:()=>({noUiSlider:second})}};
 f.data.targets.size='height';f.owner.children=()=>[f.slider,child];
 f.handlers.set('change.caller',[()=>{}]);handlers.set('change.caller',[()=>{}]);f.install();
 api.off=ns=>{if(after)off(ns);throw Error('release');};
 assert.throws(()=>f.state.dispose(),/release/);
 assert.equal(attempts,1);assert.deepEqual([...handlers.keys()],['change.caller']);
 f.emit('change',3);assert.equal(f.data.sequence,0);
 api.off=off;f.state.dispose();f.state.dispose();
 assert.deepEqual([...f.handlers.keys()],['change.caller']);assert.equal(attempts,1);
});

for(const after of [false,true])test(`R167 acquisition failure retains rollback for repair ${after?'after':'before'} effect`,()=>{
 const f=fixture(),api=f.slider.el.querySelector().noUiSlider,on=api.on,off=api.off;
 const primary=Error('registration'),release=Error('rollback');
 api.on=(name,fn)=>{on(name,fn);if(name.startsWith('change.'))throw primary;};
 api.off=ns=>{if(after)off(ns);throw release;};
 assert.throws(f.install,error=>error.name==='AggregateError' && error.errors.includes(primary) && error.errors.includes(release));
 f.emit('change',3);assert.equal(f.data.sequence,0);
 api.on=on;api.off=off;f.state.dispose();assert.equal(f.handlers.size,0);
});

for(const transition of ['remove','replace'])test(`R167 ${transition} release failure remains retryable and inert`,()=>{
 const f=fixture(),api=f.slider.el.querySelector().noUiSlider,off=api.off;
 f.install();const old=[...f.handlers].find(([name])=>name.startsWith('change.'))[1].at(-1);
 const handlers=new Map(),next={on:(n,fn)=>add(handlers,n,fn),off:ns=>{for(const n of handlers.keys())if(n.endsWith(ns))handlers.delete(n);}};
 if(transition==='remove')f.owner.children=()=>[];
 else f.slider.el.querySelector=()=>({noUiSlider:next});
 api.off=()=>{throw Error('retire');};assert.throws(()=>f.state.reconcile(),/retire/);
 old(['3'],0,[3]);assert.equal(f.data.sequence,0);
 api.off=off;f.state.reconcile();assert.equal(f.handlers.size,0);
 if(transition==='replace'){
  const change=[...handlers].find(([name])=>name.startsWith('change.'))[1].at(-1);
  change(['4'],0,[4]);assert.equal(f.data.sequence,1);
 }
 f.state.dispose();assert.equal(handlers.size,0);
});


test('R167 reports every independent release failure and retries only unfinished owners',()=>{
 const f=fixture(),api=f.slider.el.querySelector().noUiSlider,off=api.off;
 const handlers=new Map(),first=Error('first'),second=Error('second');
 const nativeOff=ns=>{for(const n of handlers.keys())if(n.endsWith(ns))handlers.delete(n);};
 const other={on:(n,fn)=>add(handlers,n,fn),off:()=>{throw second;}};
 f.data.targets.size='height';f.owner.children=()=>[f.slider,{model:{id:'size'},el:{querySelector:()=>({noUiSlider:other})}}];
 f.install();api.off=()=>{throw first;};
 assert.throws(()=>f.state.dispose(),e=>e.name==='AggregateError' && e.errors.length===2 && e.errors[0]===first && e.errors[1]===second);
 api.off=off;other.off=nativeOff;f.state.dispose();assert.equal(f.handlers.size+handlers.size,0);
});

test('R167 callbacks stay inactive until all registration stages commit',()=>{
 const f=fixture(),api=f.slider.el.querySelector().noUiSlider,on=api.on;
 api.on=(name,fn)=>{on(name,fn);f.emit('change',3);};
 f.install();assert.equal(f.data.sequence,0);f.emit('change',4);assert.equal(f.data.sequence,1);f.state.dispose();
});


test('R167 failed observer disconnect cannot prevent native handler release and remains retryable',()=>{
 const f=fixture();f.install();const disconnect=f.observer.disconnect,primary=Error('disconnect');
 f.observer.disconnect=()=>{throw primary;};
 assert.throws(()=>f.state.dispose(),e=>e===primary);assert.equal(f.handlers.size,0);
 f.observer.disconnect=disconnect;f.state.dispose();f.state.dispose();assert.equal(f.disconnects,1);
});

test('R167 disposal cancels scheduled reconciliation and rejects an already dequeued callback',()=>{
 const f=fixture();f.install();f.observer.notify();assert.equal(f.frames.size,1);
 const callback=[...f.frames.values()][0];f.state.dispose();assert.equal(f.frames.size,0);
 callback();f.observer.notify();assert.equal(f.handlers.size,0);assert.equal(f.frames.size,0);
});


for(const after of [false,true])test(`R167 failed frame cancellation retries ${after?'after':'before'} effect independently`,()=>{
 const hooks={},f=fixture(hooks),primary=Error('cancel');f.install();f.observer.notify();
 hooks.cancel=id=>{if(after)f.frames.delete(id);throw primary;};
 assert.throws(()=>f.state.dispose(),e=>e===primary);assert.equal(f.handlers.size,0);
 delete hooks.cancel;f.state.dispose();f.state.dispose();assert.equal(f.frames.size,0);
});


for(const transition of ['remove','replace'])for(const stage of ['start','change','end'])for(const after of [false,true])
test(`R167 reentrant ${transition} during ${stage} ${after?'after':'before'} acquisition effect retires immediately`,()=>{
 const f=fixture(),api=f.slider.el.querySelector().noUiSlider,on=api.on;
 const handlers=new Map(),next={on:(n,fn)=>add(handlers,n,fn),off:ns=>{for(const n of handlers.keys())if(n.endsWith(ns))handlers.delete(n);}};
 api.on=(name,fn)=>{
  if(name.startsWith(stage+'.')){
   if(after)on(name,fn);
   if(transition==='remove')f.owner.children=()=>[];
   else f.slider.el.querySelector=()=>({noUiSlider:next});
   f.state.reconcile();if(!after)on(name,fn);
  }else on(name,fn);
 };
 f.install();assert.equal(f.handlers.size,0);f.emit('change',3);assert.equal(f.data.sequence,0);
 f.state.reconcile();
 if(transition==='replace'){
  const change=[...handlers].find(([name])=>name.startsWith('change.'))[1].at(-1);
  change(['4'],0,[4]);assert.equal(f.data.sequence,1);
 }
 f.state.dispose();assert.equal(handlers.size,0);
});


for(const stage of ['start','change','end'])for(const after of [false,true])for(const repeats of [1,3])
test(`R169 reentrant layout ${stage} ${after?'after':'before'} effect reuses one owner (${repeats})`,()=>{
 const f=fixture(),api=f.slider.el.querySelector().noUiSlider,on=api.on;
 let reentered=false,caller=0;add(f.handlers,'change.caller',()=>caller++);
 api.on=(name,fn)=>{
  if(!reentered&&name.startsWith(stage+'.')){
   reentered=true;if(after)on(name,fn);for(let n=0;n<repeats;n++)f.install();if(!after)on(name,fn);
  }else on(name,fn);
 };
 f.install();api.on=on;assert.equal(count(f.handlers),4);
 f.emit('change',3);assert.equal(f.data.sequence,1);assert.equal(caller,1);
 f.state.reconcile();f.emit('change',4);assert.equal(f.data.sequence,2);assert.equal(caller,2);
 f.state.dispose();assert.deepEqual([...f.handlers.keys()],['change.caller']);
});

test('R169 repeated layouts keep native subscriptions and pointer revision without churn',()=>{
 const f=fixture(),api=f.slider.el.querySelector().noUiSlider,on=api.on,off=api.off;let acquired=0,released=0;
 api.on=(n,fn)=>{acquired++;on(n,fn);};api.off=ns=>{released++;off(ns);};
 f.install();f.emit('start',2);f.data.revision=1;for(let n=0;n<5;n++)f.install();f.emit('change',3);
 assert.equal(f.data.commit.revision,0);assert.equal(acquired,3);assert.equal(released,0);assert.equal(f.disconnects,0);
 f.emit('end',3);f.emit('change',4);assert.equal(f.data.commit.revision,1);f.state.dispose();
});

for(const after of [false,true])test(`R169 failed terminal cleanup blocks replacement ${after?'after':'before'} effect until repair`,()=>{
 const f=fixture(),api=f.slider.el.querySelector().noUiSlider,off=api.off,primary=Error('old release');
 f.install();const oldDispose=f.state.dispose;const oldNames=[...f.handlers.keys()];
 api.off=ns=>{if(after)off(ns);throw primary;};assert.throws(()=>f.state.dispose(),e=>e===primary);
 assert.throws(f.install,e=>e===primary);f.emit('change',3);assert.equal(f.data.sequence,0);
 api.off=off;f.install();assert.equal(count(f.handlers),3);assert.ok([...f.handlers.keys()].every(n=>!oldNames.includes(n)));
 oldDispose();f.emit('change',4);assert.equal(f.data.sequence,1);f.state.dispose();assert.equal(count(f.handlers),0);
});

for(const stage of ['start','change','end'])for(const after of [false,true])
test(`R169 terminal reentry during ${stage} ${after?'after':'before'} effect cannot resurrect an owner`,()=>{
 const f=fixture(),api=f.slider.el.querySelector().noUiSlider,on=api.on;let closed=false;
 api.on=(name,fn)=>{
  if(!closed&&name.startsWith(stage+'.')){closed=true;if(after)on(name,fn);f.state.dispose();f.install();if(!after)on(name,fn);}
  else on(name,fn);
 };
 f.install();assert.equal(count(f.handlers),0);api.on=on;
 f.install();f.emit('change',4);assert.equal(f.data.sequence,1);assert.equal(count(f.handlers),3);f.state.dispose();
});


test('R170 explicit reconciliation cancels the exact queued frame before close',()=>{
 const f=fixture();f.install();f.observer.notify();assert.equal(f.frames.size,1);
 f.state.reconcile();assert.equal(f.frames.size,0);f.state.dispose();assert.equal(f.frames.size,0);
});

test('R170 repeated manual reconciliation cannot accumulate queued frames',()=>{
 const f=fixture();f.install();for(let n=0;n<6;n++){f.observer.notify();f.state.reconcile();assert.equal(f.frames.size,0);}
 f.state.dispose();
});

test('R170 dequeued old work cannot consume a newer queued frame',()=>{
 const f=fixture();f.install();f.observer.notify();const [id,old]=[...f.frames][0];f.frames.delete(id);
 f.state.reconcile();f.observer.notify();old();f.observer.notify();
 assert.equal(f.frames.size,1);f.state.dispose();assert.equal(f.frames.size,0);
});

for(const after of [false,true])test(`R170 manual cancellation repair ${after?'after':'before'} effect retains ownership`,()=>{
 const hooks={},f=fixture(hooks),primary=Error('manual cancel');f.install();f.observer.notify();
 hooks.cancel=id=>{if(after)f.frames.delete(id);throw primary;};assert.throws(()=>f.state.reconcile(),e=>e===primary);
 f.emit('change',3);assert.equal(f.data.sequence,1);delete hooks.cancel;f.state.reconcile();assert.equal(f.frames.size,0);
 f.observer.notify();assert.equal(f.frames.size,1);f.state.dispose();assert.equal(f.frames.size,0);
});

test('R170 a scheduled callback consumes itself without cancelling a past handle',()=>{
 const hooks={},f=fixture(hooks);let cancelled=0;hooks.cancel=()=>cancelled++;
 f.install();f.observer.notify();const [id,run]=[...f.frames][0];f.frames.delete(id);run();
 assert.equal(cancelled,0);assert.equal(f.frames.size,0);f.state.dispose();
});

test('R170 a reentrant cancellation notification retains its newly queued frame',()=>{
 const hooks={},f=fixture(hooks);f.install();f.observer.notify();const [id,old]=[...f.frames][0];
 hooks.cancel=handle=>{f.frames.delete(handle);old();f.observer.notify();};
 f.state.reconcile();assert.equal(f.frames.size,1);delete hooks.cancel;f.state.dispose();assert.equal(f.frames.size,0);
});

for(const after of [false,true])test(`R170 close during frame acquisition ${after?'after':'before'} effect releases its late handle`,()=>{
 const hooks={},f=fixture(hooks);f.install();
 hooks.request=(fn,effect)=>{let id;if(after)id=effect();f.state.dispose();f.install();if(!after)id=effect();return id;};
 f.observer.notify();assert.equal(f.frames.size,0);assert.equal(count(f.handlers),0);delete hooks.request;
 f.install();f.emit('change',3);assert.equal(f.data.sequence,1);f.state.dispose();
});


function extraView(f,id='size',ready=true){
 const handlers=new Map(),api={on:(n,fn)=>add(handlers,n,fn),off:ns=>{for(const n of handlers.keys())if(n.endsWith(ns))handlers.delete(n);}};
 const extra={handlers,api,ready,caller:0};extra.root={querySelector:()=>extra.ready?{noUiSlider:api}:null};
 extra.widget={model:{id,disabled:false},el:extra.root};f.data.targets[id]='width';
 add(handlers,'change.caller',()=>extra.caller++);
 extra.emit=value=>{for(const [name,callbacks]of [...handlers])if(name.startsWith('change.'))for(const fn of [...callbacks])fn([String(value)],0,[value]);};
 return extra;
}
function drainFrames(f){
 for(let n=0;n<6&&f.frames.size;n++){const [id,run]=[...f.frames][0];f.frames.delete(id);run();}
 assert.equal(f.frames.size,0);
}

for(const after of [false,true])test(`R171 observation repair ${after?'after':'before'} effect confirms the root before relying on it`,()=>{
 const f=fixture();f.install();const extra=extraView(f,'size',false),observer=f.observer,observe=observer.observe,primary=Error('observe');let attempts=0;
 f.owner.children=()=>[f.slider,extra.widget];
 observer.observe=root=>{if(root===extra.root){attempts++;if(after)observe.call(observer,root);throw primary;}observe.call(observer,root);};
 assert.throws(()=>f.state.reconcile(),e=>e===primary);
 observer.observe=root=>{if(root===extra.root)attempts++;observe.call(observer,root);};f.state.reconcile();
 assert.equal(attempts,2);assert.ok(observer.observed.has(extra.root));
 extra.ready=true;observer.notify();drainFrames(f);extra.emit(621);
 assert.equal(f.data.commit.source,'size');assert.equal(f.data.sequence,1);assert.equal(extra.caller,1);
 f.state.dispose();assert.deepEqual([...extra.handlers.keys()],['change.caller']);assert.equal(observer.observed.size,0);
});

for(const after of [false,true])test(`R171 observer retirement failure ${after?'after':'before'} effect cannot retain active removed bindings`,()=>{
 const f=fixture(),extra=extraView(f);f.owner.children=()=>[f.slider,extra.widget];f.install();
 const observer=f.observer,disconnect=observer.disconnect,primary=Error('disconnect');
 observer.disconnect=()=>{if(after)disconnect.call(observer);throw primary;};f.owner.children=()=>[f.slider];
 assert.throws(()=>f.state.reconcile(),e=>e===primary);extra.emit(621);
 assert.equal(f.data.sequence,0);assert.equal(extra.caller,1);assert.deepEqual([...extra.handlers.keys()],['change.caller']);
 observer.disconnect=disconnect;f.state.reconcile();assert.ok(observer.observed.has(f.slider.el));assert.ok(!observer.observed.has(extra.root));
 f.emit('change',3);assert.equal(f.data.sequence,1);f.state.dispose();assert.equal(observer.observed.size,0);
});

for(const after of [false,true])test(`R171 combined native and observer failures ${after?'after':'before'} effect preserve both errors and retry`,()=>{
 const f=fixture(),extra=extraView(f);f.owner.children=()=>[f.slider,extra.widget];f.install();
 const observer=f.observer,disconnect=observer.disconnect,off=extra.api.off,primary=Error('release'),secondary=Error('observer');
 extra.api.off=ns=>{if(after)off(ns);throw primary;};observer.disconnect=()=>{if(after)disconnect.call(observer);throw secondary;};f.owner.children=()=>[f.slider];
 assert.throws(()=>f.state.reconcile(),e=>e.name==='AggregateError'&&e.errors.length===2&&e.errors.includes(primary)&&e.errors.includes(secondary));
 extra.emit(621);assert.equal(f.data.sequence,0);assert.equal(extra.caller,1);
 extra.api.off=off;observer.disconnect=disconnect;f.state.reconcile();extra.emit(622);
 assert.equal(f.data.sequence,0);assert.equal(extra.caller,2);assert.deepEqual([...extra.handlers.keys()],['change.caller']);
 f.state.dispose();assert.equal(observer.observed.size,0);
});

for(const after of [false,true])test(`R171 close during observation ${after?'after':'before'} effect releases late native observation`,()=>{
 const f=fixture();f.install();const extra=extraView(f,'size',false),observer=f.observer,observe=observer.observe;
 f.owner.children=()=>[f.slider,extra.widget];
 observer.observe=root=>{if(root===extra.root){if(after)observe.call(observer,root);f.state.dispose();f.install();if(!after)observe.call(observer,root);}else observe.call(observer,root);};
 f.state.reconcile();assert.equal(observer.observed.size,0);assert.equal(count(f.handlers),0);assert.ok(f.state.sliderCommits.complete());
 f.install();f.emit('change',3);assert.equal(f.data.sequence,1);f.state.dispose();
});

for(const after of [false,true])test(`R171 reentrant observation removal ${after?'after':'before'} effect cannot confirm stale roots`,()=>{
 const f=fixture();f.install();const extra=extraView(f,'size',false),observer=f.observer,observe=observer.observe;let reentered=false;
 f.owner.children=()=>[f.slider,extra.widget];
 observer.observe=root=>{
  if(root===extra.root&&!reentered){reentered=true;if(after)observe.call(observer,root);f.owner.children=()=>[f.slider];f.state.reconcile();if(!after)observe.call(observer,root);}
  else observe.call(observer,root);
 };
 f.state.reconcile();drainFrames(f);assert.ok(!observer.observed.has(extra.root));assert.ok(observer.observed.has(f.slider.el));
 f.emit('change',3);assert.equal(f.data.sequence,1);f.state.dispose();assert.equal(observer.observed.size,0);
});

for(const after of [false,true])test(`R171 reentrant disconnect ${after?'after':'before'} effect preserves the latest view inventory`,()=>{
 const f=fixture(),extra=extraView(f),next=extraView(f,'next');f.owner.children=()=>[f.slider,extra.widget];f.install();
 const observer=f.observer,disconnect=observer.disconnect;let reentered=false;
 f.owner.children=()=>[f.slider];
 observer.disconnect=()=>{
  if(!reentered){reentered=true;if(after)disconnect.call(observer);f.owner.children=()=>[next.widget];f.state.reconcile();if(!after)disconnect.call(observer);}
  else disconnect.call(observer);
 };
 f.state.reconcile();drainFrames(f);next.emit(621);assert.equal(f.data.commit.source,'next');assert.equal(f.data.sequence,1);
 assert.ok(observer.observed.has(next.root));assert.ok(!observer.observed.has(extra.root));assert.ok(!observer.observed.has(f.slider.el));
 f.state.dispose();assert.equal(observer.observed.size,0);
});

test('R171 incomplete discovery does not retire unvisited live bindings',()=>{
 const f=fixture(),extra=extraView(f);f.owner.children=()=>[f.slider,extra.widget];f.install();
 const primary=Error('view getter'),bad={model:{id:'bad'},get el(){throw primary;}};
 f.owner.children=()=>[bad,f.slider,extra.widget];assert.throws(()=>f.state.reconcile(),e=>e===primary);
 f.emit('change',3);extra.emit(621);assert.equal(f.data.sequence,2);
 f.owner.children=()=>[f.slider,extra.widget];f.state.reconcile();f.state.dispose();
});

for(const after of [false,true])test(`R171 scheduler, API and observer failures ${after?'after':'before'} effect aggregate independently`,()=>{
 const hooks={},f=fixture(hooks),extra=extraView(f);f.owner.children=()=>[f.slider,extra.widget];f.install();f.observer.notify();
 const observer=f.observer,disconnect=observer.disconnect,off=extra.api.off,frameError=Error('frame'),apiError=Error('api'),observerError=Error('observer');
 hooks.cancel=id=>{if(after)f.frames.delete(id);throw frameError;};extra.api.off=ns=>{if(after)off(ns);throw apiError;};
 observer.disconnect=()=>{if(after)disconnect.call(observer);throw observerError;};f.owner.children=()=>[f.slider];
 assert.throws(()=>f.state.reconcile(),e=>e.name==='AggregateError'&&e.errors.length===3&&[frameError,apiError,observerError].every(error=>e.errors.includes(error)));
 extra.emit(621);assert.equal(f.data.sequence,0);
 delete hooks.cancel;extra.api.off=off;observer.disconnect=disconnect;f.state.reconcile();assert.equal(f.frames.size,0);
 assert.deepEqual([...extra.handlers.keys()],['change.caller']);f.state.dispose();assert.equal(observer.observed.size,0);
});


for(const action of ['reconcile','dispose','notify'])for(const after of [false,true])for(const fail of [false,true])
test(`R172 ticket cancellation fences ${action} reentry ${after?'after':'before'} effect (failure=${fail})`,()=>{
 const hooks={},f=fixture(hooks),primary=Error('controlled cancellation');f.install();f.observer.notify();
 let attempts=0,caller=0;add(f.handlers,'change.caller',()=>caller++);
 hooks.cancel=id=>{
  attempts++;if(attempts>1)throw Error('recursive cancellation');
  if(after)f.frames.delete(id);
  if(action==='notify')f.observer.notify();else f.state[action]();
  if(fail)throw primary;
 };
 if(fail)assert.throws(()=>f.state.reconcile(),e=>e===primary);else f.state.reconcile();
 assert.equal(attempts,1);delete hooks.cancel;
 if(action!=='dispose'){
  f.state.reconcile();drainFrames(f);f.emit('change',3);assert.equal(f.data.sequence,1);
 }else{f.emit('change',3);assert.equal(f.data.sequence,0);}
 assert.equal(caller,1);f.state.dispose();assert.equal(f.frames.size,0);
 assert.deepEqual([...f.handlers.keys()],['change.caller']);assert.ok(f.state.sliderCommits.complete());
});


for(const action of ['none','reconcile','dispose','notify'])test(`R173 native-contract acquisition failure with ${action} reentry reports and recovers`,()=>{
 const hooks={},f=fixture(hooks),primary=Error('no-effect request failure');f.install();
 hooks.request=()=>{if(action==='notify')f.observer.notify();else if(action!=='none')f.state[action]();throw primary;};
 assert.throws(()=>f.observer.notify(),e=>e===primary);assert.equal(f.frames.size,0);
 delete hooks.request;if(action==='dispose'){assert.ok(f.state.sliderCommits.complete());f.install();}
 f.observer.notify();assert.equal(f.frames.size,1);drainFrames(f);
 f.emit('change',3);assert.equal(f.data.sequence,1);f.state.dispose();assert.ok(f.state.sliderCommits.complete());
});

for(const close of [false,true])test(`R173 unsupported effect-then-throw wrapper stays inert without physical-completion claims (close=${close})`,()=>{
 const hooks={},f=fixture(hooks),primary=Error('unsupported request after effect');f.install();
 hooks.request=(fn,effect)=>{effect();if(close)f.state.dispose();throw primary;};
 assert.throws(()=>f.observer.notify(),e=>e===primary);assert.equal(f.frames.size,1);
 const [id,late]=[...f.frames][0];f.frames.delete(id);delete hooks.request;
 f.state.dispose();f.install();f.observer.notify();const [fresh]=[...f.frames][0];
 late();assert.ok(f.frames.has(fresh));assert.equal(f.frames.size,1);assert.equal(f.data.sequence,0);
 drainFrames(f);f.emit('change',3);assert.equal(f.data.sequence,1);f.state.dispose();assert.equal(f.frames.size,0);
});


test('maintenance: ticket guard permits independent newer-ticket cancellation during old release',()=>{
 const hooks={},f=fixture(hooks);f.install();f.observer.notify();const [first,old]=[...f.frames][0];
 const counts=new Map();let caller=0;f.frames.set(10000,()=>caller++);
 hooks.cancel=id=>{
  const count=(counts.get(id)??0)+1;counts.set(id,count);assert.equal(count,1);
  f.frames.delete(id);
  if(id===first){old();f.observer.notify();f.state.reconcile();f.state.dispose();}
  else f.state.reconcile();
 };
 f.state.reconcile();assert.ok(counts.size>=2);assert.deepEqual([...f.frames.keys()],[10000]);
 f.frames.get(10000)();f.frames.delete(10000);assert.equal(caller,1);assert.ok(f.state.sliderCommits.complete());
});
test('maintenance: a consumed old ticket and cancellation failure preserve a newer live frame',()=>{
 const hooks={},f=fixture(hooks),primary=Error('cancel after new ticket');f.install();f.observer.notify();
 const [id,old]=[...f.frames][0];hooks.cancel=()=>{f.frames.delete(id);old();f.observer.notify();throw primary;};
 assert.throws(()=>f.state.reconcile(),e=>e===primary);const [fresh]=[...f.frames][0];assert.notEqual(fresh,id);
 old();f.observer.notify();assert.equal(f.frames.size,1);assert.ok(f.frames.has(fresh));
 delete hooks.cancel;f.state.dispose();assert.equal(f.frames.size,0);assert.ok(f.state.sliderCommits.complete());
});
test('maintenance: zero-valued native handles remain owned and cancellable',()=>{
 const hooks={},f=fixture(hooks);f.install();hooks.request=fn=>{f.frames.set(0,fn);return 0;};
 f.observer.notify();assert.ok(f.frames.has(0));f.state.dispose();assert.equal(f.frames.size,0);assert.ok(f.state.sliderCommits.complete());
});


for(const after of [false,true])test(`maintenance: nested distinct-root observations release late effects after every provider returns (${after})`,()=>{
 const f=fixture(),first=extraView(f,'first',false),second=extraView(f,'second',false);f.install();
 const observer=f.observer,observe=observer.observe;let entered=false;
 f.owner.children=()=>[f.slider,first.widget];
 observer.observe=root=>{
  if(root===first.root&&!entered){
   entered=true;if(after)observe.call(observer,root);
   f.owner.children=()=>[f.slider,first.widget,second.widget];f.state.reconcile();assert.equal(f.disconnects,0);
   if(!after)observe.call(observer,root);
  }else if(root===second.root){
   if(after)observe.call(observer,root);f.state.dispose();assert.equal(f.disconnects,0);
   if(!after)observe.call(observer,root);
  }else observe.call(observer,root);
 };
 f.state.reconcile();assert.ok(entered);assert.equal(f.disconnects,1);assert.equal(observer.observed.size,0);
 assert.equal(count(f.handlers),0);assert.ok(f.state.sliderCommits.complete());
});


for(const primary of [Error('primary'),0,false,'',null,undefined,NaN])test(`test cleanup preserves explicit primary ${String(primary)}`,()=>{
 const source=readFileSync(join(__dirname,'../../tests/browser/test_controls.py'),'utf8');
 const match=source.match(/_OBSERVATION_TEST_CLEANUP = r"""([\s\S]*?)"""/);assert.ok(match);
 const cleanup=new Function('return ('+match[1]+')')(),events=[];let caught,thrown=false;
 try{cleanup({callerHandle:null,hasPrimary:true,primary,state:{dispose(){events.push('dispose');throw Error('secondary');}},observers:[{native:{disconnect(){events.push('disconnect');}}}],hosts:[{remove(){events.push('remove');}}]});}catch(error){caught=error;thrown=true;}
 assert.equal(thrown,true);assert.ok(Object.is(caught,primary));assert.deepEqual(events,['dispose','disconnect','remove']);
});
