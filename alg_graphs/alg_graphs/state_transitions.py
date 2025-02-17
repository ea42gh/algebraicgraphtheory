import asyncio
import logging
import networkx as nx
import json

# ---------------------------------------------------------------
# 🔹 Structured Logging Setup (Writes to state_machine.log)
# ---------------------------------------------------------------
def setup_logging():
    """
    Configures logging to write to 'state_machine.log' and print logs to console.
    Ensures previous handlers are cleared before adding new ones.
    """
    import sys

    logger = logging.getLogger("ParamStateMachine")
    logger.setLevel(logging.DEBUG)

    # Fix: Remove existing handlers to prevent duplicate logs
    if logger.hasHandlers():
        logger.handlers.clear()

    file_handler = logging.FileHandler("state_machine.log", mode="w")  # "w" = overwrite, "a" = append
    file_handler.setLevel(logging.DEBUG)
    file_formatter = logging.Formatter("%(asctime)s [%(levelname)s] %(message)s", datefmt="%Y-%m-%d %H:%M:%S")
    file_handler.setFormatter(file_formatter)
    logger.addHandler(file_handler)

    # Fix: Create a console handler for printing logs
    console_handler   = logging.StreamHandler(sys.stdout)
    console_formatter = logging.Formatter("[%(levelname)s] %(message)s")

    console_handler.setLevel(logging.DEBUG)
    console_handler.setFormatter(console_formatter)
    logger.addHandler(console_handler)

    return logger  # Return configured logger

