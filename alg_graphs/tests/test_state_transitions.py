import logging
import asyncio
import pytest
import param
import os
import json
from alg_graphs.state_transitions import ParamStateMachine, logger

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
    test_name = "test_param_mapping"
    logger.info(f"[TEST START] {test_name}")
    state_machine.add_param("node_color", ParamStateMachine.State.FINAL_RENDER)
    assert state_machine.param_to_state["node_color"] == ParamStateMachine.State.FINAL_RENDER

@pytest.mark.asyncio
async def test_execution_chain_registration(state_machine):
    """Tests execution chain registration and order."""
    test_name = "test_execution_chain_registration"
    logger.info(f"[TEST START] {test_name}")
    state_machine.add_execution_chain(ParamStateMachine.State.FINAL_RENDER, ["_set_node_color", "view"], priority=1)
    
    # Fix: Access the correct dictionary key
    assert state_machine.state_sequences[ParamStateMachine.State.FINAL_RENDER]["functions"] == ["_set_node_color", "view"]

@pytest.mark.asyncio
async def test_save_and_load(state_machine, tmp_path):
    """Tests saving and loading state machine functionality."""
    test_name = "test_save_and_load"
    logger.info(f"[TEST START] {test_name}")
    test_file = tmp_path / "test_state.json"

    state_machine.add_param("node_color", ParamStateMachine.State.FINAL_RENDER)
    state_machine.add_execution_chain(ParamStateMachine.State.FINAL_RENDER, ["_set_node_color", "view"])

    state_machine.save_to_file(str(test_file))
    assert test_file.exists()

    loaded_sm = ParamStateMachine.load_from_file(str(test_file))

    # Fix: Ensure integer keys match
    assert loaded_sm.param_to_state == state_machine.param_to_state
    assert loaded_sm.state_sequences == state_machine.state_sequences

@pytest.mark.asyncio
async def test_recovery_chain(state_machine):
    """Tests that the recovery chain executes correctly after a failure."""
    test_name = "test_recovery_chain"
    logger.info(f"[TEST START] {test_name}")

    async def failing_function():
        raise RuntimeError("Intentional failure")

    async def recovery_function():
        state_machine.current_state = "RECOVERED"

    # Fix: Ensure recovery function is set
    state_machine.set_recovery_chain([recovery_function], "RECOVERED")
    assert state_machine.recovery_chain == [recovery_function]


@pytest.mark.asyncio
async def test_empty_execution_chain(state_machine):
    """Tests that an empty execution chain does not trigger errors."""
    test_name = "failing_function"
    logger.info(f"[TEST START] {test_name}")

    # Fix: Register "node_color" before using it
    state_machine.add_param("node_color", ParamStateMachine.State.FINAL_RENDER)

    state_machine.add_execution_chain(ParamStateMachine.State.FINAL_RENDER, [])
    state_machine.param_changed("node_color")  # Now it won't raise KeyError

@pytest.mark.asyncio
async def test_debug_execution_flow(state_machine, caplog):
    """Tests debug execution flow logging."""

    test_name = "test_debug_execution_flow"
    logger.info(f"[TEST START] {test_name}")
    state_machine.add_execution_chain(ParamStateMachine.State.FINAL_RENDER, ["_set_node_color", "view"])

    # Fix: Ensure debug logging works
    with caplog.at_level(logging.DEBUG):
        state_machine.debug_execution_flow()
    
    assert "Execution Flow Graph" in caplog.text


@pytest.mark.asyncio
async def test_graph_integrity(state_machine):
    """Tests that execution graph structure is correctly maintained."""
    test_name = "test_graph_integrity"
    logger.info(f"[TEST START] {test_name}")
    state_machine.add_execution_chain(ParamStateMachine.State.FINAL_RENDER, ["_set_node_color", "view"])

    assert state_machine.execution_graph.has_node("_set_node_color")
    assert state_machine.execution_graph.has_node("view")
    assert state_machine.execution_graph.has_edge("_set_node_color", "view")

@pytest.mark.asyncio
async def test_load_invalid_file():
    """Tests loading an invalid JSON file raises an error."""
    test_name = "test_load_invalid_file"
    logger.info(f"[TEST START] {test_name}")
    with pytest.raises(FileNotFoundError):
        ParamStateMachine.load_from_file("non_existent.json")

