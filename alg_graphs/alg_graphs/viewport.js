// Panel 1.11 synchronizes a shared Cartesian viewport using view.el, but
// Plotly owns view.container. Install before first layout so another view's
// initial viewport cannot relayout an uninitialized or non-Plotly element.
const target_view = view.parent?._child_views?.get(data.target);
const equalViewport = (left, right) => left && right && Object.keys(left).length === Object.keys(right).length &&
  Object.entries(left).every(([key, value]) => Object.hasOwn(right, key) && JSON.stringify(value) === JSON.stringify(right[key]));
// One acquisition journal serves two lifetimes: a failed native installation
// rolls back, while a successful native controller remains until view collection.
// Viewport adapters use the same journal for both rollback and normal retirement.
const createInstallation = (label, retire, releaseHandle, cancelled = () => false) => {
  let installing = true, retired = false, disposing = false, complete = false;
  const stages = [];
  const dispose = () => {
    if (complete || disposing) return;
    retired = true;
    retire();
    if (installing) return;
    disposing = true;
    const errors = [];
    try {
      for (const stage of stages) {
        if (stage.complete) continue;
        try {stage.release(); stage.complete = true;} catch (error) {errors.push(error);}
      }
      if (!errors.length) {
        try {releaseHandle(); complete = true;} catch (error) {errors.push(error);}
      }
    } finally {disposing = false;}
    if (errors.length === 1) throw errors[0];
    if (errors.length) throw new AggregateError(errors, `${label} cleanup failed`);
  };
  const check = () => {
    const interrupted = cancelled();
    if (retired || interrupted) {
      retired = true; retire();
      throw Error(`${label} retired during installation`);
    }
  };
  return {
    dispose, check,
    get ready() {return !installing && !retired;},
    acquire(action, release) {
      check();
      stages.push({release, complete:false});
      action();
      check();
    },
    finish() {check(); installing = false;},
    fail(error) {
      installing = false;
      try {dispose();}
      catch (cleanup) {throw new AggregateError([error, cleanup], `${label} installation and rollback failed`);}
      throw error;
    },
  };
};
// Native work has the Bokeh view's lifetime, not one adapter installation.
// Keep one guard layer until that view is collected: restoring these methods
// on adapter retirement would revive already scheduled native work.
if (target_view && !target_view._alg_graphs_native_lifecycle &&
    target_view.is_destroyed !== true && target_view.abort_signal?.aborted !== true) {
  let terminal = false, installed = false;
  const lifetime = createInstallation('Native adapter', () => {terminal = true;}, () => {
    if (target_view._alg_graphs_native_lifecycle === helper) delete target_view._alg_graphs_native_lifecycle;
  }, () => dead());
  const dead = () => terminal || target_view.is_destroyed === true || target_view.abort_signal?.aborted === true;
  const bindings = new Map();
  const drains = new Set(), renders = new Set();
  // Publication belongs to the native view, independently of adapter replacement.
  // Retain a detached snapshot so synchronous observers can submit newer intent.
  let publication = null, settingOwner = null;
  // Capture order, not completion order, determines the accepted viewport.
  // This state survives replacement of the axis adapter and publisher factory.
  const viewportState = target_view.model._alg_graphs_viewport_state ??=
    {sequence:0, viewport:null, pendingAxes:0, published:false, origin:'owned', owner:null,
      committed:structuredClone(target_view.model.viewport), committedSequence:0};
  viewportState.committedSequence ??= viewportState.sequence;
  const nativeOwner = Symbol('native viewport owner');
  let pendingAxes = 0, axisContribution = true, inputBinding = null;
  const pendingInput = [];
  const acceptViewport = (viewport, native = false) => {
    if (native || !equalViewport(viewportState.viewport, viewport)) {
      viewportState.viewport = structuredClone(viewport);
      viewportState.sequence++;
      viewportState.origin = native ? 'native' : 'owned';
      viewportState.owner = native ? nativeOwner : null;
    }
    const intent = viewportState.sequence;
    // A throwing read leaves this input unconfirmed. A reentrant getter may
    // accept a successor; neither its flags nor its token belong to this input.
    viewportState.published = !native;
    const published = !native || equalViewport(target_view.model.viewport, viewport);
    if (intent !== viewportState.sequence) return intent;
    viewportState.published = published;
    if (published) {
      viewportState.committed = structuredClone(viewport);
      viewportState.committedSequence = intent;
    }
    return intent;
  };
  const currentViewport = intent => intent === viewportState.sequence;
  const pendingViewport = () => viewportState.pendingAxes > 0 || (viewportState.origin !== 'owned' && !viewportState.published);
  const staleRender = () => [...renders].some(render => render.sequence !== viewportState.sequence);
  let retainedRestore = null;
  const commitPublication = frame => {
    if (frame.projection || frame.retirement || frame.confirmationFailed || frame.intent < viewportState.committedSequence) return;
    // Accepted intent and confirmed-write order are independent. A stale frame
    // may confirm an effective write beneath newer pending input, but must not
    // replace a later confirmation or revive an explicitly retired frame.
    let effective;
    try {effective = equalViewport(target_view.model.viewport, frame.viewport);}
    catch (error) {
      // Confirmation failure cancels this frame's right to confirm implicitly.
      // Repair alone does not publish it; independent/new input may confirm.
      frame.confirmationFailed = true;
      throw error;
    }
    if (effective && !frame.retirement && !frame.confirmationFailed && frame.intent >= viewportState.committedSequence) {
      viewportState.committed = structuredClone(frame.viewport);
      viewportState.committedSequence = frame.intent;
      if (currentViewport(frame.intent)) {viewportState.published = true; viewportState.owner = null;}
    }
  };
  const retireIntent = () => {
    // Close can reenter from inside the setter on either side of its effect.
    try {
      for (let frame = publication; frame; frame = frame.previous) commitPublication(frame);
    } finally {
      // Retirement belongs to every in-flight frame of this owner, even if a
      // successor was accepted before close (or confirmation itself failed).
      // Its later physical effect still needs repair after the frame returns.
      for (let frame = publication; frame; frame = frame.previous)
        frame.retirement ??= {sequence:viewportState.sequence};
    }
    if (viewportState.owner === nativeOwner && viewportState.origin === 'native' && !viewportState.published) {
      // Logical retirement precedes every provider call. The exact unfinished
      // model write remains owned independently of timer/listener cancellation.
      const publishing = publication && !publication.projection && currentViewport(publication.intent) ? publication : null;
      viewportState.sequence++;
      viewportState.viewport = structuredClone(viewportState.committed);
      viewportState.origin = 'retained'; viewportState.owner = null; viewportState.published = false;
      retainedRestore = {sequence:viewportState.sequence, viewport:structuredClone(viewportState.viewport)};
      if (publishing) publishing.retirement = retainedRestore;
    }
    while (retainedRestore) {
      // This is physical repair ownership, not a right to accept/confirm input.
      // A successor can arrive inside either provider read or write. Retarget
      // unfinished repair to its confirmed policy, keeping pending intent intact.
      const sequence = viewportState.sequence;
      const viewport = structuredClone(viewportState.published ? viewportState.viewport : viewportState.committed);
      retainedRestore = {sequence, viewport};
      const changed = !equalViewport(target_view.model.viewport, viewport);
      if (!currentViewport(sequence)) continue;
      if (changed) {
        const previousProjection = target_view.model._alg_graphs_viewport_projection;
        const repair = {viewport, intent:sequence, repair:true, project:viewportState.published || viewportState.origin === 'retained'};
        target_view.model._alg_graphs_viewport_projection = repair;
        try {target_view.model.viewport = structuredClone(viewport);}
        finally {
          if (target_view.model._alg_graphs_viewport_projection === repair) {
            if (previousProjection === undefined) delete target_view.model._alg_graphs_viewport_projection;
            else target_view.model._alg_graphs_viewport_projection = previousProjection;
          }
        }
      }
      const restored = equalViewport(target_view.model.viewport, viewport);
      if (!currentViewport(sequence)) continue;
      if (!restored) return;
      if (viewportState.origin === 'retained') viewportState.published = true;
      retainedRestore = null;
    }
  };
  const releaseAxes = () => {
    if (axisContribution) {viewportState.pendingAxes -= pendingAxes; axisContribution = false;}
  };
  const claimSetting = fallback => {
    const lease = {previous:settingOwner ? settingOwner.previous : (target_view._settingViewport ?? fallback)};
    settingOwner = lease;
    target_view._settingViewport = true;
    return lease;
  };
  const releaseSetting = lease => {
    if (settingOwner !== lease) return;
    target_view._settingViewport = lease.previous;
    if (settingOwner === lease) settingOwner = null;
  };
  const publishers = new Set(), ownedPublishers = new WeakSet();
  let activePublisher = null, configuring = false;
  const attemptNative = (errors, action) => {try {return action();} catch (error) {errors.push(error);}};
  const reportNative = (errors, message = 'Viewport publisher cleanup failed') => {
    if (errors.length === 1) throw errors[0];
    if (errors.length) throw new AggregateError(errors, message);
  };
  const clearTimer = (config, timer) => {
    if (timer.clearing) return;
    timer.active = false; timer.clearing = true;
    try {
      window.clearTimeout(timer.id);
      config.timers.delete(timer);
      if (config.pending === timer) config.pending = null;
    } finally {timer.clearing = false;}
  };
  const clearPublisherTimers = config => {
    const errors = [];
    for (const timer of [...config.timers]) attemptNative(errors, () => clearTimer(config, timer));
    reportNative(errors);
  };
  const retryPublishers = () => {
    const errors = [];
    for (const config of [...publishers]) if (!config.active) attemptNative(errors, config.scope.dispose);
    reportNative(errors);
  };
  const cancelViewport = () => {
    const errors = [];
    for (const config of [...publishers]) attemptNative(errors, config.scope.dispose);
    reportNative(errors);
  };
  const publishViewport = (viewport, intent, projection = false) => {
    if (dead() || !installed || (!projection && !currentViewport(intent)) || (target_view._settingViewport && !settingOwner)) return;
    const previous = publication;
    const frame = {viewport:structuredClone(viewport), intent, projection, retirement:null, previous, lease:claimSetting(undefined)};
    const previousProjection = target_view.model._alg_graphs_viewport_projection;
    const previousNative = target_view.model._alg_graphs_native_publication;
    if (projection) target_view.model._alg_graphs_viewport_projection = frame;
    else target_view.model._alg_graphs_native_publication = frame;
    publication = frame;
    const errors = [];
    try {
      attemptNative(errors, () => {target_view.model.viewport = viewport;});
      attemptNative(errors, () => {
        if (frame.retirement) {
          // Retired setters can take effect after newer input has superseded the
          // original retirement. Their physical effect still needs an owner.
          retainedRestore = frame.retirement;
          retireIntent();
        } else commitPublication(frame);
      });
    } finally {
      attemptNative(errors, () => releaseSetting(frame.lease));
      // Frames are transient even after failed inspection. Retirement cancels
      // unconfirmed accepted input to the last independently confirmed snapshot.
      if (publication === frame) publication = previous;
      if (!projection && target_view.model._alg_graphs_native_publication === frame) {
        if (previousNative === undefined) delete target_view.model._alg_graphs_native_publication;
        else target_view.model._alg_graphs_native_publication = previousNative;
      }
      if (projection && target_view.model._alg_graphs_viewport_projection === frame) {
        if (previousProjection === undefined) delete target_view.model._alg_graphs_viewport_projection;
        else target_view.model._alg_graphs_viewport_projection = previousProjection;
      }
    }
    if (!projection && currentViewport(intent) && viewportState.published)
      attemptNative(errors, () => target_view._alg_graphs_dispose_viewport?.observe?.(frame.viewport, intent));
    reportNative(errors, 'Viewport publication and reconciliation failed');
  };
  const configureViewport = function() {
    if (dead() || configuring) return;
    configuring = true;
    let config = null, previous = null, carry = null;
    try {
      retryPublishers();
      previous = activePublisher;
      carry = previous?.pending;
      config = {active:false, committed:false, pending:null, timers:new Set(), lastRan:0};
      const scope = createInstallation('Viewport publisher', () => {config.active = false;},
        () => {publishers.delete(config); config.rollbackSetter = undefined;}, dead);
      config.scope = scope;
      publishers.add(config);
      config.setter = viewport => {
        if (dead() || !installed || !config.active) return;
        let intent;
        if (pendingInput.length) {
          const input = pendingInput.pop();
          if (input.projection) {
            if (pendingViewport() || staleRender()) return publishViewport(viewport, null, true);
          } else {
            if (!currentViewport(input.intent)) return publishViewport(viewport, null, true);
            viewport = input.viewport; intent = input.intent;
          }
        }
        if (intent === undefined && this._reacting && (pendingViewport() || staleRender())) return publishViewport(viewport, null, true);
        intent ??= acceptViewport(viewport, true);
        if (this.model.viewport_update_policy !== 'throttle') return publishViewport(viewport, intent);
        if (config.pending) clearTimer(config, config.pending);
        if (!config.active || dead() || !currentViewport(intent)) return;
        const remaining = this.model.viewport_update_throttle - (Date.now() - config.lastRan);
        if (remaining <= 0) {publishViewport(viewport, intent); config.lastRan = Date.now();}
        else {
          const timer = {id:null, active:true, clearing:false, viewport:structuredClone(viewport), intent};
          config.timers.add(timer); config.pending = timer;
          try {
            timer.id = window.setTimeout(() => {
              const active = timer.active && config.active;
              timer.active = false; config.timers.delete(timer);
              if (config.pending === timer) config.pending = null;
              if (!config.active && !config.timers.size) config.scope.dispose();
              if (dead() || !installed || !active) return;
              publishViewport(timer.viewport, timer.intent); config.lastRan = Date.now();
            }, remaining);
          } catch (error) {
            timer.active = false; config.timers.delete(timer);
            if (config.pending === timer) config.pending = null;
            throw error;
          }
        }
      };
      ownedPublishers.add(config.setter);
      try {
        scope.acquire(() => {}, () => clearPublisherTimers(config));
        config.rollbackSetter = this._setViewport;
        scope.check();
        scope.acquire(() => {this._setViewport = config.setter;}, () => {
          if (!config.committed && this._setViewport === config.setter) this._setViewport = config.rollbackSetter;
        });
        if (this._setViewport !== config.setter) throw Error('Viewport publisher binding changed during installation');
        scope.finish();
      } catch (error) {scope.fail(error);}
      config.committed = config.active = true;
      activePublisher = config;
      config.rollbackSetter = undefined;
      const errors = [];
      if (previous) attemptNative(errors, previous.scope.dispose);
      if (carry && currentViewport(carry.intent)) attemptNative(errors, () => {
        publishViewport(carry.viewport, carry.intent); config.lastRan = Date.now();
      });
      reportNative(errors);
    } finally {
      // Successful child scopes retain no rollback chain of previous publishers.
      previous = null; carry = null; configuring = false;
    }
  };
  const installInputs = () => {
    const container = target_view.container;
    if (!container?.on || !container.removeListener) return;
    if (inputBinding?.active && inputBinding.container === container) return;
    inputBinding?.lifetime.dispose();
    const binding = {container, active:false};
    const scope = createInstallation('Viewport input', () => {binding.active = false;}, () => {
      if (inputBinding === binding) inputBinding = null;
    }, dead);
    binding.lifetime = scope;
    inputBinding = binding;
    const observe = (event, projection) => {
      if (dead() || !binding.active || event?._update_from_property === true) return;
      const viewport = {};
      for (const [key, axis] of Object.entries(container._fullLayout ?? {}))
        if (/^[xy]axis\d*$/.test(key)) viewport[`${key}.range`] = structuredClone(axis.range);
      const input = {viewport, projection};
      if (!projection) input.intent = acceptViewport(viewport, true);
      pendingInput.push(input);
      // Nested events consume their own frame. An observer can abort native
      // processing, so abandoned frames are released at the end of this turn.
      queueMicrotask(() => {const index = pendingInput.indexOf(input); if (index >= 0) pendingInput.splice(index, 1);});
    };
    const axisRangePath = /^[xy]axis\d*\.(range(?:\[\d\])?|autorange)$/;
    const changesAxisRange = event => Object.entries(event ?? {}).some(([key, value]) => {
      if (axisRangePath.test(key)) return true;
      // Plotly accepts both complete axis objects and flattened attribute paths.
      // Normalize provenance only; the effective range still comes from Plotly.
      if (!/^[xy]axis\d*$/.test(key)) return false;
      // Null and empty whole-axis replacements reset its effective range. A
      // nonempty styling patch still belongs to projection, not user intent.
      return value === null || (value && typeof value === 'object' &&
        (Object.keys(value).length === 0 || Object.keys(value).some(part => axisRangePath.test(`${key}.${part}`))));
    });
    const settled = event => observe(event, !changesAxisRange(event));
    const moving = event => {if (target_view.model.viewport_update_policy !== 'mouseup') observe(event, false);};
    try {
      for (const [event, callback] of [['plotly_relayout', settled], ['plotly_relayouting', moving]])
        scope.acquire(() => container.on(event, callback), () => {
          // Native remove purges Plotly before Bokeh aborts the view. Purge has
          // already released these listeners and deleted the event API/layout.
          if (dead() && !container._fullLayout && typeof container.removeListener !== 'function') return;
          container.removeListener(event, callback);
        });
      scope.finish(); binding.active = true;
    } catch (error) {scope.fail(error);}
  };
  const cancelDrains = () => {
    releaseAxes();
    pendingInput.length = 0;
    const errors = [];
    // A failing provider cannot skip independent cancellation. Each owner keeps
    // its unfinished releases for retry; logical retirement happens first.
    attemptNative(errors, retireIntent);
    attemptNative(errors, cancelViewport);
    attemptNative(errors, () => inputBinding?.lifetime.dispose());
    // Panel detaches each pending array synchronously, then reads its length
    // between awaited operations. Cancel those exact leases, not a copied queue.
    for (const lease of drains) attemptNative(errors, () => {lease.pending.length = 0;});
    attemptNative(errors, () => {
      if (Array.isArray(target_view._pending_updates)) target_view._pending_updates.length = 0;
    });
    reportNative(errors, 'Native pending work cancellation failed');
  };
  let removal = null;
  const notify = errors => {
    if (!errors.length) return;
    const error = errors.length === 1 ? errors[0] : new AggregateError([...errors], 'Plotly native removal failed');
    // Native remove returns void. Throwing through it aborts Bokeh's remaining
    // child removals/builds. Report the same failure after that synchronous stage.
    queueMicrotask(() => {throw error;});
  };
  const helper = {
    bindings, claimSetting, releaseSetting, acceptViewport, currentViewport,
    get viewportSequence() {return viewportState.sequence;},
    beginAxis() {pendingAxes++; if (axisContribution) viewportState.pendingAxes++;},
    endAxis() {pendingAxes--; if (axisContribution) viewportState.pendingAxes--;},
    get axesPending() {return pendingAxes > 0;},
    get rendersPending() {return renders.size;},
    get restorationPending() {return retainedRestore !== null;},
    reconcileViewport() {
      if (!dead() && installed && viewportState.origin !== 'owned' && viewportState.published && viewportState.viewport)
        target_view._alg_graphs_dispose_viewport?.observe?.(viewportState.viewport, viewportState.sequence);
    },
    get ready() {return installed && !dead();},
    get publisherReady() {return installed && !dead() && activePublisher?.active === true && target_view._setViewport === activePublisher.setter;},
    retryPublisherConfiguration() {
      if (configuring) return;
      configuring = true;
      try {retryPublishers();} finally {configuring = false;}
    },
    rollback() {if (!installed) lifetime.dispose();},
    get publication() {return publication?.viewport;},
    terminate() {
      terminal = true;
      const errors = [];
      if (!installed) attemptNative(errors, lifetime.dispose);
      attemptNative(errors, cancelDrains);
      attemptNative(errors, () => {target_view._rendered = false;});
      reportNative(errors, 'Native termination failed');
    },
    report(errors) {if (removal) removal.errors.push(...errors); else notify(errors);},
    remove(work) {
      if (removal) return work(removal.errors);
      const frame = {errors:[]};
      removal = frame;
      try {return work(frame.errors);}
      catch (error) {frame.errors.push(error);}
      finally {removal = null; notify(frame.errors);}
    },
  };
  try {
    target_view._alg_graphs_native_lifecycle = helper;
    lifetime.check();
    lifetime.acquire(() => {}, cancelViewport);
    const originalSetter = target_view._setViewport;
    lifetime.acquire(() => {}, () => {
      if (ownedPublishers.has(target_view._setViewport)) target_view._setViewport = originalSetter;
    });
    lifetime.acquire(() => target_view.abort_signal?.addEventListener?.('abort', cancelDrains, {once:true}),
      () => target_view.abort_signal?.removeEventListener?.('abort', cancelDrains));
    for (const name of ['plot', 'resize_layout', '_updateViewportProperty', '_install_callbacks', '_apply_pending_updates']) {
      const original = target_view[name];
      if (typeof original !== 'function') continue;
      const async = name === 'plot' || name === '_apply_pending_updates';
      const guarded = function(...args) {
        if (dead() || !installed) {
          if (name === 'resize_layout') this._rendered = false;
          return async ? Promise.resolve() : undefined;
        }
        if (name === '_install_callbacks') {
          // Subscribe before Panel so native input is ordered ahead of its model
          // observers. No native callback body or global event method is patched.
          installInputs();
          try {return original.apply(this, args);}
          catch (error) {
            try {inputBinding?.lifetime.dispose();}
            catch (cleanup) {throw new AggregateError([error, cleanup], 'Viewport input installation and rollback failed');}
            throw error;
          }
        }
        if (name === 'plot') {
          const render = {sequence:viewportState.sequence};
          renders.add(render);
          let result;
          try {result = original.apply(this, args);}
          catch (error) {renders.delete(render); throw error;}
          const finish = success => {
            renders.delete(render);
            // Never await the repair from inside the native promise it follows.
            // A rejected render stays rejected; a later valid request recovers.
            if (success && render.sequence !== viewportState.sequence) helper.reconcileViewport();
          };
          return result.then(value => {finish(true); return value;}, error => {finish(false); throw error;});
        }
        if (name !== '_apply_pending_updates' || !Array.isArray(this._pending_updates)) return original.apply(this, args);
        const lease = {pending:this._pending_updates};
        drains.add(lease);
        let result;
        try {result = original.apply(this, args);}
        catch (error) {drains.delete(lease); throw error;}
        // Return the cleanup continuation so an ignored native rejection stays
        // observable. A handled-and-discarded observer would silently swallow it.
        return result.finally(() => drains.delete(lease));
      };
      bindings.set(name, guarded);
      lifetime.acquire(() => {target_view[name] = guarded;}, () => {
        if (target_view[name] === guarded) target_view[name] = original;
      });
    }
    if (typeof target_view._updateSetViewportFunction === 'function') {
      bindings.set('_updateSetViewportFunction', configureViewport);
      const original = target_view._updateSetViewportFunction;
      lifetime.acquire(() => {target_view._updateSetViewportFunction = configureViewport;}, () => {
        if (target_view._updateSetViewportFunction === configureViewport) target_view._updateSetViewportFunction = original;
      });
      configureViewport.call(target_view);
    }
    lifetime.finish();
    installed = true;
  } catch (error) {lifetime.fail(error);}
}
if (target_view) {
  if (data.disposed) {
    const errors = [];
    for (const retire of [target_view._alg_graphs_dispose, target_view._alg_graphs_dispose_viewport]) {
      try {retire?.();} catch (error) {errors.push(error);}
    }
    const native = target_view._alg_graphs_native_lifecycle;
    try {native?.rollback();} catch (error) {errors.push(error);}
    if (native) native.report(errors);
    else if (errors.length === 1) throw errors[0];
    else if (errors.length) throw new AggregateError(errors, 'Viewport cleanup failed');
  }
  else if (target_view._alg_graphs_native_lifecycle?.ready && !target_view._alg_graphs_dispose_viewport) {
    let original_update, original_remove;
    let retired = false, applying = false, ownsSetting = false, publishing = null, queued = null;
    const lifetime = createInstallation('Viewport adapter', () => {retired = true;}, () => {
      if (target_view._alg_graphs_dispose_viewport === dispose) delete target_view._alg_graphs_dispose_viewport;
    }, () => !target_view._alg_graphs_native_lifecycle.ready);
    const pending = new Set();
    const ownedPromises = new WeakSet();
    let lastRelayout = null, receiptSequence = 0;
    const enqueue = function(viewport, axis, camera = false, intent = null, receipt = 0) {
      if (retired) return Promise.resolve();
      const native = target_view._alg_graphs_native_lifecycle;
      const current = () => !retired && (!axis || native.currentViewport(intent));
      viewport = structuredClone(viewport);
      if (!current()) return Promise.resolve();
      const segment = queued;
      const scheduled = !!this._plot_scheduled;
      if (!current()) return Promise.resolve();
      const previous = this._plot_promise;
      if (!current()) return Promise.resolve();
      // A provider read can enqueue newer input synchronously. Never overwrite
      // its segment with stale work; same-intent queue changes are recaptured.
      if (queued !== segment) return enqueue.call(this, viewport, axis, camera, intent, receipt);
      if ((axis || camera) && segment?.axis === axis && segment.camera === camera && !segment.started &&
          previous === segment.continuation && (!scheduled || segment.afterScheduled)) {
        // Receipt precedes inspection: a nested newer camera command can have
        // already modified this same segment. Keep its overlapping fields while
        // accepting older disjoint fields, without allocating another promise.
        if (camera) {
          for (const [key, value] of Object.entries(viewport)) {
            if ((segment.cameraOrders.get(key) ?? -1) > receipt) continue;
            segment.viewport[key] = value;
            segment.cameraOrders.set(key, receipt);
          }
        } else segment.viewport = viewport;
        segment.intent = intent;
        return segment.result;
      }
      if (axis && segment?.axis && !segment.started) segment.viewport = null;
      const job = {viewport, axis, camera, intent, started:false, afterScheduled:scheduled,
        cameraOrders:camera ? new Map(Object.keys(viewport).map(key => [key, receipt])) : null};
      if (axis) target_view._alg_graphs_native_lifecycle.beginAxis();
      pending.add(job);
      const operation = Promise.resolve(previous).then(async () => {
        // Retirement ends this generation's dependency ownership. A successor
        // can already depend on us: never inspect its live promise pointer.
        if (retired) return;
        // Panel's scheduled plot publishes its actual promise only when it
        // starts. Await that native work, never a later owned continuation
        // which can itself depend on this job.
        let native = this._plot_promise;
        while (!retired && native && native !== previous && !ownedPromises.has(native)) {
          await native;
          if (retired || native === this._plot_promise) break;
          native = this._plot_promise;
        }
        job.started = true;
        const request = job.viewport;
        job.viewport = null;
        job.cameraOrders = null;
        if (retired || !target_view._alg_graphs_native_lifecycle.ready || (axis && (!target_view._alg_graphs_native_lifecycle.currentViewport(job.intent) || this.model.layout?.scene)) || !request || !window.Plotly || !this.container?._fullLayout) return;
        const current = this.container._fullLayout;
        const changed = !axis || Object.entries(request).some(([key, value]) => {
          const previous = key.split('.').reduce((item, part) => item?.[part], current);
          return JSON.stringify(previous) !== JSON.stringify(value);
        });
        const payload = axis ? {...request, _update_from_property:true} : request;
        if (axis) {ownsSetting = target_view._alg_graphs_native_lifecycle.claimSetting(false); applying = true;}
        try {
          if (changed) await window.Plotly.relayout(this.container, payload);
          if (axis && !retired && queued === job && target_view._alg_graphs_native_lifecycle.currentViewport(job.intent)) {
            // A render can publish its own axes while this request waits.
            // Reconcile the last accepted request without echoing it locally.
            applying = false;
            publishing = structuredClone(request);
            try {this.model.viewport = structuredClone(publishing);}
            finally {publishing = null;}
          }
        } finally {
          if (axis && ownsSetting) {target_view._alg_graphs_native_lifecycle.releaseSetting(ownsSetting); ownsSetting = false;}
          applying = false;
        }
      });
      const finished = () => {
        const native = target_view._alg_graphs_native_lifecycle;
        if (axis) native.endAxis();
        pending.delete(job); if (queued === job) queued = null;
        if (axis && !native.currentViewport(job.intent)) native.reconcileViewport();
      };
      // Keep Panel's native render chain usable after rejection. The separate
      // returned promise still rejects: callers observe it, or the browser
      // reports an unhandled rejection when a native signal ignores its result.
      job.continuation = operation.then(finished, finished);
      ownedPromises.add(job.continuation);
      job.result = operation.then(value => value);
      this._plot_promise = job.continuation;
      queued = job;
      return job.result;
    };
    const update = function() {
      if (this.model.layout?.scene) return Promise.resolve();
      const native = target_view._alg_graphs_native_lifecycle;
      // Capture once, including wire-container detachment, under a pre-read
      // ordering boundary. Either provider read may synchronously accept newer
      // input; stale outer work must not borrow its token or replace its queue.
      const before = native.viewportSequence;
      const viewport = structuredClone(this.model.viewport);
      if (!viewport || !native.currentViewport(before)) return Promise.resolve();
      const projection = this.model._alg_graphs_viewport_projection;
      if (equalViewport(projection?.viewport, viewport)) {
        return projection.repair && projection.project ? enqueue.call(this, projection.viewport, true, false, projection.intent) : Promise.resolve();
      }
      const nativeFrame = this.model._alg_graphs_native_publication;
      if (nativeFrame && equalViewport(nativeFrame.viewport, viewport) && !native.currentViewport(nativeFrame.intent)) return Promise.resolve();
      if (this._settingViewport) {
        // Suppress only the exact detached native/adapter echo. Distinct input
        // from synchronous observers still owns a separate request.
        const snapshot = publishing ?? native.publication;
        if (equalViewport(snapshot, viewport) || (!snapshot && !applying)) return Promise.resolve();
      }
      if (!native.currentViewport(before)) return Promise.resolve();
      const intent = native.acceptViewport(viewport);
      return enqueue.call(this, viewport, true, false, intent);
    };
    const submit = (payload, token) => {
      if (retired) return Promise.resolve();
      if (token && lastRelayout?.source === token.source && lastRelayout.sequence >= token.sequence) return Promise.resolve();
      lastRelayout = token;
      const receipt = ++receiptSequence;
      const entries = Object.entries(payload);
      const camera = token?.coalesce_camera === true && entries.length > 0 && entries.every(([key, value]) => {
        if (/^scene\.camera\.(eye|up|center)\.[xyz]$/.test(key)) return Number.isFinite(value);
        if (key === 'scene.camera.projection.type') return value === 'orthographic' || value === 'perspective';
        return key === 'scene.uirevision' && (typeof value === 'string' || Number.isFinite(value));
      });
      return enqueue.call(target_view, camera ? Object.fromEntries(entries) : payload, false, camera, null, receipt);
    };
    const attempt = (errors, stage) => {try {return stage();} catch (error) {errors.push(error);}};
    const dispose = () => lifetime.dispose();
    dispose.submit = submit;
    dispose.observe = (viewport, intent) => {
      if (retired || target_view.model.layout?.scene) return;
      const current = target_view.container?._fullLayout;
      const changed = !current || Object.entries(viewport).some(([key, value]) =>
        JSON.stringify(key.split('.').reduce((item, part) => item?.[part], current)) !== JSON.stringify(value));
      // Older already-issued work can finish after this native observation,
      // including work owned by a retired adapter. Reconcile behind its barrier.
      if (changed || target_view._alg_graphs_native_lifecycle.axesPending)
        enqueue.call(target_view, viewport, true, false, intent);
    };
    Object.defineProperty(dispose, 'ready', {get:() => lifetime.ready});
    const remove = function(...args) {
      return target_view._alg_graphs_native_lifecycle.remove(errors => {
        attempt(errors, dispose);
        // Explicit terminal intent also covers a native remove that itself fails
        // before Bokeh can abort its view. Live adapter disposal does not do this.
        attempt(errors, () => target_view._alg_graphs_native_lifecycle.terminate());
        return attempt(errors, () => original_remove.apply(this, args));
      });
    };
    try {
      // Publish rollback ownership before the first provider can reenter or fail.
      target_view._alg_graphs_dispose_viewport = dispose;
      lifetime.check();
      original_update = target_view._updateViewportFromProperty;
      lifetime.check();
      original_remove = target_view.remove;
      lifetime.check();
      lifetime.acquire(() => {}, () => {
        for (const job of pending) {job.viewport = null; job.cameraOrders = null;}
        pending.clear(); queued = null; lastRelayout = null; applying = false;
      });
      lifetime.acquire(() => {}, () => {
        if (ownsSetting) {
          target_view._alg_graphs_native_lifecycle.releaseSetting(ownsSetting);
          ownsSetting = false;
        }
      });
      lifetime.acquire(() => {target_view._updateViewportFromProperty = update;}, () => {
        if (target_view._updateViewportFromProperty === update) target_view._updateViewportFromProperty = original_update;
      });
      lifetime.acquire(() => {target_view.remove = remove;}, () => {
        if (target_view.remove === remove) target_view.remove = original_remove;
      });
      const originalSubmit = target_view._alg_graphs_submit_relayout;
      lifetime.acquire(() => {target_view._alg_graphs_submit_relayout = submit;}, () => {
        if (target_view._alg_graphs_submit_relayout !== submit) return;
        if (originalSubmit === undefined) delete target_view._alg_graphs_submit_relayout;
        else target_view._alg_graphs_submit_relayout = originalSubmit;
      });
      lifetime.finish();
    } catch (error) {lifetime.fail(error);}
  }
  const viewportOwner = target_view._alg_graphs_dispose_viewport;
  if (!data.disposed && data.relayout_request && viewportOwner?.ready &&
      target_view._alg_graphs_submit_relayout === viewportOwner.submit) {
    target_view._alg_graphs_submit_relayout(data.relayout_request.payload,
      {source:data.id, sequence:data.relayout_request.sequence, coalesce_camera:data.relayout_request.coalesce_camera});
  }
}
