import asyncio
import logging
import networkx as nx
import json
import traceback
from datetime import datetime

# ===================================================================================================================
# Structured Logging Setup (Writes to state_machine.log)
# -------------------------------------------------------------------------------------------------------------------
def log_exception(exception, msg=""):
    """Logs exceptions with stack trace."""
    logger.critical(f"{msg} | {str(exception)}")
    logger.critical(traceback.format_exc())
# -------------------------------------------------------------------------------------------------------------------
def setup_logging():
    """Configures structured logging for state transitions."""
    import sys

    logger = logging.getLogger("ParamStateMachine")
    logger.setLevel(logging.DEBUG)

    if logger.hasHandlers():
        logger.handlers.clear()

    file_handler = logging.FileHandler("state_machine.log", mode="w")
    file_handler.setLevel(logging.DEBUG)
    file_formatter = logging.Formatter("%(asctime)s [%(levelname)s] %(message)s", datefmt="%Y-%m-%d %H:%M:%S")
    file_handler.setFormatter(file_formatter)
    logger.addHandler(file_handler)

    console_handler = logging.StreamHandler(sys.stdout)
    console_formatter = logging.Formatter("[%(levelname)s] %(message)s")
    console_handler.setLevel(logging.DEBUG)
    console_handler.setFormatter(console_formatter)
    logger.addHandler(console_handler)

    logging.basicConfig(format="%(levelname)s: %(message)s", level=logging.DEBUG, force=True)

    return logger