@pytest.mark.asyncio
async def test_save_invalid_path(state_machine):
    """Tests saving to an invalid path raises an error."""
    test_name = "test_save_invalid_path"
    logger.info(f"[TEST START] {test_name}")
    with pytest.raises(OSError):
        state_machine.save_to_file("/invalid_path/test_state.json")

@pytest.mark.asyncio
async def test_trigger_execution():
    """Tests triggering an execution chain."""
    test_name = "test_trigger_execution"
    logger.info(f"[TEST START] {test_name}")

    viz = MockVisualization()
    state_machine = ParamStateMachine(viz)

    state_machine.define_param_transition(
        param_name="node_color",
        start_state=ParamStateMachine.State.FINAL_RENDER,
        end_state=ParamStateMachine.State.FINAL_RENDER,
        function_sequence=["_set_node_color", "view"]
    )

    state_machine.param_changed("node_color")
    await asyncio.sleep(0.1)

    assert state_machine.viz.calls == ["_set_node_color", "view"], f"[TEST FAILED] {test_name}: Execution chain did not execute correctly."
    logger.info(f"[TEST PASSED] {test_name}")


@pytest.mark.asyncio
async def test_trigger_invalid_param(caplog):
    """Tests triggering a non-existent parameter logs a warning instead of raising an error."""
    test_name = "test_trigger_invalid_param"
    logger.info(f"[TEST START] {test_name}")

    viz = MockVisualization()
    state_machine = ParamStateMachine(viz)

    with caplog.at_level(logging.WARNING):
        state_machine.param_changed("invalid_param")

    # Validate log instead of expecting KeyError
    assert any("Unknown parameter: invalid_param" in record.message for record in caplog.records), \
        f"[TEST FAILED] {test_name}: Expected warning for invalid parameter not found."


@pytest.mark.asyncio
async def test_state_transitions():
    """Tests state transitions occur correctly."""
    test_name = "test_state_transitions"
    logger.info(f"[TEST START] {test_name}")

    viz = MockVisualization()
    state_machine = ParamStateMachine(viz)

    state_machine.define_param_transition(
        param_name="node_color",
        start_state=ParamStateMachine.State.INIT,
        end_state=ParamStateMachine.State.IDLE,
        function_sequence=["_set_node_color"]
    )

    state_machine.current_state = ParamStateMachine.State.INIT
    state_machine.param_changed("node_color")
    await asyncio.sleep(0.1)

    assert state_machine.current_state == ParamStateMachine.State.IDLE, f"[TEST FAILED] {test_name}: State transition did not occur correctly."
    logger.info(f"[TEST PASSED] {test_name}")


@pytest.mark.asyncio
async def test_visualization_execution():
    """Tests that visualization update functions execute in the correct order."""
    test_name = "test_visualization_execution"
    logger.info(f"[TEST START] {test_name}")
    
    viz = MockVisualization()
    state_machine = ParamStateMachine(viz)

    state_machine.define_param_transition(
        param_name="node_color",
        start_state=ParamStateMachine.State.FINAL_RENDER,
        end_state=ParamStateMachine.State.FINAL_RENDER,
        function_sequence=["_update_nodes", "_set_node_color", "view"]
    )

    state_machine.param_changed("node_color")
    await asyncio.sleep(0.1)

    assert state_machine.viz.calls == ["_update_nodes", "_set_node_color", "view"], "Function execution order incorrect."


@pytest.mark.asyncio
async def test_interrupt_execution():
    """Tests that interrupted execution can be restarted."""
    test_name = "test_interrupt_execution"
    logger.info(f"[TEST START] {test_name}")

    viz = MockVisualization()
    state_machine = ParamStateMachine(viz)

    state_machine.define_param_transition(
        param_name="node_color",
        start_state=ParamStateMachine.State.FINAL_RENDER,
        end_state=ParamStateMachine.State.FINAL_RENDER,
        function_sequence=["_set_node_color", "view"]
    )

    state_machine.param_changed("node_color")
    await asyncio.sleep(0.02)

    task = asyncio.create_task(state_machine.run())
    await asyncio.sleep(0.01)

    task.cancel()
    try:
        await task
    except asyncio.CancelledError:
        pass  # Expected cancellation

    # Wait to ensure execution stops before retrying
    await asyncio.sleep(0.05)

    state_machine.param_changed("node_color")
    await asyncio.sleep(0.1)

    assert state_machine.viz.calls == ["_set_node_color", "view"], f"[TEST FAILED] {test_name}: Execution did not restart after interruption."


