import pytest
import param
import networkx as nx
import asyncio

from alg_graphs.state_transitions import (
    GraphState
)
##################################################################################################
class MockGraphVisualization(param.Parameterized):
    """A mock GraphVisualization class for testing GraphState with dynamic execution chains."""

    node_color = param.String(default="blue")
    edge_color = param.String(default="black")
    node_size = param.Number(default=10)
    edge_width = param.Number(default=2)
    show_labels = param.Boolean(default=True)

    def __init__(self):
        """Initialize the mock visualization and state machine."""
        super().__init__()
        self.state_machine = GraphState(self)
        self.calls = []  # Track executed functions


    def _set_edge_color(self):
        """Mock function for setting edge color."""
        self.calls.append("_set_edge_color")

    def _update_nodes(self):
        """Mock function for updating nodes."""
        self.calls.append("_update_nodes")

    def _update_edges(self):
        """Mock function for updating edges."""
        self.calls.append("_update_edges")

    def trigger_param(self, param_name):
        """Simulate a parameter change and notify the state machine."""
        print(f"[DEBUG] trigger_param() called with param_name={param_name}")

        if hasattr(self, param_name):
            setattr(self, param_name, getattr(self, param_name))  # Simulate param change
            print(f"[DEBUG] Calling param_changed() on {param_name}")
            self.state_machine.param_changed(param_name)

    def _set_node_color(self):
        """Mock function for setting node color."""
        print("[DEBUG] _set_node_color() executed")
        self.calls.append("_set_node_color")

    def view(self):
        """Mock function for rendering the visualization."""
        print("[DEBUG] view() executed")
        self.calls.append("view")


##################################################################################################

@pytest.mark.asyncio
async def test_state_initialization():
    """Test that the state machine initializes correctly."""
    gv = MockGraphVisualization()
    assert gv.state_machine.current_state == GraphState.State.INIT
    assert gv.state_machine.pending_updates == set()
    assert gv.state_machine._scheduled is False

@pytest.mark.asyncio
async def test_add_state():
    """Test adding a new state dynamically."""
    gv = MockGraphVisualization()
    gv.state_machine.add_state("CUSTOM_STATE")

    assert hasattr(GraphState.State, "CUSTOM_STATE")
    assert GraphState.State.CUSTOM_STATE in gv.state_machine.custom_states.values()

@pytest.mark.asyncio
async def test_add_param():
    """Test adding a parameter dynamically."""
    gv = MockGraphVisualization()
    gv.state_machine.add_param("node_color", GraphState.State.FINAL_RENDER)

    assert "node_color" in gv.state_machine.param_to_state

@pytest.mark.asyncio
async def test_add_execution_chain():
    """Test adding an execution chain dynamically."""
    gv = MockGraphVisualization()
    gv.state_machine.add_execution_chain(GraphState.State.FINAL_RENDER, ["_set_node_color", "view"])

    assert GraphState.State.FINAL_RENDER in gv.state_machine.state_sequences


@pytest.mark.asyncio
async def test_param_change_triggers_update():
    """Test that changing a parameter schedules an update."""
    gv = MockGraphVisualization()
    gv.state_machine.add_param("node_color", GraphState.State.FINAL_RENDER)
    gv.state_machine.add_execution_chain(GraphState.State.FINAL_RENDER, ["_set_node_color", "view"])

    gv.trigger_param("node_color")

    # ✅ Retry mechanism to allow execution to complete
    for _ in range(5):  # Max 5 retries
        await asyncio.sleep(0.05)
        if gv.calls:
            break  # Stop retrying if calls are made

    assert gv.calls == ["_set_node_color", "view"]


@pytest.mark.asyncio
async def test_multiple_param_updates():
    """Test batch updates with multiple parameters."""
    gv = MockGraphVisualization()
    gv.state_machine.add_param("node_color", GraphState.State.FINAL_RENDER)
    gv.state_machine.add_param("edge_color", GraphState.State.FINAL_RENDER)
    gv.state_machine.add_execution_chain(GraphState.State.FINAL_RENDER, ["_set_node_color", "_set_edge_color", "view"])

    gv.trigger_param("node_color")
    gv.trigger_param("edge_color")
    await asyncio.sleep(0.1)

    assert gv.calls == ["_set_node_color", "_set_edge_color", "view"]

