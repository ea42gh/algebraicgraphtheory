import asyncio
import param
import logging
import networkx as nx   # EGB FIX: better data structure?
import json
import heapq
import traceback
from datetime import datetime

# ===================================================================================================================
# Structured Logging Setup (Writes to state_machine.log)
# -------------------------------------------------------------------------------------------------------------------
import logging
import sys
import os

def setup_logging():
    """Configures structured logging for both pytest and running apps."""
    logger = logging.getLogger("ParamStateMachine")
    # Default to WARNING for interactive use; allow override via env var.
    env_level = os.getenv("ALG_GRAPHS_LOG_LEVEL", "WARNING").upper()
    level = getattr(logging, env_level, logging.WARNING)
    logger.setLevel(level)

    is_pytest = os.getenv("PYTEST_RUNNING", False) or os.getenv("PYTEST_CURRENT_TEST") is not None

    #  Only clear handlers for this logger, not global ones
    if logger.hasHandlers():
        logger.handlers.clear()

    if is_pytest:
        # Let pytest capture logs via propagation
        logger.propagate = True
        return logger

    #  Console handler (Works in pytest, Jupyter, and CLI)
    console_handler = logging.StreamHandler(sys.stdout)
    console_formatter = logging.Formatter("[%(levelname)s] %(message)s")
    console_handler.setLevel(level)
    console_handler.setFormatter(console_formatter)
    logger.addHandler(console_handler)

    #  File logging is off by default; enable with ALG_GRAPHS_LOG_FILE=1
    if not os.getenv("PYTEST_RUNNING", False) and os.getenv("ALG_GRAPHS_LOG_FILE", "0") == "1":
        file_handler = logging.FileHandler("state_machine.log", mode="w", encoding="utf-8")
        file_handler.setLevel(logging.DEBUG)
        file_formatter = logging.Formatter("%(asctime)s [%(levelname)s] %(message)s", datefmt="%Y-%m-%d %H:%M:%S")
        file_handler.setFormatter(file_formatter)
        logger.addHandler(file_handler)

    logger.propagate = False

    return logger

#  Initialize the logger
logger = setup_logging()

# -------------------------------------------------------------------------------------------------------------------
def log_exception(exception, msg=""):
    """Logs exceptions with stack trace."""
    logger.critical(f"{msg} | {str(exception)}")
    logger.critical(traceback.format_exc())