logger = setup_logging()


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
    class State:
        """Defines the finite states of the execution process."""
        INIT         = 0
        IDLE         = 1
        RUNNING      = 2
        ERROR        = 3
        FINAL_RENDER = 4
    # ---------------------------------------------------------------------------------------------------------------
    def __init__(self, viz):
        """Initializes ParamStateMachine."""
        self.viz                 = viz
        self.param_to_state      = {}
        self.state_sequences     = {}
        self.state_priorities    = {}
        self.state_transitions   = {}
        self.pending_updates     = set()
        self.custom_states       = {}
        self.execution_graph     = nx.DiGraph()
        self._lock               = asyncio.Lock()
        self.current_state       = self.State.INIT
        self.recovery_chain      = []
        self.running             = False
        self.execution_queue     = asyncio.Queue()

        self.verify_consistency()

        # Debug log to verify attribute setup
        logger.info("[INIT] ParamStateMachine initialized.")
        logger.debug(f"[INIT] Execution graph created. Nodes: {len(self.execution_graph.nodes())} | Edges: {len(self.execution_graph.edges())}")
        logger.debug(f"[INIT] State dictionaries initialized with {len(self.param_to_state)} parameters.")

        # List all member functions (IC Compliance: Indented by 4 spaces)
        methods = [method for method in dir(self) if callable(getattr(self, method)) and not method.startswith("__")]
        logger.debug("[INIT] Available member functions:")
        for method in sorted(methods):
            logger.debug(f"    {method}")  # IC Compliance: Indented by 4 spaces

        logger.info("[INIT] ParamStateMachine initialization complete.")
    # ---------------------------------------------------------------------------------------------------------------
    def _validate_parameter(self, param, function_errors):
        """Ensures the parameter is registered and logs an error if missing."""
        if param not in self.param_to_state:
            if param in self.state_sequences:  # Auto-registered parameters are valid
                logger.info(f"[INFO] Parameter '{param}' was auto-registered. No action needed.")
                return True

            logger.error(f"[PROVISIONING ERROR] Parameter '{param}' is not registered.")
            function_errors.append(param)
            return False
        return True

    # ---------------------------------------------------------------------------------------------------------------
    def _validate_transition(self, param, invalid_transitions):
        """Ensures a valid transition exists for the parameter's state."""
        start_state = self.param_to_state[param]
        transition_key = (param, start_state)

        if transition_key not in self.state_transitions:
            if param in self.state_sequences:  # Allow auto-registered params without transitions
                logger.warning(f"[INFO] Parameter '{param}' has no explicit transition but was auto-registered.")
                return True

            logger.error(f"[PROVISIONING ERROR] No transition defined for '{param}' from '{start_state}'.")
            invalid_transitions.append(param)
            return False

        return True

    # ---------------------------------------------------------------------------------------------------------------
    def _validate_execution_chain(self, param, execution_issues, function_errors):
        """Ensures the execution sequence is valid for the given parameter."""
        start_state = self.param_to_state[param]
        execution_chain = self.state_sequences.get(start_state, {}).get("functions", [])

        if not isinstance(execution_chain, list):
            logger.error(f"[PROVISIONING ERROR] Execution sequence is not a list for state '{start_state}'.")
            execution_issues.append(param)
            return

        for func in execution_chain:
            if not isinstance(func, str):
                logger.error(f"[PROVISIONING ERROR] Function name '{func}' should be a string.")
                function_errors.append(func)
                continue

            if not hasattr(self, func) or not callable(getattr(self, func)):
                logger.error(f"[PROVISIONING ERROR] Function '{func}' is not callable or does not exist.")
                function_errors.append(func)

    # ---------------------------------------------------------------------------------------------------------------
    def _finalize_consistency_check(self, missing_states, invalid_transitions, execution_issues, function_errors):
        """Logs results and determines if provisioning succeeded or failed."""
        if missing_states or invalid_transitions or execution_issues or function_errors:
            logger.warning(
                f"[PROVISIONING FAILED] {len(missing_states)} missing states, "
                f"{len(invalid_transitions)} invalid transitions, "
                f"{len(execution_issues)} execution issues, "
                f"{len(function_errors)} function errors."
            )
            return False

        logger.info("[PROVISIONING SUCCESS] All state transitions and function sequences are valid.")
        return True

    # ---------------------------------------------------------------------------------------------------------------
    def verify_consistency(self, param_name=None):
        """
        Validates that all necessary transitions, execution sequences, and functions exist.

        If a specific parameter is given, it ensures that the parameter's provisioning is correct.

        Returns:
            bool: True if checks pass, False otherwise.
        """
        logger.info("[PROVISIONING CHECK] Verifying system consistency.")

        missing_states = []
        invalid_transitions = []
        execution_issues = []
        function_errors = []

        parameters_to_check = [param_name] if param_name else self.param_to_state.keys()

        for param in parameters_to_check:
            if not self._validate_parameter(param, function_errors):
                continue  # Skip further checks if the parameter is invalid

            if not self._validate_transition(param, invalid_transitions):
                continue  # Skip further checks if the transition is invalid

            self._validate_execution_chain(param, execution_issues, function_errors)

        return self._finalize_consistency_check(missing_states, invalid_transitions, execution_issues, function_errors)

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

        # Check if the parameter is already registered with the same state
        if param_name in self.param_to_state:
            if self.param_to_state[param_name] == state:
                logger.debug(f"[INFO] Parameter '{param_name}' is already registered with state '{state}'. No action needed.")
                return True  # Ignore duplicate registration
            else:
                logger.warning(f"[WARNING] Parameter '{param_name}' is already registered with state '{self.param_to_state[param_name]}'. Overwriting with '{state}'.")

        # Register parameter
        logger.debug(f"[ADD PARAM] Attempting to register parameter '{param_name}' with state '{state}'.")
        self.param_to_state[param_name] = state
        self._ensure_state_exists(state)

        logger.info(f"[SUCCESS] Parameter '{param_name}' registered with state '{state}'.")
        return True
    # ---------------------------------------------------------------------------------------------------------------
    def _update_execution_graph(self, function_sequence):
        """Updates the execution graph with a new sequence of function calls."""
        if not function_sequence:
            logger.warning("[GRAPH UPDATE] No functions provided for execution graph update.")
            return

        # Ensure all functions exist as nodes in a single pass
        for func in function_sequence:
            if func not in self.execution_graph:
                self.execution_graph.add_node(func)

        # Add edges between consecutive functions
        for funcA, funcB in zip(function_sequence, function_sequence[1:]):
            self.execution_graph.add_edge(funcA, funcB)
            logger.debug(f"[GRAPH UPDATE] Added edge: {funcA} → {funcB}")

    # ---------------------------------------------------------------------------------------------------------------
    def _register_transition(self, param, start_state, function_sequence, end_state, priority):
        """Registers a state transition for a parameter."""

        if not self._validate_parameter(param, []):
            return False

        if not self._validate_transition(param, []):
            return False

        self.state_transitions[(param, start_state)] = end_state
        self.state_sequences[start_state] = {
            "end_state": end_state,
            "functions": function_sequence,
            "priority": priority
        }

        logger.debug(f"[TRANSITION REGISTRATION] Defined transition for ('{param}', '{start_state}') → '{end_state}' with execution chain: {function_sequence}.")
        return True

    # ---------------------------------------------------------------------------------------------------------------
    def _validate_function_sequence(self, function_sequence):
        """Ensures all functions exist and are callable."""

        for func in function_sequence:
            if not isinstance(func, str):
                logger.error(f"[INVALID FUNCTION] Expected string function name, got {type(func).__name__}.")
                return False

            if not hasattr(self, func) or not callable(getattr(self, func)):
                logger.error(f"[INVALID FUNCTION] Function '{func}' is not callable or does not exist.")
                return False
        return True

    # ---------------------------------------------------------------------------------------------------------------
    def _ensure_state_exists(self, state):
        """Ensures the given state exists in state_sequences."""
        if state not in self.state_sequences:
            logger.warning(f"[AUTO-REGISTER] State '{state}' was missing. Adding it.")
            self.state_sequences[state] = {"functions": [], "priority": 0, "end_state": state}

    # ---------------------------------------------------------------------------------------------------------------
    def add_execution_chain(self, param, start_state, function_sequence, end_state=None, priority=0):
        """Registers an execution chain for a given parameter and start state."""

        # Ensure parameter is registered successfully
        if not self._add_param(param, start_state):
            return False

        # Ensure states exist
        self._ensure_state_exists(start_state)
        if not end_state:
            end_state = start_state
        else:
            self._ensure_state_exists(end_state)

        # Register transition
        self._register_transition(param, start_state, function_sequence, end_state or start_state, priority)

        # Update execution graph
        self._update_execution_graph(function_sequence)

        return True

    # ---------------------------------------------------------------------------------------------------------------
    async def param_changed(self, param_name):
        """Handles parameter change and enqueues execution."""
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
        """Executes function sequences for queued updates."""

        logger.debug(f"[RUN] Entering run(). self.running: {self.running}")

        if self.running:
            logger.debug("[RUN] Already running. Exiting.")
            return

        self.running = True  # Correctly set after confirming run execution

        try:
            logger.debug("[LOCK] Attempting to acquire execution lock.")
            async with self._lock:
                logger.debug("[LOCK] Execution lock acquired.")
                logger.info(f"[RUN] Processing queued updates. Queue size: {self.execution_queue.qsize()}")

                while not self.execution_queue.empty():
                    param_name = await self.execution_queue.get()
                    logger.debug(f"[QUEUE] Dequeued parameter: {param_name}. Remaining queue: {list(self.execution_queue._queue)}")

                    if param_name not in self.param_to_state:
                        logger.warning(f"[SKIP] Invalid or removed parameter '{param_name}'. Skipping execution.")
                        continue

                    start_state = self.param_to_state[param_name]
                    transition_key = (param_name, start_state)
                    function_sequence = self.state_sequences.get(transition_key, {}).get("functions", [])

                    end_state = self.state_sequences.get(transition_key, {}).get("end_state", start_state)
                    logger.debug(f"[TRANSITION] Checking transition for '{param_name}' (Start: {start_state}, End: {end_state})")

                    if function_sequence:
                        logger.info(f"[EXECUTION] Starting function sequence for '{param_name}': {function_sequence}")

                        try:
                            await self._execute_function_sequence(function_sequence)
                            logger.debug(f"[EXECUTION COMPLETE] Function sequence finished for '{param_name}'.")

                        except Exception as e:
                            logger.error(f"Function sequence failed for '{param_name}'. Triggering recovery.")
                            logger.critical(f"Execution error: {str(e)}")

                            await self._handle_execution_error(param_name)
                            logger.debug(f"[RECOVERY] Recovery initiated for '{param_name}'.")
                            return

                    else:
                        logger.info(f"[NO EXECUTION] No function sequence for '{param_name}', transitioning to '{end_state}'.")

                    self.current_state = end_state
                    self.param_to_state[param_name] = end_state  # Track parameter state
                    logger.info(f"[STATE UPDATE] '{param_name}' moved to state '{self.current_state}'.")

                    self.execution_queue.task_done()
                    logger.debug(f"[QUEUE] Execution task completed for '{param_name}'. Remaining queue: {self.execution_queue.qsize()}.")

                logger.info(f"[RUN COMPLETE] Execution cycle finished. Final state: {self.current_state}.")

        except Exception as e:
            logger.critical(f"Execution error: {str(e)}")
            await self._handle_execution_error(None)
            logger.debug("[ERROR HANDLING] Recovery process initiated.")

        finally:
            self.running = False
            self.active_task = None
            logger.info(f"[RUN END] Execution finished. Resetting state. Final state: {self.current_state}.")

    # ---------------------------------------------------------------------------------------------------------------
    def define_param_transition(self, param_name, start_state, end_state=None, function_sequence=None, priority=0):
        """Defines a state transition for a specific parameter with its unique function sequence."""

        if param_name is None or start_state is None:
            logger.error(f"Invalid transition definition: param={param_name}, start_state={start_state}")
            return

        logger.debug(f"[TRANSITION] Defining transition for (param='{param_name}', start_state='{start_state}') → '{end_state or start_state}'.")

        if function_sequence is None:
            function_sequence = []
        if end_state is None:
            end_state = start_state

        key = (param_name, start_state)

        self.state_transitions[(param_name, start_state)] = end_state
        self.param_to_state[param_name] = start_state
        self.state_priorities[param_name] = priority

        # Store transition with (param, start_state) key
        self.state_sequences[key] = {"functions": function_sequence, "end_state": end_state, "priority": priority}

        logger.info(f"[TRANSITION REGISTERED] '{param_name}' ({start_state} → {end_state}) via {function_sequence} (Priority: {priority}).")

    # ---------------------------------------------------------------------------------------------------------------
    async def _execute_function_sequence(self, function_sequence):
        """Executes a sequence of visualization update functions asynchronously."""

        logger.info(f"[START] Executing function sequence: {function_sequence}")
        logger.debug(f"Executing function sequence: {function_sequence}")

        # 🔍 DEBUG ADDED: Ensure function_sequence is a list
        if not isinstance(function_sequence, list):
            logger.error(f"function_sequence is not a list! Found: {type(function_sequence)} - Value: {function_sequence}")
            return

        executed_functions = []
        for func_name in function_sequence:
            logger.debug(f"Checking function: {func_name}")
            # 🔍 DEBUG ADDED: Ensure func_name is a string
            if not isinstance(func_name, str):
                logger.error(f"Invalid function name type: {type(func_name)} - Value: {func_name}")
                continue

            func = getattr(self.viz, func_name, None) or getattr(self, func_name, None)
            # 🔍 DEBUG ADDED: Log available functions before checking existence
            logger.debug(f"Available functions in self.viz: {dir(self.viz)}")
            logger.debug(f"Available functions in self: {dir(self)}")


            if func is None:
                logger.error(f"Function '{func_name}' does not exist. Skipping execution.")

                continue

            if not callable(func):
                logger.warning(f"Function '{func_name}' is not callable. Skipping execution.")

                continue

            try:
                logger.debug(f"[EXECUTE] About to call function: {func_name}")

                result = func()

                logger.debug(f"[EXECUTE] Finished calling: {func_name}")
                # 🔍 DEBUG ADDED: Log return type of function
                logger.debug(f"Function '{func_name}' returned type: {type(result)}")

                if asyncio.iscoroutine(result):
                    await result  # Await async functions

                executed_functions.append(func_name)  #  Append only if execution was successful
                logger.info(f"[SUCCESS] Executed function: {func_name}")

            except Exception as e:
                logger.critical(f"Execution error in function: {func_name} | {e}", exc_info=True)

        logger.info(f"[COMPLETE] Function sequence execution finished. Executed: {executed_functions}")

    # ---------------------------------------------------------------------------------------------------------------
    async def _handle_execution_error(self, error, function_name=None):
        """Handles execution errors and attempts recovery."""

        try:
            raise error        # Re-raise the error to ensure traceback captures it
        except Exception:
            function_name = function_name if function_name else "Unhandled execution error"
            error_traceback = traceback.format_exc()
            logger.error( f"Executing recovery function: {function_name}: {error}\n[TRACEBACK] Full error details:\n{error_traceback}")

        if not self.recovery_chain:
            logger.info("[RECOVERY] No recovery sequence defined. Execution will not be retried.")
            return

        logger.info("[RECOVERY] Initiating recovery sequence.")

        for recovery_func in self.recovery_chain:
            func = getattr(self.viz, recovery_func, None)

            if not callable(func):
                logger.warning(f"Recovery function '{recovery_func}' not found or is not callable in visualization module. Skipping.")
                continue

            try:
                logger.info(f"[RECOVERY] Executing '{recovery_func}'")
                await func() if asyncio.iscoroutinefunction(func) else func()
            except Exception as recovery_error:
                logger.critical(f"[RECOVERY ERROR] Failed '{recovery_func}': {recovery_error}", exc_info=True)

        logger.info("[RECOVERY COMPLETE] Recovery process finished.")

    async def _old__handle_execution_error(self, error, function_name=None):
        """Handles errors encountered during function execution asynchronously."""

        logger.info("[START] Handling execution error")

        # Log the error occurrence
        if function_name:
            logger.debug("Entering _handle_execution_error before logging error.")
            logger.error(
                f"Function '{function_name}' encountered an execution error: {error}",
                exc_info=error if isinstance(error, BaseException) else None
            )
        else:
            logger.error(f"Unhandled execution error: {error}", exc_info=True)

        logger.debug("[TRACEBACK] Full error details:\n" + traceback.format_exc())

        # Recovery process if a recovery chain exists
        if self.recovery_chain:
            logger.info("[RECOVERY] Initiating recovery sequence.")
            try:
                for recovery_func in self.recovery_chain:
                    logger.debug(f"Available recovery functions: {dir(self.viz)}")

                    if hasattr(self.viz, recovery_func):
                        func = getattr(self.viz, recovery_func)
                        logger.debug(f"Found recovery function: {func}")

                        if callable(func):
                            logger.debug(f"[RECOVERY] Executing recovery function: {recovery_func}")
                            if asyncio.iscoroutinefunction(func):
                                await func()  # Await async functions
                            else:
                                func()  # Call normal functions
                        else:
                            logger.warning(f"Recovery function '{recovery_func}' is not callable. Skipping.")
                    else:
                        logger.warning(f"Recovery function '{recovery_func}' not found in visualization module.")

                logger.info("[RECOVERY COMPLETE] Recovery sequence executed successfully.")

            except Exception as recovery_error:
                logger.critical(f"Recovery sequence failed: {recovery_error}", exc_info=True)

        else:
            logger.info("[RECOVERY] No recovery sequence defined. Execution will not be retried.")

    # ---------------------------------------------------------------------------------------------------------------
    def set_recovery_chain(self, param, fallback_state=None):
        """Defines a recovery state for a given parameter."""

        if not self._validate_parameter(param, []):
            logger.error(f"[ERROR] Invalid parameter: '{param}'. Cannot set recovery chain.")
            return False

        if fallback_state and not self._validate_transition(param, fallback_state):
            logger.error(f"[ERROR] Invalid recovery state: '{fallback_state}' for '{param}'.")
            return False

        self.recovery_states[param] = fallback_state
        logger.info(f"[SUCCESS] Recovery state set for '{param}' → '{fallback_state}'.")
        return True

    # ---------------------------------------------------------------------------------------------------------------
    def save_to_file(self, file_path):
        """Saves the current state machine to a JSON file."""

        logger.info(f"[SAVE] Saving state machine to file: {file_path}")

        try:
            state_data = {
                "state_transitions": self.state_transitions,
                "param_to_state": self.param_to_state,
                "state_priorities": self.state_priorities,
                "state_sequences": self.state_sequences,
                "recovery_chain": self.recovery_chain
            }

            with open(file_path, "w") as f:
                json.dump(state_data, f, indent=4)

            logger.info(f"[SAVE SUCCESS] State machine successfully saved to '{file_path}'.")

        except Exception as e:
            logger.critical(f"[SAVE ERROR] Failed to save state machine to '{file_path}': {e}", exc_info=True)

    # ---------------------------------------------------------------------------------------------------------------
    @classmethod
    def load_from_file(self, file_path):
        """Loads the state machine from a JSON file."""

        logger.info(f"[LOAD] Loading state machine from file: {file_path}")

        try:
            with open(file_path, "r") as f:
                state_data = json.load(f)

            # Log before applying state data
            logger.debug(f"[LOAD DEBUG] Loaded state data from '{file_path}': {state_data}")

            self.state_transitions = state_data.get("state_transitions", {})
            self.param_to_state    = state_data.get("param_to_state", {})
            self.state_priorities  = state_data.get("state_priorities", {})
            self.state_sequences   = state_data.get("state_sequences", {})
            self.recovery_chain    = state_data.get("recovery_chain", [])

            logger.info(f"[LOAD SUCCESS] State machine successfully loaded from '{file_path}'.")

        except FileNotFoundError:
            logger.error(f"[LOAD ERROR] File '{file_path}' not found.")
        except json.JSONDecodeError:
            logger.critical(f"[LOAD ERROR] Failed to parse JSON from '{file_path}'.", exc_info=True)
        except Exception as e:
            logger.critical(f"[LOAD ERROR] Unexpected error while loading from '{file_path}': {e}", exc_info=True)

    # ---------------------------------------------------------------------------------------------------------------
    def validate_transitions(self):
        """Validates all defined state transitions and execution sequences for consistency."""

        logger.info("[VALIDATION] Starting transition validation.")

        invalid_transitions = []

        for (param, start_state), end_state in self.state_transitions.items():
            # Log each transition being checked
            logger.debug(f"[VALIDATION CHECK] '{param}': {start_state} → {end_state}")

            if end_state not in self.state_sequences:
                logger.error(f"[INVALID TRANSITION] '{param}': {start_state} → {end_state} (End state undefined).")
                invalid_transitions.append((param, start_state, end_state))

            # Validate function execution sequence
            execution_chain = self.state_sequences.get(start_state, {}).get("functions", [])
            if not isinstance(execution_chain, list):
                logger.warning(f"[INVALID] Execution sequence is not a list for state '{start_state}'.")
                return False

            for func in execution_chain:
                if not isinstance(func, str):
                    logger.warning(f"[INVALID] Function name should be a string: {func}")
                    return False

        if invalid_transitions:
            logger.warning(f"[VALIDATION FAILED] {len(invalid_transitions)} invalid transitions found.")
            for param, start, end in invalid_transitions:
                logger.debug(f"[INVALID] '{param}': {start} → {end} (End state not found).")
            return False
        else:
            logger.info("[VALIDATION SUCCESS] All transitions and function sequences are valid.")
            return True

    # ---------------------------------------------------------------------------------------------------------------
    # EGB FIX  need to add graphviz output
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
#        state_machine.save_to_file("state_machine.json")
#        print("\nState machine saved.")
#
#        loaded_state_machine = ParamStateMachine.load_from_file("state_machine.json")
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