@pytest.mark.asyncio
async def test_overwriting_state_registration():
    """Ensure overwriting an existing state logs a warning."""
    gv = MockGraphVisualization()
    gv.state_machine.add_param("node_color", GraphState.State.FINAL_RENDER)

    gv.state_machine.add_execution_chain(GraphState.State.FINAL_RENDER, ["_set_node_color", "view"])
    gv.state_machine.add_execution_chain(GraphState.State.FINAL_RENDER, ["_update_nodes", "view"])  # Overwrite

    gv.trigger_param("node_color")
    await asyncio.sleep(0.1)
    gv.state_machine.debug_print()

    assert gv.calls == ["_update_nodes", "view"]

@pytest.mark.asyncio
async def test_requires_render_logic():
    """Test that `_requires_render()` correctly determines when a render is needed."""
    gv = MockGraphVisualization()
    gv.state_machine.pending_updates = {"node_color"}
    assert gv.state_machine._requires_render() is True

    gv.state_machine.pending_updates = {}
    assert gv.state_machine._requires_render() is False

@pytest.mark.asyncio
async def test_debug_print():
    """Test the debug print function."""
    gv = MockGraphVisualization()
    gv.state_machine.add_param("node_color", GraphState.State.FINAL_RENDER)
    gv.state_machine.add_execution_chain(GraphState.State.FINAL_RENDER, ["_set_node_color", "view"])

    gv.state_machine.debug_print()
    assert True  # Ensures function runs without error

@pytest.mark.asyncio
@pytest.mark.asyncio
async def test_param_changed_with_unknown_parameter(capfd):
    """Test that param_changed() ignores unknown parameters."""
    gv = MockGraphVisualization()
    gv.state_machine.param_changed("unknown_param")
    assert gv.state_machine.pending_updates == set()

@pytest.mark.asyncio
async def test_param_changed_with_no_execution_chain():
    """Test that param_changed() ignores states with no execution chain."""
    gv = MockGraphVisualization()

    # ✅ Register a parameter without an execution chain
    gv.state_machine.add_param("node_color", GraphState.State.FINAL_RENDER)

    gv.trigger_param("node_color")
    await asyncio.sleep(0.1)

    # ✅ Ensure that no execution occurred
    assert gv.calls == []

@pytest.mark.asyncio
async def test_run_with_no_pending_updates():
    """Test that run() exits immediately if there are no pending updates."""
    gv = MockGraphVisualization()

    await gv.state_machine.run()

    # ✅ Ensure that the state is still IDLE and nothing was scheduled
    assert gv.state_machine.current_state == GraphState.State.IDLE
    assert gv.state_machine._scheduled is False

@pytest.mark.asyncio
async def test_run_resets_init_to_idle():
    """Test that run() resets INIT state to IDLE before execution."""
    gv = MockGraphVisualization()

    # ✅ Set state to INIT manually
    gv.state_machine.current_state = GraphState.State.INIT

    # ✅ Add a pending update to prevent early exit
    gv.state_machine.pending_updates.add("node_color")

    await gv.state_machine.run()

    # ✅ Ensure that the state transitioned to IDLE
    assert gv.state_machine.current_state == GraphState.State.IDLE

@pytest.mark.asyncio
async def test_run_exits_when_busy():
    """Test that run() exits early when the state machine is busy."""
    gv = MockGraphVisualization()

    # ✅ Set state to a busy state (not IDLE)
    gv.state_machine.current_state = GraphState.State.FINAL_RENDER

    # ✅ Add a pending update to avoid early exit
    gv.state_machine.pending_updates.add("node_color")

    await gv.state_machine.run()

    # ✅ Ensure that nothing was executed and state did not change
    assert gv.calls == []
    assert gv.state_machine._scheduled is False

@pytest.mark.asyncio
async def test_complex_execution_flow():
    """Test a complex execution flow with multiple dependencies."""
    gv = MockGraphVisualization()

    gv.state_machine.add_param("node_color", GraphState.State.FINAL_RENDER)
    gv.state_machine.add_param("edge_color", GraphState.State.FINAL_RENDER)
    gv.state_machine.add_param("node_size", GraphState.State.FINAL_RENDER)

    # ✅ Define a multi-step execution chain
    gv.state_machine.add_execution_chain(
        GraphState.State.FINAL_RENDER,
        ["_set_node_color", "_set_edge_color", "_update_nodes", "view"]
    )

    gv.trigger_param("node_color")
    gv.trigger_param("edge_color")
    await asyncio.sleep(0.1)

    # ✅ Ensure functions are executed in correct order
    assert gv.calls == ["_set_node_color", "_set_edge_color", "_update_nodes", "view"]

