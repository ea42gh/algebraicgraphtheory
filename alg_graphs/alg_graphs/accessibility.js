// Own one observer/frame and delegated listeners per mounted viewer.
const owner = view.parent;
if (!owner?.el || data.disposed) { state.dispose?.(); return; }
// after_layout can run again during a press. Reuse the live owner instead of
// restoring/reparenting its headers and discarding the in-flight gesture.
if (state.accessibilityOwner === owner && state.accessibilityActive) {
  state.reconcile(); return;
}
state.dispose?.();
state.accessibilityOwner = owner;
state.accessibilityActive = true;
let disposed = false;
let frame = null;
const roots = new Set();
const listeners = new Map();
const modelSignals = new Map();
const observeSignal = (model, signal) => {
  if (!signal) return;
  const signals = modelSignals.get(model) ?? new Set();
  if (!signals.has(signal)) {
    signal.connect(schedule); signals.add(signal); modelSignals.set(model, signals);
  }
};
const tabOrders = new Map();
const tabGestures = new Map();
const endTabGesture = root => {
  const gesture = tabGestures.get(root);
  if (!gesture) return;
  gesture.document.removeEventListener('pointerup', gesture.end, true);
  gesture.document.removeEventListener('pointercancel', gesture.end, true);
  gesture.document.defaultView?.removeEventListener('blur', gesture.cancel, true);
  tabGestures.delete(root);
};
const beginTabGesture = (root, event) => {
  if (!root._gvTabs || !event.target.closest?.('[role="tab"], .bk-tab') ||
      (event.button ?? 0) !== 0 || event.isPrimary === false) return;
  const existing = tabGestures.get(root);
  if (existing) { existing.ids.add(event.pointerId); return; }
  const doc = root.ownerDocument ?? document;
  const gesture = {document: doc, ids: new Set([event.pointerId])};
  gesture.cancel = () => {endTabGesture(root); schedule();};
  gesture.end = event => {
    if (!gesture.ids.delete(event.pointerId) || gesture.ids.size) return;
    gesture.cancel();
  };
  tabGestures.set(root, gesture);
  // Follow release outside the component without capturing/retargeting input.
  // These listeners exist only for the active gesture and are removed on close.
  doc.addEventListener('pointerup', gesture.end, true);
  doc.addEventListener('pointercancel', gesture.end, true);
  doc.defaultView?.addEventListener('blur', gesture.cancel, true);
};
const moveTabHeader = (root, header, before) => {
  const focused = root.activeElement;
  const preserve = focused && header.contains?.(focused);
  root.insertBefore(header, before);
  // Reparenting detaches focus in browsers without state-preserving DOM moves.
  if (preserve && root.activeElement !== focused) focused.focus({preventScroll: true});
};
const restoreTabOrder = root => {
  const saved = tabOrders.get(root);
  if (!saved) return;
  const {header, parent, next, firstPanel} = saved;
  // Restore only the exact arrangement we installed, preserving later caller edits.
  if (header.parentNode === parent && header.nextSibling === firstPanel)
    moveTabHeader(parent, header, next?.parentNode === parent ? next : null);
  tabOrders.delete(root);
};
const normalizeTabOrder = (root, current, headers) => {
  // Even moving the same header subtree cancels a native WebKit click. Wait
  // until release, then use the existing frame to normalize after activation.
  if (tabGestures.has(root)) return;
  const top = node => {
    while (node?.parentNode && node.parentNode !== root) node = node.parentNode;
    return node?.parentNode === root ? node : null;
  };
  const header = top(headers);
  const panels = new Set(children(current).map(child => top(child.el)).filter(Boolean));
  const siblings = [...(root.children ?? [])];
  const firstPanel = siblings.find(node => panels.has(node) && node !== header);
  if (!header || !firstPanel) return;
  const saved = tabOrders.get(root);
  if (saved && saved.header !== header) restoreTabOrder(root);
  if (siblings.indexOf(header) > siblings.indexOf(firstPanel)) {
    if (!tabOrders.has(root)) tabOrders.set(root, {header, parent: root, next: header.nextSibling});
    moveTabHeader(root, header, firstPanel);
    tabOrders.get(root).firstPanel = firstPanel;
  } else if (tabOrders.has(root) && header.nextSibling === firstPanel) {
    tabOrders.get(root).firstPanel = firstPanel;
  }
};
const supplementalColors = new Map();
const restoreColor = input => {
  const previous = supplementalColors.get(input);
  for (const [name, value] of Object.entries(previous)) {
    if (value === null) input.removeAttribute(name); else input.setAttribute(name, value);
  }
  supplementalColors.delete(input);
};
const inputSemantics = new Map();
const setSemantic = (input, name, value) => {
  let attributes = inputSemantics.get(input);
  if (!attributes) { attributes = new Map(); inputSemantics.set(input, attributes); }
  const current = input.getAttribute(name);
  let saved = attributes.get(name);
  if (!saved) { saved = {original: current}; attributes.set(name, saved); }
  // Live viewer semantics remain authoritative while owned. Preserve a later
  // caller write (including removal) as the value to restore on release.
  else if (current !== saved.applied) saved.original = current;
  input.setAttribute(name, value); saved.applied = String(value);
};
const restoreSemantic = (input, name) => {
  const attributes = inputSemantics.get(input), saved = attributes?.get(name);
  if (!saved) return;
  if (input.getAttribute(name) === saved.applied) {
    if (saved.original === null) input.removeAttribute(name);
    else input.setAttribute(name, saved.original);
  }
  attributes.delete(name);
  if (!attributes.size) inputSemantics.delete(input);
};
const restoreInput = input => {
  for (const name of [...(inputSemantics.get(input)?.keys() ?? [])]) restoreSemantic(input, name);
};
const style = `
button:focus-visible, input:focus-visible, select:focus-visible,
textarea:focus-visible, [tabindex]:focus-visible {
  outline: 3px solid #005fcc !important; outline-offset: 2px !important;
}
`;
const children = current => {
  const values = typeof current.children === "function" ? current.children() :
    (current.child_views ?? current._child_views ?? []);
  return typeof values.values === "function" ? [...values.values()] :
    (Symbol.iterator in Object(values) ? [...values] : Object.values(values));
};
const views = () => {
  const result = [];
  const seen = new Set();
  const visit = current => {
    if (!current || seen.has(current)) return;
    seen.add(current); result.push(current);
    for (const child of children(current)) visit(child);
  };
  visit(owner);
  return result;
};
const rootOf = current => current.el?.shadowRoot ??
  (typeof current.shadow_el?.querySelector === "function" ? current.shadow_el : current.el);
