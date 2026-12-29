const {test}=require('node:test');
const assert=require('node:assert/strict');
const {readFileSync}=require('node:fs');
const {join}=require('node:path');
const vm=require('node:vm');
const code=readFileSync(join(__dirname,'../alg_graphs/slider_commits.js'),'utf8');
function fixture(hooks={}){
 const handlers=new Map(),frames=new Map();let frame=0,disconnects=0,observer;
 const api={on:(name,fn)=>handlers.set(name,fn),off:ns=>{for(const name of handlers.keys())if(name.endsWith(ns))handlers.delete(name);}};
 const root={querySelector:()=>({noUiSlider:api})};
 const slider={model:{id:'slider',disabled:false},el:root};
 const owner={el:{},children:()=>[slider]};
 const data={targets:{slider:'r'},revision:0,sequence:0,commit:{},disposed:false};
 const state={};const view={model:{id:'initializer'},parent:{parent:owner}};
 const context=vm.createContext({data,state,view,Object,Number,Map,Set,
   MutationObserver:class{constructor(notify){observer=this;this.notify=notify;}observe(){}disconnect(){disconnects++;}},
   requestAnimationFrame:fn=>{frames.set(++frame,fn);return frame;},cancelAnimationFrame:id=>{hooks.cancel?.(id);frames.delete(id);}});
 const install=()=>vm.runInContext('(function(){'+code+'})()',context);
 const emit=(event,value)=>{for(const [name,fn]of [...handlers])if(name.startsWith(event+'.'))fn([String(value)],0,[value]);};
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
 const f=fixture();const external=()=>{};f.handlers.set('change.caller',external);f.install();
 const obsolete=[...f.handlers].find(([name])=>name.startsWith('change.alg_graphs_'))[1];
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
 const primary=Error('controlled registration');f.handlers.set('change.caller',()=>{});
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
 const second={on:(n,fn)=>handlers.set(n,fn),off:ns=>{attempts++;for(const n of handlers.keys())if(n.endsWith(ns))handlers.delete(n);}};
 const child={model:{id:'size'},el:{querySelector:()=>({noUiSlider:second})}};
 f.data.targets.size='height';f.owner.children=()=>[f.slider,child];
 f.handlers.set('change.caller',()=>{});handlers.set('change.caller',()=>{});f.install();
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
 f.install();const old=[...f.handlers].find(([name])=>name.startsWith('change.'))[1];
 const handlers=new Map(),next={on:(n,fn)=>handlers.set(n,fn),off:ns=>{for(const n of handlers.keys())if(n.endsWith(ns))handlers.delete(n);}};
 if(transition==='remove')f.owner.children=()=>[];
 else f.slider.el.querySelector=()=>({noUiSlider:next});
 api.off=()=>{throw Error('retire');};assert.throws(()=>f.state.reconcile(),/retire/);
 old(['3'],0,[3]);assert.equal(f.data.sequence,0);
 api.off=off;f.state.reconcile();assert.equal(f.handlers.size,0);
 if(transition==='replace'){
  const change=[...handlers].find(([name])=>name.startsWith('change.'))[1];
  change(['4'],0,[4]);assert.equal(f.data.sequence,1);
 }
 f.state.dispose();assert.equal(handlers.size,0);
});


test('R167 reports every independent release failure and retries only unfinished owners',()=>{
 const f=fixture(),api=f.slider.el.querySelector().noUiSlider,off=api.off;
 const handlers=new Map(),first=Error('first'),second=Error('second');
 const nativeOff=ns=>{for(const n of handlers.keys())if(n.endsWith(ns))handlers.delete(n);};
 const other={on:(n,fn)=>handlers.set(n,fn),off:()=>{throw second;}};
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
 const handlers=new Map(),next={on:(n,fn)=>handlers.set(n,fn),off:ns=>{for(const n of handlers.keys())if(n.endsWith(ns))handlers.delete(n);}};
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
  const change=[...handlers].find(([name])=>name.startsWith('change.'))[1];
  change(['4'],0,[4]);assert.equal(f.data.sequence,1);
 }
 f.state.dispose();assert.equal(handlers.size,0);
});
