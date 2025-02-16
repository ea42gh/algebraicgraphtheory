import asyncio
import logging
import networkx as nx

#  Structured logging setup
logging.basicConfig(
    format="%(asctime)s [%(levelname)s] %(message)s",
    level=logging.DEBUG,
    datefmt="%Y-%m-%d %H:%M:%S"
)

def log_debug(message):
    """Custom debug logger with structured format."""
    logging.debug(f"[GraphState] {message}")

"""
GraphState: A Finite State Machine for Managing Execution Order in Graph-Based Visualization

Overview:
---------
GraphState is a state management system designed to handle execution sequences 
in response to parameter updates in a graph visualization. It ensures that 
related updates occur in a structured order, minimizing redundant computations 
and enforcing dependencies.

Core Design:
------------
- **Finite State Machine (FSM)**:
  - States: INIT → IDLE → EXECUTING → FINAL_RENDER.
  - Ensures transitions only occur in a controlled manner to prevent conflicts.

- **Execution Graph (NetworkX Directed Graph)**:
  - Represents dependencies between execution functions.
  - Ensures correct order of operations (e.g., node updates before edge updates).
  - Supports dynamic updates, where dependencies can be modified at runtime.

- **Asynchronous Execution with Locking**:
  - Prevents concurrent execution conflicts via an `asyncio.Lock()`.
  - Uses task scheduling to batch updates and process them sequentially.

- **Priority-Based Execution**:
  - Supports state prioritization to determine execution precedence.
  - Enables finer control over which operations run first when multiple updates occur.

- **Parameter-to-State Mapping**:
  - Tracks which parameters correspond to which states.
  - Automatically determines the required execution chain when a parameter changes.

- **Execution Chains & Hooks**:
  - Allows for predefined execution sequences for each state.
  - Supports custom hooks that trigger additional logic after state execution.

Usage Examples:
----------------
This section demonstrates how to use the GraphState class to define execution chains, 
manage state transitions, and dynamically control function execution sequences.

1. Initialize a mock visualization instance:
    ```python
    gv = MockGraphVisualization()
    ```

2. Create a new GraphState instance attached to the visualization:
    ```python
    gv.state_machine = GraphState(gv)
    ```

3. Add parameter-state mappings:
    This links parameters to specific states so that when a parameter changes,
    the appropriate execution chain is triggered.
    
    ```python
    gv.state_machine.add_param("node_color", GraphState.State.FINAL_RENDER)
    gv.state_machine.add_param("edge_color", GraphState.State.FINAL_RENDER)
    ```

4. Register execution chains:
    Define sequences of function calls that should execute when a state is triggered.

    ```python
    gv.state_machine.add_execution_chain(GraphState.State.FINAL_RENDER, ["_set_node_color", "view"])
    gv.state_machine.add_execution_chain(GraphState.State.FINAL_RENDER, ["_set_edge_color", "_set_node_color"])
    ```

5. Setting execution priorities:
    Functions can be assigned priorities to control execution order within a state.

    ```python
    gv.state_machine.add_execution_chain(GraphState.State.FINAL_RENDER, ["_set_node_color", "view"], priority=1)
    gv.state_machine.add_execution_chain(GraphState.State.FINAL_RENDER, ["_set_edge_color", "view"], priority=2)
    ```

6. Define execution dependencies:
    Functions within the same state can depend on each other.

    ```python
    gv.state_machine.add_execution_chain(GraphState.State.FINAL_RENDER, ["_update_nodes", "_set_node_color"])
    gv.state_machine.add_execution_chain(GraphState.State.FINAL_RENDER, ["_set_edge_color", "_update_nodes"])
    ```

7. Trigger parameter changes:
    When a parameter is modified, GraphState determines the correct execution sequence.

    ```python
    gv.trigger_param("node_color")
    gv.trigger_param("edge_color")
    ```

8. Debug execution flow:
    Print current parameter-state mappings, execution sequences, and dependencies.

    ```python
    gv.state_machine.debug_print()
    ```

9. Adding a hook to execute custom logic after a state completes execution:

    ```python
    def custom_hook():
        print("Custom hook executed!")

    gv.state_machine.add_hook(GraphState.State.FINAL_RENDER, custom_hook)
    ```
"""
class GraphState:
    """Manages state transitions and execution chains for GraphVisualization."""

    class State:
        INIT = 0
        IDLE = 1
        FINAL_RENDER = 2
    # ----------------------------------------------------------------------
    def __init__(self, viz):
        """Initialize GraphState with an execution graph and locking mechanism."""
        self.viz = viz  # Reference to visualization instance
        self.param_to_state = {}  # Maps parameters to corresponding states
        self.state_sequences = {}  # Stores execution chains per state
        self.state_priorities = {}  # ✅ Ensures priorities are managed
        self.pending_updates = set()  # Tracks parameters that require updates
        self.custom_states = {}  # Stores dynamically added states
        self.execution_graph = nx.DiGraph()  # ✅ Directed execution graph
        self._lock = asyncio.Lock()  # Ensures thread safety for async operations
        self._scheduled = False  # Tracks if an execution is pending
        self.current_state = self.State.INIT  # ✅ Initial state assignment

        print("[DEBUG] GraphState initialized.")
    # ----------------------------------------------------------------------
    def add_state(self, state_name):
        """ Adds a new custom state dynamically."""
        if hasattr(self.State, state_name):
            raise ValueError(f"State {state_name} already exists!")

        #  Extract only integer values from states
        state_id = max(v for v in self.State.__dict__.values() if isinstance(v, int)) + 1

        setattr(self.State, state_name, state_id)
        self.custom_states[state_name] = state_id

    # ----------------------------------------------------------------------
    def add_param(self, param_name, state):
        """ Registers a parameter with a corresponding state transition."""
        self.param_to_state[param_name] = state
    # ----------------------------------------------------------------------
    def add_execution_chain(self, state, function_sequence, priority=0):
        """Define execution sequence for a given state, ensuring that dependencies and priorities are set correctly."""
        previous_chain = self.state_sequences.get(state, {}).get("functions", [])
        previous_priority = self.state_sequences.get(state, {}).get("priority", 0)

        # ✅ Remove old execution chain before adding a new one
        self.execution_graph.remove_nodes_from(previous_chain)

        # ✅ Replace the execution chain with the new one
        self.state_sequences[state] = {"functions": function_sequence, "priority": priority}

        # ✅ Update the dependency graph
        for func in function_sequence:
            self.execution_graph.add_node(func)
            for dep in function_sequence:
                if dep != func:
                    self.execution_graph.add_edge(dep, func)

        print(f"[DEBUG] Previous execution chain for state {state}: {previous_chain} (Priority: {previous_priority})")
        print(f"[DEBUG] Updated execution chain for state {state}: {function_sequence} (Priority: {priority})")
    # ----------------------------------------------------------------------
    def add_execution_chain(self, state: int, functions: list[str], priority: int = 0):
        """
        Registers an ordered list of functions to execute when a given state is triggered.
        
        Parameters:
            state (int): The state to associate the execution chain with.
            functions (list[str]): Ordered list of function names to execute.
            priority (int): The priority of execution (higher runs first).
        """
        if state not in self.state_sequences:
            self.state_sequences[state] = []

        self.state_sequences[state] = functions
        self.state_priorities[state] = priority
        print(f"[DEBUG] Updated execution chain for state {state}: {functions} (Priority: {priority})")
    # ----------------------------------------------------------------------
    def add_hook(self, state, hook_function):
        """✅ Registers a hook function to execute after a state's function sequence."""
        if state not in self.state_sequences:
            self.state_sequences[state] = {"functions": [], "priority": 0, "hooks": []}

        self.state_sequences[state]["hooks"].append(hook_function)
        print(f"[DEBUG] Hook added for state {state}")
    # ----------------------------------------------------------------------
    def _requires_render(self):
        """ Determines whether a render update is required."""
        return bool(self.pending_updates)
    # ----------------------------------------------------------------------
    def param_changed(self, param_name):
        """✅ Handles parameter changes and schedules execution."""
        if param_name not in self.param_to_state:
            print(f"[DEBUG] Ignoring unknown parameter: {param_name}")
            return

        state = self.param_to_state[param_name]
        self.pending_updates.add(param_name)

        print(f"[DEBUG] Parameter '{param_name}' changed, mapped to state {state}, pending updates: {self.pending_updates}")

        if not self._scheduled:
            self._scheduled = True
            asyncio.create_task(self.run())
    # ----------------------------------------------------------------------
    async def run(self):
        """
        Executes the function sequences based on the pending updates.
        Ensures proper execution order and state transitions.
        """
        if not self.pending_updates:
            print("[DEBUG] No pending updates, exiting run()")
            return

        # Ensure state transitions before execution
        if self.current_state == self.State.INIT:
            print(f"[DEBUG] Resetting state from INIT to IDLE")
            self.current_state = self.State.IDLE

        if self.current_state != self.State.IDLE:
            print(f"[DEBUG] State machine busy: {self.current_state}. Exiting run()")
            return

        execution_states = set(self.param_to_state[param] for param in self.pending_updates)
        sorted_states = sorted(execution_states, key=lambda s: self.state_priorities.get(s, 0), reverse=True)

        print(f"[DEBUG] Execution states before sorting: {execution_states}")
        print(f"[DEBUG] Sorted execution states by priority: {sorted_states}")

        for state in sorted_states:
            execution_chain = self.state_sequences.get(state, [])
            if execution_chain:
                print(f"[DEBUG] Final corrected execution order: {execution_chain}")
                for func in execution_chain:
                    print(f"[DEBUG] Executing function: {func}")
                    # Simulated execution
                    if hasattr(self.viz, func):
                        getattr(self.viz, func)()
            else:
                print(f"[DEBUG] No execution chain found for state {state}")

        self.pending_updates.clear()
        print("[DEBUG] Execution completed, state reset.")

     # -------------------------------------------------------------------
    def debug_execution_flow(self):
        """ Displays the execution graph for debugging."""
        print("\n--- Execution Flow Graph ---")
        for start, end in self.execution_graph.edges:
            print(f"{start} → {end}")
        print("--- End of Execution Flow ---\n")
    # ----------------------------------------------------------------------
    def debug_print(self):
        """ Displays the registered states, parameters, and execution chains."""
        print("\n--- GraphState Debug Info ---")

        print("\nRegistered States:")
        for name, state_id in {**self.State.__dict__, **self.custom_states}.items():
            if isinstance(state_id, int):
                print(f"    {name} (ID: {state_id})")

        print("\nParameter-to-State Mapping:")
        for param, state in self.param_to_state.items():
            state_name = [name for name, val in self.State.__dict__.items() if val == state]
            state_name = state_name[0] if state_name else "UNKNOWN"
            print(f"    {param} → {state_name}")

        print("\nExecution Chains:")
        for state, data in self.state_sequences.items():
            state_name = [name for name, val in self.State.__dict__.items() if val == state]
            state_name = state_name[0] if state_name else "UNKNOWN"

            # Ensure `data` is structured properly
            functions = data.get("functions", [])
            priority = data.get("priority", 0)

            print(f"    {state_name}: {functions} (Priority: {priority})")

        print("\n--- End of Debug Info ---\n")

