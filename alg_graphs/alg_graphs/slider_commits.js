// Owned native noUiSlider events; never patch widget methods or global policy.
state.dispose?.();
const owner = view.parent?.parent;
if (!owner?.el || data.disposed) return;
let disposed = false, frame = null;
const bindings = new Map(), roots = new Set();
const namespace = `.alg_graphs_${view.model.id}`;
const children = current => {
  const values = typeof current.children === 'function' ? current.children() :
    (current.child_views ?? current._child_views ?? []);
  return typeof values.values === 'function' ? [...values.values()] :
    (Symbol.iterator in Object(values) ? [...values] : Object.values(values));
};
const rootOf = current => current.el?.shadowRoot ?? current.shadow_el ?? current.el;
const reconcile = () => {
  frame = null;
  if (disposed) return;
  const alive = new Set(), seen = new Set(), liveRoots = new Set();
  const visit = current => {
    if (!current || seen.has(current)) return;
    seen.add(current);
    const root = rootOf(current);
    if (root) liveRoots.add(root);
    const id = current.model?.id;
    if (Object.hasOwn(data.targets,id)) {
      const api = root?.querySelector?.('.noUi-target')?.noUiSlider;
      if (api?.on && api?.off) {
        alive.add(id);
        const previous = bindings.get(id);
        if (previous?.api !== api) {
          previous?.api.off(namespace);
          const binding = {api, revision:null};
          api.on(`start${namespace}`, () => {binding.revision = data.revision;});
          api.on(`change${namespace}`, (_formatted, handle, values) => {
            if (disposed || current.model.disabled) return;
            const integerSize = data.targets[id] === 'height' || data.targets[id] === 'width';
            // noUi's unformatted value can be 620.9999999999999 at pixel 621.
            const value = integerSize ? Math.round(values[handle]) : values[handle];
            if (!Number.isFinite(value)) return;
            data.sequence += 1;
            data.commit = {source:id, sequence:data.sequence,
              revision:binding.revision ?? data.revision, value};
          });
          api.on(`end${namespace}`, () => {binding.revision = null;});
          bindings.set(id,binding);
        }
      }
    }
    for (const child of children(current)) visit(child);
  };
  visit(owner);
  if ([...roots].some(root => !liveRoots.has(root))) {observer.disconnect();roots.clear();}
  for (const root of liveRoots) {
    if (!roots.has(root)) {roots.add(root);observer.observe(root,{childList:true,subtree:true});}
  }
  for (const [id,binding] of bindings) {
    if (!alive.has(id)) {binding.api.off(namespace);bindings.delete(id);}
  }
};
const schedule = () => {
  if (!disposed && frame === null) frame = requestAnimationFrame(reconcile);
};
const observer = new MutationObserver(schedule);
state.dispose = () => {
  if (disposed) return;
  disposed = true;observer.disconnect();
  if (frame !== null) cancelAnimationFrame(frame);
  frame = null;
  for (const {api} of bindings.values()) api.off(namespace);
  bindings.clear();roots.clear();
};
state.reconcile = reconcile;
reconcile();
