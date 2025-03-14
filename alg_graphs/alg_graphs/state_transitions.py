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
    logger.setLevel(logging.ERROR)

    #  Only clear handlers for this logger, not global ones
    if logger.hasHandlers():
        logger.handlers.clear()

    #  Console handler (Works in pytest, Jupyter, and CLI)
    console_handler = logging.StreamHandler(sys.stdout)
    console_formatter = logging.Formatter("[%(levelname)s] %(message)s")
    console_handler.setLevel(logging.ERROR)
    console_handler.setFormatter(console_formatter)
    logger.addHandler(console_handler)

    #  File logging (disabled in pytest unless explicitly enabled)
    if not os.getenv("PYTEST_RUNNING", False):
        file_handler = logging.FileHandler("state_machine.log", mode="w", encoding="utf-8")
        file_handler.setLevel(logging.DEBUG)
        file_formatter = logging.Formatter("%(asctime)s [%(levelname)s] %(message)s", datefmt="%Y-%m-%d %H:%M:%S")
        file_handler.setFormatter(file_formatter)
        logger.addHandler(file_handler)

    logger.propaget = False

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
    # ---------------------------------------------------------------------------------------------------------------
    def __init__(self, viz):
        """Initializes ParamStateMachine."""
        logger.info("[INIT] =================================================  initializing ParamStateMachine.")
        self.viz = viz  #  External visualization module (if any)

        #  Set up configuration settings
        self.safe_state      = "READY"
        self.number_of_tries = 1  # Number of times to retry failing function execution

        #  Initialize resettable state variables
        self._initialize_state()

        self._lock                 = asyncio.Lock()
        self._pending_updates_lock = asyncio.Lock()

        #  Run consistency check last to ensure everything is properly set up
        logger.info("[INIT] ParamStateMachine initialization complete.")
        self.verify_consistency()

    # ---------------------------------------------------------------------------------------------------------------
    def _initialize_state(self):
        """Initializes or resets all state-tracking variables."""

        #  Core state tracking
        self.states            = set()
        self.valid_states      = set(["READY"])  #  Ensure `run()` has valid states
        self.param_to_state    = {}
        self.state_sequences   = {}
        self.state_priorities  = {}
        self.state_transitions = {}
        self.pending_updates   = set()
        self.execution_graph   = nx.DiGraph()

        #  Ensure safe startup state is properly reset
        self.safe_state    = "READY"
        self.current_state = self.safe_state

        #  Reset execution queue properly
        self.execution_queue  = asyncio.Queue()
        self.running          = False
        self.active_task      = None
        self.trigger_function = None

        #  Ensure `recovery_sequence` is fully reset
        self.recovery_sequence = []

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
        for param_name in watched_params and self.trigger_function is not None:
            self.viz.param.unwatch(self.trigger_function, param_name)
        self.trigger_function = None

        logger.info(f"[WATCH REMOVED] Unset watches for params: {watched_params}")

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

        for param_name, param_obj in param_collection.items():
            if isinstance(param_obj, param.Action):
                setattr(self.viz, param_name, functools.partial(self.trigger_function, param_name))
            else:
                self.viz.param.watch(functools.partial(self.trigger_function, param_name), param_name)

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
    def _add_param(self, param_name, state):
        """Registers a parameter with an initial state and ensures state registration."""

        # Validate parameter name
        if not isinstance(param_name, str) or not param_name:
            logger.error(f"[INVALID PARAM] Cannot register parameter '{param_name}'. Must be a valid string.")
            return False

        # Validate state
        if not isinstance(state, str) or not state:
            logger.error(f"[INVALID STATE] Cannot register parameter '{param_name}' with state '{state}'. Must be a valid string.")
            return False

        # Ensure the state exists before adding the parameter to it
        if not self._ensure_state_exists(state):
            logger.error(f"[STATE ERROR] Unable to register '{param_name}' to unknown state '{state}'.")
            return False

        # Ensure param_name is initialized in param_to_state
        if param_name not in self.param_to_state:
            self.param_to_state[param_name] = {}

        # Check if the param is already registered with this state
        if state in self.param_to_state[param_name]:
            logger.debug(f"Parameter '{param_name}' is already in state '{state}'. No action needed.")
            return True  # Ignore duplicate registration

        # the entries of dict param_to_state[param_name] are not currently used.
        #     it has been kept to allow later use for tracking various statistics, etc.
        self.param_to_state[param_name][state] = True

        logger.info(f"[SUCCESS] Parameter '{param_name}' registered with state '{state}'.")
        return True

    # ---------------------------------------------------------------------------------------------------------------
    def _update_execution_graph(self, param, start_state, function_sequence):
        """Updates the execution graph, removing outdated edges and adding new ones."""

        if not function_sequence:
            logger.warning(f"[GRAPH UPDATE] No functions provided for ({param}, {start_state}).")
            return

        #  Remove old edges for this (param, start_state) before updating
        self._remove_execution_chain(param, start_state)

        #  Ensure all functions exist as nodes
        for step in function_sequence:
            if isinstance(step, list):  #  Parallel execution group
                for func in step:
                    self.execution_graph.add_node(func)
            else:
                self.execution_graph.add_node(step)

        #  Add new edges while handling parallel execution
        new_edges = 0
        prev_func = None

        for step in function_sequence:
            if isinstance(step, list):  #  Parallel execution
                for func in step:
                    if prev_func and not self.execution_graph.has_edge(prev_func, func):
                        self.execution_graph.add_edge(prev_func, func)
                        new_edges += 1
                prev_func = step  # Store parallel group as previous step
            else:  #  Sequential execution
                if prev_func and not self.execution_graph.has_edge(prev_func, step):
                    self.execution_graph.add_edge(prev_func, step)
                    new_edges += 1
                prev_func = step  # Store last function

        #  Logging update summary
        if new_edges > 0:
            logger.info(f"[GRAPH UPDATE] {new_edges} new edges added for ({param}, {start_state}).")
        else:
            logger.debug(f"[GRAPH UPDATE] No new edges added for ({param}, {start_state}); all connections existed.")

    # ---------------------------------------------------------------------------------------------------------------
    def _remove_execution_chain(self, param, start_state):
        """Removes execution chain edges from the graph to maintain integrity."""

        if (param, start_state) not in self.state_sequences:
            logger.debug(f"[GRAPH CLEANUP] No execution chain found for ({param}, {start_state}). Nothing to remove.")
            return

        #  Identify and remove all edges for the given execution chain
        edges_to_remove = list(self.execution_graph.edges((param, start_state)))

        if edges_to_remove:
            self.execution_graph.remove_edges_from(edges_to_remove)
            logger.info(f"[GRAPH CLEANUP] Removed {len(edges_to_remove)} edges for ({param}, {start_state}).")

    # ---------------------------------------------------------------------------------------------------------------
    def _register_transition(self, param, start_state, function_sequence, end_state, priority):
        """Registers a state transition and ensures cleanup of previous execution chains."""

        transition_key = (param, start_state)

        # Validate function sequence: Ensure it is a list of strings
        if not isinstance(function_sequence, list) or (function_sequence and not all(isinstance(func, str) for func in function_sequence)):
            logger.error(f"[INVALID SEQUENCE] Function sequence for ('{param}', '{start_state}') is invalid.")

            # Cleanup orphaned execution chains
            if transition_key in self.state_sequences:
                logger.warning(f"[CLEANUP] Removing orphaned execution chain for ('{param}', '{start_state}').")
                del self.state_sequences[transition_key]

            if param in self.param_to_state and start_state in self.param_to_state[param]:
                logger.warning(f"[CLEANUP] Removing orphaned parameter '{param}' from state '{start_state}'.")
                del self.param_to_state[param][start_state]

                # If `param` has no other states left, remove it completely
                if not self.param_to_state[param]:
                    del self.param_to_state[param]

            return False  # Indicate transition registration failure

        # Cleanup previous execution graph
        logger.info(f"[GRAPH CLEANUP] Cleaning up old dependencies for ('{param}', '{start_state}').")
        self._cleanup_execution_graph(param, start_state)

        # Register new transition
        self.state_sequences[transition_key] = {
            "functions": function_sequence,
            "next_state": end_state,
            "priority": priority
        }
        self.state_transitions[transition_key] = end_state

        # Ensure functions exist before checking for missing ones
        for func in function_sequence:
            self.execution_graph.add_node(func)  # Ensures function exists in graph before validation

        # Check for missing functions
        missing_functions = [func for func in function_sequence if func not in self.execution_graph]
        if missing_functions:
            for missing_func in missing_functions:
                logger.warning(f"[MISSING FUNCTION] '{missing_func}' not found in execution graph.")

        num_edges_before = len(self.execution_graph.edges)

        # Ensure every function in sequence is connected in execution graph
        if function_sequence:
            for i in range(len(function_sequence) - 1):
                if not self.execution_graph.has_edge(function_sequence[i], function_sequence[i + 1]):
                    self.execution_graph.add_edge(function_sequence[i], function_sequence[i + 1])
            if not self.execution_graph.has_edge(function_sequence[-1], end_state):
                self.execution_graph.add_edge(function_sequence[-1], end_state)
        else:
            if not self.execution_graph.has_edge(start_state, end_state):
                self.execution_graph.add_edge(start_state, end_state)

        num_edges_after = len(self.execution_graph.edges)
        edges_added     = num_edges_after - num_edges_before

        if edges_added > 0:
            logger.info(f"[GRAPH UPDATE] {edges_added} new edges added to execution graph.")
        else:
            logger.debug("[GRAPH UPDATE] No new edges added; all connections existed.")

        logger.info(f"[SUCCESS] Execution chain for ('{param}', '{start_state}') → '{end_state}' registered with priority {priority}.")
        return True  # Indicate successful registration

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
    def _ensure_state_exists(self, state):
        """Ensures that a state is properly registered within the system."""

        if not isinstance(state, str) or not state:
            logger.error(f"[INVALID STATE] Cannot ensure state '{state}'. Must be a valid string.")
            return False

        if state in self.states:
            logger.debug(f"State '{state}' already exists. No action needed.")
            return True  #  State already exists, so no need to modify

        #  Register new state only if it's truly missing
        self.states.add(state)
        logger.info(f"[STATE ADDED] Registered new state: '{state}'.")

        return True

    # ---------------------------------------------------------------------------------------------------------------
    def _cleanup_execution_graph(self, param, start_state):
        """Removes old execution graph dependencies when an execution chain is overwritten."""

        transition_key = (param, start_state)

        if transition_key not in self.state_sequences:
            return  # No cleanup needed if transition does not exist

        old_functions = self.state_sequences[transition_key].get("functions", [])
        next_state = self.state_sequences[transition_key].get("next_state")

        # Ensure old function sequence exists before attempting to remove edges
        if old_functions:
            for i in range(len(old_functions) - 1):
                if self.execution_graph.has_edge(old_functions[i], old_functions[i + 1]):
                    self.execution_graph.remove_edge(old_functions[i], old_functions[i + 1])

            # Ensure the last function in sequence is disconnected from `next_state`
            if next_state and self.execution_graph.has_edge(old_functions[-1], next_state):
                self.execution_graph.remove_edge(old_functions[-1], next_state)

        # Remove orphaned function nodes
        for func in old_functions:
            if func in self.execution_graph and self.execution_graph.degree(func) == 0:
                self.execution_graph.remove_node(func)

        # Also check start_state
        if start_state in self.execution_graph and self.execution_graph.degree(start_state) == 0:
            self.execution_graph.remove_node(start_state)

        # Also check next_state (in case it became orphaned)
        if next_state and next_state in self.execution_graph and self.execution_graph.degree(next_state) == 0:
            self.execution_graph.remove_node(next_state)

        # Remove any orphaned nodes in the execution graph
        orphaned_nodes = [node for node in self.execution_graph.nodes if self.execution_graph.degree(node) == 0]
        for node in orphaned_nodes:
            self.execution_graph.remove_node(node)

        logger.info(f"[GRAPH CLEANUP] Removed old dependencies for ('{param}', '{start_state}').")

    # ---------------------------------------------------------------------------------------------------------------
    def _remove_param(self, param, start_state):
        """Removes a specific (param, start_state) pair from the state machine."""

        #  Ensure the parameter exists
        if param not in self.param_to_state:
            logger.warning(f"[REMOVAL WARNING] Attempted to remove non-existent parameter '{param}'.")
            return False  #  Exit early

        #  Ensure `start_state` exists for this parameter before trying to remove it
        if start_state not in self.param_to_state[param]:
            logger.warning(f"[REMOVAL WARNING] Attempted to remove ('{param}', '{start_state}'), but state not found.")
            return False  #  Exit early

        #  Remove only the specific state for the given param
        del self.param_to_state[param][start_state]

        #  If `param` has no more states left, remove it entirely
        if not self.param_to_state[param]:
            del self.param_to_state[param]
            logger.info(f"[REMOVE PARAM] '{param}' completely removed from state machine.")

        #  Remove associated state transitions
        transition_key = (param, start_state)
        if transition_key in self.state_transitions:
            del self.state_transitions[transition_key]

        if transition_key in self.state_sequences:
            del self.state_sequences[transition_key]

        #  Only remove `start_state` if **no other parameters** reference it
        state_still_used = any(start_state in states for states in self.param_to_state.values())
        if not state_still_used:
            self._remove_state(start_state)

        logger.info(f"[REMOVAL SUCCESS] Removed '{param}' from state '{start_state}'.")
        return True  #  Indicate successful removal

    # ---------------------------------------------------------------------------------------------------------------
    def _remove_state(self, state):
        """Removes a state from the system, ensuring all dependencies are cleared."""

        if state not in self.states:
            logger.warning(f"[REMOVE SKIP] State '{state}' does not exist. Skipping removal.")
            return False  #  Exit early if the state does not exist

        logger.info(f"[REMOVE STATE] Removing state '{state}' from the system.")

        #  Remove from `self.states`
        self.states.discard(state)

        #  Remove from `valid_states`
        self.valid_states.discard(state)

        #  Remove related state transitions
        self.state_transitions = {
            key: value for key, value in self.state_transitions.items() if key[1] != state
        }

        #  Remove associated function sequences
        self.state_sequences = {
            key: value for key, value in self.state_sequences.items() if key[1] != state
        }

        #  Remove from `param_to_state`
        params_to_remove = [param for param, states in self.param_to_state.items() if state in states]
        for param in params_to_remove:
            del self.param_to_state[param][state]
            if not self.param_to_state[param]:  #  Remove empty param entries
                del self.param_to_state[param]

        #  Remove state from the execution graph
        if state in self.execution_graph:
            self.execution_graph.remove_node(state)
            logger.debug(f"[GRAPH UPDATE] Removed '{state}' from execution graph.")

        logger.info(f"[REMOVE COMPLETE] Successfully removed state '{state}'.")
        return True

    # ---------------------------------------------------------------------------------------------------------------
    def add_execution_chain(self, param, start_state=None, function_sequence=None, end_state=None, priority=None):
        """Registers an execution chain for a given parameter and start state.
           Ensures cleanup occurs if validation fails."""

        start_state       = start_state if start_state else "READY"
        end_state         = end_state if end_state else start_state
        priority          = priority if priority else 0
        function_sequence = function_sequence if function_sequence else []

        if isinstance(function_sequence, str):
            function_sequence = [function_sequence]

        #  Prevent invalid transitions (same state, no function)
        if start_state == end_state and not function_sequence:
            logger.error(f"[PROVISIONING ERROR] Invalid transition ({param}, {start_state}) → {end_state}: No function sequence and no state change.")
            return False

        #  Ensure `start_state` is registered before proceeding
        if not self._add_param(param, start_state):
            return False

        #  Tentatively add transition to state_sequences
        self.state_sequences[(param, start_state)] = {
            "functions": function_sequence,
            "next_state": end_state,
            "priority": priority
        }

        #  Validate execution chain
        if not self._validate_execution_chain(param, start_state):
            logger.error(f"[PROVISIONING ERROR] Execution chain validation failed for ('{param}', '{start_state}').")
            self._cleanup_failed_chain(param, start_state)  #  Perform cleanup
            return False

        self._register_transition(param, start_state, function_sequence, end_state, priority)

        #  Update execution graph
        self._update_execution_graph(param, start_state, function_sequence)

        logger.info(f"[SUCCESS] Execution chain for (param='{param}', state='{start_state}') → '{end_state}' registered with priority {priority}.")
        return True

    # ---------------------------------------------------------------------------------------------------------------
    def _cleanup_failed_chain(self, param, start_state):
        """Removes a failed execution chain attempt while preserving a consistent state.

        - Only removes the `start_state` entry from `param_to_state`.
        - Removes `param` entirely only if no states remain.
        """

        #  Remove only the specific transition from `state_sequences`
        if (param, start_state) in self.state_sequences:
            del self.state_sequences[(param, start_state)]

        #  Remove only `start_state` from `param_to_state[param]`
        if param in self.param_to_state and start_state in self.param_to_state[param]:
            del self.param_to_state[param][start_state]

            #  If `param` has no remaining states, remove it completely
            if not self.param_to_state[param]:
                del self.param_to_state[param]
                logger.info(f"[CLEANUP] Removed parameter '{param}' entirely since it had no remaining states.")

        logger.warning(f"[CLEANUP] Removed failed execution chain for ('{param}', '{start_state}').")

    # ---------------------------------------------------------------------------------------------------------------
    async def param_changed(self, param_name):
        """Handles parameter change and enqueues possible execution. run() looks up current state to decide!"""
        logger.debug(f"[PARAM CHANGE] Detected change in parameter '{param_name}'.")

        if param_name not in self.param_to_state:
            logger.warning(f"[IGNORE] Unknown parameter: '{param_name}'. No action taken.")
            return

        # Prevent duplicate enqueues
        if param_name in self.execution_queue._queue:
            logger.debug(f"[SKIP] '{param_name}' is already in the queue. Avoiding duplicate execution.")
            return

        await self.execution_queue.put(param_name)
        logger.info(f"[QUEUED] Execution for '{param_name}' has been added to the queue.")

        # Initiate execution cycle if not running
        if not self.running:
            logger.debug("[RUN] Initiating execution cycle.")
            self.active_task = asyncio.create_task(self.run())
        else:
            logger.debug("[RUN] Execution already in progress, queued update.")

    # ---------------------------------------------------------------------------------------------------------------
    async def run(self):
        """Executes function sequences while ensuring recovery only occurs for invalid system states or failed executions."""

        if self.running:
            logger.debug("[RUN] Already running. Exiting.")
            return

        try:
            async with self._lock:
                logger.debug("[LOCK] Execution lock acquired.")
                self.running = True

                while not self.execution_queue.empty():
                    param_name = await self.execution_queue.get()
                    logger.info(f"[PROCESSING] Handling '{param_name}'.")

                    #  Ensure system state is valid
                    if not hasattr(self, "valid_states") or self.current_state not in self.valid_states:
                        logger.error(f"[ERROR] Invalid system state '{self.current_state}'. Triggering recovery.")
                        await self._execute_recovery_sequence()

                        #  Move to a safe fallback state
                        self.current_state = getattr(self, "safe_state", "READY")
                        logger.info(f"[RECOVERY SUCCESS] System moved to safe state: '{self.current_state}'.")
                        continue  #  Skip further execution and process next parameter

                    #  Find the corresponding transition for (param, system state)
                    transition_key = (param_name, self.current_state)

                    if transition_key not in self.state_sequences:
                        logger.warning(f"[SKIP] No transition defined for ('{param_name}', '{self.current_state}'). Skipping execution.")
                        continue  #  Do nothing and move to the next item

                    transition_data = self.state_sequences[transition_key]
                    function_sequence = transition_data.get("functions", [])
                    end_state = transition_data.get("next_state", self.current_state)

                    if function_sequence:
                        try:
                            await self._execute_function_sequence(function_sequence, param_name)
                            logger.debug(f"[EXECUTION COMPLETE] Function sequence finished for '{param_name}'.")
                        except Exception as e:
                            logger.error(f"[ERROR] Execution failed for '{param_name}': {e}")
                            await self._execute_recovery_sequence()  #  Trigger recovery on failure

                    #  Update state tracking
                    self.param_to_state[param_name] = {
                        "current_state": end_state,
                        #"last_transition": (self.current_state, end_state),  #  Store as tuple instead of string
                        #"execution_count": self.param_to_state.get(param_name, {}).get("execution_count", 0) + 1,
                        #"last_execution_time": datetime.datetime.utcnow().isoformat()
                    }

                    self.current_state = end_state  #  Update system-wide state
                    async with self._pending_updates_lock:
                        self.pending_updates.discard(param_name)

                    logger.info(f"[STATE UPDATE] '{param_name}' moved to system state '{self.current_state}'.")
                    self.execution_queue.task_done()

                logger.info(f"[RUN COMPLETE] Execution cycle finished.")

        except Exception as e:
            logger.critical(f"[FATAL] Execution error: {e}")
            await self._execute_recovery_sequence()  #  Ensure recovery runs on fatal errors

        finally:
            self.running = False
            self.active_task = None
            logger.info("[RUN END] Execution finished. Resetting state.")

    # ---------------------------------------------------------------------------------------------------------------
    async def _execute_function_sequence(self, function_sequence, param_name):
        """Executes a function sequence with explicit support for parallel execution groups and retry logic."""
        logger.info(f"[EXECUTE] Running {param_name}: {function_sequence}")
        print(f"EGB   [EXECUTE] Running {param_name}: {function_sequence}")

        if not function_sequence:
            logger.info(f"[EXECUTION PASS] No functions to execute for '{param_name}'.")
            return

        logger.info(f"[START] Executing function sequence for '{param_name}': {function_sequence}")

        executed_functions = []
        failed_function = None
        retry_limit = self.number_of_tries  # Set retry limit

        for step in function_sequence:
            step = [step] if not isinstance(step, list) else step  #  Convert single function calls to a list

            parallel_tasks = []
            for func_name in step:
                #  Ensure function exists in `self.viz`
                func = getattr(self.viz, func_name, None)

                if func is None or not callable(func):
                    logger.error(f"[MISSING FUNCTION] '{func_name}' not found in 'self.viz'. Aborting sequence.")
                    failed_function = func_name
                    break  # Stop execution immediately

                logger.debug(f"[EXECUTE] Scheduling function: {func_name}")
                parallel_tasks.append(self._execute_with_retries(func_name, func))  #  Pass correct function reference

            if failed_function:
                break  # Stop execution immediately if any function is missing

            try:
                await asyncio.gather(*parallel_tasks)  #  Run functions in parallel
                executed_functions.extend(step)
                logger.info(f"[SUCCESS] Execution complete: {step}")
            except Exception as e:
                failed_function = step
                logger.error(f"[EXECUTION ERROR] Functions {step} failed: {e}")
                break  # Stop execution on failure

        #  Trigger recovery if execution failed
        if failed_function:
            logger.warning(f"[ABORT] Function '{failed_function}' failed. Running recovery for '{param_name}'.")
            await self._execute_recovery_sequence(param_name)

        #  Ensure cleanup of `pending_updates`
        async with self._pending_updates_lock:
            self.pending_updates.discard(param_name)

        return {"executed": executed_functions, "failed": failed_function}

    # ---------------------------------------------------------------------------------------------------------------
    async def _execute_with_retries(self, function_name, param_name, max_retries=None):
        """
        Executes a function with a specified number of retries upon failure.

        If `max_retries` is None, it defaults to `self.number_of_tries`.

        If all retries fail, the function triggers `_handle_execution_error()`.

        Args:
            function_name (str): The name of the function to execute.
            param_name (str): The parameter triggering execution.
            max_retries (int, optional): Maximum retry attempts. Defaults to `self.number_of_tries`.

        Returns:
            bool: True if execution succeeds, False if all retries fail.
        """

        logger = logging.getLogger("ParamStateMachine")

        max_retries = max_retries if max_retries is not None else self.number_of_tries
        retry_count = 0

        while retry_count < max_retries:
            func = getattr(self.viz, function_name, None) or getattr(self, function_name, None)

            if not func or not callable(func):
                logger.error(f"[EXECUTION ERROR] Function '{function_name}' not found or not callable.")
                break  # Invalid function, stop retries

            try:
                result = func()
                if asyncio.iscoroutine(result):  # Handle async functions
                    await result

                logger.info(f"[SUCCESS] Function '{function_name}' executed successfully on attempt {retry_count + 1}.")
                return True  #  Function executed successfully

            except Exception as e:
                retry_count += 1
                logger.warning(f"[RETRY {retry_count}/{max_retries}] Function '{function_name}' failed: {e}")

                if retry_count >= max_retries:
                    logger.critical(f"[EXECUTION FAILED] '{function_name}' failed after {max_retries} attempts.")
                    await self._handle_execution_error(e, function_name)
                    return False  # ❌ Execution ultimately failed

        return False  # ❌ Should not reach here unless all retries failed

    # ---------------------------------------------------------------------------------------------------------------
    def register_error_handler(self, handler_func):
        """Registers a custom error handler function.

        The function must be an async callable that accepts:
          - function_name (str): Name of the function that failed
          - error (Exception): The exception raised
          - Returns (bool): True if handled, False if not

        Example:
        async def my_handler(function_name, error):
            return True  # Indicate that the error was resolved

        state_machine.register_error_handler(my_handler)
        """

        if not callable(handler_func):
            raise TypeError("[ERROR HANDLER] The provided error handler is not callable.")

        if not asyncio.iscoroutinefunction(handler_func):
            raise TypeError("[ERROR HANDLER] The error handler must be an async function.")

        self.error_handler = handler_func
        logger.info("[ERROR HANDLER] Custom error handler successfully registered.")

    # ---------------------------------------------------------------------------------------------------------------
    async def _execute_recovery_sequence(self):
        """Executes the global recovery sequence to restore the system to a known good state."""

        if not self.recovery_sequence:
            logger.error("[RECOVERY MISSING] No global recovery sequence defined. System state may be inconsistent.")
            return False

        logger.info(f"[RECOVERY START] Running recovery sequence: {self.recovery_sequence}")

        for func_name in self.recovery_sequence:
            func = getattr(self.viz, func_name, None) or getattr(self, func_name, None)

            if not func or not callable(func):
                logger.error(f"[RECOVERY SKIP] Function '{func_name}' not found or not callable. Skipping.")
                continue  #  Skip missing recovery steps

            for attempt in range(1, self.number_of_tries + 1):
                try:
                    logger.info(f"[RECOVERY ATTEMPT] {attempt}/{self.number_of_tries} for '{func_name}'")
                    result = func()
                    if asyncio.iscoroutine(result):
                        await result  #  Await async functions

                    logger.info(f"[RECOVERY SUCCESS] '{func_name}' executed successfully.")
                    break  #  Stop retrying on success

                except Exception as e:
                    logger.warning(f"[RECOVERY ERROR] '{func_name}' failed: {e} (Attempt {attempt}/{self.number_of_tries})")

        logger.info("[RECOVERY COMPLETE] Recovery sequence finished.")
        return True

    # ---------------------------------------------------------------------------------------------------------------
    async def _fallback_recovery(self, param_name):
        """Attempts a fallback recovery if the standard recovery sequence fails."""

        logger.warning(f"[FALLBACK RECOVERY] Performing system reset for '{param_name}'.")

        try:
            #  Reset parameter to default state
            self.param_to_state[param_name] = {"READY": True}
            self.pending_updates.discard(param_name)

            logger.info(f"[FALLBACK SUCCESS] System reset to safe state for '{param_name}'.")

        except Exception as e:
            logger.critical(f"[FATAL] Fallback recovery failed for '{param_name}': {e}")

    # ---------------------------------------------------------------------------------------------------------------
    async def _handle_execution_error(self, error, function_name=None):
        """Handles execution errors by logging details and attempting global recovery sequence."""

        function_name = function_name if function_name else "Unknown Function"

        #  Step 1: Log the error
        error_type = type(error).__name__
        error_traceback = traceback.format_exc()
        logger.critical(f"[EXECUTION ERROR] Function: {function_name} | Error: {error_type}: {error}")
        logger.debug(f"[TRACEBACK] {error_traceback}")

        #  Step 2: Attempt to execute recovery function(s)
        if not hasattr(self, "recovery_sequence") or not self.recovery_sequence:
            logger.warning("[RECOVERY] No recovery sequence defined. Execution will not be retried.")
            return

        logger.info("[RECOVERY] Initiating global recovery sequence.")

        for recovery_func in self.recovery_sequence:
            func = getattr(self.viz, recovery_func, None) or getattr(self, recovery_func, None)

            if not func or not callable(func):
                logger.warning(f"[RECOVERY SKIP] Function '{recovery_func}' not found or not callable. Skipping.")
                continue  #  Skip missing functions

            retries = 0
            while retries < self.number_of_tries:
                try:
                    logger.info(f"[RECOVERY ATTEMPT] ({retries + 1}/{self.number_of_tries}) Executing '{recovery_func}'")

                    result = func()
                    if asyncio.iscoroutine(result):
                        await result  #  Await async recovery functions

                    logger.info(f"[RECOVERY SUCCESS] Function '{recovery_func}' executed successfully.")
                    return  #  Stop after first successful recovery

                except Exception as recovery_error:
                    retries += 1
                    logger.error(f"[RECOVERY ERROR] Function '{recovery_func}' failed: {recovery_error} (Attempt {retries}/{self.number_of_tries})")

                    if retries == self.number_of_tries:
                        logger.critical(f"[RECOVERY FAILED] '{recovery_func}' failed after {self.number_of_tries} attempts.")

        #  Step 3: If all recovery attempts fail, log a final failure message
        logger.critical("[RECOVERY] All recovery attempts failed. System may require manual intervention.")

    # ---------------------------------------------------------------------------------------------------------------
    def set_recovery_sequence(self, recovery_sequence):
        """Sets the global recovery sequence for execution error handling."""

        #  Step 1: Validate input type
        if not isinstance(recovery_sequence, list):
            logger.error(f"[RECOVERY ERROR] Expected a list for recovery sequence, got {type(recovery_sequence).__name__}: {recovery_sequence}")
            return False  #  Exit early

        #  Step 2: Validate each function in the recovery sequence
        validated_functions = []
        for func in recovery_sequence:
            if not isinstance(func, str):
                logger.error(f"[VALIDATION ERROR] Expected function name as string, got {type(func).__name__}: {func}")
                return False  #  Exit if invalid function type

            if func in validated_functions:
                logger.warning(f"[DUPLICATE WARNING] Function '{func}' appears multiple times in the recovery sequence.")

            validated_functions.append(func)

        #  Step 3: Log before overwriting the existing recovery sequence
        if hasattr(self, "recovery_sequence") and self.recovery_sequence:
            logger.warning(f"[RECOVERY OVERWRITE] Overwriting existing recovery sequence: {self.recovery_sequence} → {recovery_sequence}")

        #  Step 4: Store the validated recovery sequence
        self.recovery_sequence = validated_functions
        logger.info(f"[RECOVERY SET] Recovery sequence successfully defined: {self.recovery_sequence}")

        return True

    # ---------------------------------------------------------------------------------------------------------------
    def reset_state_machine(self):
        """Resets the entire state machine to its initial state."""

        logger = logging.getLogger("ParamStateMachine")
        logger.info("[RESET] Resetting state machine...")

        self._unset_param_triggers()  #  First remove old watchers

        #  Ensure `recovery_sequence` is cleared explicitly
        self.recovery_sequence.clear()

        #  Clear execution graph
        self.execution_graph.clear()
        logger.debug("[RESET] Execution graph cleared.")

        #  Remove all registered states
        for state in list(self.states):  # Use list() to prevent iteration issues while modifying
            self._remove_state(state)

        #  Reset all state variables using `_initialize_state()`
        self._initialize_state()

        logger.info("[RESET COMPLETE] State machine successfully reset.")

    # ---------------------------------------------------------------------------------------------------------------
    def save_configuration_to_file(self, file_path):
        """Saves the current state machine to a JSON file, including support for nested function sequences."""
        logger.info(f"[SAVE] Saving state machine to file: {file_path}")

        try:
            state_data = {
                "state_transitions": {
                    f"{k[0]}|{k[1]}": v for k, v in self.state_transitions.items() if isinstance(k, tuple)
                },
                "param_to_state": self.param_to_state,
                "state_priorities": self.state_priorities,
                "state_sequences": {
                    f"{k[0]}|{k[1]}": {
                        "functions": v.get("functions", []),  #  Supports nested lists
                        "end_state": v.get("end_state", k[1]),  # Preserve default
                        "priority": v.get("priority", 0)
                    } for k, v in self.state_sequences.items() if isinstance(k, tuple)
                },
                "execution_graph": list(self.execution_graph.edges()),
                "recovery_sequence": self.recovery_sequence,
                "trigger_function": self.trigger_function
            }

            with open(file_path, "w") as f:
                json.dump(state_data, f, indent=4)

            logger.info(f"[SAVE SUCCESS] State machine successfully saved to '{file_path}'.")

        except Exception as e:
            logger.critical(f"[SAVE ERROR] Failed to save state machine to '{file_path}': {e}", exc_info=True)

    # ---------------------------------------------------------------------------------------------------------------
    def load_configuration_from_file(self, filename):
        """Loads state machine configuration from a file and validates integrity, including support for nested function sequences."""

        try:
            with open(filename, "r") as file:
                data = json.load(file)

            logger.info(f"[LOAD] Loading state machine from '{filename}'...")

            # ✅ Reset state machine before loading
            self.reset_state_machine()

            # ✅ Load state transitions (convert keys back to tuples)
            self.state_transitions.update({
                tuple(key.split("|")): value for key, value in data.get("state_transitions", {}).items()
            })

            # ✅ Load function sequences (convert keys back to tuples)
            self.state_sequences.update({
                tuple(key.split("|")): {
                    "functions": value.get("functions", []),  # Supports nested lists
                    "end_state": value.get("end_state", key.split("|")[1]),  # Preserve default
                    "priority": value.get("priority", 0)
                } for key, value in data.get("state_sequences", {}).items()
            })

            # ✅ Restore state priorities
            self.state_priorities.update(data.get("state_priorities", {}))

            # ✅ Restore execution graph
            self.execution_graph.clear()
            for edge in data.get("execution_graph", []):
                self.execution_graph.add_edge(*tuple(edge))  # ✅ Ensure edges are tuples

            # ✅ Restore execution chains properly
            for (param, start_state), sequence in self.state_sequences.items():
                functions = sequence.get("functions", [])
                end_state = sequence.get("end_state", start_state)
                priority = sequence.get("priority", 0)  # Ensure priority is restored

                if not isinstance(functions, list):
                    logger.error(f"[LOAD ERROR] Invalid function sequence format for ({param}, {start_state}). Expected list.")
                    continue  # Skip invalid entries

                # Supports new function sequence format with nested lists
                self.add_execution_chain(param, start_state, functions, end_state, priority=priority)

            self.setup_param_triggers()  # Reapply watches dynamically after loading

            # ✅ Restore trigger function
            trigger_function_name = data.get("trigger_function", None)
            if trigger_function_name:
                self.trigger_function = getattr(self, trigger_function_name, None)

                if self.trigger_function is None:
                    logger.warning(f"[WARNING] Trigger function '{trigger_function_name}' not found. Skipping.")

            # ✅ Restore recovery sequence if available
            self.recovery_sequence = data.get("recovery_sequence", [])

            logger.info("[LOAD COMPLETE] State machine loaded successfully.")
            return True  # Indicate success

        except (FileNotFoundError, json.JSONDecodeError, ValueError, KeyError, TypeError) as e:
            logger.critical(f"[LOAD ERROR] Failed to load state machine from '{filename}': {e}")
            return False  # Handle failure gracefully

    # ---------------------------------------------------------------------------------------------------------------
    # EGB DO WE NEED THIS? FIX
    def debug_execution_flow(self):
        """Logs the execution flow structure for debugging purposes."""

        logger.info("[DEBUG FLOW] Execution flow analysis started.")

        # Log graph details
        node_count = len(self.execution_graph.nodes())
        edge_count = len(self.execution_graph.edges())
        logger.debug(f"[GRAPH INFO] Execution graph has {node_count} nodes and {edge_count} edges.")

        # Log each transition dependency
        if edge_count == 0:
            logger.warning("[GRAPH EMPTY] No execution dependencies found.")

        for start, end in self.execution_graph.edges():
            logger.debug(f"[DEPENDENCY] {start} → {end}")

        logger.info("[DEBUG FLOW COMPLETE] Execution flow analysis finished.")

    # ---------------------------------------------------------------------------------------------------------------
    def debug_console(self):
        """Launches an interactive debug console."""
        print("\nEnter 'exit' to quit the debug console.")
        while True:
            cmd = input("Debug> ").strip().lower()
            if cmd == "exit":
                break
            elif cmd == "states":
                print(f"Current State: {self.current_state}")
            elif cmd == "params":
                print(f"Parameters: {self.param_to_state}")
            elif cmd == "graph":
                self.debug_execution_flow()
            else:
                print("Unknown command. Try: states, params, graph, exit.")  # Fix: Ensured valid commands


    # ---------------------------------------------------------------------------------------------------------------
    def show_state_machine(self, html=True):
        """Generates a properly formatted Markdown or HTML representation of the state machine,
           ensuring function sequences reference `self.viz` member functions correctly.
        """

        if html:
            output = ["<h3>State Machine Overview</h3>", "<ul style='list-style-type:none;'>"]

            for param in sorted(self.param_to_state.keys()):
                output.append(f"<li><strong>{param}</strong><ul>")  # Bold parameter name

                transitions = [
                    ((p, s), self.state_sequences[(p, s)])
                    for (p, s) in sorted(self.state_sequences.keys())
                    if p == param
                ]

                if not transitions:
                    output.append("<li><i>No transitions available</i></li>")
                else:
                    for (p, start_state), sequence in transitions:
                        end_state = sequence.get("end_state", start_state)
                        function_names = sequence.get("functions", [])
                        priority = sequence.get("priority", 0)

                        #  Check if functions exist in `self.viz`
                        function_str = []
                        for func in function_names:
                            func_exists = hasattr(self.viz, func) and callable(getattr(self.viz, func, None))
                            if func_exists:
                                function_str.append(f"<code>{func}</code>")
                            else:
                                function_str.append(f"<span style='color:red;'><code>{func} ❌</code></span>")

                        function_display = ", ".join(function_str) if function_str else "<i>No Actions</i>"

                        #  Append transition details with HTML formatting
                        output.append(
                            f"<li>➡️ <b>{start_state}</b> → [{function_display}] → <b>{end_state}</b> (<i>{priority}</i>)</li>"
                        )

                output.append("</ul></li>")  # Close inner list

            output.append("</ul>")  # Close outer list
            return "\n".join(output)  # Join with newlines for readability

        #  Non-HTML (Markdown/Text) output
        output = ["# State Machine Overview\n"]

        #  Handle recovery sequence first
        if self.recovery_sequence:
            output.append("## Recovery Sequence\n")
            for func in self.recovery_sequence:
                output.append(f"├── 🔄 `{func}`")
            output.append("")  # Ensure spacing

        #  Process all registered parameters
        param_keys = sorted(self.param_to_state.keys())
        for i, param in enumerate(param_keys):
            is_last_param = (i == len(param_keys) - 1)
            param_prefix = "└──" if is_last_param else "├──"
            output.append(f"{param_prefix} **{param}**")

            # Retrieve transitions for the current param
            transitions = [
                ((p, s), self.state_sequences[(p, s)])
                for (p, s) in sorted(self.state_sequences.keys())
                if p == param
            ]

            if not transitions:
                output.append("│  └── *(No transitions available)*\n")
                continue

            for j, ((p, s), sequence) in enumerate(transitions):
                is_last_transition = (j == len(transitions) - 1)
                transition_prefix = "└──" if is_last_transition else "├──"
                function_names = sequence.get("functions", [])
                end_state = sequence.get("end_state", s)
                priority = sequence.get("priority", 0)

                #  Check if functions exist in `self.viz`
                function_str = []
                for func in function_names:
                    func_exists = hasattr(self.viz, func) and callable(getattr(self.viz, func, None))
                    if func_exists:
                        function_str.append(f"`{func}`")
                    else:
                        function_str.append(f"`{func} ❌`")  # Mark invalid functions

                function_display = ", ".join(function_str) if function_str else "`No Actions`"

                #  Maintain proper indentation & vertical bar alignment
                if is_last_param:
                    output.append(f"   {transition_prefix} `{s}` → {function_display} → `{end_state}` ({priority})")
                else:
                    output.append(f"│  {transition_prefix} `{s}` → {function_display} → `{end_state}` ({priority})")

        return "\n".join(output)

    # ---------------------------------------------------------------------------------------------------------------
    def _format_function_sequence(self, function_sequence, indent_level=0):
        """Formats function sequences, handling nested lists for parallel execution visualization."""

        if not function_sequence:
            return "∅ (No Functions)"

        if isinstance(function_sequence, str):
            return function_sequence  # Single function

        if isinstance(function_sequence, list):
            formatted_list = []
            for step in function_sequence:
                if isinstance(step, list):  #  Parallel execution
                    formatted_list.append(f"[{', '.join(step)}]")  # Brackets for parallel functions
                else:
                    formatted_list.append(step)  # Single function

            return " → ".join(formatted_list)

        return "(Invalid Sequence Format)"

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