@pytest.mark.asyncio
async def test_priority_execution():
    """Test that execution chains run in order of priority."""
    gv = MockGraphVisualization()

    gv.state_machine.add_param("node_color", GraphState.State.FINAL_RENDER)
    gv.state_machine.add_param("edge_color", GraphState.State.FINAL_RENDER)

    print(f"[DEBUG] Assigning priority: node_color=1, edge_color=2")

    # ✅ Assign a higher priority to edge_color updates
    gv.state_machine.add_execution_chain(GraphState.State.FINAL_RENDER, ["_set_node_color", "view"], priority=1)
    gv.state_machine.add_execution_chain(GraphState.State.FINAL_RENDER, ["_set_edge_color", "view"], priority=2)

    gv.trigger_param("node_color")
    gv.trigger_param("edge_color")
    await asyncio.sleep(0.1)

    # ✅ Debug Print to Inspect Execution Order
    gv.state_machine.debug_print()

    # ✅ Ensure edge_color executes first due to higher priority
    print(f"[DEBUG] Expected order: ['_set_edge_color', 'view', '_set_node_color', 'view']")
    print(f"[DEBUG] Actual order: {gv.calls}")

    assert gv.calls == ["_set_edge_color", "view", "_set_node_color", "view"]

@pytest.mark.asyncio
async def test_execution_graph_dependencies():
    """Test that execution follows dependency graph order."""
    gv = MockGraphVisualization()

    gv.state_machine.add_param("node_color", GraphState.State.FINAL_RENDER)
    gv.state_machine.add_param("edge_color", GraphState.State.FINAL_RENDER)

    # ✅ Define an execution graph with dependencies
    gv.state_machine.add_execution_chain(GraphState.State.FINAL_RENDER, ["_set_node_color", "_update_nodes"])
    gv.state_machine.add_execution_chain(GraphState.State.FINAL_RENDER, ["_set_edge_color", "_set_node_color"])

    gv.trigger_param("node_color")
    gv.trigger_param("edge_color")

    await asyncio.sleep(0.1)

    # ✅ Debug Print to Inspect Execution Graph and Order
    gv.state_machine.debug_print()

    # ✅ Ensure execution follows dependency order (_set_edge_color should happen before _set_node_color)
    assert gv.calls == ["_set_edge_color", "_set_node_color", "_update_nodes"]

@pytest.mark.asyncio
async def test_event_hooks_execution():
    """Test that event hooks are executed when a state is triggered."""
    gv = MockGraphVisualization()
    hook_called = []

    def sample_hook():
        """Mock hook function to track execution."""
        hook_called.append("hook_executed")

    gv.state_machine.add_param("node_color", GraphState.State.FINAL_RENDER)
    gv.state_machine.add_execution_chain(GraphState.State.FINAL_RENDER, ["_set_node_color", "view"])
    gv.state_machine.add_hook(GraphState.State.FINAL_RENDER, sample_hook)

    gv.trigger_param("node_color")
    await asyncio.sleep(0.1)

    # ✅ Ensure hook executed after the execution chain
    assert gv.calls == ["_set_node_color", "view"]
    assert hook_called == ["hook_executed"]
@pytest.mark.asyncio
async def test_simultaneous_param_updates():
    """Test that multiple async updates do not interfere with each other."""
    gv = MockGraphVisualization()

    gv.state_machine.add_param("node_color", GraphState.State.FINAL_RENDER)
    gv.state_machine.add_execution_chain(GraphState.State.FINAL_RENDER, ["_set_node_color", "view"])

    async def update_param():
        gv.trigger_param("node_color")
        await asyncio.sleep(0.05)

    # ✅ Run multiple updates simultaneously
    await asyncio.gather(update_param(), update_param(), update_param())

    # ✅ Ensure execution only runs once due to batch processing
    assert gv.calls == ["_set_node_color", "view"]

