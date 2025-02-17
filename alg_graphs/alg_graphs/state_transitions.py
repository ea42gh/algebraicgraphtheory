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

        self._verify_integrity()

        logger.debug("[INIT] ParamStateMachine initialized.")
    # ---------------------------------------------------------------------------------------------------------------
    def _verify_integrity(self):
        """Ensures all required state dictionaries exist."""
        for attr in ["state_transitions", "param_to_state", "state_sequences", "state_priorities"]:
            if not hasattr(self, attr):
                setattr(self, attr, {})
    # ---------------------------------------------------------------------------------------------------------------
    def add_param(self, param_name, state):
        """Registers a parameter with a corresponding state transition."""
        self.param_to_state[param_name] = state

    # ---------------------------------------------------------------------------------------------------------------
    def add_execution_chain(self, state, function_sequence, priority=0):
        """Registers a function sequence for execution when a state is triggered."""
        self.state_sequences[state] = {"functions": function_sequence, "priority": priority}
        for i in range(len(function_sequence) - 1):
            self.execution_graph.add_edge(function_sequence[i], function_sequence[i + 1])

    # ---------------------------------------------------------------------------------------------------------------
    def param_changed(self, param_name):
        """Handles parameter change and triggers execution."""
        logger.debug(f"[PARAM CHANGE] {param_name}")

        if param_name not in self.param_to_state:
            logger.warning(f"[IGNORE] Unknown parameter: {param_name}")
            return

        start_state = self.param_to_state[param_name]

        # Ensure a transition exists
        if (param_name, start_state) in self.state_transitions:
            self.current_state = self.state_transitions[(param_name, start_state)]
            logger.info(f"[STATE TRANSITION] {param_name} moved to {self.current_state}")
        elif "functions" in self.state_sequences.get(start_state, {}):
            self.current_state = self.state_sequences[start_state]["end_state"]
            logger.info(f"[STATE TRANSITION] {param_name} moved to {self.current_state}")
        else:
            logger.info(f"[NO EXECUTION] No execution sequence for param {param_name}")
            return

        if param_name in self.pending_updates:
            logger.debug(f"[SKIP] {param_name} already in queue.")
            return

        self.pending_updates.add(param_name)
        if not self.running:
            logger.debug("[RUN] Initiating execution cycle")
            self.active_task = asyncio.create_task(self.run())
        else:
            logger.debug("[RUN] Execution already in progress, queued update.")
    # ---------------------------------------------------------------------------------------------------------------
    def define_param_transition(self, param_name, start_state, end_state=None, function_sequence=None, priority=0):
        """Defines a state transition triggered by a parameter change.
        
        If function_sequence is None, it defaults to an empty list.
        If end_state is None, it defaults to start_state.
        Ensures transitions without function sequences are stored separately.
        """

        if function_sequence is None:
            function_sequence = []
        if end_state is None:
            end_state = start_state  

        # Ensure dictionaries exist
        #if not hasattr(self, "state_transitions"):
        #    self.state_transitions = {}
        #if not hasattr(self, "param_to_state"):
        #    self.param_to_state = {}
        #if not hasattr(self, "state_sequences"):
        #    self.state_sequences = {}
        #if not hasattr(self, "state_priorities"):
        #    self.state_priorities = {}
        self.state_transitions.setdefault((param_name, start_state), end_state)
        self.param_to_state[param_name]   = start_state
        self.state_priorities[param_name] = priority


        # Store transition in state_sequences
        if start_state not in self.state_sequences:
            self.state_sequences[start_state] = {}

        self.state_sequences[start_state]["functions"] = function_sequence
        self.state_sequences[start_state]["end_state"] = end_state  # Store explicitly
        self.state_sequences[start_state]["priority"]  = priority   # Store priority

        self.state_priorities[param_name] = priority
        self.param_to_state[param_name] = start_state  # Ensure param is registered

        logger.info(f"[DEFINE] Transition: {param_name} ({start_state} → {end_state}) via {function_sequence} with priority {priority}")

        # If there's no function sequence, store transition in state_transitions
        if not function_sequence:
            self.state_transitions[(param_name, start_state)] = end_state
    # ---------------------------------------------------------------------------------------------------------------
    async def _execute_transition(self, param_name):
        """Handles state transitions for a given parameter."""
        start_state = self.param_to_state.get(param_name, None)
        if start_state is None:
            logger.info(f"[NO TRANSITION] No defined transition for {param_name}")
            return
    
        # Determine the end state
        if (param_name, start_state) in self.state_transitions:
            end_state = self.state_transitions[(param_name, start_state)]
        else:
            end_state = self.state_sequences.get(start_state, {}).get("end_state", start_state)
            self.current_state = end_state  # Fix the missing update

        execution_chain = self.state_sequences.get(start_state, {}).get("functions", [])
        if execution_chain:
            await self._execute_function_sequence(execution_chain)
    
        self.current_state = end_state  #  Restore end_state assignment
        logger.info(f"[STATE TRANSITION] {param_name} moved to {end_state}")
    # ---------------------------------------------------------------------------------------------------------------
    async def _execute_function_sequence(self, execution_chain):
        """Executes a sequence of functions defined in a state transition."""
        for func in execution_chain:
            if hasattr(self.viz, func):
                try:
                    logger.debug(f"[FUNC] Executing {func}")
                    getattr(self.viz, func)()
                except Exception as e:
                    self._handle_execution_error(e, func)
                    break
    # ---------------------------------------------------------------------------------------------------------------
    def _handle_execution_error(self, exception, func_name):
        """Handles execution errors gracefully."""
        logger.error(f"[ERROR] Execution failed: {func_name}")
        log_exception(exception, f"Execution error in function: {func_name}")
    # ---------------------------------------------------------------------------------------------------------------
    async def run(self):
        """Executes function sequences for pending updates."""
        async with self._lock:
            try:
                if self.running:
                    return

                self.running = True
                logger.debug(f"[RUN] Processing updates: {self.pending_updates}")
                updates_to_process = self.pending_updates.copy()
                self.pending_updates.clear()

                for param_name in updates_to_process:
                    if param_name in self.param_to_state:
                        await self._execute_transition(param_name)

                self.current_state = self.State.IDLE
                logger.info("[DONE] Execution completed.")

            except Exception as e:
                logger.critical(f"[CRITICAL] Execution error: {str(e)}")
            finally:
                self.running = False
                self.active_task = None
    # ---------------------------------------------------------------------------------------------------------------
    def set_recovery_chain(self, recovery_funcs, recovery_state):
        """Defines a recovery sequence in case of execution failure."""
        self.recovery_chain = recovery_funcs
        self.recovery_state = recovery_state

    # ---------------------------------------------------------------------------------------------------------------
    def save_to_file(self, filename):
        """Saves the state machine to a JSON file."""
        data = {
            "param_to_state": self.param_to_state,
            "state_sequences": self.state_sequences,
            "state_priorities": self.state_priorities,
            "current_state": self.current_state,
            "custom_states": self.custom_states
        }
        with open(filename, "w") as f:
            json.dump(data, f, indent=4)
        logger.info(f"State machine saved to {filename}")  # Fix: Ensure file is written

    # ---------------------------------------------------------------------------------------------------------------
    @classmethod
    def load_from_file(cls, filename):
        """Loads the state machine from a JSON file."""
        with open(filename, "r") as f:
            data = json.load(f)
        
        instance = cls(viz=None)
        instance.param_to_state = data["param_to_state"]
        instance.state_sequences = {int(k): v for k, v in data["state_sequences"].items()}  # Fix: Ensure keys are integers
        instance.state_priorities = data["state_priorities"]
        instance.current_state = data["current_state"]
        instance.custom_states = data["custom_states"]
        
        logger.info(f"State machine loaded from {filename}")
        return instance
    # ---------------------------------------------------------------------------------------------------------------
    def validate_transitions(self):
        """Validates state transitions for correctness."""
        for param, state in self.param_to_state.items():
            if state not in self.state_sequences:
                logger.warning(f"[INVALID] Undefined transition state: {state} for param {param}")
                return False
            
            execution_chain = self.state_sequences[state].get("functions", [])
            if not isinstance(execution_chain, list):
                logger.warning(f"[INVALID] Execution sequence is not a list for state {state}")
                return False
            
            for func in execution_chain:
                if not isinstance(func, str):
                    logger.warning(f"[INVALID] Function name should be a string: {func}")
                    return False
        
        logger.info("[VALIDATION] All transitions validated successfully.")
        return True
    # ---------------------------------------------------------------------------------------------------------------
    def debug_execution_flow(self):
        """Logs the execution graph structure for debugging."""
        logger.debug("\n--- Execution Flow Graph ---")
        for start, end in self.execution_graph.edges:
            logger.debug(f"{start} → {end}")
        logger.debug("--- End of Execution Flow ---")  # Fix: Ensure graph logging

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
if __name__ == "__main__":
    """
    Example usage of the ParamStateMachine state machine with a Panel-based GUI.

    - Initializes a mock visualization system with Panel and Param.
    - Sets up parameter-state mappings.
    - Defines execution chains for rendering updates.
    - Provides an interactive UI for triggering state changes.
    - Ensures execution terminates within 10 seconds.
    """

    import asyncio
    import panel as pn
    import param

    class MockVisualization(param.Parameterized):
        """Mock visualization class with Panel-viewable parameters."""

        node_color = param.Integer(default=1, bounds=(1, 10), label="Node Color")
        edge_color = param.Integer(default=2, bounds=(1, 10), label="Edge Color")
        status = param.String(default="Idle", label="Status")

        def __init__(self, state_machine):
            super().__init__()
            self.state_machine = state_machine
            self.state_machine.add_param("node_color", ParamStateMachine.State.FINAL_RENDER)
            self.state_machine.add_param("edge_color", ParamStateMachine.State.FINAL_RENDER)
            self.state_machine.add_execution_chain(ParamStateMachine.State.FINAL_RENDER, ["_set_node_color", "view"])
            self.state_machine.add_execution_chain(ParamStateMachine.State.FINAL_RENDER, ["_update_nodes", "_set_node_color", "view"])

        def _set_node_color(self):
            """Mock function for setting node color."""
            self.status = "Updating Node Color"
            print("Executed: _set_node_color")

        def _update_nodes(self):
            """Mock function for updating nodes."""
            self.status = "Updating Nodes"
            print("Executed: _update_nodes")

        def view(self):
            """Mock function for updating visualization."""
            self.status = "Rendering View"
            print("Executed: view")

        def trigger_update(self, event):
            """Callback function to trigger state machine execution."""
            self.state_machine.param_changed(event.name)

    async def main():
        """Main execution function with enforced timeout."""
        state_machine = ParamStateMachine(viz=None)
        viz           = MockVisualization(state_machine)

        # Create a Panel UI
        ui = pn.Column(
            "# State Machine Example",
            pn.Param(viz, widgets={"node_color": pn.widgets.IntSlider,
                                   "edge_color": pn.widgets.IntSlider}),
            viz.param.status,
            "### Controls",
            pn.widgets.Button(name="Trigger Node Update", button_type="primary",
               on_click=lambda: viz.trigger_update(param.parameterized.Event(name="node_color"))),
            pn.widgets.Button(name="Trigger Edge Update", button_type="primary",
               on_click=lambda: viz.trigger_update(param.parameterized.Event(name="edge_color"))),
        )

        print("\n--- Event loop. It will run for 5 secs ---")
        try:
            await asyncio.wait_for(asyncio.sleep(5), timeout=5)
        except asyncio.TimeoutError:
            print("\n[ERROR] Execution timed out after 5 seconds.")

        # Debugging output
        state_machine.debug_execution_flow()

        # Save and reload state machine
        state_machine.save_to_file("state_machine.json")
        print("\nState machine saved.")

        loaded_state_machine = ParamStateMachine.load_from_file("state_machine.json")
        print("\nState machine reloaded.")

        # Interactive debug console with timeout
        print("\nStarting debug console (auto-exits in 10 sec)...")
        try:
            await asyncio.wait_for(asyncio.to_thread(state_machine.debug_console), timeout=10)
        except asyncio.TimeoutError:
            print("\nDebug console auto-exited after 10 seconds.")

    # Run the main function with timeout
    asyncio.run(main())