const buttonRenders = new Map();
const restoreButtonRender = current => {
  const saved = buttonRenders.get(current);
  if (current.render === saved.wrapper) {
    if (saved.own) current.render = saved.original;
    else delete current.render;
  }
  buttonRenders.delete(current);
};
const ownButtonRender = current => {
  if (buttonRenders.has(current) || typeof current.render !== 'function') return;
  const original = current.render;
  const wrapper = function(...args) {
    const root = rootOf(this), button = root?.querySelector('button');
    const focused = button && (root.activeElement === button || document.activeElement === button);
    const result = original.apply(this, args);
    if (!disposed) observe(rootOf(this));
    const replacement = rootOf(this)?.querySelector('button');
    let active = document.activeElement;
    while (active?.shadowRoot?.activeElement) active = active.shadowRoot.activeElement;
    // Native Bokeh recreates Button DOM on label/type updates. Restore only
    // this same action when its old focus fell to the document, never a caller's.
    if (!disposed && focused && replacement?.isConnected && !replacement.disabled &&
        (!active || active === document.body)) replacement.focus({preventScroll: true});
    return result;
  };
  buttonRenders.set(current, {original, wrapper, own: Object.prototype.hasOwnProperty.call(current, 'render')});
  current.render = wrapper;
};
const focusable = "input:not([type=hidden]), select, textarea, [role=slider]";
const observe = root => {
  if (!root) return;
  if (!roots.has(root)) {
    roots.add(root);
    observer.observe(root, {childList: true, subtree: true});
  }
  if (listeners.has(root)) {
    const {sheet} = listeners.get(root);
    if (sheet.parentNode !== root) root.appendChild(sheet);
    return;
  }
  const sheet = document.createElement("style");
  sheet.dataset.gvAccessibility = "";
  sheet.textContent = style;
  root.appendChild(sheet);
  const keydown = event => {
    const tab = event.target.closest?.('[role="tab"]');
    if (tab && root._gvTabs) {
      const {tabs, model} = root._gvTabs;
      const index = tabs.indexOf(tab);
      if (index < 0) return;
      const enabled = tabs.map((_, i) => i).filter(i => model.tabs[i] && !model.tabs[i].disabled);
      const vertical = model.tabs_location === 'left' || model.tabs_location === 'right';
      const forward = vertical ? 'ArrowDown' : 'ArrowRight';
      const backward = vertical ? 'ArrowUp' : 'ArrowLeft';
      let next;
      if (event.key === forward || event.key === backward) {
        const step = event.key === forward ? 1 : -1;
        for (let offset = 1; offset <= tabs.length; offset++) {
          const candidate = (index + step * offset + tabs.length) % tabs.length;
          if (enabled.includes(candidate)) { next = candidate; break; }
        }
      } else if (event.key === "Home") next = enabled[0];
      else if (event.key === "End") next = enabled.at(-1);
      else return;
      event.preventDefault();
      if (next === undefined) return;
      model.active = next;
      tabs.forEach((item, i) => { item.tabIndex = i === next ? 0 : -1;
        item.setAttribute("aria-selected", String(i === next)); });
      tabs[next].focus();
    }
    const download = event.target.closest?.('button[data-gv-download]');
    if (download && (event.key === "Enter" || event.key === " ")) {
      event.preventDefault(); download.querySelector('a')?.click();
      return;
    }
    const button = event.target.closest?.('.modebar-btn[role="button"]');
    if (button && (event.key === "Enter" || event.key === " ")) {
      event.preventDefault(); button.click();
    }
  };
  const click = event => { if (event.target.closest?.('[role="tab"]')) schedule(); };
  const pointerdown = event => beginTabGesture(root, event);
  root.addEventListener("pointerdown", pointerdown, true);
  root.addEventListener("keydown", keydown);
  root.addEventListener("click", click);
  listeners.set(root, {sheet, keydown, click, pointerdown});
};
const reconcile = () => {
  if (frame !== null) cancelAnimationFrame(frame);
  frame = null;
  if (disposed) return;
  const all = views();
  const liveModels = new Set(all.map(current => current.model));
  // TabPanels have no separate view but own the live disabled signals.
  for (const current of all)
    if (Array.isArray(current.model?.tabs))
      for (const panel of current.model.tabs) liveModels.add(panel);
  for (const current of buttonRenders.keys()) {
    if (!all.includes(current) || !data.focus_buttons?.includes(current.model?.id)) restoreButtonRender(current);
  }
  for (const current of all) {
    if (data.focus_buttons?.includes(current.model?.id)) ownButtonRender(current);
  }
  for (const [model, signals] of modelSignals) {
    if (!liveModels.has(model)) {
      for (const signal of signals) signal.disconnect(schedule);
      modelSignals.delete(model);
    }
  }
  const pairedColors = new Set();
  const liveSemanticNodes = new Set();
  const alive = new Set(all.map(rootOf).filter(root => typeof root?.querySelector === 'function'));
  if ([...roots].some(root => !alive.has(root))) {
    observer.disconnect(); roots.clear();
    for (const [root, {sheet, keydown, click, pointerdown}] of listeners) {
      if (alive.has(root)) continue;
      endTabGesture(root);
      restoreTabOrder(root);
      root.removeEventListener('pointerdown', pointerdown, true);
      root.removeEventListener('keydown', keydown);
      root.removeEventListener('click', click);
      sheet.remove(); delete root._gvTabs; listeners.delete(root);
    }
  }
  let error = null;
  for (const current of all) {
    const root = rootOf(current);
    if (typeof root?.querySelector !== "function") continue;
    observe(root);
    const message = root.querySelector('[data-gv-error]');
    if (message) error = {text: message.textContent, field: message.dataset.gvField};
  }
  for (const current of all) {
    const root = rootOf(current);
    if (typeof root?.querySelector !== "function") continue;
    if (typeof current.model?.title === "string")
      observeSignal(current.model, current.model.properties?.title?.change);
    const label = data.labels[current.model?.id] ?? current.model?.title ?? "";
    const inputs = [...root.querySelectorAll(focusable)];
    const literalState = data.validation?.[current.model?.id] ?? '';
    const literalInvalid = Boolean(literalState);
    const literalMessage = literalState === 'wrong_type' ?
      `${label}: enter a literal of the required type.` :
      `${label}: enter a valid literal. Text values need quotes, for example 'red'.`;
    inputs.forEach((input, i) => {
      liveSemanticNodes.add(input);
      if (label) setSemantic(input, 'aria-label', label);
      else restoreSemantic(input, 'aria-label');
      // The paired text entry provides the full keyboard/AT color-editing route.
      // Keep native picking available to pointers without a duplicate inaccessible stop.
      const entry = data.color_entries?.[current.model?.id];
      if (entry && all.some(child => child.model?.id === entry) && input.getAttribute('type') === 'color') {
        if (!supplementalColors.has(input)) supplementalColors.set(input, {
          tabindex: input.getAttribute('tabindex'), 'aria-hidden': input.getAttribute('aria-hidden')});
        pairedColors.add(input);
        input.tabIndex = -1;
        input.setAttribute('aria-hidden', 'true');
      }
      if (input.getAttribute('role') === 'slider' && typeof current.model.disabled === 'boolean') {
        input.setAttribute('aria-disabled', String(current.model.disabled));
        input.tabIndex = current.model.disabled ? -1 : 0;
      }
      if (!input.id) input.id = `gv-${current.model.id}-input-${i}`;
      const visibleLabel = root.querySelector('label');
      if (visibleLabel && inputs.length === 1) visibleLabel.htmlFor = input.id;
      const invalid = error && error.field && (data.fields?.[error.field] ?? []).includes(current.model?.id);
      if (invalid || literalInvalid) {
        setSemantic(input, "aria-invalid", "true");
        setSemantic(input, "aria-description", invalid ? error.text : literalMessage);
      } else {
        restoreSemantic(input, "aria-invalid");
        restoreSemantic(input, "aria-description");
      }
    });
    if (current.model?.properties?._transfers) {
      for (const button of root.querySelectorAll('button')) {
        if (button.querySelector('a')) button.setAttribute('data-gv-download', '');
      }
    }
    for (const [selector, action] of [['.bk-spin-btn-up', 'Increase'], ['.bk-spin-btn-down', 'Decrease']]) {
      for (const button of root.querySelectorAll(selector)) {
        liveSemanticNodes.add(button);
        if (label) setSemantic(button, 'aria-label', `${action} ${label}`);
        else restoreSemantic(button, 'aria-label');
      }
    }
    // The owned native adapter skips unchanged metadata, preserving gestures.
    // Refresh changed disabled metadata so native pointer CSS matches keyboard state.
    const focusedHeader = current.header_els?.indexOf(root.activeElement) ?? -1;
    if (current.model?.tabs && typeof current._update_headers === 'function') current._update_headers();
    const headers = root.querySelector('.bk-headers-wrapper, .bk-headers, .bk-header');
    const tabs = headers ? [...headers.querySelectorAll('.bk-tab')] : [];
    if (tabs.length && current.model?.tabs) {
      observeSignal(current.model, current.model.properties.active.change);
      observeSignal(current.model, current.model.properties.tabs?.change);
      observeSignal(current.model, current.model.properties.tabs_location?.change);
      for (const panel of current.model.tabs)
        observeSignal(panel, panel.properties?.disabled?.change);
      const enabled = tabs.map((_, i) => i).filter(i => current.model.tabs[i] && !current.model.tabs[i].disabled);
      const previous = current.model.active;
      if (enabled.length && !enabled.includes(previous)) {
        current.model.active = enabled.find(i => i > previous) ?? enabled[0];
        if (root.activeElement === tabs[previous]) tabs[current.model.active].focus();
      }
      if (focusedHeader >= 0 && enabled.length) {
        const target = enabled.includes(focusedHeader) ? focusedHeader : current.model.active;
        if (root.activeElement !== tabs[target]) tabs[target].focus({preventScroll: true});
      }
      normalizeTabOrder(root, current, headers);
      headers.setAttribute("role", "tablist");
      headers.setAttribute("aria-orientation",
        ['left', 'right'].includes(current.model.tabs_location) ? 'vertical' : 'horizontal');
      headers.setAttribute("aria-label", "Viewer controls");
      const previousLocation = root._gvTabs?.location;
      root._gvTabs = {tabs, model: current.model, location: current.model.tabs_location};
      // Legacy native views do not invalidate geometry on tabs_location changes.
      // Record first to avoid another invalidation when layout invokes this script.
      if (previousLocation !== current.model.tabs_location) current.invalidate_layout?.();
      tabs.forEach((tab, i) => {
        tab.id = `gv-${current.model.id}-tab-${i}`;
        tab.setAttribute("role", "tab");
        tab.setAttribute("aria-selected", String(i === current.model.active));
        tab.setAttribute("aria-disabled", String(Boolean(current.model.tabs[i]?.disabled)));
        tab.tabIndex = i === current.model.active && enabled.includes(i) ? 0 : -1;
        const panel = children(current).find(child => child.model === current.model.tabs[i].child);
        if (panel?.el) {
          panel.el.id = `gv-${current.model.id}-panel-${i}`;
          panel.el.setAttribute("role", "tabpanel");
          panel.el.setAttribute("aria-labelledby", tab.id);
          tab.setAttribute("aria-controls", panel.el.id);
        }
      });
    }
    for (const plot of root.querySelectorAll('.js-plotly-plot')) {
      plot.setAttribute("role", "group");
      plot.setAttribute("aria-label", "Graph visualization");
      for (const canvas of plot.querySelectorAll('canvas')) {
        canvas.setAttribute("role", "img");
        canvas.setAttribute("aria-label", "Graph plot. Use the viewer controls to change the display and camera.");
      }
      for (const button of plot.querySelectorAll('.modebar-btn')) {
        const name = button.getAttribute('data-title') || button.getAttribute('title');
        if (!name) continue;
        button.setAttribute('aria-label', name);
        if (!button.getAttribute('href')) button.setAttribute('role', 'button');
        button.tabIndex = 0;
      }
    }
  }
  for (const input of inputSemantics.keys()) {
    if (!liveSemanticNodes.has(input)) restoreInput(input);
  }
  for (const input of supplementalColors.keys()) {
    if (!pairedColors.has(input)) restoreColor(input);
  }
};
const schedule = () => {
  if (!disposed && frame === null) frame = requestAnimationFrame(reconcile);
};
const observer = new MutationObserver(schedule);
state.dispose = () => {
  if (disposed) return;
  disposed = true; state.accessibilityActive = false; state.accessibilityOwner = null; observer.disconnect();
  if (frame !== null) cancelAnimationFrame(frame);
  frame = null;
  for (const [root, {sheet, keydown, click, pointerdown}] of listeners) {
    endTabGesture(root);
    root.removeEventListener('pointerdown', pointerdown, true);
    root.removeEventListener('keydown', keydown);
    root.removeEventListener('click', click);
    sheet.remove(); delete root._gvTabs;
  }
  for (const current of buttonRenders.keys()) restoreButtonRender(current);
  for (const root of tabOrders.keys()) restoreTabOrder(root);
  for (const input of inputSemantics.keys()) restoreInput(input);
  for (const input of supplementalColors.keys()) restoreColor(input);
  for (const signals of modelSignals.values())
    for (const signal of signals) signal.disconnect(schedule);
  modelSignals.clear(); listeners.clear(); roots.clear();
};
state.reconcile = reconcile;
reconcile();
