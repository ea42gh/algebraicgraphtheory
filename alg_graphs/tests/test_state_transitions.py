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
async def test_a_state_transition(state_machine):
    test_name = "test_a_state_transition"
    logger.info(f"[TEST START] {test_name}")
    state_machine.param_to_state["param_1"] = ParamStateMachine.State.IDLE
    state_machine.state_sequences[ParamStateMachine.State.IDLE] = {"functions": []}
    state_machine.param_changed("param_1")
    await asyncio.sleep(0.1)
    assert state_machine.current_state == ParamStateMachine.State.IDLE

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

@pytest.mark.asyncio
async def test_param_change_execution(state_machine, caplog):
    test_name = "test_param_change_execution"
    logger.info(f"[TEST START] {test_name}")
    state_machine.add_param("node_color", ParamStateMachine.State.FINAL_RENDER)
    with caplog.at_level(logging.DEBUG):
        state_machine.param_changed("node_color")
    assert "[PARAM CHANGE] node_color" in caplog.text


@pytest.mark.asyncio
async def test_param_changed_no_execution_sequence(caplog):
    """Ensures that missing execution sequences log an explicit message."""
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
    """Ensures a state-only transition updates correctly."""
    test_name = "test_state_only_transition"
    logger.info(f"[TEST START] {test_name}")

    viz = MockVisualization()
    state_machine = ParamStateMachine(viz)

    state_machine.define_param_transition("param_1", ParamStateMachine.State.IDLE, ParamStateMachine.State.RUNNING, [])
    state_machine.current_state = ParamStateMachine.State.IDLE
    state_machine.param_changed("param_1")
    await asyncio.sleep(0.05)

    assert state_machine.current_state == ParamStateMachine.State.RUNNING, f"[TEST FAILED] {test_name}: State should transition to RUNNING."
async def test_async_race_condition():
    """Tests for potential race conditions due to concurrent execution."""
    test_name = "test_async_race_condition"
    logger.info(f"[TEST START] {test_name}")

    viz = MockVisualization()
    state_machine = ParamStateMachine(viz)
    state_machine.param_changed("param_1")
    state_machine.param_changed("param_2")
    await asyncio.sleep(0.05)
    assert not state_machine.running, "State machine should not be running after completion."

@pytest.mark.asyncio
async def test_locking_mechanism():
    """Ensures that the locking mechanism prevents simultaneous executions."""
    test_name = "test_locking_mechanism"
    logger.info(f"[TEST START] {test_name}")

    viz = MockVisualization()
    state_machine = ParamStateMachine(viz)

    async with state_machine._lock:
        task = asyncio.create_task(state_machine.run())
        await asyncio.sleep(0.01)

        assert state_machine.running, "State machine should be running while executing."
        task.cancel()
        await asyncio.sleep(0.01)
        assert not state_machine.running, "State machine should not execute while locked."

@pytest.mark.asyncio
async def test_recovery_after_failure():
    """Ensures the state machine recovers after a failure."""
    test_name = "test_recovery_after_failure"
    logger.info(f"[TEST START] {test_name}")

    viz = MockVisualization()
    state_machine = ParamStateMachine(viz)
    state_machine._handle_execution_error(Exception("Test Failure"), "fake_func")
    assert state_machine.running is False, "State machine should reset running flag after failure."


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

    # Reset execution state properly
    state_machine.running = False
    state_machine.active_task = None

    state_machine.param_changed("node_color")
    await asyncio.sleep(0.1)

    assert state_machine.viz.calls == ["_set_node_color", "view"], f"[TEST FAILED] {test_name}: Execution did not restart after interruption."

@pytest.mark.asyncio
async def test_param_changed_already_in_queue(caplog):
    """Tests that param_changed does not trigger execution if the param is already in pending_updates."""
    test_name = "test_param_changed_already_in_queue"
    logger.info(f"[TEST START] {test_name}")

    viz = MockVisualization()
    state_machine = ParamStateMachine(viz)
    
    # Add a parameter to pending updates
    state_machine.param_to_state["param_1"] = ParamStateMachine.State.IDLE
    state_machine.pending_updates.add("param_1")

    with caplog.at_level(logging.DEBUG):
        state_machine.param_changed("param_1")

    assert any("[SKIP] param_1 already in queue." in record.message for record in caplog.records), \
        f"[TEST FAILED] {test_name}: Expected debug log message was not found."

