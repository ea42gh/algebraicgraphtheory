const {test} = require("node:test");
const assert = require("node:assert/strict");
const vm = require("node:vm");
const {readFileSync} = require("node:fs");
const {join} = require("node:path");
const code = readFileSync(join(__dirname, "../alg_graphs/benchmark_browser.js"), "utf8");
function fixture(samples=2) {
  let clock=0, id=0;
  const frames=new Map(), timers=new Map(), state={}, data={samples, ack:0};
  const plot={model:{}, _plotInitialized:true, plot:async()=>{clock+=10;}, remove:()=>true};
  data.target=plot.model;
  const report={}, edits={}, edge={}, rebuild={}, baseline={}, echo={}, close={};
  const context=vm.createContext({state,data,view:{parent:{children:()=>[plot]}},
    Bokeh:{index:{}},report,edits,edge,rebuild,baseline,echo,close,
    navigator:{userAgent:"fixture", hardwareConcurrency:4},devicePixelRatio:1,innerWidth:1000,innerHeight:800,
    window:{Plotly:{version:"fixture"}},document:{visibilityState:"visible",createElement:()=>({getContext:()=>null})},
    performance:{now:()=>clock, memory:{usedJSHeapSize:1000}},
    requestAnimationFrame:fn=>{frames.set(++id,fn); return id;},cancelAnimationFrame:key=>frames.delete(key),
    setTimeout:fn=>{timers.set(++id,fn);return id;}, clearTimeout:key=>timers.delete(key)});
  vm.runInContext("(function(){"+code+"})()",context);
  const flush=()=>{const work=[...frames.values()];frames.clear();clock+=16;for(const f of work)f(clock);};
  const ack=()=>{clock+=5;data.ack=data.request.token;data.python_ms=3;state.benchmark("ack");};
  return {state,data,plot,frames,timers,report,edits,echo,ack,flush};
}

test("edit samples require matching ack, Plotly completion and two frames", async()=>{
  const f=fixture(); f.state.benchmark("edits");
  for(let i=0;i<4;i++) {
    const token=f.data.request.token;
    f.data.ack=token-1; f.state.benchmark("ack");
    assert.equal(f.state.active.acked,false);
    f.ack(); assert.equal(f.frames.size,0);
    await f.plot.plot(); f.flush(); f.flush();
  }
  assert.equal(f.state.running,false);
  const result=f.data.result.operations.edit;
  assert.equal(result.samples.length,2);
  assert.equal(result.samples[0].plot_calls,1);
  assert.equal(result.samples[0].plot_window_ms,10);
  assert.equal(result.p95_frame_gap_ms,16);
  assert.equal(result.samples[0].roundtrip_ms,47);
  assert.equal(result.samples[0].ack_elapsed_ms,5);
  assert.equal(result.samples[0].render_start_ms,5);
  assert.equal(result.samples[0].render_complete_ms,15);
  assert.equal(result.samples[0].frame_wait_ms,32);
  assert.equal(f.timers.size,0);
});

test("echo RTT excludes frame waits and does not require rendering",()=>{
  const f=fixture(); f.state.benchmark("echo");
  for(let i=0;i<4;i++)f.ack();
  const rows=f.data.result.operations.echo.samples;
  assert.equal(rows.length,2); assert.equal(rows[0].roundtrip_ms,5);
  assert.equal(rows[0].plot_calls,0); assert.equal(f.frames.size,0);
  assert.equal(rows[0].ack_elapsed_ms,5);
  assert.equal(rows[0].render_start_ms,null);
  assert.equal(rows[0].render_complete_ms,null);
  assert.equal(rows[0].frame_wait_ms,0);
});

test("dispose restores hooks, cancels work and releases plot references",async()=>{
  const f=fixture(); const original=f.state.originalPlot, remove=f.state.originalRemove;
  f.state.benchmark("edits"); f.ack(); await f.plot.plot();
  f.data.disposed=true; f.state.benchmark("disposed");
  assert.equal(f.plot.plot,original); assert.equal(f.plot.remove,remove);
  assert.equal(f.state.plotView,null); assert.equal(f.frames.size,1); assert.equal(f.timers.size,0);
  const firstObservation=f.data.result.observed_at_ms;
  f.flush();
  assert.equal(f.frames.size,0);
  assert.ok(f.data.result.observed_at_ms > firstObservation);
  assert.equal(f.edits.disabled,true); assert.equal(f.data.result.closed,true);
});

test("missing kernel response reports timeout instead of a partial percentile",()=>{
  const f=fixture();f.state.benchmark("echo");[...f.timers.values()][0]();
  assert.match(f.data.result.error,/Timed out/);assert.equal(f.state.running,false);
});


test("close request carries the final client observation before kernel teardown",()=>{
  const f=fixture();f.state.benchmark("close");
  assert.equal(f.data.request.operation,"close");
  assert.equal(f.data.request.result.closed,true);
  assert.equal(f.data.request.result.instrumentation_attached,false);
  assert.equal(f.state.plotView,null);
});


test("render completion before ack still waits and reports both browser-clock stages", async()=>{
  const f=fixture(1); f.state.benchmark("edits");
  for(let i=0;i<3;i++) {
    await f.plot.plot();
    assert.equal(f.frames.size,0);
    f.ack(); f.flush(); f.flush();
  }
  const row=f.data.result.operations.edit.samples[0];
  assert.equal(row.ack_elapsed_ms,15);
  assert.equal(row.render_start_ms,0);
  assert.equal(row.render_complete_ms,10);
  assert.equal(row.frame_wait_ms,32);
  assert.equal(row.roundtrip_ms,47);
});


test("same-view Panel comparison uses the full render-completion protocol", async()=>{
  const f=fixture(1); f.state.benchmark("baseline");
  for(let i=0;i<3;i++) {
    assert.equal(f.data.request.operation,"panel_edit");
    f.ack(); await f.plot.plot(); f.flush(); f.flush();
  }
  assert.equal(f.data.result.operations.panel_edit.samples.length,1);
  assert.equal(f.data.result.operations.panel_edit.samples[0].plot_calls,1);
});


test("full-rebuild comparison keeps the same ack/render/frame gate and phase payload", async()=>{
  const f=fixture(1); f.state.benchmark("rebuild");
  for(let i=0;i<3;i++) {
    assert.equal(f.data.request.operation,"rebuild_edit");
    f.data.python_stages_ms={renderer_ms:1,camera_ms:.5,publication_ms:1};
    f.ack(); await f.plot.plot(); f.flush(); f.flush();
  }
  const row=f.data.result.operations.rebuild_edit.samples[0];
  assert.equal(row.python_stages_ms.renderer_ms,1);
  assert.equal(row.python_stages_ms.camera_ms,.5);
  assert.equal(row.python_stages_ms.publication_ms,1);
  assert.equal(row.roundtrip_ms,47);
});


test("edge edits retain matched acknowledgement, plot and frame completion",async()=>{
  const f=fixture(1); f.state.benchmark("edge");
  assert.equal(f.data.request.operation,"edge_edit");
  for(let i=0;i<3;i++){f.ack(); await f.plot.plot(); f.flush(); f.flush();}
  const op=f.data.result.operations.edge_edit;
  assert.equal(op.samples.length,1); assert.equal(op.samples[0].plot_calls,1);
  assert.ok(op.samples[0].roundtrip_ms>op.samples[0].python_ms);
  f.state.dispose(); assert.equal(f.frames.size,0); assert.equal(f.timers.size,0);
});
