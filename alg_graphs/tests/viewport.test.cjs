const {test} = require('node:test');
const assert = require('node:assert/strict');
const {readFileSync} = require('node:fs');
const {join} = require('node:path');
const vm = require('node:vm');
const code = readFileSync(join(__dirname, '../alg_graphs/viewport.js'), 'utf8');
function fixture() {
  const calls = [], state = {removed:0};
  const original = function() {throw Error('wrong viewport target');};
  const remove = function() {state.removed++;};
  const target = {container:{_fullLayout:{xaxis:{range:[0,1]}}},
    model:{viewport:{'xaxis.range':[2,4]}}, _updateViewportFromProperty:original, remove};
  const data = {target:{layout:{}},disposed:false};
  const context = vm.createContext({structuredClone,window:{Plotly:{relayout:async (element, values)=>calls.push([element,values])}},
    view:{parent:{_child_views:new Map([[data.target,target]])}},data});
  const run = vm.compileFunction(code,[],{parsingContext:context});
  const install = () => run();
  return {calls,state,original,remove,target,data,context,install};
}
test('shared viewport applies to the owned Plotly container without mutating the model',async()=>{
  const f=fixture();f.install();await f.target._updateViewportFromProperty();
  assert.equal(f.calls[0][0],f.target.container);
  assert.deepEqual(JSON.parse(JSON.stringify(f.calls[0][1])),{'xaxis.range':[2,4],_update_from_property:true});
  assert.deepEqual(f.target.model.viewport,{'xaxis.range':[2,4]});
  assert.equal(f.target._settingViewport,false);
});
for(const state of ['uninitialized','reacting','setting','equal']) test(`viewport skips ${state} views`,async()=>{
  const f=fixture();f.install();
  if(state==='uninitialized')delete f.target.container._fullLayout;
  if(state==='reacting')f.target._reacting=true;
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

test('scene views retain Panel viewport methods',()=>{
  const f=fixture();f.data.target.layout.scene={};f.install();
  assert.equal(f.target._updateViewportFromProperty,f.original);assert.equal(f.target.remove,f.remove);
});