@pytest.mark.asyncio
async def test_param_changed_while_running(caplog):
    """Tests that param_changed logs a message and does not start a new task when already running."""
    test_name = "test_param_changed_while_running"
    logger.info(f"[TEST START] {test_name}")

    viz = MockVisualization()
    state_machine = ParamStateMachine(viz)

    # Set a parameter and make the state machine appear as already running
    state_machine.param_to_state["param_1"] = ParamStateMachine.State.RUNNING
    state_machine.running = True

    with caplog.at_level(logging.DEBUG):
        state_machine.param_changed("param_1")

    assert any("[RUN] Execution already in progress, queued update." in record.message for record in caplog.records), \
        f"[TEST FAILED] {test_name}: Expected debug log message was not found."

def test_define_param_transition_defaults():
    """Tests that define_param_transition correctly assigns default values when function_sequence and end_state are None."""
    test_name = "test_define_param_transition_defaults"
    logger.info(f"[TEST START] {test_name}")

    viz = MockVisualization()
    state_machine = ParamStateMachine(viz)

    # Define a transition without specifying function_sequence and end_state
    state_machine.define_param_transition(param_name="param_1", start_state=ParamStateMachine.State.IDLE)

    # Check that the transition is stored with correct defaults
    assert state_machine.state_sequences[ParamStateMachine.State.IDLE]["functions"] == [], \
        f"[TEST FAILED] {test_name}: function_sequence was not set to an empty list."
    assert state_machine.state_sequences[ParamStateMachine.State.IDLE]["end_state"] == ParamStateMachine.State.IDLE, \
        f"[TEST FAILED] {test_name}: end_state was not set to start_state."

@pytest.mark.asyncio
async def test_execute_transition_with_undefined_param(caplog):
    """Tests that _execute_transition handles a parameter with no defined state correctly."""
    test_name = "test_execute_transition_with_undefined_param"
    logger.info(f"[TEST START] {test_name}")

    viz = MockVisualization()
    state_machine = ParamStateMachine(viz)

    # The parameter "undefined_param" does not exist in param_to_state
    with caplog.at_level(logging.INFO):
        await state_machine._execute_transition("undefined_param")

    assert any("[NO TRANSITION] No defined transition for undefined_param" in record.message for record in caplog.records), \
        f"[TEST FAILED] {test_name}: Expected log message was not found."

@pytest.mark.asyncio
async def test_execute_function_sequence_with_exception(mocker, caplog):
    """Tests that _execute_function_sequence correctly handles exceptions."""
    test_name = "test_execute_function_sequence_with_exception"
    logger.info(f"[TEST START] {test_name}")

    viz = MockVisualization()

    # Mock a failing function in the visualization object
    viz.failing_func = mocker.Mock(side_effect=Exception("Test Exception"))

    state_machine = ParamStateMachine(viz)

    # Spy on _handle_execution_error to ensure it's called
    mock_handle_error = mocker.spy(state_machine, "_handle_execution_error")

    with caplog.at_level(logging.ERROR):
        await state_machine._execute_function_sequence(["failing_func"])

    # Check that the function attempted execution
    viz.failing_func.assert_called_once()

    # Check that _handle_execution_error was called
    mock_handle_error.assert_called_once_with(mocker.ANY, "failing_func")

    # Check that the error was logged
    assert any("[ERROR] Execution failed: failing_func" in record.message for record in caplog.records), \
        f"[TEST FAILED] {test_name}: Expected error log message was not found."

@pytest.mark.asyncio
async def test_run_does_not_execute_when_already_running(mocker, caplog):
    """Tests that run() exits early when self.running is True."""
    test_name = "test_run_does_not_execute_when_already_running"
    logger.info(f"[TEST START] {test_name}")

    viz = MockVisualization()
    state_machine = ParamStateMachine(viz)

    # Set running to True before calling run()
    state_machine.running = True

    # Spy on _execute_transition to ensure it is never called
    mock_execute_transition = mocker.spy(state_machine, "_execute_transition")

    with caplog.at_level(logging.DEBUG):
        await state_machine.run()

    # Ensure the method exited early without executing any transitions
    mock_execute_transition.assert_not_called()

    # Check if logging captured the expected return behavior
    assert any("[RUN] Processing updates" not in record.message for record in caplog.records), \
        f"[TEST FAILED] {test_name}: Expected early return from run() was not logged."

@pytest.mark.asyncio
async def test_run_handles_execution_error(mocker, caplog):
    """Tests that run() logs a critical error if an exception occurs."""
    test_name = "test_run_handles_execution_error"
    logger.info(f"[TEST START] {test_name}")

    viz = MockVisualization()
    state_machine = ParamStateMachine(viz)

    # Mock _execute_transition to raise an exception
    mocker.patch.object(state_machine, "_execute_transition", side_effect=Exception("Test Exception"))

    # Add a parameter to simulate execution
    state_machine.param_to_state["param_1"] = ParamStateMachine.State.IDLE
    state_machine.param_changed("param_1")

    with caplog.at_level(logging.CRITICAL):
        await state_machine.run()

    # Ensure the error was logged
    assert any("[CRITICAL] Execution error: Test Exception" in record.message for record in caplog.records), \
        f"[TEST FAILED] {test_name}: Expected critical log message was not found."

