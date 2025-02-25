import asyncio
import logging
import networkx as nx   # EGB FIX: better data structure?
import json
import heapq
import traceback
from datetime import datetime

# ===================================================================================================================
# Structured Logging Setup (Writes to state_machine.log)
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
# -------------------------------------------------------------------------------------------------------------------
logger = setup_logging()
# -------------------------------------------------------------------------------------------------------------------
def log_exception(exception, msg=""):
    """Logs exceptions with stack trace."""
    logger.critical(f"{msg} | {str(exception)}")  #  Now works because logger is already initialized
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
    class State:
        """Defines the finite states of the execution process. Not the states used to define transitions"""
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
        #logger.info("[INIT] ParamStateMachine initialized.")
        #logger.debug(f"[INIT] Execution graph created. Nodes: {len(self.execution_graph.nodes())} | Edges: {len(self.execution_graph.edges())}")
        #logger.debug(f"[INIT] State dictionaries initialized with {len(self.param_to_state)} parameters.")

        # List all member functions (IC Compliance: Indented by 4 spaces)
        #methods = [method for method in dir(self) if callable(getattr(self, method)) and not method.startswith("__")]
        #logger.debug("[INIT] Available member functions:")
        #for method in sorted(methods):
        #   logger.debug(f"    {method}")  # IC Compliance: Indented by 4 spaces

        logger.info("[INIT] ParamStateMachine initialization complete.")
    # ---------------------------------------------------------------------------------------------------------------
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

        start_state    = self.param_to_state[param]
        transition_key = (param, start_state)

        #  Check if parameter has a valid transition
        has_transition = transition_key in self.state_transitions

        #  Check if parameter has an execution sequence
        has_execution_sequence = transition_key in self.state_sequences and bool(self.state_sequences[transition_key]["functions"])

        if not has_transition and not has_execution_sequence:
            logger.warning(f"Parameter '{param}' has neither a defined transition nor an execution sequence.")
            function_errors.append(param)
            return False

        logger.info(f"[VALIDATION PASS] Parameter '{param}' is correctly registered and configured.")
        return True
    # ---------------------------------------------------------------------------------------------------------------
    def _validate_transition(self, param, invalid_transitions):
        """Ensures a valid transition exists for the parameter's state."""

        if param not in self.param_to_state:
            logger.error(f"Parameter '{param}' not registered in state machine.")
            invalid_transitions.append(param)
            return False  # Prevents further execution if param is missing

        start_state = self.param_to_state[param]
        transition_key = (param, start_state)

        # Explicitly check if transition exists
        if transition_key not in self.state_transitions:
            if param in self.state_sequences:  # Allow auto-registered params
                logger.warning(f"Parameter '{param}' has no explicit transition but was auto-registered.")
                return True  # Doesn't fail, just warns

            logger.error(f"[PROVISIONING ERROR] No transition defined for '{param}' from '{start_state}'.")
            invalid_transitions.append(param)
            return False  # Clean exit without crashing

        return True  #  Safe return if the transition exists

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
                logger.debug(f"Parameter '{param_name}' is already registered with state '{state}'. No action needed.")
                return True  # Ignore duplicate registration
            else:
                logger.warning(f"Parameter '{param_name}' is already registered with state '{self.param_to_state[param_name]}'. Overwriting with '{state}'.")

        # Register parameter
        logger.debug(f"[ADD PARAM] Attempting to register parameter '{param_name}' with state '{state}'.")
        self.param_to_state[param_name] = state
        self._ensure_state_exists(state)

        logger.info(f"[SUCCESS] Parameter '{param_name}' registered with state '{state}'.")
        return True
    # ---------------------------------------------------------------------------------------------------------------
    def _update_execution_graph(self, function_sequence):
        """Updates the execution graph with a new sequence of function calls, preventing duplicate edges."""
        if not function_sequence:
            logger.warning("[GRAPH UPDATE] No functions provided for execution graph update.")
            return

        # Ensure all functions exist as nodes
        for func in function_sequence:
            if func not in self.execution_graph:
                self.execution_graph.add_node(func)

        #  Only add edges if they don’t already exist
        new_edges = 0
        for funcA, funcB in zip(function_sequence, function_sequence[1:]):
            if not self.execution_graph.has_edge(funcA, funcB):
                self.execution_graph.add_edge(funcA, funcB)
                new_edges += 1  #  Track new edges added

        #  Avoid excessive logging
        if new_edges > 0:
            logger.info(f"[GRAPH UPDATE] {new_edges} new edges added to execution graph.")
        else:
            logger.debug("[GRAPH UPDATE] No new edges added; all connections existed.")

    # ---------------------------------------------------------------------------------------------------------------
    def _register_transition(self, param, start_state, function_sequence, end_state, priority):
        """Registers a state transition and ensures cleanup of previous execution chains."""

        transition_key = (param, start_state)

        #  Validate function sequence: Ensure it is a list of strings
        if not isinstance(function_sequence, list) or (function_sequence and not all(isinstance(func, str) \
                   for func in function_sequence)):

            logger.error(f"[INVALID SEQUENCE] Function sequence for param '{param}' and state '{start_state}' is invalid.")

            #  If validation fails, remove the param and start state to prevent orphaned entries
            if transition_key in self.state_sequences:
                logger.warning(f"[CLEANUP] Removing orphaned execution chain for (param='{param}', state='{start_state}').")
                del self.state_sequences[transition_key]
            if param in self.param_to_state and self.param_to_state[param] == start_state:
                logger.warning(f"[CLEANUP] Removing orphaned parameter '{param}' from state '{start_state}'.")
                del self.param_to_state[param]

            return False  # Indicate transition registration failure

        #  Cleanup previous execution graph
        logger.info(f"[GRAPH CLEANUP] Cleaning up old dependencies for (param='{param}', state='{start_state}').")
        self._cleanup_execution_graph(param, start_state)

        #  Register new transition
        self.state_sequences[transition_key] = {
            "functions": function_sequence,
            "end_state": end_state,
            "priority": priority
        }
        self.state_transitions[transition_key] = end_state

        # <<< logger: Check for missing functions before adding edges
        missing_functions = [func for func in function_sequence if func not in self.execution_graph]
        if missing_functions:
            for missing_func in missing_functions:
                logger.warning(f"[MISSING FUNCTION] '{missing_func}' not found in execution graph.")
        num_edges_before = len(self.execution_graph.edges)  # for informative logger message
        # logger >>>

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

        # <<< logger informative logger message
        num_edges_after = len(self.execution_graph.edges)
        edges_added = num_edges_after - num_edges_before

        if edges_added > 0:
            logger.info(f"[GRAPH UPDATE] {edges_added} new edges added to execution graph.")
        else:
            logger.debug("[GRAPH UPDATE] No new edges added; all connections existed.")
        # logger >>>>

        logger.info(f"[SUCCESS] Execution chain for (param='{param}', state='{start_state}') → '{end_state}' registered with priority {priority}.")
        return True  # Indicate successful registration

    # ---------------------------------------------------------------------------------------------------------------
    def _validate_function_sequence(self, function_sequence):
        """Ensures all functions exist and are callable."""
        if function_sequence is None or len(function_sequence) == 0:
            return True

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
            self.state_sequences[state] = {"functions": [], "priority": 0, "end_state": state }

    # ---------------------------------------------------------------------------------------------------------------
    def _cleanup_execution_graph(self, param, start_state):
        """Removes old execution graph dependencies when an execution chain is overwritten."""
    
        transition_key = (param, start_state)
        if transition_key not in self.state_sequences:
            return
    
        old_functions = self.state_sequences[transition_key]["functions"]
    
        # Remove edges
        for i in range(len(old_functions) - 1):
            if self.execution_graph.has_edge(old_functions[i], old_functions[i + 1]):
                self.execution_graph.remove_edge(old_functions[i], old_functions[i + 1])
    
        if old_functions:
            end_state = self.state_sequences[transition_key]["end_state"]
            if self.execution_graph.has_edge(old_functions[-1], end_state):
                self.execution_graph.remove_edge(old_functions[-1], end_state)
    
        # Remove orphaned function nodes
        for func in old_functions:
            if func in self.execution_graph and self.execution_graph.degree(func) == 0:
                self.execution_graph.remove_node(func)
    
        # Also check start_state
        if start_state in self.execution_graph and self.execution_graph.degree(start_state) == 0:
            self.execution_graph.remove_node(start_state)
    
        logger.warning(f"[GRAPH CLEANUP] Removed old dependencies for ({param}, {start_state}).")

    # ---------------------------------------------------------------------------------------------------------------
    def _remove_param(self, param, start_state):
        """Removes a specific (param, start_state) transition, but keeps other states intact."""

        transition_key = (param, start_state)

        # Remove only this specific transition
        if transition_key in self.state_transitions:
            del self.state_transitions[transition_key]

        if transition_key in self.state_sequences:
            del self.state_sequences[transition_key]

        # If the param has no remaining state mappings, safely remove from param_to_state
        if not any(k[0] == param for k in self.state_transitions.keys()):
            self.param_to_state.pop(param, None)  # Safely remove without KeyError

        logger.info(f"[REMOVE PARAM] Removed ({param}, {start_state}) transition, leaving other states intact.")

    # ---------------------------------------------------------------------------------------------------------------
    def add_execution_chain(self, param, start_state=None, function_sequence=None, end_state=None, priority=None):
        """Registers an execution chain for a given parameter and start state."""

        start_state       = start_state       if start_state       else "READY"
        end_state         = end_state         if end_state         else start_state
        priority          = priority          if priority          else 0
        function_sequence = function_sequence if function_sequence else []

        # Ensure parameter, start_state is registered successfully
        if not self._add_param(param, start_state):
            return False

        self._ensure_state_exists(end_state)

        if not self._register_transition(param, start_state, function_sequence, end_state, priority):
            logger.error(f"Failed to register transition: ({param}, {start_state}) → {end_state}")
            self._remove_param(param,start_state)  # Clean up param if transition fails
            return False

        # Update execution graph
        self._update_execution_graph(function_sequence)

        logger.info(f"[SUCCESS] Execution chain for (param='{param}', state='{start_state}') → '{end_state}' registered with priority {priority}.")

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
        """Executes function sequences for queued updates, processing high-priority tasks first."""

        #  Early exit to avoid unnecessary lock contention
        if self.running:
            logger.debug("[RUN] Already running. Exiting.")
            return

        try:
            logger.debug("[RUN] Attempting to acquire execution lock.")
            async with self._lock:
                logger.debug("[LOCK] Execution lock acquired.")

                logger.info(f"[RUN] Processing queued updates. Queue size: {self.execution_queue.qsize()}")

                self.running = True

                #  Convert execution queue to priority queue (min-heap)
                task_queue = []
                while not self.execution_queue.empty():
                    param_name = await self.execution_queue.get()
                    priority = self.state_priorities.get(param_name, 0)  #  Default priority = 0
                    heapq.heappush(task_queue, (-priority, param_name))  #  Higher priority executes first

                while task_queue:
                    _, param_name = heapq.heappop(task_queue)

                    logger.debug(f"[QUEUE] Dequeued parameter: {param_name}. Remaining queue size: {len(task_queue)}")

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
                            return  #  Ensure function exits on critical failure

                    else:
                        logger.info(f"[NO EXECUTION] No function sequence for '{param_name}', transitioning to '{end_state}'.")

                    #  Update state tracking
                    self.current_state = end_state
                    self.param_to_state[param_name] = end_state
                    logger.info(f"[STATE UPDATE] '{param_name}' moved to state '{self.current_state}'.")

                    self.execution_queue.task_done()
                    logger.debug(f"[QUEUE] Execution task completed for '{param_name}'. Remaining tasks: {len(task_queue)}.")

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

        if not function_sequence:
            logger.info(f"[EXECUTION PASS] state transition. No functions to execute")
            return

        logger.info(f"[START] Executing function sequence: {function_sequence}")

        executed_functions = []
        failed_functions = []

        for func_name in function_sequence:
            func = getattr(self.viz, func_name, None) or getattr(self, func_name, None)

            if func is None:
                logger.error(f"[MISSING FUNCTION] '{func_name}' not found in visualization or state machine. Skipping.")
                failed_functions.append(func_name)
                continue  #  Skip missing functions safely

            if not callable(func):
                logger.warning(f"[NON-CALLABLE] '{func_name}' exists but is not callable. Skipping execution.")
                failed_functions.append(func_name)
                continue  #  Skip non-callable functions safely

            try:
                logger.debug(f"[EXECUTE] Calling function: {func_name}")

                result = func()  #  Call function normally
                if asyncio.iscoroutine(result):
                    await result  #  Await async functions

                executed_functions.append(func_name)  #  Track successful execution
                logger.info(f"[SUCCESS] Executed function: {func_name}")

            except Exception as e:
                logger.error(f"[FUNCTION ERROR] Execution failed for '{func_name}': {str(e)}")
                failed_functions.append(func_name)
                await self._handle_execution_error(e, func_name)

        if executed_functions:
            logger.info(f"[EXECUTION COMPLETE] {len(executed_functions)} functions executed successfully: {executed_functions}")

        if failed_functions:
            logger.warning(f"[EXECUTION WARN] {len(failed_functions)} functions failed: {failed_functions}")

        return {"executed": executed_functions, "failed": failed_functions}  #  Return structured response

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
    async def _execute_recovery(self, function_name):
        """Executes the default recovery procedure if no error handler is available."""

        if not self.recovery_chain:
            logger.warning("[RECOVERY] No recovery sequence defined. Execution will not be retried.")
            return

        logger.info("[RECOVERY] Initiating default recovery sequence.")

        for recovery_func in self.recovery_chain:
            func = getattr(self.viz, recovery_func, None)

            if not callable(func):
                logger.warning(f"Recovery function '{recovery_func}' not found or is not callable. Skipping.")
                continue

            try:
                logger.info(f"[RECOVERY] Executing '{recovery_func}'")
                await func() if asyncio.iscoroutinefunction(func) else func()
            except Exception as recovery_error:
                logger.critical(f"[RECOVERY ERROR] Failed '{recovery_func}': {recovery_error}", exc_info=True)

            logger.info("[RECOVERY COMPLETE] Recovery process finished.")

    # ---------------------------------------------------------------------------------------------------------------
    async def _handle_execution_error(self, error, function_name=None):
        """Handles execution errors by logging details and attempting recovery."""
        
        function_name = function_name if function_name else "Unknown Function"
        
        #  Step 1: Log the error
        error_type = type(error).__name__
        error_traceback = traceback.format_exc() 
        logger.critical(f"Execution error in function: {function_name} | {error}")
        logger.debug(f"[TRACEBACK] {error_traceback}")
        
        #  Step 2: Attempt to execute recovery function(s)
        if self.recovery_chain:
            logger.info("[RECOVERY] Initiating default recovery sequence.")
            for recovery_func in self.recovery_chain:
                func = getattr(self.viz, recovery_func, None)
                
                if not func or not callable(func):
                    logger.warning(f"Recovery function '{recovery_func}' not found or is not callable in visualization module. Skipping.")
                    continue  # ❌ Skip missing functions
                
                try:
                    logger.info(f"[RECOVERY] Executing '{recovery_func}'")
                    result = func()  # Call function normally
                    if asyncio.iscoroutine(result):
                        await result  # Await async functions
                    logger.info(f"[RECOVERY COMPLETE] Recovery function '{recovery_func}' executed successfully.")
                    return  # ✅ Stop after first successful recovery
                except Exception as recovery_error:
                    logger.critical(f"[CRITICAL] [RECOVERY ERROR] Failed '{recovery_func}': {recovery_error}")
        
        #  Step 3: If no valid recovery sequence exists, log and exit
        logger.info("[RECOVERY] No recovery sequence defined. Execution will not be retried.")

    # ---------------------------------------------------------------------------------------------------------------
    def set_recovery_chain(self, recovery_sequence):
        """Sets the recovery chain sequence for execution error handling."""

        # Validate input type
        if not isinstance(recovery_sequence, list):
            logger.error(f"[RECOVERY ERROR] Expected a list for recovery chain, got {type(recovery_sequence).__name__}: {recovery_sequence}")
            return False  # Exit early before logging recovery setup

        # Check for overwriting an existing recovery chain
        if hasattr(self, "recovery_chain") and self.recovery_chain:
            logger.warning(f"Overwriting existing recovery chain: {self.recovery_chain} → {recovery_sequence}")

        # Log recovery setup
        logger.info(f"[RECOVERY SETUP] Defining recovery chain: {recovery_sequence}")

        # Validate each function in the recovery sequence
        for func in recovery_sequence:
            if not isinstance(func, str):
                logger.error(f"[VALIDATION ERROR] Expected function name as string, got {type(func).__name__}: {func}")
                return False
            logger.info(f"[RECOVERY FUNCTION] Added '{func}' to recovery chain.")

        # Store the recovery sequence
        self.recovery_chain = recovery_sequence
        logger.info("[RECOVERY SET] Recovery sequence successfully defined.")

        return True

    # ---------------------------------------------------------------------------------------------------------------
    def reset_state_machine(self):
        """Resets the entire state machine to its initial state."""

        logger = logging.getLogger("ParamStateMachine")

        logger.info("[RESET] Resetting state machine...")

        # Clear execution graph
        self.execution_graph.clear()
        logger.debug("[RESET] Execution graph cleared.")

        # Reset all state variables
        self.state_transitions = {}
        self.param_to_state = {}
        self.state_priorities = {}
        self.state_sequences = {}
        self.recovery_chain = []

        logger.info("[RESET COMPLETE] State machine successfully reset.")

    # ---------------------------------------------------------------------------------------------------------------
    def save_configuration_to_file(self, file_path):
        """Saves the current state machine to a JSON file."""
        logger.info(f"[SAVE] Saving state machine to file: {file_path}")
    
        try:
            state_data = {
                "state_transitions": {
                    f"{k[0]}|{k[1]}": v for k, v in self.state_transitions.items() if isinstance(k, tuple)
                },
                "param_to_state": self.param_to_state,
                "state_priorities": self.state_priorities,
                "state_sequences": {
                    f"{k[0]}|{k[1]}": v for k, v in self.state_sequences.items() if isinstance(k, tuple)
                },
                "execution_graph": list(self.execution_graph.edges()),
                "recovery_chain": self.recovery_chain
            }
    
            with open(file_path, "w") as f:
                json.dump(state_data, f, indent=4)
    
            logger.info(f"[SAVE SUCCESS] State machine successfully saved to '{file_path}'.")
    
        except Exception as e:
            logger.critical(f"[SAVE ERROR] Failed to save state machine to '{file_path}': {e}", exc_info=True)
    
    # ---------------------------------------------------------------------------------------------------------------
    def load_configuration_from_file(self, filename):
        """Loads state machine configuration from a file and validates integrity."""
    
        try:
            with open(filename, "r") as file:
                data = json.load(file)
    
            logger.info(f"[LOAD] Loading state machine from '{filename}'...")
    
            # Reset state machine before loading
            self.reset_state_machine()
    
            # Load state transitions (convert keys back to tuples)
            self.state_transitions.update({
                tuple(key.split("|")): value for key, value in data.get("state_transitions", {}).items()
            })
    
            # Load function sequences (convert keys back to tuples)
            self.state_sequences.update({
                tuple(key.split("|")): value for key, value in data.get("state_sequences", {}).items()
            })
    
            # ✅ Restore state priorities
            self.state_priorities.update(data.get("state_priorities", {}))
    
            # ✅ Restore execution graph
            self.execution_graph.clear()
            for edge in data.get("execution_graph", []):  
                self.execution_graph.add_edge(*edge)
    
            # ✅ Restore execution chains properly
            execution_data = list(self.state_sequences.items())
            for (param, start_state), sequence in execution_data:
                functions = sequence.get("functions", [])
                end_state = sequence.get("end_state", start_state)
                priority = sequence.get("priority", 0)  # ✅ Ensure priority is restored
    
                if not isinstance(functions, list):
                    logger.error(f"[LOAD ERROR] Invalid function sequence format for ({param}, {start_state}). Expected list.")
                    continue  # Skip invalid entries
    
                self.add_execution_chain(param, start_state, functions, end_state, priority=priority)
    
            logger.info("[LOAD COMPLETE] State machine loaded successfully.")
    
            return True  # Indicate success
    
        except (FileNotFoundError, json.JSONDecodeError, ValueError, KeyError, TypeError) as e:
            logger.critical(f"[LOAD ERROR] Failed to load state machine from '{filename}': {e}")
            return False  # Handle failure gracefully
    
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
    def show_state_machine(self):
        """Generates a tree-like Markdown representation of the state machine."""
        output = ["# State Machine Overview"]

        # Sort parameters alphabetically for consistent output
        for param in sorted(self.param_to_state.keys()):
            output.append(f"{param}")  # Parameter as the root node

            transitions = [
                ((p, s), self.state_transitions[(p, s)])
                for (p, s) in sorted(self.state_transitions.keys())
                if p == param
            ]

            for i, ((p, s), end_state) in enumerate(transitions):
                function_list = self.state_sequences.get((p, s), {}).get("functions", [])
                prefix = "└──" if i == len(transitions) - 1 else "├──"  # Tree formatting
                output.append(f"   {prefix} {s} → {function_list} → {end_state}")

        return "\n".join(output)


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
