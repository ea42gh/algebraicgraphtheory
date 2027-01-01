// Opt-in benchmark probe. Clock durations never cross browser/server epochs.
if (!state.benchmark) {
  const find = (candidate, seen = new Set()) => {
    if (!candidate || seen.has(candidate)) return null;
    seen.add(candidate);
    if (candidate.model === data.target) return candidate;
    const children = typeof candidate.children === "function" ? candidate.children() :
      (candidate._child_views ?? candidate.child_views ?? []);
    for (const child of typeof children.values === "function" ? children.values() : Object.values(children)) {
      const match = find(child, seen); if (match) return match;
    }
    return null;
  };
  state.plotView = find(view.parent);
  if (!state.plotView && typeof Bokeh.index.find === "function") state.plotView = [...Bokeh.index.find(data.target)][0];
  if (!state.plotView || typeof state.plotView.plot !== "function") {
    report.textContent = "Waiting for the Plotly view; retry after layout.";
    return;
  }
  state.token = 0;
  state.results = {};
  state.frame = null;
  state.reportFrame = null;
  state.timeout = null;
  state.heap = () => performance.memory?.usedJSHeapSize ?? null;
  const canvas = document.createElement("canvas");
  const gl = canvas.getContext("webgl");
  const debug = gl?.getExtension("WEBGL_debug_renderer_info");
  state.metadata = {user_agent: navigator.userAgent, hardware_concurrency: navigator.hardwareConcurrency,
    device_memory_gib: navigator.deviceMemory ?? null, pixel_ratio: devicePixelRatio,
    viewport: [innerWidth, innerHeight], visibility: document.visibilityState, plotly: window.Plotly?.version ?? null,
    webgl_renderer: debug ? gl.getParameter(debug.UNMASKED_RENDERER_WEBGL) : null};
  gl?.getExtension("WEBGL_lose_context")?.loseContext();
  state.publish = () => {
    const result = {schema_version: 1, metadata: state.metadata, operations: state.results,
      server_environment: data.server_environment, workload: data.workload,
      observed_at_ms: performance.now(), heap_used_bytes: state.heap(), closed: !!state.closed, instrumentation_attached: !!state.plotView};
    report.textContent = JSON.stringify(result, null, 2);
    data.result = result;
  };
  state.percentile = (values, q) => {
    const sorted = [...values].sort((a,b) => a-b), index = (sorted.length - 1) * q;
    return sorted[Math.floor(index)] + (sorted[Math.ceil(index)] - sorted[Math.floor(index)]) * (index % 1);
  };
  state.fail = message => {
    if (state.frame !== null) cancelAnimationFrame(state.frame);
    clearTimeout(state.timeout); state.active = null; state.running = false;
    report.textContent = message;
    data.result = {error: message, metadata: state.metadata};
  };
  state.send = () => {
    state.active = {token: ++state.token, sent: performance.now(), pending: 0, calls: 0, acked: false};
    data.request = {token: state.token, operation: state.operation};
    state.timeout = setTimeout(() => state.fail("Timed out waiting for a matching kernel response and Plotly completion"), 15000);
  };
  state.finish = () => {
    const sample = state.active;
    if (!sample || !sample.acked || sample.pending || (state.operation !== "echo" && !sample.calls)) return;
    if (state.frame !== null) cancelAnimationFrame(state.frame);
    const complete = () => {
        state.frame = null;
        if (state.active !== sample || sample.pending) return;
        clearTimeout(state.timeout);
        const row = {roundtrip_ms: performance.now() - sample.sent, python_ms: sample.python_ms,
          python_stages_ms: sample.pythonStages,
          plot_window_ms: sample.calls ? sample.last - sample.first : 0, plot_calls: sample.calls,
          ack_elapsed_ms: sample.ackTime - sample.sent,
          render_start_ms: sample.calls ? sample.first - sample.sent : null,
          render_complete_ms: sample.calls ? sample.last - sample.sent : null,
          frame_wait_ms: sample.calls ? performance.now() - Math.max(sample.last, sample.ackTime) : 0,
          frame_gap_ms: sample.frameGap ?? null};
        // Two warmups per operation are excluded from reported percentiles.
        if (state.iteration >= 2) state.rows.push(row);
        state.iteration++;
        state.active = null;
        if (state.iteration < data.samples + 2) { state.send(); return; }
        state.running = false;
        state.results[state.operation] = {samples: state.rows,
          p50_roundtrip_ms: state.percentile(state.rows.map(r => r.roundtrip_ms), .5),
          p95_roundtrip_ms: state.percentile(state.rows.map(r => r.roundtrip_ms), .95),
          p50_plot_ms: state.percentile(state.rows.map(r => r.plot_window_ms), .5),
          p95_plot_ms: state.percentile(state.rows.map(r => r.plot_window_ms), .95),
          p50_python_ms: state.percentile(state.rows.map(r => r.python_ms), .5),
          p95_frame_gap_ms: state.operation !== "echo" ? state.percentile(state.rows.map(r => r.frame_gap_ms), .95) : null,
          heap_before_bytes: state.heapBefore, heap_after_bytes: state.heap()};
        state.publish();
    };
    if (state.operation === "echo") complete();
    else state.frame = requestAnimationFrame(firstFrame => {
      state.frame = requestAnimationFrame(secondFrame => {sample.frameGap = secondFrame - firstFrame; complete();});
    });
  };
  state.originalPlot = state.plotView.plot;
  state.instrumentedPlot = async function(...args) {
    const sample = state.running && state.operation !== "echo" ? state.active : null;
    if (sample) {sample.first ??= performance.now(); sample.pending++; sample.calls++;}
    try {return await state.originalPlot.apply(this, args);}
    catch (error) {state.fail(String(error)); throw error;}
    finally {
      if (sample && state.active === sample) {sample.last = performance.now(); sample.pending--; state.finish();}
    }
  };
  state.originalRemove = state.plotView.remove;
  state.dispose = () => {
    if (state.frame !== null) cancelAnimationFrame(state.frame);
    if (state.reportFrame !== null) cancelAnimationFrame(state.reportFrame);
    clearTimeout(state.timeout); state.active = null; state.running = false;
    if (state.plotView?.plot === state.instrumentedPlot) state.plotView.plot = state.originalPlot;
    if (state.plotView?.remove === state.instrumentedRemove) state.plotView.remove = state.originalRemove;
    state.plotView = null; state.originalPlot = null; state.originalRemove = null;
    state.instrumentedPlot = null; state.instrumentedRemove = null;
  };
  state.instrumentedRemove = function(...args) {
    const original = state.originalRemove;
    state.dispose();
    return original.apply(this, args);
  };
  state.plotView.plot = state.instrumentedPlot;
  state.plotView.remove = state.instrumentedRemove;
  state.benchmark = action => {
    if (action === "remove") {state.dispose(); return;}
    if (action === "disposed") {
      if (!data.disposed) return;
      state.closed = true; state.dispose();
      edits.disabled = true; edge.disabled = true; rebuild.disabled = true; baseline.disabled = true; echo.disabled = true; close.disabled = true;
      state.publish();
      // A server-driven script runs inside Bokeh's inbound patch guard. Defer
      // the outbound result until that guard unwinds, preserving closure in JSON.
      state.reportFrame = requestAnimationFrame(() => {state.reportFrame = null; state.publish();});
      return;
    }
    if (action === "ack") {
      if (state.active?.token !== data.ack) return;
      state.active.pythonStages = {...(data.python_stages_ms ?? {})};
      state.active.acked = true; state.active.ackTime = performance.now(); state.active.python_ms = data.python_ms; state.finish(); return;
    }
    if (state.running || state.closed || action === "after_layout") return;
    if (action === "close") {
      // Carry the terminal client observation in the request that closes Python.
      // Post-close derived property changes may not echo through notebook patches.
      state.closed = true; state.dispose(); state.publish();
      data.request = {token: ++state.token, operation: "close", result: data.result}; return;
    }
    if (state.plotView?._reacting || !state.plotView?._plotInitialized) {
      report.textContent = "Plot is still initializing; retry."; return;
    }
    if (document.visibilityState === "hidden") {
      report.textContent = "Keep the benchmark tab visible before measuring."; return;
    }
    state.operation = action === "edits" ? "edit" : action === "edge" ? "edge_edit" : action === "rebuild" ? "rebuild_edit" : action === "baseline" ? "panel_edit" : "echo";
    state.rows = []; state.iteration = 0; state.running = true; state.heapBefore = state.heap();
    report.textContent = `Measuring ${data.samples} ${state.operation} samples after two warmupsâ€¦`;
    state.send();
  };
  report.textContent = "Ready. Keep this notebook visible while measuring.";
}