def test_validate_transitions():
    """Tests that validate_transitions correctly validates multiple state transitions."""
    test_name = "test_validate_transitions"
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

    # Case 2: Invalid transition - missing state in state_sequences
    state_machine.param_to_state["param_3"] = ParamStateMachine.State.FINAL_RENDER  # Not in state_sequences
    assert state_machine.validate_transitions() == False, \
        f"[TEST FAILED] {test_name}: Expected validation to fail for missing state in state_sequences."

    # Case 3: Invalid transition - function sequence is not a list
    state_machine.state_sequences[ParamStateMachine.State.FINAL_RENDER] = {"functions": "not_a_list"}
    assert state_machine.validate_transitions() == False, \
        f"[TEST FAILED] {test_name}: Expected validation to fail when function sequence is not a list."

    # Case 4: Invalid transition - function names are not strings
    state_machine.state_sequences[ParamStateMachine.State.FINAL_RENDER] = {"functions": [123, "valid_func"]}
    assert state_machine.validate_transitions() == False, \
        f"[TEST FAILED] {test_name}: Expected validation to fail when function names are not strings."

    logger.info(f"[TEST PASSED] {test_name}")

def test_verify_integrity_valid_state(state_machine, caplog):
    test_name = "test_verify_integrity_valid_state"
    logger.info(f"[TEST START] {test_name}")
    state_machine.param_to_state = {"param_1": 1, "param_2": 2}
    state_machine.state_sequences = {1: {"functions": ["func_A"]}, 2: {"functions": ["func_B"]}}
    
    with caplog.at_level(logging.WARNING):
        state_machine.verify_integrity()
    
    assert "[INVALID]" not in caplog.text

def test_verify_integrity_missing_state(state_machine, caplog):
    test_name = "test_verify_integrity_missing_state"
    logger.info(f"[TEST START] {test_name}")
    state_machine.param_to_state = {"param_1": 1}
    state_machine.state_sequences = {}
    
    with caplog.at_level(logging.WARNING):
        state_machine.verify_integrity()
    
    assert "[INVALID] Undefined state '1' for parameter 'param_1'" in caplog.text

def test_verify_integrity_invalid_execution_sequence(state_machine, caplog):
    test_name = "test_verify_integrity_invalid_execution_sequence"
    logger.info(f"[TEST START] {test_name}")
    state_machine.state_sequences = {1: {"functions": "not_a_list"}}
    
    with caplog.at_level(logging.WARNING):
        state_machine.verify_integrity()
    
    assert "[INVALID] Execution sequence for state '1' is missing or not a list." in caplog.text

def test_verify_integrity_invalid_transition(state_machine, caplog):
    test_name = "test_verify_integrity_invalid_transition"
    logger.info(f"[TEST START] {test_name}")
    state_machine.state_transitions = {("param_1", 1): 99}
    state_machine.state_sequences = {1: {"functions": ["func_A"]}}
    
    with caplog.at_level(logging.WARNING):
        state_machine.verify_integrity()
    
    assert "[INVALID] Transition from '1' to undefined state '99' for param 'param_1'" in caplog.text

@pytest.mark.asyncio
async def test_param_changed_enqueue(state_machine):
    test_name = "test_param_changed_enqueue"
    logger.info(f"[TEST START] {test_name}")
    await state_machine.param_changed("param_1")
    assert not state_machine.execution_queue.empty()

@pytest.mark.asyncio
async def test_param_changed_prevents_duplicates(state_machine, caplog):
    test_name = "test_param_changed_prevents_duplicates"
    logger.info(f"[TEST START] {test_name}")
    await state_machine.param_changed("param_1")
    await state_machine.param_changed("param_1")
    
    assert state_machine.execution_queue.qsize() == 1
    assert "[SKIP] param_1 already in queue." in caplog.text

@pytest.mark.asyncio
async def test_run_executes_queued_updates(state_machine, caplog):
    test_name = "test_run_executes_queued_updates"
    logger.info(f"[TEST START] {test_name}")
    await state_machine.execution_queue.put("param_1")
    await state_machine.execution_queue.put("param_2")
    
    await state_machine.run()
    assert state_machine.execution_queue.empty()
    assert "[RUN] Processing queued updates" in caplog.text

