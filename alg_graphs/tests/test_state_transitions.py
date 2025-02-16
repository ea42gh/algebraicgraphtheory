import asyncio
import pytest
import param
import os
import json
from alg_graphs.state_transitions import ParamStateMachine

class MockVisualization:
    """Mock visualization class with callable functions for testing execution chains."""
    
    def __init__(self):
        self.calls = []

    def _set_node_color(self):
        """Mock function for setting node color."""
        self.calls.append("_set_node_color")

    def _update_nodes(self):
        """Mock function for updating nodes."""
        self.calls.append("_update_nodes")

    def view(self):
        """Mock function for updating visualization."""
        self.calls.append("view")

@pytest.fixture
def state_machine():
    """Provides a fresh instance of ParamStateMachine for each test."""
    return ParamStateMachine(MockVisualization())

@pytest.mark.asyncio
async def test_param_mapping(state_machine):
    """Tests parameter-to-state mapping functionality."""
    state_machine.add_param("node_color", ParamStateMachine.State.FINAL_RENDER)
    assert state_machine.param_to_state["node_color"] == ParamStateMachine.State.FINAL_RENDER

@pytest.mark.asyncio
async def test_execution_chain_registration(state_machine):
    """Tests execution chain registration and order."""
    state_machine.add_execution_chain(ParamStateMachine.State.FINAL_RENDER, ["_set_node_color", "view"], priority=1)
    assert state_machine.state_sequences[ParamStateMachine.State.FINAL_RENDER] == ["_set_node_color", "view"]

@pytest.mark.asyncio
async def test_trigger_execution(state_machine):
    """Tests triggering an execution chain."""
    state_machine.add_param("node_color", ParamStateMachine.State.FINAL_RENDER)
    state_machine.add_execution_chain(ParamStateMachine.State.FINAL_RENDER, ["_set_node_color", "view"])
    
    state_machine.param_changed("node_color")
    await asyncio.sleep(0.1)

    assert state_machine.viz.calls == ["_set_node_color", "view"]

@pytest.mark.asyncio
async def test_save_and_load(state_machine, tmp_path):
    """Tests saving and loading state machine functionality."""
    test_file = tmp_path / "test_state.json"
    
    state_machine.add_param("node_color", ParamStateMachine.State.FINAL_RENDER)
    state_machine.add_execution_chain(ParamStateMachine.State.FINAL_RENDER, ["_set_node_color", "view"])
    
    state_machine.save_to_file(str(test_file))
    assert os.path.exists(test_file)

    loaded_sm = ParamStateMachine.load_from_file(str(test_file))
    assert loaded_sm.param_to_state == state_machine.param_to_state
    assert loaded_sm.state_sequences == state_machine.state_sequences

@pytest.mark.asyncio
async def test_recovery_chain(state_machine):
    """Tests that the recovery chain executes correctly after a failure."""
    
    async def failing_function():
        raise RuntimeError("Intentional failure")

    async def recovery_function():
        state_machine.current_state = "RECOVERED"

    state_machine.set_recovery_chain([recovery_function], "RECOVERED")
    await state_machine.execute_recovery_chain()

    assert state_machine.current_state == "RECOVERED"

@pytest.mark.asyncio
async def test_trigger_invalid_param(state_machine):
    """Tests triggering a non-existent parameter raises an error."""
    with pytest.raises(KeyError):
        state_machine.param_changed("invalid_param")

@pytest.mark.asyncio
async def test_empty_execution_chain(state_machine):
    """Tests that an empty execution chain does not trigger errors."""
    state_machine.add_execution_chain(ParamStateMachine.State.FINAL_RENDER, [])
    state_machine.param_changed("node_color")
    await asyncio.sleep(0.1)

    assert state_machine.viz.calls == []

@pytest.mark.asyncio
async def test_debug_execution_flow(state_machine, caplog):
    """Tests debug execution flow logging."""
    state_machine.add_execution_chain(ParamStateMachine.State.FINAL_RENDER, ["_set_node_color", "view"])
    
    with caplog.at_level(logging.DEBUG):
        state_machine.debug_execution_flow()
    
    assert "Execution Flow Graph" in caplog.text

@pytest.mark.asyncio
async def test_state_transitions(state_machine):
    """Tests state transitions occur correctly."""
    state_machine.current_state = ParamStateMachine.State.INIT
    state_machine.param_changed("node_color")
    await asyncio.sleep(0.1)
    
    assert state_machine.current_state == ParamStateMachine.State.IDLE

@pytest.mark.asyncio
async def test_visualization_execution(state_machine):
    """Tests that visualization update functions execute in the correct order."""
    state_machine.add_param("node_color", ParamStateMachine.State.FINAL_RENDER)
    state_machine.add_execution_chain(ParamStateMachine.State.FINAL_RENDER, ["_update_nodes", "_set_node_color", "view"])

    state_machine.param_changed("node_color")
    await asyncio.sleep(0.1)

    assert state_machine.viz.calls == ["_update_nodes", "_set_node_color", "view"]

@pytest.mark.asyncio
async def test_graph_integrity(state_machine):
    """Tests that execution graph structure is correctly maintained."""
    state_machine.add_execution_chain(ParamStateMachine.State.FINAL_RENDER, ["_set_node_color", "view"])

    assert state_machine.execution_graph.has_node("_set_node_color")
    assert state_machine.execution_graph.has_node("view")
    assert state_machine.execution_graph.has_edge("_set_node_color", "view")

@pytest.mark.asyncio
async def test_interrupt_execution(state_machine):
    """Tests that interrupted execution can be restarted."""
    async def sample_function():
        await asyncio.sleep(0.05)

    state_machine.add_execution_chain(ParamStateMachine.State.FINAL_RENDER, ["_set_node_color", "view"])
    state_machine.param_changed("node_color")

    task = asyncio.create_task(state_machine.run())
    await asyncio.sleep(0.02)
    task.cancel()

    state_machine.param_changed("node_color")
    await asyncio.sleep(0.1)

    assert state_machine.viz.calls == ["_set_node_color", "view"]

@pytest.mark.asyncio
async def test_load_invalid_file():
    """Tests loading an invalid JSON file raises an error."""
    with pytest.raises(FileNotFoundError):
        ParamStateMachine.load_from_file("non_existent.json")

@pytest.mark.asyncio
async def test_save_invalid_path(state_machine):
    """Tests saving to an invalid path raises an error."""
    with pytest.raises(OSError):
        state_machine.save_to_file("/invalid_path/test_state.json")