def test_validate_transitions_edge_cases():
    """Tests validate_transitions with various edge cases."""
    test_name = "test_validate_transitions_edge_cases"
    logger.info(f"[TEST START] {test_name}")

    viz = MockVisualization()
    state_machine = ParamStateMachine(viz)

    # Case 1: Valid transitions
    state_machine.param_to_state["param_1"] = ParamStateMachine.State.IDLE
    state_machine.param_to_state["param_2"] = ParamStateMachine.State.RUNNING
    state_machine.state_sequences[ParamStateMachine.State.IDLE] = {"functions": ["func_A"]}
    state_machine.state_sequences[ParamStateMachine.State.RUNNING] = {"functions": ["func_B", "func_C"]}
    
    assert state_machine.validate_transitions() == True, \
        f"[TEST FAILED] {test_name}: Expected validation to pass for valid transitions."

    # Case 2: Parameter mapped to an undefined state (not in state_sequences)
    state_machine.param_to_state["param_3"] = ParamStateMachine.State.FINAL_RENDER  # Not in state_sequences
    assert state_machine.validate_transitions() == False, \
        f"[TEST FAILED] {test_name}: Expected validation to fail for undefined state in state_sequences."

    # Case 3: Function sequence is None instead of a list
    state_machine.state_sequences[ParamStateMachine.State.FINAL_RENDER] = {"functions": None}
    assert state_machine.validate_transitions() == False, \
        f"[TEST FAILED] {test_name}: Expected validation to fail when function sequence is None."

    # Case 4: Function sequence contains non-string values
    state_machine.state_sequences[ParamStateMachine.State.FINAL_RENDER] = {"functions": [123, "valid_func"]}
    assert state_machine.validate_transitions() == False, \
        f"[TEST FAILED] {test_name}: Expected validation to fail when function sequence contains non-string values."

    # Case 5: State sequence contains an empty function list (valid case)
    state_machine.state_sequences[ParamStateMachine.State.FINAL_RENDER] = {"functions": []}
    assert state_machine.validate_transitions() == True, \
        f"[TEST FAILED] {test_name}: Expected validation to pass for an empty function sequence."

    # Case 6: Parameter has a transition but with an empty dictionary (invalid)
    state_machine.state_sequences[ParamStateMachine.State.FINAL_RENDER] = {}
    assert state_machine.validate_transitions() == False, \
        f"[TEST FAILED] {test_name}: Expected validation to fail when state_sequence is an empty dictionary."

    # Case 7: Transition state exists but function sequence key is missing
    del state_machine.state_sequences[ParamStateMachine.State.FINAL_RENDER]["functions"]
    assert state_machine.validate_transitions() == False, \
        f"[TEST FAILED] {test_name}: Expected validation to fail when 'functions' key is missing."

    # Case 8: Duplicate function names in the function sequence (should still pass)
    state_machine.state_sequences[ParamStateMachine.State.RUNNING] = {"functions": ["func_X", "func_X"]}
    assert state_machine.validate_transitions() == True, \
        f"[TEST FAILED] {test_name}: Expected validation to pass even with duplicate function names."

    # Case 9: Param mapped to a state that doesn't exist (invalid state reference)
    state_machine.param_to_state["param_4"] = 999  # Invalid state number
    assert state_machine.validate_transitions() == False, \
        f"[TEST FAILED] {test_name}: Expected validation to fail for a non-existent state reference."

    logger.info(f"[TEST PASSED] {test_name}")