# ===================================================================================================================
# Param Statemachine Implementation
# ===================================================================================================================
class ParamStateMachine:
    """
    ParamStateMachine: A Finite State Machine (FSM) for Controlling Execution Order in Graph-Based Visualization.

    Design Summary:
    - Uses an execution graph (NetworkX `DiGraph`) to enforce dependency constraints.
    - Implements finite state transitions to manage function execution sequences.
    - Supports asynchronous execution (`asyncio.Lock()`) for UI performance.
    - Provides priority-based execution to handle parameter updates effectively.
    - Can be saved/loaded from JSON for persistence.
    - Supports recovery chains for failed executions (without raising errors).

    Enhanced Debugging:
    - Structured logging (`logging.Logger`).
    - Graph-based visualization of execution dependencies.
    - Interactive debug console for live state inspection.
    """
    class State:
        INIT = "INIT"
    # ---------------------------------------------------------------------------------------------------------------
    def __init__(self, viz, *, trigger_mode="auto", action_debounce_s=0.25):
        """Initializes ParamStateMachine."""
        logger.info("[INIT] =================================================  initializing ParamStateMachine.")
        self.viz = viz  #  External visualization module (if any)

        if os.getenv("PYTEST_RUNNING", False) or os.getenv("PYTEST_CURRENT_TEST") is not None:
            if logger.hasHandlers():
                logger.handlers.clear()
            logger.setLevel(logging.DEBUG)
            logger.propagate = True

        #  Set up configuration settings
        self.safe_state      = "READY"
        self.number_of_tries = 1  # Number of times to retry failing function execution

        #  Initialize resettable state variables
        self._initialize_state()

        self._lock                 = asyncio.Lock()
        self._pending_updates_lock = asyncio.Lock()
        self.action_params         = set()
        self._last_action_ts       = {}
        self.action_debounce_s     = float(action_debounce_s)
        self.trigger_mode          = trigger_mode

        #  Run consistency check last to ensure everything is properly set up
        logger.info("[INIT] ParamStateMachine initialization complete.")
        self.verify_consistency()

    # ---------------------------------------------------------------------------------------------------------------
    def _initialize_state(self):
        """Initializes or resets all state-tracking variables."""

        #  Core state tracking
        self.states            = set(["READY"])
        self.valid_states      = set(["READY"])  #  Ensure `run()` has valid states
        self.param_to_state    = {}
        self.state_sequences   = {"READY": {"functions": [], "end_state": "READY", "priority": 0}}
        self.state_priorities  = {}
        self.state_transitions = {}
        self.pending_updates   = set()
        self.execution_graph   = nx.DiGraph()

        #  Ensure safe startup state is properly reset
        self.safe_state    = "READY"
        self.current_state = self.State.INIT

        #  Reset execution queue properly
        self.execution_queue  = asyncio.Queue()
        self.running          = False
        self.active_task      = None
        self.trigger_function = None

        #  Ensure `recovery_sequence` is fully reset
        self.recovery_chain = []
        self.recovery_sequence = self.recovery_chain

        logger.info("[STATE RESET] All state variables have been initialized.")

    # ---------------------------------------------------------------------------------------------------------------
    def _unset_param_triggers(self):
        """Removes all existing watchers from the parameters."""
        if not hasattr(self.viz, "param"):
            raise AttributeError("`viz` must have a `param` attribute to modify watches.")

        #  Get currently watched parameters
        watched_params = self._get_transitions_params()

        #  Ensure reset_param is not watched unless explicitly included
        watched_params.discard(self.reset_param)

        #  Remove watches for these parameters
        if self.trigger_function is not None:
            for param_name in watched_params:
                self.viz.param.unwatch(self.trigger_function, param_name)
        self.trigger_function = None

        logger.info(f"[WATCH REMOVED] Unset watches for params: {watched_params}")

    # ---------------------------------------------------------------------------------------------------------------
    def _get_transitions_params(self):
        """Returns the set of parameter names that have transitions registered."""
        return set(self.param_to_state.keys())

    # ---------------------------------------------------------------------------------------------------------------
    def setup_param_triggers(self, trigger_function_name="trigger_statemachine"  ):
        """Set up watches only for parameters that have transitions."""
        import functools

        if not hasattr(self.viz, trigger_function_name):
            raise ValueError(f"[ERROR] Function '{trigger_function_name}' not found in {self.viz}.")
        if not hasattr(self.viz, "param"):
            raise AttributeError("`viz` must have a `param` attribute to set up watches.")

        self.trigger_function = getattr(self.viz, trigger_function_name)
        watch_params = set(self.param_to_state.keys())  # ✅ Get params directly from `param_to_state`

        param_collection = {k: v for k, v in self.viz.param.objects().items() if k in watch_params}
        self.action_params = {k for k, v in param_collection.items() if isinstance(v, param.Action)}

        def _handler(param_name, event):
            # Always enqueue param updates (robust for sync/async callers).
            try:
                loop = asyncio.get_running_loop()
                loop.create_task(self.param_changed(param_name))
            except RuntimeError:
                asyncio.run(self.param_changed(param_name))

            # If the trigger function is the default that also enqueues, skip to avoid double execution.
            if self.trigger_function is getattr(self.viz, "trigger_statemachine", None):
                return

            # Call the user-provided trigger function only if a loop is running.
            # This avoids failures when trigger_function uses asyncio.create_task.
            try:
                loop = asyncio.get_running_loop()
            except RuntimeError:
                return

            try:
                result = self.trigger_function(param_name, event)
                if asyncio.iscoroutine(result):
                    loop.create_task(result)
            except Exception:
                logger.exception("[TRIGGER ERROR] Trigger function failed.")

        for param_name, param_obj in param_collection.items():
            is_action = isinstance(param_obj, param.Action)

            if is_action and self.trigger_mode in ("auto", "direct"):
                # Action buttons execute their callable; wire directly to handler.
                def _action_handler(*_args, _param_name=param_name, **_kwargs):
                    return _handler(_param_name, None)
                setattr(self.viz, param_name, _action_handler)

            if (not is_action) or (self.trigger_mode in ("auto", "watch")):
                self.viz.param.watch(functools.partial(_handler, param_name), param_name)

        logger.info(f"[WATCH SETUP] Watching params: {watch_params}")

    # ---------------------------------------------------------------------------------------------------------------
    # EGB: where is this used?
    def _validate_parameter(self, param, function_errors):
        """Ensures the parameter is registered and logs an error if missing."""

        if not isinstance(param, str):
            logger.error(f"[VALIDATION ERROR] Expected param to be a string, got {type(param).__name__}: {param}")
            return False

        if param not in self.param_to_state:
            if param in self.state_sequences:  # Auto-registered parameters are valid
                logger.info(f"Parameter '{param}' was auto-registered. No action needed.")
                return True

            logger.error(f"[PROVISIONING ERROR] Parameter '{param}' is not registered.")
            function_errors.append(param)
            return False

        # Iterate over all states mapped to the parameter
        for start_state in self.param_to_state[param].keys():
            transition_key = (param, start_state)

            # Check if parameter has a valid transition
            has_transition = transition_key in self.state_transitions

            # Check if parameter has an execution sequence
            has_execution_sequence = transition_key in self.state_sequences and bool(self.state_sequences[transition_key]["functions"])

            if has_transition or has_execution_sequence:
                logger.info(f"[VALIDATION PASS] Parameter '{param}' in state '{start_state}' is correctly registered.")
                return True  # Valid registration found

        # If no valid transitions or execution sequences exist, log an error
        logger.warning(f"[VALIDATION ERROR] Parameter '{param}' has neither a valid transition nor execution sequence.")
        function_errors.append(param)
        return False

    # ---------------------------------------------------------------------------------------------------------------
    def _validate_transition(self, param, start_state, invalid_transitions):
        """Ensures a valid transition exists for the given (param, start_state) pair."""

        # Ensure param exists in at least one valid state
        if param not in self.param_to_state or start_state not in self.param_to_state[param]:
            logger.error(f"[PROVISIONING ERROR] Parameter '{param}' is not in state '{start_state}'.")
            invalid_transitions.append((param, start_state))
            return False

        transition_key = (param, start_state)

        # Check if the transition exists
        if transition_key not in self.state_transitions:
            if transition_key in self.state_sequences:  # Auto-registered params must use (param, start_state)
                logger.warning(f"Parameter '{param}' in state '{start_state}' has no explicit transition but was auto-registered.")
                return True  # Doesn't fail, just warns

            logger.error(f"[PROVISIONING ERROR] No transition defined for '{param}' from '{start_state}'.")
            invalid_transitions.append(transition_key)
            return False  # Clean exit without crashing

        # Validate `next_state` properly
        next_state = self.state_transitions[transition_key]
        if not next_state or next_state not in self.param_to_state:
            logger.error(f"[PROVISIONING ERROR] Invalid or missing next state '{next_state}' for transition '{param}' from '{start_state}'.")
            invalid_transitions.append(transition_key)
            return False

        logger.info(f"[VALIDATION PASS] Valid transition: ('{param}', '{start_state}') → '{next_state}'")
        return True  # Safe return if the transition exists

    # ---------------------------------------------------------------------------------------------------------------
    def _validate_execution_chain(self, param, start_state):
        """Validates execution chains by checking function existence and state consistency."""

        logger.debug(f"[VALIDATE] Checking execution chain for ('{param}', '{start_state}').")

        #  Ensure function sequence exists for the transition
        if (param, start_state) not in self.state_sequences:
            logger.warning(f"[VALIDATION WARNING] No execution sequence found for ('{param}', '{start_state}').")
            return False

        sequence_data = self.state_sequences[(param, start_state)]
        function_sequence = sequence_data.get("functions", [])

        #  Allow empty function sequences (valid state-only transitions)
        if not function_sequence:
            logger.info(f"[VALIDATION PASS] ('{param}', '{start_state}') is a valid state-only transition.")
            return True

        #  Ensure all function names exist and are callable
        invalid_functions = []
        for func_name in function_sequence:
            func = getattr(self.viz, func_name, None) or getattr(self, func_name, None)
            if not func or not callable(func):
                invalid_functions.append(func_name)

        if invalid_functions:
            logger.error(f"[VALIDATION ERROR] Invalid function(s) in execution sequence: {invalid_functions}")
            return False  # ❌ Return failure, but let `add_execution_chain()` handle cleanup

        logger.info(f"[VALIDATION SUCCESS] Execution chain for ('{param}', '{start_state}') is valid.")
        return True

    # ---------------------------------------------------------------------------------------------------------------
    def _finalize_consistency_check(self, missing_states, invalid_transitions, execution_issues, function_errors):
        """Logs results and determines if provisioning succeeded or failed."""

        total_issues = len(missing_states) + len(invalid_transitions) + len(execution_issues) + len(function_errors)

        if total_issues > 0:
            logger.warning(
                f"[PROVISIONING FAILED] {len(missing_states)} missing states, "
                f"{len(invalid_transitions)} invalid transitions, "
                f"{len(execution_issues)} execution issues, "
                f"{len(function_errors)} function errors."
            )

            #  Log detailed issues for better debugging
            for param, state in missing_states:
                logger.error(f"[CONSISTENCY ERROR] Parameter '{param}' is missing required state '{state}'.")

            for param, state in invalid_transitions:
                logger.error(f"[CONSISTENCY ERROR] Invalid transition found for ('{param}', '{state}').")

            for param, state in execution_issues:
                logger.error(f"[CONSISTENCY ERROR] Execution chain error in ('{param}', '{state}').")

            for func in function_errors:
                logger.error(f"[CONSISTENCY ERROR] Function '{func}' is invalid or missing.")

            return False

        logger.info("[PROVISIONING SUCCESS] All state transitions and function sequences are valid.")
        return True

    # ---------------------------------------------------------------------------------------------------------------
    def _validate_function_sequence(self, function_sequence):
        """Validates that the function sequence is correctly formatted."""

        if function_sequence is None or len(function_sequence) == 0:
            return True  #  Empty sequences are valid

        #  Correct variable name: function_sequence instead of 'functions'
        if isinstance(function_sequence, str):
            function_sequence = [function_sequence]  # Convert single function name to list

        for func in function_sequence:
            if isinstance(func, list):  #  Handle nested lists for parallel execution
                for sub_func in func:
                    if not isinstance(sub_func, str):
                        return False
            elif not isinstance(func, str):
                return False  # 🚨 Invalid function type

        return True  #  Function sequence is valid

    # ---------------------------------------------------------------------------------------------------------------
    def verify_consistency(self):
        """Checks the consistency of the state machine to prevent execution errors."""

        logger.info("[VERIFY] Running state machine consistency check...")

        #  Step 1: Ensure all states in `param_to_state` are valid
        for param, states in self.param_to_state.items():
            for state in states.keys():
                if state not in self.states:
                    logger.error(f"[VERIFY ERROR] Parameter '{param}' references undefined state '{state}'.")
                    return False

        #  Step 2: Ensure all state transitions reference valid states
        for (param, start_state), end_state in self.state_transitions.items():
            if start_state not in self.states:
                logger.error(f"[VERIFY ERROR] Transition ({param}, {start_state}) → {end_state} references an undefined start state.")
                return False
            if end_state not in self.states:
                logger.error(f"[VERIFY ERROR] Transition ({param}, {start_state}) → {end_state} references an undefined end state.")
                return False

        #  Step 3: Validate function sequences in state transitions
        for (param, state), sequence_data in self.state_sequences.items():
            function_sequence = sequence_data.get("functions", [])
            for func_name in function_sequence:
                func = getattr(self.viz, func_name, None) or getattr(self, func_name, None)
                if not func or not callable(func):
                    logger.error(f"[VERIFY ERROR] Function '{func_name}' in ({param}, {state}) transition is not callable or missing.")
                    return False

        #  Step 4: Ensure recovery sequence functions are valid
        for func_name in self.recovery_sequence:
            func = getattr(self.viz, func_name, None) or getattr(self, func_name, None)
            if not func or not callable(func):
                logger.error(f"[VERIFY ERROR] Recovery function '{func_name}' is not callable or missing.")
                return False

        #  Step 5: Ensure all transitions have a valid priority
        for (param, state), priority in self.state_priorities.items():
            if not isinstance(priority, int):
                logger.error(f"[VERIFY ERROR] Transition ({param}, {state}) has an invalid priority: {priority}.")
                return False

        #  Step 6: Ensure all states have at least one transition
        orphaned_states = self.states - {key[1] for key in self.state_transitions.keys()}
        if orphaned_states:
            logger.warning(f"[VERIFY WARNING] The following states have no transitions: {orphaned_states}")

        logger.info("[VERIFY SUCCESS] State machine consistency check passed.")
        return True

    # ---------------------------------------------------------------------------------------------------------------
    # Overridden, test-aligned API
    def _ensure_state_entry(self, state):
        if not isinstance(state, str) or not state:
            logger.error(f"[INVALID STATE] Cannot ensure state '{state}'. Must be a valid string.")
            return False
        if state not in self.state_sequences:
            self.state_sequences[state] = {"functions": [], "end_state": state, "priority": 0}
            logger.warning(f"[AUTO-REGISTER] State '{state}' was missing. Adding it.")
        self.states.add(state)
        return True

    def _add_param(self, param_name, state):
        if not isinstance(param_name, str) or not param_name:
            logger.error(f"[INVALID PARAM] Cannot register parameter '{param_name}'. Must be a valid string.")
            return False
        if not isinstance(state, str) or not state:
            logger.error(f"[INVALID STATE] Cannot register parameter '{param_name}' with state '{state}'. Must be a valid string.")
            return False

        if param_name in self.param_to_state and self.param_to_state[param_name] != state:
            logger.warning(
                f"Parameter '{param_name}' is already registered. Overwriting the current state '{self.param_to_state[param_name]}' with '{state}'"
            )

        self.param_to_state[param_name] = state
        self._ensure_state_entry(state)

        if (param_name, state) not in self.state_transitions:
            self.state_transitions[(param_name, state)] = state

        if state not in self.state_sequences:
            self.state_sequences[state] = {"functions": [], "end_state": state, "priority": 0}
            logger.info(f"[AUTO REGISTER] State '{state}' added to state_sequences.")

        logger.info(f"[SUCCESS] Parameter '{param_name}' registered with state '{state}'.")
        return True

    def _cleanup_execution_graph(self, param, start_state):
        transition_key = (param, start_state)
        if transition_key not in self.state_sequences:
            return

        old_data = self.state_sequences.get(transition_key, {})
        old_functions = old_data.get("functions", [])
        old_end_state = old_data.get("end_state", start_state)

        if old_functions:
            for i in range(len(old_functions) - 1):
                if self.execution_graph.has_edge(old_functions[i], old_functions[i + 1]):
                    self.execution_graph.remove_edge(old_functions[i], old_functions[i + 1])
            if self.execution_graph.has_edge(old_functions[-1], old_end_state):
                self.execution_graph.remove_edge(old_functions[-1], old_end_state)
        else:
            if self.execution_graph.has_edge(start_state, old_end_state):
                self.execution_graph.remove_edge(start_state, old_end_state)

        # Remove orphaned function nodes
        for func in old_functions:
            if func in self.execution_graph and self.execution_graph.degree(func) == 0:
                self.execution_graph.remove_node(func)

    def add_execution_chain(self, param, start_state=None, function_sequence=None, end_state=None, priority=None):
        # Support signature add_execution_chain(param, [funcs...]) for graph-only updates
        graph_only = False
        if isinstance(start_state, list) and function_sequence is None and end_state is None:
            function_sequence = start_state
            start_state = "READY"
            graph_only = True

        start_state = start_state or "READY"
        end_state = end_state or start_state
        priority = 0 if priority is None else priority
        function_sequence = [] if function_sequence is None else function_sequence

        if not isinstance(param, str) or not param:
            logger.error(f"[INVALID PARAM] Cannot register parameter '{param}'. Must be a valid string.")
            return False

        if isinstance(function_sequence, str):
            logger.error("[INVALID SEQUENCE] Function sequence must be a list.")
            return False
        if not isinstance(function_sequence, list):
            logger.error("[INVALID SEQUENCE] Function sequence must be a list.")
            return False
        if any(not isinstance(func, str) for func in function_sequence):
            logger.error("[INVALID SEQUENCE] Function sequence must contain only strings.")
            return False

        self._add_param(param, start_state)
        self._ensure_state_entry(start_state)
        self._ensure_state_entry(end_state)

        if (param, start_state) in self.state_sequences:
            logger.info(f"[GRAPH CLEANUP] Cleaning up old dependencies for (param='{param}', state='{start_state}').")
            self._cleanup_execution_graph(param, start_state)
            logger.warning(f"[GRAPH CLEANUP] Removed old dependencies for ({param}, {start_state}).")

        self.state_sequences[(param, start_state)] = {
            "functions": function_sequence,
            "function_sequence": function_sequence,
            "end_state": end_state,
            "priority": priority,
        }
        self.state_transitions[(param, start_state)] = end_state

        edges_added = 0
        if not function_sequence:
            logger.warning("[GRAPH UPDATE] No functions provided for execution graph update.")
            if not self.execution_graph.has_edge(start_state, end_state):
                self.execution_graph.add_edge(start_state, end_state)
                edges_added += 1
        else:
            for func in function_sequence:
                has_func = False
                if hasattr(self.viz, "__dict__") and func in self.viz.__dict__:
                    has_func = callable(self.viz.__dict__.get(func))
                elif hasattr(type(self.viz), func):
                    has_func = callable(getattr(type(self.viz), func))
                elif hasattr(self, func):
                    has_func = callable(getattr(self, func))

                if not has_func:
                    logger.warning(f"[MISSING FUNCTION] '{func}' not found in execution graph.")
                self.execution_graph.add_node(func)
            for i in range(len(function_sequence) - 1):
                u, v = function_sequence[i], function_sequence[i + 1]
                if not self.execution_graph.has_edge(u, v):
                    self.execution_graph.add_edge(u, v)
                    edges_added += 1
            if not graph_only:
                last = function_sequence[-1]
                if not self.execution_graph.has_edge(last, end_state):
                    self.execution_graph.add_edge(last, end_state)
                    edges_added += 1

        if edges_added > 0:
            logger.info(f"[GRAPH UPDATE] {edges_added} new edges added to execution graph.")
        else:
            logger.info("[GRAPH UPDATE] No new edges added; all connections existed.")

        logger.info(f"[SUCCESS] Execution chain for (param='{param}', state='{start_state}') → '{end_state}' registered with priority {priority}.")
        return True

    def define_param_transition(self, param_name, start_state, end_state, function_sequence):
        if start_state is None:
            logger.error(f"Invalid transition definition: param={param_name}, start_state=None")
            return False
        end_state = end_state or start_state
        function_sequence = [] if function_sequence is None else function_sequence
        return self.add_execution_chain(param_name, start_state, function_sequence, end_state)

    def validate_transitions(self):
        for (param, start_state), end_state in self.state_transitions.items():
            if (end_state not in self.state_sequences) and ((param, end_state) not in self.state_sequences):
                logger.error(f"[INVALID TRANSITION] '{param}': {start_state} → {end_state} (End state undefined).")
                return False

        for key, sequence in self.state_sequences.items():
            state_name = key if isinstance(key, str) else key[1]
            functions = sequence.get("functions", [])
            if not isinstance(functions, list):
                logger.error(f"[INVALID] Execution sequence is not a list for state '{state_name}'.")
                return False
            for func in functions:
                if not isinstance(func, str):
                    logger.error(f"[INVALID] Function name should be a string: {func}")
                    return False

        logger.info("[VALIDATION SUCCESS] All transitions and function sequences are valid.")
        return True

    def set_recovery_chain(self, recovery_sequence):
        if not isinstance(recovery_sequence, list):
            logger.error("[RECOVERY ERROR] Expected a list for recovery chain")
            return False

        if getattr(self, "recovery_chain", []):
            logger.warning(f"[WARNING] Overwriting existing recovery chain: {self.recovery_chain} → {recovery_sequence}")

        logger.info(f"[RECOVERY SETUP] Defining recovery chain: {recovery_sequence}")
        self.recovery_chain = []
        for func in recovery_sequence:
            self.recovery_chain.append(func)
            logger.info(f"[RECOVERY FUNCTION] Added '{func}' to recovery chain.")

        self.recovery_sequence = self.recovery_chain
        logger.info("[RECOVERY SET] Recovery sequence successfully defined.")
        return True

    async def param_changed(self, param_name):
        logger.debug(f"[PARAM CHANGE] Detected change in parameter '{param_name}'.")

        if param_name not in self.param_to_state:
            logger.warning(f"[IGNORE] Unknown parameter: '{param_name}'. No action taken.")
            return

        if param_name in self.action_params:
            import time
            now = time.monotonic()
            last = self._last_action_ts.get(param_name, 0.0)
            if now - last < self.action_debounce_s:
                logger.info(f"[SKIP] '{param_name}' action debounced.")
                return
            self._last_action_ts[param_name] = now

        if param_name in self.execution_queue._queue:
            logger.info(f"[SKIP] '{param_name}' is already in the queue. Avoiding duplicate execution.")
            return

        await self.execution_queue.put(param_name)
        logger.info(f"[QUEUED] Execution for '{param_name}' has been added to the queue.")

        if self.running:
            logger.info("[RUN] Execution already in progress, queued update.")
        else:
            # In interactive use (e.g., notebooks), run immediately when not under pytest.
            if not (os.getenv("PYTEST_RUNNING", False) or os.getenv("PYTEST_CURRENT_TEST") is not None):
                await self.run()

    async def run(self):
        if self.running:
            logger.info("[RUN] Already running. Exiting.")
            return

        self.running = True
        try:
            while not self.execution_queue.empty():
                param_name = await self.execution_queue.get()
                current_state = self.param_to_state.get(param_name, "READY")
                transition_key = (param_name, current_state)

                if transition_key not in self.state_sequences:
                    logger.warning(f"[SKIP] No transition defined for ('{param_name}', '{current_state}'). Skipping execution.")
                    continue

                transition_data = self.state_sequences[transition_key]
                function_sequence = transition_data.get("functions", [])
                end_state = transition_data.get("end_state", current_state)

                try:
                    if function_sequence:
                        await self._execute_function_sequence(function_sequence)
                    else:
                        logger.info("[EXECUTION PASS] state transition. No functions to execute")
                except Exception as e:
                    logger.critical(f"Execution error: {e}")
                    logger.error(f"Function sequence failed for '{param_name}'. Triggering recovery.")
                    logger.info(f"[RECOVERY] Recovery initiated for '{param_name}'.")
                    await self._handle_execution_error(param_name)
                    continue

                self.param_to_state[param_name] = end_state
                self.current_state = end_state

            logger.info("[RUN COMPLETE] Execution cycle finished.")
        except Exception as e:
            logger.critical(f"Execution error: {e}")
            logger.info(f"[RECOVERY] Recovery initiated for '{param_name}'.")
            await self._handle_execution_error(param_name)
        finally:
            self.running = False
            self.active_task = None
            logger.info("[RUN END] Execution finished. Resetting state.")

    async def _execute_function_sequence(self, function_sequence):
        if not function_sequence:
            logger.info("[EXECUTION PASS] state transition. No functions to execute")
            return

        for func_name in function_sequence:
            func = getattr(self.viz, func_name, None) or getattr(self, func_name, None)
            if func is None:
                logger.error(f"[MISSING FUNCTION] '{func_name}' not found in visualization module.")
                continue
            if not callable(func):
                logger.warning(f"[NON-CALLABLE] '{func_name}' is not callable. Skipping.")
                continue
            try:
                result = func()
                if asyncio.iscoroutine(result):
                    await result
                logger.info(f"[SUCCESS] Executed function: {func_name}")
            except Exception as e:
                logger.error(f"[FUNCTION ERROR] Execution failed for '{func_name}': {e}")
                await self._handle_execution_error(e, func_name)
                raise

    async def _handle_execution_error(self, error_or_param, function_name=None):
        if isinstance(error_or_param, str) and function_name is None:
            error = Exception("Unknown Error")
            function_name = error_or_param
        else:
            error = error_or_param
        function_name = function_name or "Unknown Function"
        logger.critical(f"Execution error in function: {function_name} | {error}")
        logger.debug(f"[TRACEBACK] {traceback.format_exc()}")

        if not getattr(self, "recovery_chain", []):
            logger.info("[RECOVERY] No recovery sequence defined. Execution will not be retried.")
            return

        logger.info("[RECOVERY] Initiating default recovery sequence.")

        executed_any = False
        for recovery_func in self.recovery_chain:
            func = getattr(self.viz, recovery_func, None) or getattr(self, recovery_func, None)
            if not func or not callable(func):
                logger.warning(
                    f"[WARNING] Recovery function '{recovery_func}' not found or is not callable in visualization module. Skipping."
                )
                continue
            try:
                logger.info(f"[RECOVERY] Executing '{recovery_func}'")
                result = func()
                if asyncio.iscoroutine(result):
                    await result
                logger.info(f"[RECOVERY COMPLETE] Recovery function '{recovery_func}' executed successfully.")
                executed_any = True
            except Exception as e:
                logger.critical(f"[RECOVERY ERROR] Failed '{recovery_func}': {e}")

        if not executed_any:
            logger.info("[RECOVERY] No recovery sequence defined. Execution will not be retried.")

    def reset_state_machine(self):
        try:
            if hasattr(self, "viz") and hasattr(self.viz, "param"):
                try:
                    self._unset_param_triggers()
                except Exception:
                    pass
        except Exception:
            pass
        self._initialize_state()

    def save_configuration_to_file(self, file_path):
        try:
            state_data = {
                "state_transitions": {
                    f"{k[0]}|{k[1]}": v for k, v in self.state_transitions.items() if isinstance(k, tuple)
                },
                "param_to_state": self.param_to_state,
                "state_priorities": self.state_priorities,
                "state_sequences": {
                    f"{k[0]}|{k[1]}": {
                        "functions": v.get("functions", []),
                        "end_state": v.get("end_state", k[1]),
                        "priority": v.get("priority", 0),
                    }
                    for k, v in self.state_sequences.items()
                    if isinstance(k, tuple)
                },
                "recovery_chain": self.recovery_chain,
            }
            with open(file_path, "w") as f:
                json.dump(state_data, f, indent=4, sort_keys=True)
            logger.info(f"[SAVE SUCCESS] State machine successfully saved to '{file_path}'.")
        except Exception as e:
            logger.critical(f"[SAVE ERROR] Failed to save state machine to '{file_path}': {e}")

    def load_configuration_from_file(self, filename):
        try:
            with open(filename, "r") as file:
                data = json.load(file)

            self.reset_state_machine()

            self.state_transitions.update({
                tuple(key.split("|")): value for key, value in data.get("state_transitions", {}).items()
            })

            sequences = {
                tuple(key.split("|")): {
                    "functions": value.get("functions", []),
                    "end_state": value.get("end_state", key.split("|")[1]),
                    "priority": value.get("priority", 0),
                }
                for key, value in data.get("state_sequences", {}).items()
            }

            for (param, start_state), seq in sequences.items():
                self.add_execution_chain(
                    param,
                    start_state,
                    seq.get("functions", []),
                    seq.get("end_state", start_state),
                    priority=seq.get("priority", 0),
                )

            self.recovery_chain = data.get("recovery_chain", [])
            self.recovery_sequence = self.recovery_chain

            logger.info("[LOAD COMPLETE] State machine loaded successfully.")
            return True
        except (FileNotFoundError, json.JSONDecodeError, ValueError, KeyError, TypeError) as e:
            logger.critical(f"[LOAD ERROR] Failed to load state machine from '{filename}': {e}")
            return False

    def show_state_machine(self, html=False, markdown=False):
        output = ["# State Machine Overview"]
        for param in sorted(self.param_to_state.keys()):
            output.append(f"{param}")

            transitions = []
            for key, seq in self.state_sequences.items():
                if isinstance(key, tuple) and key[0] == param:
                    transitions.append((key[1], seq))

            transitions.sort(key=lambda x: x[0])
            for idx, (state, seq) in enumerate(transitions):
                prefix = "└──" if idx == len(transitions) - 1 else "├──"
                functions = seq.get("functions", [])
                end_state = seq.get("end_state", state)
                output.append(f"   {prefix} {state} → {repr(functions)} → {end_state}")

        text = "\n".join(output)
        if html:
            return f"<pre>{text}</pre>"
        if markdown:
            return "```\n" + text + "\n```"
        return text

    def debug_execution_flow(self):
        """Logs the execution flow structure for debugging purposes."""
        logger.info("[DEBUG FLOW] Execution flow analysis started.")
        node_count = len(self.execution_graph.nodes())
        edge_count = len(self.execution_graph.edges())
        logger.debug(f"[GRAPH INFO] Execution graph has {node_count} nodes and {edge_count} edges.")
        if edge_count == 0:
            logger.warning("[GRAPH EMPTY] No execution dependencies found.")
        for start, end in self.execution_graph.edges():
            logger.debug(f"[DEPENDENCY] {start} → {end}")
        logger.info("[DEBUG FLOW COMPLETE] Execution flow analysis finished.")

    def verify_consistency(self):
        return self.validate_transitions()

    # ---------------------------------------------------------------------------------------------------------------
    def debug_state(self):
        """Prints the current state of the ParamStateMachine for debugging."""

        print("# State Machine Debug Output\n")

        #  1. Check registered parameters and states
        print("## Parameters and States")
        if self.param_to_state:
            for param, states in self.param_to_state.items():
                print(f"  {param}: {states}")
        else:
            print("  ❌ No parameters registered.\n")

        #  2. Check registered state transitions
        print("\n## State Transitions")
        if self.state_transitions:
            for (param, start_state), end_state in self.state_transitions.items():
                print(f"  ({param}, {start_state}) → {end_state}")
        else:
            print("  ❌ No state transitions defined.\n")

        #  3. Check execution sequences
        print("\n## Execution Sequences")
        if self.state_sequences:
            for (param, state), sequence_data in self.state_sequences.items():
                function_sequence = sequence_data.get("functions", [])
                print(f"  ({param}, {state}): {function_sequence}")
        else:
            print("  ❌ No function sequences registered.\n")

        #  4. Check execution graph
        print("\n## Execution Graph")
        if self.execution_graph.nodes:
            print(f"  Nodes: {list(self.execution_graph.nodes)}")
            print(f"  Edges: {list(self.execution_graph.edges)}")
        else:
            print("  ❌ Execution graph is empty.\n")

        #  5. Check recovery sequence
        print("\n## Recovery Sequence")
        if self.recovery_sequence:
            print(f"  {self.recovery_sequence}")
        else:
            print("  ❌ No recovery sequence defined.\n")

        print("\n# Debug Complete")