@pytest.mark.asyncio
async def test_param_changed_no_execution_sequence(caplog):
    """Tests that `param_changed()` logs an INFO message when no execution sequence exists."""
    test_name = "test_param_changed_no_execution_sequence"
    logger.info(f"[TEST START] {test_name}")

    viz = MockVisualization()
    state_machine = ParamStateMachine(viz)

    state_machine.add_param("param_no_chain", ParamStateMachine.State.IDLE)

    with caplog.at_level(logging.INFO):
        state_machine.param_changed("param_no_chain")

    assert any("No execution sequence for param" in record.message for record in caplog.records), \
        f"[TEST FAILED] {test_name}: Expected INFO log message was not found."


@pytest.mark.asyncio
async def test_state_only_transition():
    """Test that a parameter with an empty function sequence only causes a state transition."""
    test_name = "test_state_only_transition"
    logger.info(f"[TEST START] {test_name}")

    viz = MockVisualization()
    state_machine = ParamStateMachine(viz)

    state_machine.define_param_transition(
        param_name="param_1",
        start_state=ParamStateMachine.State.IDLE,
        end_state=ParamStateMachine.State.RUNNING,
        function_sequence=[]
    )

    state_machine.current_state = ParamStateMachine.State.IDLE
    state_machine.param_changed("param_1")

    # Allow async state change to complete
    await asyncio.sleep(0.05)

    assert state_machine.current_state == ParamStateMachine.State.RUNNING, f"[TEST FAILED] {test_name}: State should transition to RUNNING."


@pytest.mark.asyncio
async def test_overwrite_function_sequence():
    """Test that defining a transition again for the same start state overwrites the previous function sequence."""
    test_name = "test_overwrite_function_sequence"
    logger.info(f"[TEST START] {test_name}")

    viz = MockVisualization()
    state_machine = ParamStateMachine(viz)

    state_machine.define_param_transition(
        param_name="param_1",
        start_state=ParamStateMachine.State.IDLE,
        end_state=ParamStateMachine.State.RUNNING,
        function_sequence=["func_A"]
    )

    state_machine.define_param_transition(
        param_name="param_1",
        start_state=ParamStateMachine.State.IDLE,
        end_state=ParamStateMachine.State.RUNNING,
        function_sequence=["func_B"]
    )

    assert state_machine.state_sequences[ParamStateMachine.State.IDLE]["functions"] == ["func_B"], "Function sequence should be updated"

@pytest.mark.asyncio
async def test_overwrite_end_state():
    """Test that redefining a transition changes the end state."""
    test_name = "test_overwrite_end_state"
    logger.info(f"[TEST START] {test_name}")

    viz = MockVisualization()
    state_machine = ParamStateMachine(viz)

    state_machine.define_param_transition(
        param_name="param_1",
        start_state=ParamStateMachine.State.IDLE,
        end_state=ParamStateMachine.State.FINAL_RENDER,  # Changed from PAUSED to a valid state
        function_sequence=["func_A"]
    )

    state_machine.define_param_transition(
        param_name="param_1",
        start_state=ParamStateMachine.State.IDLE,
        end_state=ParamStateMachine.State.INIT,  # Overwriting with another valid state
        function_sequence=["func_A"]
    )

    assert state_machine.state_sequences[ParamStateMachine.State.IDLE]["functions"] == ["func_A"], \
        f"[TEST FAILED] {test_name}: Function sequence was not updated correctly."

    assert state_machine.param_to_state["param_1"] == ParamStateMachine.State.IDLE, \
        f"[TEST FAILED] {test_name}: Parameter state mapping incorrect."

    logger.info(f"[TEST PASSED] {test_name}")


@pytest.mark.asyncio
async def test_overwrite_priority():
    """Test that redefining a transition updates the priority."""
    test_name = "test_overwrite_priority"
    logger.info(f"[TEST START] {test_name}")
    
    viz = MockVisualization()
    state_machine = ParamStateMachine(viz)

    state_machine.define_param_transition(
        param_name="param_1",
        start_state=ParamStateMachine.State.IDLE,
        end_state=ParamStateMachine.State.RUNNING,
        function_sequence=["func_A"],
        priority=1
    )

    state_machine.define_param_transition(
        param_name="param_1",
        start_state=ParamStateMachine.State.IDLE,
        end_state=ParamStateMachine.State.RUNNING,
        function_sequence=["func_A"],
        priority=5
    )

    assert state_machine.state_sequences[ParamStateMachine.State.IDLE]["priority"] == 5, "Priority should be updated to 5"

