// Owned native noUiSlider events; never patch widget methods or global policy.
const owner = view.parent?.parent;
if (!owner?.el || data.disposed) {state.dispose?.(); return;}
const previous = state.sliderCommits;
if (previous) {
  if (!previous.retired) {if (previous.ready) state.reconcile(); return;}
  // Reentrant layout during terminal release cannot resurrect the view.
  if (previous.busy || previous.closing) return;
  state.dispose();
  if (!previous.complete()) return;
}
const generation = (state.sliderCommitGeneration ?? 0) + 1;
state.sliderCommitGeneration = generation;
// One per-view source of truth for retirement and terminal release phases.
const lifecycle = {retired:false, ready:false, busy:1, closing:false};
state.sliderCommits = lifecycle;
let frame = null, observerPending = false, observer = null;
const bindings = new Map(), pending = new Set(), roots = new Set();
const pendingRoots = new Set(), observingRoots = new Set();
let disconnecting = false, resetPending = false, reconcileSerial = 0;
const namespace = `.alg_graphs_${view.model.id}_${generation}`;
const report = errors => {
  if (errors.length === 1) throw errors[0];
  if (errors.length) throw new AggregateError(errors, 'Native slider ownership failed');
};
const retire = binding => {binding.active = false; binding.retired = true;};
const release = (binding, errors, attempted) => {
  retire(binding);
  if (binding.acquiring || binding.releasing || attempted.has(binding)) return;
  attempted.add(binding);
  binding.releasing = true;
  try {
    binding.api.off(namespace);
    pending.delete(binding);
    if (bindings.get(binding.id) === binding) bindings.delete(binding.id);
  } catch (error) {errors.push(error);}
  finally {binding.releasing = false;}
};
const releaseRetired = (errors, attempted) => {
  for (const binding of pending) if (binding.retired) release(binding, errors, attempted);
};
const children = current => {
  const values = typeof current.children === 'function' ? current.children() :
    (current.child_views ?? current._child_views ?? []);
  return typeof values.values === 'function' ? [...values.values()] :
    (Symbol.iterator in Object(values) ? [...values] : Object.values(values));
};
const rootOf = current => current.el?.shadowRoot ?? current.shadow_el ?? current.el;
const acquire = (current, id, api, errors, attempted) => {
  // Own the namespace before any registration can take effect. Reentrant close
  // retires immediately, but physical release waits for the provider to return.
  const binding = {id, api, revision:null, active:false, retired:false, acquiring:true, releasing:false};
  bindings.set(id, binding); pending.add(binding);
  const live = () => !lifecycle.retired && binding.active && !binding.retired;
  const callbacks = {
    start: () => {if (live()) binding.revision = data.revision;},
    change: (_formatted, handle, values) => {
      if (!live() || current.model.disabled) return;
      const integerSize = data.targets[id] === 'height' || data.targets[id] === 'width';
      // noUi's unformatted value can be 620.9999999999999 at pixel 621.
      const value = integerSize ? Math.round(values[handle]) : values[handle];
      if (!Number.isFinite(value)) return;
      data.sequence += 1;
      data.commit = {source:id, sequence:data.sequence,
        revision:binding.revision ?? data.revision, value};
    },
    end: () => {if (live()) binding.revision = null;}
  };
  try {
    for (const [event, callback] of Object.entries(callbacks)) {
      api.on(`${event}${namespace}`, callback);
      if (lifecycle.retired || binding.retired) return;
    }
    binding.active = true;
  } catch (error) {errors.push(error); retire(binding);}
  finally {
    binding.acquiring = false;
    if (lifecycle.retired) retire(binding);
    if (binding.retired) release(binding, errors, attempted);
  }
};
const cancelFrame = errors => {
  const ticket = frame;
  if (ticket === null) return;
  ticket.retired = true;
  if (ticket.acquiring || ticket.cancelling) return;
  ticket.cancelling = true;
  try {
    cancelAnimationFrame(ticket.id);
    if (frame === ticket) frame = null;
  } catch (error) {errors.push(error);}
  finally {ticket.cancelling = false;}
};
const releaseObserver = errors => {
  resetPending = true;
  for (const root of roots) pendingRoots.add(root);
  roots.clear();
  if (observingRoots.size || disconnecting) return;
  if (!observerPending) {resetPending = false; pendingRoots.clear(); return;}
  disconnecting = true;
  try {
    observer.disconnect();
    observerPending = resetPending = false;
    pendingRoots.clear();
  } catch (error) {errors.push(error);}
  finally {disconnecting = false;}
};
const observeRoot = (root, serial, errors) => {
  if (lifecycle.retired || resetPending || roots.has(root) || observingRoots.has(root)) return;
  pendingRoots.add(root); observingRoots.add(root); observerPending = true;
  let succeeded = false;
  try {observer.observe(root,{childList:true,subtree:true}); succeeded = true;}
  catch (error) {errors.push(error);}
  finally {
    observingRoots.delete(root);
    if (succeeded && !lifecycle.retired && !resetPending && serial === reconcileSerial) {
      roots.add(root); pendingRoots.delete(root);
    }
    // A provider can return an observation after a reentrant close/reset.
    if (!observingRoots.size && (lifecycle.retired || resetPending)) releaseObserver(errors);
  }
};
const reconcile = () => {
  if (!lifecycle.ready) return;
  const errors = [], attempted = new Set(), serial = ++reconcileSerial;
  lifecycle.busy += 1;
  try {
    cancelFrame(errors);
    if (lifecycle.retired) {report(errors); return;}
    const wanted = new Map(), seen = new Set(), liveRoots = new Set();
    let complete = true;
    const visit = current => {
      if (lifecycle.retired || serial !== reconcileSerial || !current || seen.has(current)) return;
      seen.add(current);
      try {
        const root = rootOf(current);
        if (root) liveRoots.add(root);
        const id = current.model?.id;
        if (Object.hasOwn(data.targets,id)) {
          const api = root?.querySelector?.('.noUi-target')?.noUiSlider;
          if (api?.on && api?.off) wanted.set(id,{current,api});
        }
      } catch (error) {complete = false; errors.push(error);}
      try {for (const child of children(current)) visit(child);}
      catch (error) {complete = false; errors.push(error);}
    };
    visit(view.parent?.parent);
    if (lifecycle.retired || serial !== reconcileSerial) {report(errors); return;}
    // Logical removal precedes every provider effect, including observer reset.
    for (const [id,binding] of bindings) {
      const target = wanted.get(id);
      if ((target && target.api !== binding.api) || (complete && !target)) retire(binding);
    }
    releaseRetired(errors, attempted);
    if (!lifecycle.retired && serial === reconcileSerial) {
      for (const [id,{current,api}] of wanted) {
        const previous = bindings.get(id);
        if (previous?.api !== api || previous.retired) {
          if (previous) release(previous, errors, attempted);
          if (!lifecycle.retired && !bindings.has(id)) acquire(current, id, api, errors, attempted);
        }
        if (lifecycle.retired || serial !== reconcileSerial) break;
      }
    }
    if (!lifecycle.retired && serial === reconcileSerial) {
      const knownRoots = new Set([...roots,...pendingRoots]);
      if (resetPending || (complete && [...knownRoots].some(root => !liveRoots.has(root)))) releaseObserver(errors);
      if (!lifecycle.retired && serial === reconcileSerial && !resetPending) {
        for (const root of liveRoots) {
          observeRoot(root, serial, errors);
          if (lifecycle.retired || serial !== reconcileSerial) break;
        }
      }
    }
    report(errors);
  } finally {
    lifecycle.busy -= 1;
    // A newer inventory superseded this pass; reconcile once after late effects.
    if (!lifecycle.retired && serial !== reconcileSerial && !errors.length) schedule();
  }
};
const schedule = () => {
  if (lifecycle.retired || frame !== null) return;
  // Native scheduler contract: return the handle, or throw without queuing work.
  // An effect-then-throw wrapper has no cancellable handle; only logical safety
  // is guaranteed for its late callback, not physical completion.
  // Own the ticket before requesting its handle; close can reenter a provider.
  const ticket = {id:null, retired:false, acquiring:true, cancelling:false}, errors = [];
  frame = ticket; lifecycle.busy += 1;
  try {
    ticket.id = requestAnimationFrame(() => {
      if (frame !== ticket) return;
      frame = null;
      if (!ticket.retired && !lifecycle.retired) reconcile();
    });
  } catch (error) {
    ticket.retired = true;
    if (frame === ticket) frame = null;
    errors.push(error);
  } finally {
    ticket.acquiring = false;
    if (frame === ticket && (ticket.retired || lifecycle.retired)) cancelFrame(errors);
    lifecycle.busy -= 1;
  }
  report(errors);
};
state.dispose = () => {
  if (lifecycle.closing) return;
  lifecycle.retired = true; lifecycle.closing = true;
  const errors = [], attempted = new Set();
  for (const binding of pending) retire(binding);
  try {
    releaseObserver(errors);
    cancelFrame(errors);
    releaseRetired(errors, attempted);
  } finally {lifecycle.closing = false;}
  report(errors);
};
// Completion covers owned resources under the native scheduler contract above.
lifecycle.complete = () => lifecycle.retired && !lifecycle.busy && !lifecycle.closing
  && pending.size === 0 && !observerPending && observingRoots.size === 0 && !disconnecting && !resetPending
  && pendingRoots.size === 0 && frame === null;
state.reconcile = reconcile;
try {
  observer = new MutationObserver(schedule);
  observerPending = true; lifecycle.ready = true;
  if (lifecycle.retired) state.dispose(); else reconcile();
} catch (error) {
  if (!lifecycle.ready) lifecycle.retired = true;
  throw error;
} finally {lifecycle.busy -= 1;}