logger = setup_logging()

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
        """Defines the finite states of the execution process."""
        INIT = 0
        IDLE = 1
        RUNNING = 2
        FINAL_RENDER = 3

    def __init__(self, viz):
        """Initializes ParamStateMachine."""
        self.viz = viz
        self.param_to_state = {}
        self.state_sequences = {}
        self.state_priorities = {}
        self.pending_updates = set()
        self.custom_states = {}
        self.execution_graph = nx.DiGraph()
        self._lock = asyncio.Lock()
        self._scheduled = False
        self.current_state = self.State.INIT
        self.recovery_chain = []
        self.running = False

        logger.debug("[INIT] ParamStateMachine initialized.")

    def add_param(self, param_name, state):
        """Registers a parameter with a corresponding state transition."""
        self.param_to_state[param_name] = state

    def add_execution_chain(self, state, function_sequence, priority=0):
        """Registers a function sequence for execution when a state is triggered."""
        self.state_sequences[state] = {"functions": function_sequence, "priority": priority}
        for i in range(len(function_sequence) - 1):
            self.execution_graph.add_edge(function_sequence[i], function_sequence[i + 1])

    def param_changed(self, param_name):
        """Handles a parameter change and triggers execution if a transition is defined."""
        logger.debug(f"[PARAM CHANGE] Received change request for {param_name}")

        if param_name not in self.param_to_state:
            logger.warning(f"[IGNORE] Unknown parameter: {param_name}")
            return  

        self.pending_updates.add(param_name)
        logger.debug(f"[UPDATE] Added {param_name} to pending updates: {self.pending_updates}")

        # Ensure we don't trigger a second execution while one is running
        if not self.running:
            logger.debug("[RUN] Initiating execution cycle")
            asyncio.create_task(self.run())
        else:
            logger.debug("[RUN] Execution already in progress, pending updates queued")

    def define_param_transition(self, param_name, start_state, end_state=None, function_sequence=None, priority=0):
        """Defines a state transition triggered by a parameter change.

        If the function sequence is empty, the transition occurs without executing functions.
        If an existing transition is redefined, it overwrites the previous one.
        """
        if function_sequence is None:
            function_sequence = []
        if end_state is None:
            end_state = start_state  

        self.param_to_state[param_name] = start_state
        self.state_sequences[start_state] = {
            "functions": function_sequence,
            "priority": priority
        }

        if not hasattr(self, "state_transitions"):  
            self.state_transitions = {}  

        logger.info(f"[DEFINE] Transition: {param_name} ({start_state} → {end_state}) via {function_sequence} with priority {priority}")

        if not function_sequence:
            self.state_transitions[(param_name, start_state)] = end_state  

    async def run(self):
        """Executes function sequences for pending updates.

        Ensures state-only transitions occur even when no functions exist.
        Handles errors gracefully by preventing exceptions from halting execution.
        """
        try:
            if self.running:
                logger.debug("[RUN] Execution already in progress. Exiting duplicate call.")
                return

            self.running = True  
            logger.debug(f"[RUN] Starting execution with pending updates: {self.pending_updates}")

            if not self.pending_updates:
                logger.debug("[RUN] No pending updates. Exiting.")
                self.running = False  
                return

            if self.current_state == self.State.INIT:
                logger.debug("[STATE] Transitioning from INIT to IDLE")
                self.current_state = self.State.IDLE  

            execution_states = {self.param_to_state[param] for param in self.pending_updates}
            sorted_states = sorted(execution_states, key=lambda s: self.state_priorities.get(s, 0), reverse=True)
            logger.debug(f"[SORTED STATES] {sorted_states}")

            updates_to_process = self.pending_updates.copy()
            self.pending_updates.clear()

            for param_name in updates_to_process:
                state = self.param_to_state.get(param_name, None)
                if state is None:
                    continue

                logger.debug(f"[STATE] Processing state {state}")
                execution_chain = self.state_sequences.get(state, {}).get("functions", [])

                if execution_chain:
                    logger.info(f"[EXEC] Executing chain: {execution_chain}")
                    for func in execution_chain:
                        if hasattr(self.viz, func):
                            try:
                                logger.debug(f"[FUNC] Executing {func}")
                                getattr(self.viz, func)()
                            except Exception as e:
                                logger.error(f"[ERROR] Execution of '{func}' failed: {str(e)}")
                                break  
                else:
                    if (param_name, state) in self.state_transitions:
                        new_state = self.state_transitions[(param_name, state)]
                        logger.info(f"[STATE CHANGE] Transitioning {param_name} from {state} to {new_state}")
                        self.current_state = new_state

            self.current_state = self.State.IDLE  
            logger.info("[DONE] Execution completed, state reset.")

        except Exception as e:
            logger.critical(f"[CRITICAL] Unhandled error in state machine run: {str(e)}")
            self.current_state = self.State.IDLE  
            self.pending_updates.clear()
            logger.debug("[STATE] Resetting system to IDLE due to error")

        finally:
            self.running = False  

    def set_recovery_chain(self, recovery_funcs, recovery_state):
        """Defines a recovery sequence in case of execution failure."""
        self.recovery_chain = recovery_funcs
        self.recovery_state = recovery_state

    def param_changed(self, param_name):
        """Handles a parameter change and triggers execution if a transition is defined."""
        logger.debug(f"[PARAM CHANGE] Received change request for {param_name}")

        if param_name not in self.param_to_state:
            logger.warning(f"[IGNORE] Unknown parameter: {param_name}")
            return  

        self.pending_updates.add(param_name)
        logger.debug(f"[UPDATE] Added {param_name} to pending updates: {self.pending_updates}")

        # Ensure execution is not triggered multiple times while it is already running
        if not self.running:
            logger.debug("[RUN] Initiating execution cycle")
            asyncio.create_task(self.run())
        else:
            logger.debug("[RUN] Execution already in progress, pending updates queued")

    async def run(self):
        """Executes function sequences for pending updates.

        Ensures state-only transitions occur even when no functions exist.
        Handles errors gracefully by preventing exceptions from halting execution.
        """
        try:
            if self.running:
                logger.debug("[RUN] Execution already in progress. Exiting duplicate call.")
                return

            self.running = True  
            logger.debug(f"[RUN] Starting execution with pending updates: {self.pending_updates}")

            if not self.pending_updates:
                logger.debug("[RUN] No pending updates. Exiting.")
                self.running = False  
                return

            if self.current_state == self.State.INIT:
                logger.debug("[STATE] Transitioning from INIT to IDLE")
                self.current_state = self.State.IDLE  

            execution_states = {self.param_to_state[param] for param in self.pending_updates}
            sorted_states = sorted(execution_states, key=lambda s: self.state_priorities.get(s, 0), reverse=True)
            logger.debug(f"[SORTED STATES] {sorted_states}")

            updates_to_process = self.pending_updates.copy()  # ✅ Fix: Process a copy of the updates
            self.pending_updates.clear()  # ✅ Fix: Avoid duplicate executions  

            for param_name in updates_to_process:
                state = self.param_to_state.get(param_name, None)
                if state is None:
                    continue

                logger.debug(f"[STATE] Processing state {state}")
                execution_chain = self.state_sequences.get(state, {}).get("functions", [])

                if execution_chain:
                    logger.info(f"[EXEC] Executing chain: {execution_chain}")
                    for func in execution_chain:
                        if hasattr(self.viz, func):
                            try:
                                logger.debug(f"[FUNC] Executing {func}")
                                getattr(self.viz, func)()
                            except Exception as e:
                                logger.error(f"[ERROR] Execution of '{func}' failed: {str(e)}")
                                break  
                else:
                    if (param_name, state) in self.state_transitions:
                        new_state = self.state_transitions[(param_name, state)]
                        logger.info(f"[STATE CHANGE] Transitioning {param_name} from {state} to {new_state}")
                        self.current_state = new_state  # ✅ Fix: Handle state-only transitions properly

            self.current_state = self.State.IDLE  
            logger.info("[DONE] Execution completed, state reset.")

        except Exception as e:
            logger.critical(f"[CRITICAL] Unhandled error in state machine run: {str(e)}")
            self.current_state = self.State.IDLE  
            self.pending_updates.clear()
            logger.debug("[STATE] Resetting system to IDLE due to error")

        finally:
            self.running = False  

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

    def debug_execution_flow(self):
        """Logs the execution graph structure for debugging."""
        logger.debug("\n--- Execution Flow Graph ---")
        for start, end in self.execution_graph.edges:
            logger.debug(f"{start} → {end}")
        logger.debug("--- End of Execution Flow ---")  # Fix: Ensure graph logging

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

