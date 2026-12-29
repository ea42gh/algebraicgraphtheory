const {test}=require('node:test');
const assert=require('node:assert/strict');
const {readFileSync}=require('node:fs');
const {join}=require('node:path');
const vm=require('node:vm');
const code=readFileSync(join(__dirname,'../alg_graphs/slider_commits.js'),'utf8');
function fixture(){
 const handlers=new Map(),frames=new Map();let frame=0,disconnects=0;
 const api={on:(name,fn)=>handlers.set(name,fn),off:ns=>{for(const name of handlers.keys())if(name.endsWith(ns))handlers.delete(name);}};
 const root={querySelector:()=>({noUiSlider:api})};
 const slider={model:{id:'slider',disabled:false},el:root};
 const owner={el:{},children:()=>[slider]};
 const data={targets:{slider:'r'},revision:0,sequence:0,commit:{},disposed:false};
 const state={};const view={model:{id:'initializer'},parent:{parent:owner}};
 const context=vm.createContext({data,state,view,Object,Number,Map,Set,
   MutationObserver:class{observe(){}disconnect(){disconnects++;}},
   requestAnimationFrame:fn=>{frames.set(++frame,fn);return frame;},cancelAnimationFrame:id=>frames.delete(id)});
 const install=()=>vm.runInContext('(function(){'+code+'})()',context);
 const emit=(event,value)=>{for(const [name,fn]of [...handlers])if(name.startsWith(event+'.'))fn([String(value)],0,[value]);};
 return{data,state,view,owner,slider,handlers,frames,install,emit,get disconnects(){return disconnects;}};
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
