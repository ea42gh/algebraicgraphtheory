// Compile only this trusted package factory in a global Function environment.
// ReactiveHTML callbacks have per-view lexical contexts; native shared methods
// must not inherit those contexts. Cache the isolated binding once per lifetime.
function bindTabHeaders(lifetime, owner) {
  if (!lifetime) return;
  const bind = lifetime._alg_graphs_tab_binding ??= (new Function(
    `return (${createTabHeaderBinding.toString()})();`
  ))();
  bind(lifetime, owner);
  if (lifetime.data.closed[0]) delete lifetime._alg_graphs_tab_binding;
}

function createTabHeaderBinding() {
  // One pure queue per native view, independent of GUI ownership generations.
  function createNativeQueue(current) {
    const nativeEntry = current.update_children;
    const queue = {pending: 0, tail: Promise.resolve(), removed: false,
                   activeJob: null, temporary: null};
    const restore = saved => {
      for (const [name, {original, wrapper, own}] of saved) {
        if (current[name] !== wrapper) continue;
        if (own) current[name] = original; else delete current[name];
      }
    };
    queue.restoreTemporary = (force = false) => {
      if (!queue.temporary || (queue.pending && !force)) return;
      restore(queue.temporary); queue.temporary = null;
    };
    queue.wrap = original => {
      const invoke = (receiver, args) => {
        // Forwarding is available once per job. It stays consumed after native
        // entry returns a promise, including notifications emitted by decorators.
        if (queue.activeJob && original === nativeEntry) queue.activeJob.nativeEntered = true;
        return original.apply(receiver, args);
      };
      const wrapper = function(...args) {
        // Synchronous decorators can delegate through a retained adapter. Their
        // native call already belongs to the running job; do not enqueue twice.
        if (queue.removed || current.is_destroyed) return Promise.resolve();
        if (queue.activeJob && !queue.activeJob.nativeEntered && current.update_children !== wrapper) return invoke(this, args);
        if (!current._alg_graphs_tab_headers && !queue.temporary) {
          const saved = new Map(); queue.temporary = saved;
          const install = (name, make) => {
            const previous = current[name], own = Object.prototype.hasOwnProperty.call(current, name);
            const hook = make(previous); saved.set(name, {original: previous, wrapper: hook, own}); current[name] = hook;
          };
          install('update_children', queue.wrap);
          install('remove', remove => function(...values) {
            queue.removed = true; return remove.apply(this, values);
          });
        }
        queue.pending++;
        const update = queue.tail.then(() => {
          if (queue.removed || current.is_destroyed) return;
          const previous = queue.activeJob;
          queue.activeJob = {nativeEntered: false};
          try { return invoke(this, args); }
          finally { queue.activeJob = previous; }
        }).finally(() => {
          queue.pending--;
          current._alg_graphs_tab_headers?.restore();
          queue.restoreTemporary();
        });
        queue.tail = update.then(() => undefined, () => undefined);
        return update;
      };
      return wrapper;
    };
    return queue;
  }

  // Native record closures receive only their tab view, never a viewer/owner.
  function createTabHeaderRecord(current) {
    const legacy = !('_children_update' in current) && typeof current.update_children === 'function';
    const queue = legacy ? (current._alg_graphs_tab_queue ??= createNativeQueue(current)) : null;
    // Absorb a busy unowned bridge without making it the next restore target.
    queue?.restoreTemporary(true);
    const record = {owners: new Map(), methods: new Map(), disposed: false, queue};
    current._alg_graphs_tab_headers = record;
    record.restore = () => {
      if (!record.disposed || queue?.pending) return;
      for (const [name, {original, wrapper, own}] of record.methods) {
        if (current[name] !== wrapper) continue;
        if (own) current[name] = original; else delete current[name];
      }
      if (current._alg_graphs_tab_headers === record) delete current._alg_graphs_tab_headers;
      queue?.restoreTemporary();
    };
    const wrap = (name, make) => {
      const original = current[name], own = Object.prototype.hasOwnProperty.call(current, name);
      const wrapper = make(original);
      record.methods.set(name, {original, wrapper, own}); current[name] = wrapper;
    };
    const signature = () => [current.model.disabled, ...current.model.tabs.flatMap(tab =>
      [tab.title, tab.disabled, tab.closable, tab.tooltip])];
    const container = () => current.headers_wrapper_el ?? current.header_el;
    let previous = signature(), header = container(), elements = current.header_els;
    wrap('_update_headers', original => function(...args) {
      if (record.disposed) return original.apply(this, args);
      const next = signature();
      // Child/TabPanel replacements leave these native handlers valid: they
      // capture the same index and header metadata, not the child model.
      if (header && header === container() && elements === current.header_els &&
          elements?.length === current.model.tabs.length &&
          elements.every(el => el.parentNode === header) &&
          next.length === previous.length && next.every((value, i) => value === previous[i])) return;
      const result = original.apply(this, args);
      previous = signature(); header = container(); elements = current.header_els;
      return result;
    });
    // Current Panel provides this queue. Backport only its missing capability;
    // build_views is not reentrant on the legacy endpoint.
    if (queue) wrap('update_children', queue.wrap);
    wrap('remove', original => function(...args) {
      if (queue) queue.removed = true;
      for (const release of [...record.owners.values()]) release();
      return original.apply(this, args);
    });
    return record;
  }

  function acquireTabHeaderBinding(current, lifetime, bindings) {
    const record = current._alg_graphs_tab_headers ?? createTabHeaderRecord(current);
    record.disposed = false;
    const release = () => {
      bindings.delete(current); record.owners.delete(lifetime.id);
      if (record.owners.size) return;
      record.disposed = true;
      record.restore();
    };
    bindings.set(current, release); record.owners.set(lifetime.id, release);
  }

  // Per-root lifetime survives temporary view removal by dynamic containing tabs.
  function bindTabHeaders(lifetime, owner) {
    if (!lifetime) return;
    if (lifetime.data.closed[0]) {
      for (const release of [...(lifetime._alg_graphs_tabs?.values() ?? [])]) release();
      delete lifetime._alg_graphs_tabs;
      return;
    }
    if (!owner) return;
    const bindings = lifetime._alg_graphs_tabs ??= new Map();
    const children = current => {
      const values = typeof current.children === 'function' ? current.children() :
        (current.child_views ?? current._child_views ?? []);
      return typeof values.values === 'function' ? [...values.values()] :
        (Symbol.iterator in Object(values) ? [...values] : Object.values(values));
    };
    const candidates = new Set();
    const visit = current => {
      if (!current || candidates.has(current)) return;
      candidates.add(current); children(current).forEach(visit);
    };
    visit(owner);
    for (let parent = owner.parent ?? owner._parent; parent; parent = parent.parent ?? parent._parent)
      candidates.add(parent);
    for (const current of candidates) {
      if (!current.model?.tabs || typeof current._update_headers !== 'function' || bindings.has(current)) continue;
      acquireTabHeaderBinding(current, lifetime, bindings);
    }
  }
  return bindTabHeaders;
}
