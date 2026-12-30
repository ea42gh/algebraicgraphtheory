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
const lifecycle = {retired:false, ready:false, busy:1, closing:false};
state.sliderCommits = lifecycle;
let disposed = false, closing = false, frame = null, observerPending = false, observer = null;
const bindings = new Map(), pending = new Set(), roots = new Set();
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
  const live = () => !disposed && binding.active && !binding.retired;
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
      if (disposed || binding.retired) return;
    }
    binding.active = true;
  } catch (error) {errors.push(error); retire(binding);}
  finally {
    binding.acquiring = false;
    if (disposed) retire(binding);
    if (binding.retired) release(binding, errors, attempted);
  }
};
const cancelFrame = errors => {
  const ticket = frame;
  if (ticket === null) return;
  ticket.retired = true;
  if (ticket.acquiring) return;
  try {
    cancelAnimationFrame(ticket.id);
    if (frame === ticket) frame = null;
  } catch (error) {errors.push(error);}
};
const reconcile = () => {
  if (!lifecycle.ready) return;
  lifecycle.busy += 1;
  try {
    const errors = [], attempted = new Set();
    cancelFrame(errors);
    if (disposed) {report(errors); return;}
    releaseRetired(errors, attempted);
    const alive = new Set(), seen = new Set(), liveRoots = new Set();
    const visit = current => {
      if (disposed || !current || seen.has(current)) return;
      seen.add(current);
      const root = rootOf(current);
      if (root) liveRoots.add(root);
      const id = current.model?.id;
      if (Object.hasOwn(data.targets,id)) {
        const api = root?.querySelector?.('.noUi-target')?.noUiSlider;
        if (api?.on && api?.off) {
          alive.add(id);
          const previous = bindings.get(id);
          if (previous?.api !== api || previous.retired) {
            if (previous) release(previous, errors, attempted);
            // Do not overlap namespaces while an older provider release is pending.
            if (!disposed && !bindings.has(id)) acquire(current, id, api, errors, attempted);
          }
        }
      }
      for (const child of children(current)) visit(child);
    };
    visit(view.parent?.parent);
    if (!disposed) {
      if ([...roots].some(root => !liveRoots.has(root))) {observer.disconnect();roots.clear();}
      for (const root of liveRoots) {
        if (!roots.has(root)) {roots.add(root);observerPending = true;observer.observe(root,{childList:true,subtree:true});}
      }
      for (const [id,binding] of bindings) if (!alive.has(id)) release(binding, errors, attempted);
    }
    report(errors);
  } finally {lifecycle.busy -= 1;}
};
const schedule = () => {
  if (disposed || frame !== null) return;
  // Own the ticket before requesting its handle; close can reenter a provider.
  const ticket = {id:null, retired:false, acquiring:true}, errors = [];
  frame = ticket; lifecycle.busy += 1;
  try {
    ticket.id = requestAnimationFrame(() => {
      if (frame !== ticket) return;
      frame = null;
      if (!ticket.retired && !disposed) reconcile();
    });
  } catch (error) {
    ticket.retired = true;
    if (frame === ticket) frame = null;
    errors.push(error);
  } finally {
    ticket.acquiring = false;
    if (frame === ticket && (ticket.retired || disposed)) cancelFrame(errors);
    lifecycle.busy -= 1;
  }
  report(errors);
};
state.dispose = () => {
  if (closing) return;
  disposed = lifecycle.retired = true; closing = lifecycle.closing = true;
  const errors = [], attempted = new Set();
  for (const binding of pending) retire(binding);
  try {
    if (observerPending) {
      try {observer.disconnect(); observerPending = false; roots.clear();}
      catch (error) {errors.push(error);}
    }
    cancelFrame(errors);
    releaseRetired(errors, attempted);
  } finally {closing = lifecycle.closing = false;}
  report(errors);
};
lifecycle.complete = () => disposed && !lifecycle.busy && !lifecycle.closing
  && pending.size === 0 && !observerPending && frame === null;
state.reconcile = reconcile;
try {
  observer = new MutationObserver(schedule);
  observerPending = true; lifecycle.ready = true;
  if (disposed) state.dispose(); else reconcile();
} catch (error) {
  if (!lifecycle.ready) disposed = lifecycle.retired = true;
  throw error;
} finally {lifecycle.busy -= 1;}
