# ParamStateMachine

A lightweight, async-friendly state machine for coordinating parameter-driven execution in Panel/Param apps.

It provides:
- Parameter-triggered execution chains.
- Explicit state transitions.
- Optional recovery sequences.
- Safe usage in notebooks (no running event loop required).
- Debounced Action buttons to avoid double-execution.

## Concepts

- **Parameter**: A Param/Panel parameter name (e.g. `pm1`, `sgn`).
- **State**: A string label (e.g. `READY`).
- **Execution chain**: Ordered list of function names to run when a parameter changes in a given state.
- **Transition**: `(param, start_state) -> end_state`.

## Quickstart

```python
import panel as pn
import param
from alg_graphs import ParamStateMachine

class SimpleApp(pn.viewable.Viewer):
    pm1 = param.Action(label="+1")
    sgn = param.Boolean(default=True, label="Sign")
    result = param.Integer(default=0)

    def __init__(self, **params):
        super().__init__(**params)
        self.multiplier = 1
        self.state_machine = ParamStateMachine(self)

        self.state_machine.add_execution_chain("sgn", "READY", ["set_multiplier"], "READY")
        self.state_machine.add_execution_chain("pm1", "READY", ["plus_1", "_update_view"], "READY")
        self.state_machine.setup_param_triggers()

    def plus_1(self):
        self.result += self.multiplier

    def set_multiplier(self):
        self.multiplier = 1 if self.sgn else -1

    def _update_view(self):
        self.param.trigger("result")

    def __panel__(self):
        return pn.Column(self.param.pm1, self.param.sgn, self.param.result)
```

## Examples (3)

### Example 1: Action buttons and boolean parameters

```python
class Calc(pn.viewable.Viewer):
    pm1 = param.Action(label="+/- 1")
    sgn = param.Boolean(default=True)
    result = param.Integer(default=0)

    def __init__(self, **params):
        super().__init__(**params)
        self.multiplier = 1
        self.state_machine = ParamStateMachine(self)
        self.state_machine.add_execution_chain("sgn", "READY", ["set_multiplier"], "READY")
        self.state_machine.add_execution_chain("pm1", "READY", ["plus_1"], "READY")
        self.state_machine.setup_param_triggers()

    def plus_1(self):
        self.result += self.multiplier

    def set_multiplier(self):
        self.multiplier = 1 if self.sgn else -1
```

### Example 2: Debounce and trigger_mode

```python
class FastClicks(pn.viewable.Viewer):
    pm1 = param.Action(label="+1")
    result = param.Integer(default=0)

    def __init__(self, **params):
        super().__init__(**params)
        self.state_machine = ParamStateMachine(
            self,
            trigger_mode="direct",
            action_debounce_s=0.10,
        )
        self.state_machine.add_execution_chain("pm1", "READY", ["plus_1"], "READY")
        self.state_machine.setup_param_triggers()

    def plus_1(self):
        self.result += 1
```

### Example 3: Recovery chain

```python
class Recovering(pn.viewable.Viewer):
    pm1 = param.Action(label="Run")
    result = param.Integer(default=0)

    def __init__(self, **params):
        super().__init__(**params)
        self.state_machine = ParamStateMachine(self)
        self.state_machine.add_execution_chain("pm1", "READY", ["unstable", "_update_view"], "READY")
        self.state_machine.set_recovery_chain(["recover"])
        self.state_machine.setup_param_triggers()

    def unstable(self):
        raise RuntimeError("oops")

    def recover(self):
        self.result = -1

    def _update_view(self):
        self.param.trigger("result")
```

## API Reference

### Class: `ParamStateMachine`

**Constructor**

```python
ParamStateMachine(viz, *, trigger_mode="auto", action_debounce_s=0.25, auto_run=True)
```

- `viz`: The owner object (must expose `param` and the functions referenced in execution chains).
- `trigger_mode`:
  - `"auto"` (default): Action params are wired directly, non-Action params use `param.watch`.
  - `"direct"`: Only direct wiring for Actions.
  - `"watch"`: Only `param.watch` for Actions.
- `action_debounce_s`: Debounce window in seconds for Action params.
- `auto_run`: If False, `param_changed` only enqueues and you must call `run()` manually.

**Core methods**

- `add_execution_chain(param, start_state, function_sequence, end_state=None, priority=None)`
  - Registers an execution chain.
- `define_param_transition(param_name, start_state, end_state, function_sequence)`
  - Alias for `add_execution_chain` with defaults.
- `setup_param_triggers(trigger_function_name="trigger_statemachine")`
  - Registers watchers for params with transitions.
- `param_changed(param_name)`
  - Async hook used by watchers. Enqueues and runs when not already running.
- `run()`
  - Async worker that drains the queue.
- `set_recovery_chain(recovery_sequence)`
  - Registers a recovery sequence to run on errors.
- `save_configuration_to_file(file_path)`
  - Saves transitions, sequences, and recovery chain to JSON.
- `load_configuration_from_file(filename)`
  - Loads config from JSON.
- `show_state_machine(html=False)`
  - Returns a text tree of transitions.
- `debug_execution_flow()`
  - Logs execution graph structure.
- `reset_state_machine()`
  - Clears state and resets queues.

**Important attributes**

- `param_to_state`: Mapping of param name to current state.
- `state_sequences`: Execution sequences keyed by `(param, start_state)`.
- `state_transitions`: Transition map for `(param, start_state)`.
- `execution_queue`: Async queue of pending param updates.
- `action_debounce_s`: Debounce window for Action params.
- `trigger_mode`: Wiring strategy for Action params.

## Troubleshooting

**Buttons do nothing**
- Ensure `setup_param_triggers()` was called after `add_execution_chain()`.
- Ensure the function names in the sequence exist on your viz object.
- In notebooks, prefer `trigger_mode="direct"` if Actions are not firing.

**Buttons run twice**
- Increase `action_debounce_s` (e.g. 0.25 → 0.5).
- Use `trigger_mode="direct"` to avoid dual wiring.

**Warnings about missing functions**
- Verify the method names in `function_sequence` exist and are callable.
- For async functions, return a coroutine (they are awaited automatically).

**No event loop running**
- This is handled internally for `param_changed`. If you manually call `trigger_statemachine`, prefer `param_changed`.

**Logging too noisy**
- Set `ALG_GRAPHS_LOG_LEVEL=WARNING` (default) or `ERROR` to reduce output.

## Environment and logging

- `ALG_GRAPHS_LOG_LEVEL`: controls default log level outside pytest. Common values: `DEBUG`, `INFO`, `WARNING`, `ERROR`.