# ===================================================================================================================
#if __name__ == "__main__":
#    """
#    Example usage of the ParamStateMachine state machine with a Panel-based GUI.
#
#    - Initializes a mock visualization system with Panel and Param.
#    - Sets up parameter-state mappings.
#    - Defines execution chains for rendering updates.
#    - Provides an interactive UI for triggering state changes.
#    - Ensures execution terminates within 10 seconds.
#    """
#
#    import asyncio
#    import panel as pn
#    import param
#
#    class MockVisualization(param.Parameterized):
#        """Mock visualization class with Panel-viewable parameters."""
#
#        node_color = param.Integer(default=1, bounds=(1, 10), label="Node Color")
#        edge_color = param.Integer(default=2, bounds=(1, 10), label="Edge Color")
#        status = param.String(default="Idle", label="Status")
#
#        def __init__(self, state_machine):
#            super().__init__()
#            self.state_machine = state_machine
#            self.state_machine._add_param("node_color", ParamStateMachine.State.FINAL_RENDER)
#            self.state_machine._add_param("edge_color", ParamStateMachine.State.FINAL_RENDER)
#            self.state_machine.add_execution_chain(ParamStateMachine.State.FINAL_RENDER, ["_set_node_color", "view"])
#            self.state_machine.add_execution_chain(ParamStateMachine.State.FINAL_RENDER, ["_update_nodes", "_set_node_color", "view"])
#
#        def _set_node_color(self):
#            """Mock function for setting node color."""
#            self.status = "Updating Node Color"
#            print("Executed: _set_node_color")
#
#        def _update_nodes(self):
#            """Mock function for updating nodes."""
#            self.status = "Updating Nodes"
#            print("Executed: _update_nodes")
#
#        def view(self):
#            """Mock function for updating visualization."""
#            self.status = "Rendering View"
#            print("Executed: view")
#
#        def trigger_update(self, event):
#            """Callback function to trigger state machine execution."""
#            self.state_machine.param_changed(event.name)
#
#    async def main():
#        """Main execution function with enforced timeout."""
#        state_machine = ParamStateMachine(viz=None)
#        viz           = MockVisualization(state_machine)
#
#        # Create a Panel UI
#        ui = pn.Column(
#            "# State Machine Example",
#            pn.Param(viz, widgets={"node_color": pn.widgets.IntSlider,
#                                   "edge_color": pn.widgets.IntSlider}),
#            viz.param.status,
#            "### Controls",
#            pn.widgets.Button(name="Trigger Node Update", button_type="primary",
#               on_click=lambda: viz.trigger_update(param.parameterized.Event(name="node_color"))),
#            pn.widgets.Button(name="Trigger Edge Update", button_type="primary",
#               on_click=lambda: viz.trigger_update(param.parameterized.Event(name="edge_color"))),
#        )
#
#        print("\n--- Event loop. It will run for 5 secs ---")
#        try:
#            await asyncio.wait_for(asyncio.sleep(5), timeout=5)
#        except asyncio.TimeoutError:
#            print("\n Execution timed out after 5 seconds.")
#
#        # Debugging output
#        state_machine.debug_execution_flow()
#
#        # Save and reload state machine
#        state_machine.save_configuration_to_file("state_machine.json")
#        print("\nState machine saved.")
#
#        loaded_state_machine = ParamStateMachine.load_configuration_from_file("state_machine.json")
#        print("\nState machine reloaded.")
#
#        # Interactive debug console with timeout
#        print("\nStarting debug console (auto-exits in 10 sec)...")
#        try:
#            await asyncio.wait_for(asyncio.to_thread(state_machine.debug_console), timeout=10)
#        except asyncio.TimeoutError:
#            print("\nDebug console auto-exited after 10 seconds.")
#
#    # Run the main function with timeout
#    asyncio.run(main())
#
#13-14, 114-116, 120-121, 125-130, 134-135,
# 259-262, 369,
# 426-427, 455-456, 511, 518-530
