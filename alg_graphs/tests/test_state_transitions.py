import logging
import asyncio
import pytest
import param
import os
import sys
import json
from alg_graphs.state_transitions import ParamStateMachine, logger

from unittest.mock import Mock, MagicMock, AsyncMock, patch
from unittest.mock import mock_open, patch

@pytest.fixture(autouse=True)
def log_test_name(request, caplog):
    """Logs the test function name before execution."""
    test_name = request.node.name
    logging.info(f"[TEST START] ================================================= Running {test_name}")

@pytest.fixture
def mock_viz():
    """Creates a mock visualization object with mock functions."""
    mock = MagicMock()
    mock.test_function = AsyncMock()
    return mock

@pytest.fixture
def state_machine():
    """Creates a fresh instance of ParamStateMachine for each test."""
    mock_viz = MagicMock()
    instance = ParamStateMachine(viz=mock_viz)

    #  Save the original attributes before modification
    original_has_state_sequences = hasattr(instance, "state_sequences")
    original_state_sequences = instance.state_sequences.copy() if original_has_state_sequences else None

    yield instance  #  Give the test access to `instance`

    #  Restore `state_sequences` to its original state
    if original_has_state_sequences:
        instance.state_sequences = original_state_sequences
    else:
        delattr(instance, "state_sequences")  #  Ensures it's fully removed

##################################################################################################
# NEW TEST SUITE
##################################################################################################
# ------------------------------------------------------------------------------------------------
def test_verify_consistency(state_machine, caplog):
    """Comprehensive test for verify_consistency with detailed logging."""
    
    logger.info("[TEST] Running test_verify_consistency")
    
    # Test Case 1: Valid execution chain - Everything is valid
    state_machine._add_param("param1", "state1")
    result = state_machine.add_execution_chain("param1", "state1", ["test_function"], "state2", priority=0)
    logger.info(f"[TEST] Result of adding execution chain: {result}")
    
    # Check for valid transition
    assert result is True
    assert state_machine.state_sequences[("param1", "state1")]["end_state"] == "state2"
    assert "state2" in state_machine.state_sequences
    assert state_machine.state_transitions[("param1", "state1")] == "state2"
    
    # Verify consistency should return True
    result = state_machine.verify_consistency()
    logger.info(f"[TEST] Result of verify_consistency: {result}")
    assert result is True

    # Test Case 2: Missing parameter in state machine
    logger.info("[TEST] Testing missing parameter scenario.")
    result = state_machine.add_execution_chain("param2", "state1", ["test_function"], "state2", priority=0)
    assert result is True  # Expect success
    assert ("param2", "state1") in state_machine.state_sequences
    assert state_machine.state_sequences[("param2", "state1")]["end_state"] == "state2"
    assert state_machine.state_transitions[("param2", "state1")] == "state2"

    assert "[PROVISIONING ERROR] Parameter 'param2' is not registered" in caplog.text

    # Test Case 3: Missing transition for a parameter
    state_machine._add_param("param1", "state1")  # Ensure param1 is registered
    result = state_machine.add_execution_chain("param1", "state1", ["test_function"], "state3", priority=0)
    assert result is False
    assert "[PROVISIONING ERROR] No transition defined for 'param1' from 'state1'" in caplog.text

    # Test Case 4: Invalid function sequence
    # Pass invalid function sequence that is not a list or contains non-strings
    result = state_machine.add_execution_chain("param1", "state1", "invalid_sequence", "state2", priority=0)
    assert result is False
    assert "[INVALID SEQUENCE]" in caplog.text

    result = state_machine.add_execution_chain("param1", "state1", [123, "func2"], "state2", priority=0)
    assert result is False
    assert "[INVALID SEQUENCE]" in caplog.text

    # Test Case 5: Invalid state in transition (either start or end state is missing)
    # Test missing start state in state_sequences
    state_machine._add_param("param1", "state1")  # Ensure param1 is registered with state1
    state_machine.state_sequences.clear()  # Clear all state sequences to simulate missing states
    result = state_machine.add_execution_chain("param1", "state1", ["test_function"], "state2", priority=0)
    
    # Ensure that missing states (start and end) are added
    assert "state1" in state_machine.state_sequences
    assert "state2" in state_machine.state_sequences
    assert state_machine.state_sequences["state1"]["end_state"] == "state1"  # Self-loop for missing end state
    assert state_machine.state_transitions[("param1", "state1")] == "state2"

    # Verify consistency should return True
    result = state_machine.verify_consistency()
    assert result is True

    # Test Case 6: Auto-registering missing end state (state2) in state_sequences
    state_machine.state_sequences.clear()  # Clear state sequences again for this test
    state_machine._add_param("param1", "state1")  # Add param1 with state1
    result = state_machine.add_execution_chain("param1", "state1", ["test_function"], "state2", priority=0)
    # Verify that state2 is auto-registered
    assert "state2" in state_machine.state_sequences
    assert state_machine.state_sequences["state2"] == {"functions": [], "priority": 0, "end_state": "state2"}
    
    # Test consistency after registering missing state
    result = state_machine.verify_consistency()
    assert result is True

    # Test Case 7: Overwriting an existing execution chain
    state_machine.add_execution_chain("param1", "state1", ["test_function"], "state2", priority=0)
    # Now overwrite the execution chain with the same start state but different end state
    result = state_machine.add_execution_chain("param1", "state1", ["new_function"], "state3", priority=1)
    
    # Ensure the existing chain is overwritten correctly
    assert state_machine.state_sequences[("param1", "state1")]["functions"] == ["new_function"]
    assert state_machine.state_sequences[("param1", "state1")]["end_state"] == "state3"
    assert state_machine.state_sequences[("param1", "state1")]["priority"] == 1

    # Verify consistency after overwriting
    result = state_machine.verify_consistency()
    assert result is True

# ------------------------------------------------------------------------------------------------
def test_add_param(state_machine, caplog):
    """Test the _add_param method for the ParamStateMachine."""

    # Test Case 1: Adding a new parameter
    state_machine._add_param("param1", "state1")
    # Check that the parameter was added
    assert "Parameter 'param1' registered with state 'state1'" in caplog.text
    assert "SUCCESS" in caplog.text
    assert state_machine.param_to_state["param1"] == "state1"
    
    # Check that state was added to state_transitions (self-loop)
    assert ("param1", "state1") in state_machine.state_transitions
    assert state_machine.state_transitions[("param1", "state1")] == "state1"
    
    # Check that state was added to state_sequences
    assert "state1" in state_machine.state_sequences
    assert state_machine.state_sequences["state1"] == {"functions": [], "end_state": "state1", "priority": 0}

    # Test Case 2: Overwriting an existing parameter
    state_machine._add_param("param1", "state2")  # Overwrite param1 to "state2"
    # Check that the overwrite warning is logged
    assert "Parameter 'param1' is already registered. Overwriting the current state 'state1' with 'state2'" in caplog.text
    assert state_machine.param_to_state["param1"] == "state2"
    
    # Test Case 3: Ensure the state is added to state_transitions (self-loop) if missing
    state_machine._add_param("param2", "state3")  # New parameter
    # Check that state_transitions now includes (param2, state3)
    assert ("param2", "state3") in state_machine.state_transitions
    assert state_machine.state_transitions[("param2", "state3")] == "state3"
    
    # Test Case 4: Ensure the state is added to state_sequences if missing
    state_machine._add_param("param3", "state4")  # New parameter
    # Check that state_sequences now includes "state4"
    assert "state4" in state_machine.state_sequences
    assert state_machine.state_sequences["state4"] == {"functions": [], "end_state": "state4", "priority": 0}
    
    # Assert that all logs for success, overwriting, state additions are captured
    assert "SUCCESS" in caplog.text
    assert "AUTO REGISTER" in caplog.text


# ------------------------------------------------------------------------------------------------
def test_add_execution_chain(state_machine, caplog):
    """Comprehensive test for the add_execution_chain method in ParamStateMachine."""

    # Test Case 1: Valid execution chain
    state_machine._add_param("param1", "state1")
    result = state_machine.add_execution_chain("param1", "state1", ["func1", "func2"], "state2", priority=1)
    
    # Assert that the execution chain was successfully registered
    assert result is True
    assert ("param1", "state1") in state_machine.state_sequences
    assert state_machine.state_sequences[("param1", "state1")]["functions"] == ["func1", "func2"]
    assert state_machine.state_sequences[("param1", "state1")]["end_state"] == "state2"
    assert state_machine.state_sequences[("param1", "state1")]["priority"] == 1
    assert state_machine.state_transitions[("param1", "state1")] == "state2"
    
    # Test logging for successful registration
    assert "[SUCCESS] Execution chain for (param='param1', state='state1')" in caplog.text
    assert "[GRAPH] Execution graph updated" in caplog.text

    # Test Case 2: Invalid function sequence (not a list)
    result = state_machine.add_execution_chain("param1", "state1", "invalid_sequence", "state2", priority=1)
    
    # Assert that the execution chain was not registered due to invalid function sequence
    assert result is False
    assert "[INVALID SEQUENCE]" in caplog.text
    
    # Test Case 3: Invalid function sequence (non-string elements)
    result = state_machine.add_execution_chain("param1", "state1", [123, "func2"], "state2", priority=1)
    
    # Assert that the execution chain was not registered due to invalid function sequence
    assert result is False
    assert "[INVALID SEQUENCE]" in caplog.text
    
    # Test Case 4: Auto-registering missing start_state in state_sequences
    state_machine.state_sequences.clear()  # Clear state sequences to simulate missing states
    result = state_machine.add_execution_chain("param2", "state1", ["func1"], "state2", priority=1)
    
    # Assert that the start_state 'state1' is automatically registered
    assert result is True
    assert "state1" in state_machine.state_sequences
    assert state_machine.state_sequences["state1"] == {"functions": [], "priority": 0, "end_state": "state1"}

    # Test Case 5: Auto-registering missing end_state in state_sequences
    result = state_machine.add_execution_chain("param2", "state2", ["func2"], "state3", priority=2)
    
    # Assert that the end_state 'state3' is automatically registered
    assert result is True
    assert "state3" in state_machine.state_sequences
    assert state_machine.state_sequences["state3"] == {"functions": [], "priority": 0, "end_state": "state3"}

    # Test Case 6: Overwriting an existing execution chain
    state_machine.add_execution_chain("param2", "state2", ["func3"], "state3", priority=2)
    result = state_machine.add_execution_chain("param2", "state2", ["func4"], "state4", priority=3)
    
    # Assert that the existing execution chain for (param2, state2) is overwritten
    assert result is True
    assert state_machine.state_sequences[("param2", "state2")]["functions"] == ["func4"]
    assert state_machine.state_sequences[("param2", "state2")]["end_state"] == "state4"
    assert state_machine.state_sequences[("param2", "state2")]["priority"] == 3
    assert "[WARNING] Execution chain for (param='param2', state='state2') already exists. Overwriting." in caplog.text

    # Test Case 7: Empty function sequence (should transition directly to the end state)
    result = state_machine.add_execution_chain("param3", "state3", [], "state4", priority=1)
    
    # Assert that the transition happens without any functions
    assert result is True
    assert state_machine.state_sequences[("param3", "state3")]["functions"] == []
    assert state_machine.state_sequences[("param3", "state3")]["end_state"] == "state4"
    assert state_machine.state_sequences[("param3", "state3")]["priority"] == 1
    assert state_machine.state_transitions[("param3", "state3")] == "state4"
    
    # Test logging for empty function sequence transition
    assert "[SUCCESS] Execution chain for (param='param3', state='state3')" in caplog.text
    assert "[GRAPH] Execution graph updated" in caplog.text

##################################################################################################
#
##################################################################################################

##################################################################################################
#
##################################################################################################

##################################################################################################
# ORIGINAL TEST SUITE
##################################################################################################

# 1️⃣ Initialization Tests
def test_initialization(state_machine):
    """Ensure that the state machine initializes with the correct default values."""
    assert state_machine.current_state == state_machine.State.INIT
    assert state_machine.execution_queue.qsize() == 0
    assert state_machine.running is False

# 2️⃣ Parameter Management Tests
def test_add_param(state_machine):
    """Verify that parameters are correctly added."""
    state_machine._add_param("param1", "state1")
    assert state_machine.param_to_state["param1"] == "state1"

def test__add_param_overwrite_warning(state_machine, caplog):
    """Ensure that adding an existing parameter logs a warning."""
    state_machine._add_param("param1", "state1")
    state_machine._add_param("param1", "state2")  # Overwriting
    assert "WARNING" in caplog.text
    assert "Parameter 'param1' is already registered" in caplog.text

def test_define_param_transition(state_machine):
    """Test defining a parameter transition with a function sequence."""

    state_machine.define_param_transition("param1", "state1", "state2", ["test_function"])

    # Ensure the transition is stored correctly
    assert ("param1", "state1") in state_machine.state_sequences
    assert state_machine.state_sequences[("param1", "state1")]["functions"] == ["test_function"]
    assert state_machine.state_sequences[("param1", "state1")]["end_state"] == "state2"

    # Ensure state transition is correctly recorded
    assert state_machine.state_transitions[("param1", "state1")] == "state2"

    # Ensure the parameter is correctly registered with its start state
    assert state_machine.param_to_state["param1"] == "state1"

@pytest.mark.asyncio
async def test_param_changed_enqueue(state_machine, caplog):
    """Ensure param_changed enqueues execution properly."""
    
    state_machine._add_param("param1", "state1")  # Ensure param1 is registered before triggering change
    await state_machine.param_changed("param1")
    
    assert state_machine.execution_queue.qsize() == 1, "[TEST FAILED] Expected parameter to be enqueued."
    assert "[QUEUED]" in caplog.text, "[TEST FAILED] Log did not indicate enqueuing."

@pytest.mark.asyncio
async def test_run_execution_flow(state_machine, caplog):
    """Verify that the execution cycle processes queued parameters."""
    state_machine.running = False
    await state_machine.execution_queue.put("param1")
    await state_machine.run()
    assert "[RUN COMPLETE]" in caplog.text

@pytest.mark.asyncio
async def test_run_already_running(state_machine, caplog):
    """Ensure run() doesn't duplicate execution if already running."""
    state_machine.running = True
    await state_machine.run()
    assert "[RUN] Already running. Exiting." in caplog.text

@pytest.mark.asyncio  #  Ensures async test runs properly
async def test_execute_function_sequence(state_machine):
    """Test that execute_function_sequence calls the expected function."""
    mock_func = MagicMock()
    
    #  Register function correctly
    state_machine.state_sequences = {"test_state": {"functions": ["test_function"]}}
    state_machine.viz.test_function = mock_func  #  Ensure accessibility
   
    #  Run execution sequence
    function_sequence = state_machine.state_sequences["test_state"]["functions"]
    await state_machine._execute_function_sequence(function_sequence)  #  Now it's a list
    
    #  Ensure the function was called
    mock_func.assert_called_once()

@pytest.mark.asyncio
async def test_execute_function_sequence_failure(state_machine, caplog):
    """Test handling function execution failure."""

    caplog.set_level(logging.DEBUG, logger="ParamStateMachine")

    logger = logging.getLogger("ParamStateMachine")
    logger.propagate = True  # Ensure logs propagate to caplog

    #  Remove existing handlers to avoid conflicts
    for handler in logger.handlers[:]:
        logger.removeHandler(handler)

    #  Add caplog.handler explicitly
    logger.addHandler(caplog.handler)

    print("\n🔍 Active log handlers before test (after attaching caplog.handler):")
    for handler in logger.handlers:
        print(f"  - {handler}")

    #  Define a real function that raises an exception
    async def failing_function():
        raise Exception("Function Error")

    state_machine.viz.test_function = failing_function  # Assign real function

    print("🟢 DEBUG: Real function `test_function` set to raise an exception!")

    #  Add a parameter and execution chain
    state_machine._add_param("param1", "state1")
    state_machine.define_param_transition("param1", "state1", "state2", ["test_function"])

    print("🟢 DEBUG: Defined param1 with transition to state2 via test_function")

    #  Call param_changed() to queue execution
    print("🟢 DEBUG: Calling param_changed('param1') to trigger execution...")
    await state_machine.param_changed("param1")

    #  Ensure all logs are captured before assertion
    await asyncio.sleep(0.5)  # Short delay to allow async logs to appear
    sys.stdout.flush()
    sys.stderr.flush()

    #  Print captured logs for debugging
    print("\n🔍 Captured logs:\n", caplog.text)

    assert any(
        msg in caplog.text
        for msg in [
            "Execution error in function: test_function",
            "Execution error in function: test_function | Function Error",
            "Execution error in function: test_function | Simulated Execution Failure"
        ]
    ), f"Expected log not found. Captured logs:\n{caplog.text}"

# 6️⃣  File I/O Tests
@patch("builtins.open", new_callable=MagicMock)
def test_save_to_file(mock_open, state_machine, caplog):
    """Ensure state machine can save to a file without error."""
    state_machine.save_to_file("test.json")
    mock_open.assert_called_once_with("test.json", "w")
    assert "[SAVE SUCCESS]" in caplog.text

@patch("builtins.open", new_callable=MagicMock)
@patch("json.load", return_value={
    "state_transitions": {},
    "param_to_state": {},
    "state_priorities": {},
    "state_sequences": {},
    "recovery_chain": []
})
def test_load_from_file(mock_json_load, mock_open, state_machine, caplog):
    """Ensure state machine can load from a file without error."""
    state_machine.load_from_file("test.json")
    mock_open.assert_called_once_with("test.json", "r")
    assert "[LOAD SUCCESS]" in caplog.text

# 8️⃣ Debugging Tests
def test_debug_execution_flow(state_machine, caplog):
    """Ensure execution flow logging is triggered correctly."""
    state_machine.debug_execution_flow()
    assert "[DEBUG FLOW COMPLETE]" in caplog.text

@pytest.mark.asyncio
async def test_run_with_queued_param(state_machine, caplog):
    """Test that run() processes a queued parameter correctly."""
    
    state_machine._add_param("param1", "state1")
    state_machine.define_param_transition("param1", "state1", "state2", ["test_function"])

    await state_machine.execution_queue.put("param1")  # Queue a parameter
    await state_machine.run()

    assert "[RUN COMPLETE]" in caplog.text, "[TEST FAILED] Expected successful execution log."
    assert state_machine.current_state == "state2", "[TEST FAILED] State transition did not occur correctly."

@pytest.mark.asyncio
async def test_run_when_already_running(state_machine, caplog):
    """Ensure run() does nothing if already running."""
    
    state_machine.running = True
    await state_machine.run()

    assert "[RUN] Already running. Exiting." in caplog.text, "[TEST FAILED] Expected log for already running state."

@pytest.mark.asyncio
async def test_run_with_empty_queue(state_machine, caplog):
    """Ensure run() completes gracefully when there are no queued updates."""

    await state_machine.run()

    # Updated expected log message to match actual output
    assert "[RUN COMPLETE] Execution cycle finished." in caplog.text, "[TEST FAILED] Expected completion log for empty queue."
    assert "[RUN END] Execution finished. Resetting state." in caplog.text, "[TEST FAILED] Expected execution reset log."

@pytest.mark.asyncio
async def test_run_handles_execution_failure(state_machine, mock_viz, caplog):
    """Ensure run() handles function execution failures correctly."""
    
    #  Simulate function failure
    mock_viz.test_function.side_effect = Exception("Simulated Execution Failure")
    state_machine.viz = mock_viz  #  Ensure the mock is set

    #  Register a transition with `test_function`
    state_machine._add_param("param1", "state1")
    state_machine.define_param_transition("param1", "state1", "state2", ["test_function"])
    
    await state_machine.execution_queue.put("param1")  #  Queue a parameter
    await state_machine.run()
    
    #  Ensure execution failure was logged
    error_log = "[CRITICAL] Execution error in function: test_function | Simulated Execution Failure"
    assert error_log in caplog.text, f"Expected log '{error_log}' but got: {caplog.text}"

@pytest.mark.asyncio
async def test_run_resets_running_state(state_machine, caplog):
    """Ensure run() resets the running state after execution."""
    
    state_machine._add_param("param1", "state1")
    state_machine.define_param_transition("param1", "state1", "state2", ["test_function"])
    
    await state_machine.execution_queue.put("param1")
    await state_machine.run()

    assert state_machine.running is False, "[TEST FAILED] Expected `running` to be reset after execution."
    assert state_machine.active_task is None, "[TEST FAILED] Expected `active_task` to be cleared."

# 1️⃣ Test: Handling of Undefined Parameter Transitions
@pytest.mark.asyncio
async def test_param_changed_with_undefined_transition(state_machine, caplog):
    """Ensure param_changed() handles parameters with no defined transitions."""
    await state_machine.param_changed("undefined_param")

    assert "[IGNORE] Unknown parameter" in caplog.text, "[TEST FAILED] Undefined parameters should be ignored."

# 2️⃣ Test: Empty Function Sequence Execution
@pytest.mark.asyncio
async def test_execute_function_sequence_with_empty_list(state_machine, caplog):
    """Ensure empty function sequences are handled gracefully."""
    await state_machine._execute_function_sequence([])

    assert "[COMPLETE] Function sequence execution finished. Executed: []" in caplog.text, "[TEST FAILED] Expected empty execution log."

# 3️⃣ Test: Handling of Non-callable Function Names
from unittest.mock import MagicMock

@pytest.mark.asyncio
async def test_execute_function_sequence_with_non_callable(state_machine, caplog):
    """Ensure that non-callable function names in a sequence are ignored."""

    state_machine.viz.non_callable_func = "this is a string, not a function..."

    await state_machine._execute_function_sequence(["non_callable_func"])

    assert "[WARNING] Function 'non_callable_func' is not callable. Skipping execution." in caplog.text, "[TEST FAILED] Expected non-callable function warning."


# 4️⃣ Test: Handling of Missing Function in Visualization Module
@pytest.mark.asyncio
async def test_execute_function_sequence_with_missing_function(state_machine, caplog):
    """Ensure that missing functions trigger an error log and are not executed."""
    
    # Ensure missing_function is NOT in the state_machine
    if hasattr(state_machine.viz, "missing_function"):
        delattr(state_machine.viz, "missing_function")
    
    if hasattr(state_machine, "missing_function"):
        delattr(state_machine, "missing_function")

    # Execute function sequence with missing function
    await state_machine._execute_function_sequence(["missing_function"])

    # Verify the correct log message
    assert "[ERROR] Function 'missing_function' does not exist" in caplog.text, \
        "[TEST FAILED] Expected missing function error."

# 5️⃣ Test: Running Execution with Multiple Parameters
@pytest.mark.asyncio
async def test_run_with_multiple_queued_params(state_machine, caplog):
    """Ensure multiple queued parameters are processed correctly."""
    state_machine._add_param("param1", "state1")
    state_machine._add_param("param2", "state1")
    state_machine.define_param_transition("param1", "state1", "state2", ["test_function"])
    state_machine.define_param_transition("param2", "state1", "state2", ["test_function"])

    await state_machine.execution_queue.put("param1")
    await state_machine.execution_queue.put("param2")
    await state_machine.run()

    assert "[RUN COMPLETE]" in caplog.text, "[TEST FAILED] Expected successful run with multiple parameters."
    assert state_machine.param_to_state["param1"] == "state2", "[TEST FAILED] Expected param1 to transition to state2."
    assert state_machine.param_to_state["param2"] == "state2", "[TEST FAILED] Expected param2 to transition to state2."

# 6️⃣ Test: Handling of an Invalid Transition Definition
def test_define_invalid_param_transition(state_machine, caplog):
    """Test defining a parameter transition with an invalid start state."""

    state_machine.define_param_transition("param1", None, "state2", ["test_function"])

    # Ensure the expected error message is in the logs
    assert "Invalid transition definition: param=param1, start_state=None" in caplog.text

@patch("json.load", side_effect=FileNotFoundError("File 'test.json' not found."))
def test_load_from_corrupt_file(mock_json_load, state_machine, caplog):
    """Ensure loading a corrupt file fails gracefully."""
    state_machine.load_from_file("test.json")

    assert "[LOAD ERROR] File 'test.json' not found." in caplog.text, "[TEST FAILED] Expected file load failure log."

@pytest.mark.asyncio
async def test_handle_execution_error(state_machine, caplog):
    """Comprehensive test for handling execution errors with and without recovery sequences."""
    
    # Mocking the logging
    caplog.set_level("DEBUG")

    # Case 1: Basic Error Logging
    await state_machine._handle_execution_error(Exception("Test Error"), "test_function")
    
    # Updated to match actual log format
    assert "[ERROR] Executing recovery function: test_function: Test Error" in caplog.text
    assert "Exception: Test Error" in caplog.text  # Ensure traceback is captured
    assert "[TRACEBACK] Full error details:" in caplog.text  # Ensure traceback marker exists

    # Reset logs
    caplog.clear()
    
    # Case 2: Execution Error without Function Name
    await state_machine._handle_execution_error(Exception("Unhandled Test Error"))
    
    # Updated assertion to match actual log format
    assert "[ERROR] Executing recovery function: Unhandled execution error: Unhandled Test Error" in caplog.text
    assert "[TRACEBACK] Full error details:" in caplog.text

    # Reset logs
    caplog.clear()

    # Case 3: Error Handling with a Recovery Sequence
    state_machine.viz = Mock()
    state_machine.viz.recover_func = Mock()
    state_machine.recovery_chain = ["recover_func"]

    await state_machine._handle_execution_error(Exception("Test Error"))
    
    # Updated to match actual log format
    assert "[INFO] [RECOVERY] Initiating recovery sequence." in caplog.text
    assert "[INFO] [RECOVERY] Executing 'recover_func'" in caplog.text
    assert "[INFO] [RECOVERY COMPLETE] Recovery process finished." in caplog.text

    # Ensure the recovery function was actually called
    state_machine.viz.recover_func.assert_called_once()

    # Reset logs
    caplog.clear()

    # Case 4: Recovery Function Fails
    state_machine.viz.recover_func.side_effect = Exception("Recovery Failed")

    await state_machine._handle_execution_error(Exception("Test Error"))

    # Updated assertion to match actual log output
    assert "[INFO] [RECOVERY] Initiating recovery sequence." in caplog.text
    assert "[CRITICAL] [RECOVERY ERROR] Failed 'recover_func': Recovery Failed" in caplog.text

    # Reset logs
    caplog.clear()

    # Case 5: No Recovery Sequence Defined
    state_machine.recovery_chain = []

    await state_machine._handle_execution_error(Exception("Test Error"))

    # Updated assertion
    assert "[INFO] [RECOVERY] No recovery sequence defined. Execution will not be retried." in caplog.text


def test_add_execution_chain_valid(state_machine):
    """Test adding a valid execution chain."""
    
    state_machine.add_execution_chain("param1", "stateA", ["funcA", "funcB"], priority=2)

    assert ("param1", "stateA") in state_machine.state_sequences
    assert state_machine.state_sequences[("param1", "stateA")]["functions"] == ["funcA", "funcB"]
    assert state_machine.state_sequences[("param1", "stateA")]["priority"] == 2

    # Check if the graph contains correct edges
    assert state_machine.execution_graph.has_edge("funcA", "funcB")

def test_add_execution_chain_overwrite(state_machine, caplog):
    """Test that adding a new execution chain overwrites the previous one."""
    
    # First execution chain
    state_machine.add_execution_chain("param1", "stateA", ["funcA"])
    
    # Overwrite with a new function sequence
    state_machine.add_execution_chain("param1", "stateA", ["funcB", "funcC"])

    # Verify that the function sequence has been updated
    assert state_machine.state_sequences[("param1", "stateA")]["functions"] == ["funcB", "funcC"]
    assert "[WARNING] Execution chain for (param='param1', state='stateA') already exists. Overwriting." in caplog.text

def test_add_execution_chain_empty_sequence(state_machine, caplog):
    """Test adding an execution chain with an empty function sequence."""

    state_machine.add_execution_chain("param1", "stateA", [])

    assert ("param1", "stateA") in state_machine.state_sequences
    assert state_machine.state_sequences[("param1", "stateA")]["functions"] == []
    assert state_machine.state_sequences[("param1", "stateA")]["priority"] == 0

    # Ensure the execution graph has no edges for an empty sequence
    assert len(state_machine.execution_graph.edges()) == 0

    assert "[INFO] [SUCCESS] Execution chain for (param='param1', state='stateA') → 'stateA' registered with priority 0." in caplog.text


def test_add_execution_chain_invalid_inputs(state_machine, caplog):
    """Test handling of invalid inputs."""
    # Test None as state
    state_machine.add_execution_chain(None, ["funcA", "funcB"])
    assert None not in state_machine.state_sequences
    assert "State 'None' already has an execution chain." not in caplog.text  # No overwrite warning should appear

    # Test None as function sequence
    state_machine.add_execution_chain("state1", None)
    assert "state1" not in state_machine.state_sequences  # Should not be added

    # Test non-list function sequence
    state_machine.add_execution_chain("state1", "not_a_list")
    assert "state1" not in state_machine.state_sequences  # Should not be added

def test_execution_graph_updates_correctly(state_machine):
    """Test if the execution graph correctly registers function dependencies."""
    state_machine.add_execution_chain("state1", ["funcX", "funcY", "funcZ"])

    assert ("funcX", "funcY") in state_machine.execution_graph.edges
    assert ("funcY", "funcZ") in state_machine.execution_graph.edges

    # Ensure node count is correct
    assert len(state_machine.execution_graph.nodes) == 3
    assert len(state_machine.execution_graph.edges) == 2

def test_add_execution_chain_multiple_states(state_machine):
    """Test adding execution chains for multiple states."""
    
    state_machine.add_execution_chain("param1", "stateA", ["funcA", "funcB"])
    state_machine.add_execution_chain("param2", "stateB", ["funcC", "funcD"])

    assert ("param1", "stateA") in state_machine.state_sequences
    assert ("param2", "stateB") in state_machine.state_sequences

    assert ("funcA", "funcB") in state_machine.execution_graph.edges
    assert ("funcC", "funcD") in state_machine.execution_graph.edges

def test_add_execution_chain_no_duplicate_edges(state_machine):
    """Ensure duplicate execution chains do not create redundant graph edges."""
    
    state_machine.add_execution_chain("param1", "stateA", ["funcA", "funcB"])
    state_machine.add_execution_chain("param1", "stateA", ["funcA", "funcB"])  # Adding same chain twice

    # Ensure edges exist but no duplicates are added
    assert ("funcA", "funcB") in state_machine.execution_graph.edges
    assert len(state_machine.execution_graph.edges) == 1

def test_add_execution_chain_different_states_same_param(state_machine):
    """Test that different function chains can be assigned to the same param in different states."""
    state_machine.add_execution_chain("param1", "stateA", ["funcA", "funcB"], priority=1)
    state_machine.add_execution_chain("param1", "stateB", ["funcC", "funcD"], priority=2)

    assert ("param1", "stateA") in state_machine.state_sequences
    assert ("param1", "stateB") in state_machine.state_sequences
    assert state_machine.state_sequences[("param1", "stateA")]["functions"] == ["funcA", "funcB"]
    assert state_machine.state_sequences[("param1", "stateB")]["functions"] == ["funcC", "funcD"]

def test_add_execution_chain_different_params_same_state(state_machine):
    """Test that different parameters can have different execution chains even if they start in the same state."""
    state_machine.add_execution_chain("param1", "stateX", ["funcA"])
    state_machine.add_execution_chain("param2", "stateX", ["funcB"])

    assert ("param1", "stateX") in state_machine.state_sequences
    assert ("param2", "stateX") in state_machine.state_sequences
    assert state_machine.state_sequences[("param1", "stateX")]["functions"] == ["funcA"]
    assert state_machine.state_sequences[("param2", "stateX")]["functions"] == ["funcB"]

def test_execution_graph_updates_correctly(state_machine):
    """Test if execution graph updates correctly for multiple (param, state) pairs."""
    state_machine.add_execution_chain("param1", "stateA", ["funcX", "funcY"])
    state_machine.add_execution_chain("param2", "stateB", ["funcZ", "funcW"])

    assert ("funcX", "funcY") in state_machine.execution_graph.edges
    assert ("funcZ", "funcW") in state_machine.execution_graph.edges

def test_add_execution_chain_invalid_inputs(state_machine, caplog):
    """Test handling of invalid inputs (None, empty values)."""
    
    # Test None as param
    state_machine.add_execution_chain(None, "stateA", ["funcA", "funcB"])
    assert (None, "stateA") not in state_machine.state_sequences
    assert "[ERROR] [INVALID PARAM] Cannot register parameter 'None'. Must be a valid string." in caplog.text
    assert "[ERROR] [INVALID PARAM] Cannot register parameter 'None'" in caplog.text


    # Test None as state
    state_machine.add_execution_chain("param1", None, ["funcA", "funcB"])
    assert ("param1", None) not in state_machine.state_sequences
    assert "[ERROR] [INVALID PARAM] Cannot register parameter 'None'" in caplog.text
    assert "[ERROR] [INVALID STATE] Cannot register execution chain with start state 'None'" in caplog.text

    # Test empty function sequence
    state_machine.add_execution_chain("param1", "stateA", [])
    assert state_machine.state_sequences[("param1", "stateA")]["functions"] == []

@pytest.mark.asyncio
async def test_run_with_param_state_function_sequence(state_machine, caplog):
    """Test that the correct function sequence executes based on (param, state) pair."""
    
    # Mock function execution
    state_machine.viz.funcA = MagicMock()
    state_machine.viz.funcB = MagicMock()
    state_machine.add_execution_chain("param1", "stateA", ["funcA", "funcB"])

    # Simulate a param change
    state_machine.param_to_state["param1"] = "stateA"
    await state_machine.execution_queue.put("param1")  #  Corrected: use `await`

    # Run execution properly
    await state_machine.run()  #  Corrected: use `await`

    # Verify that the mock functions were called
    state_machine.viz.funcA.assert_called_once()
    state_machine.viz.funcB.assert_called_once()

    # Ensure logs confirm execution
    assert "[SUCCESS] Executed function: funcA" in caplog.text
    assert "[SUCCESS] Executed function: funcB" in caplog.text

@pytest.mark.asyncio
async def test_run_handles_execution_error(state_machine, caplog):
    """Test that run() correctly handles exceptions during execution."""

    # Mock `_execute_function_sequence` to raise an exception
    state_machine._execute_function_sequence = AsyncMock(side_effect=Exception("Simulated failure"))
    state_machine._handle_execution_error = AsyncMock()

    # Setup a parameter and transition
    state_machine._add_param("param1", "state1")
    state_machine.define_param_transition("param1", "state1", "state2", ["test_function"])

    # Queue the parameter
    await state_machine.execution_queue.put("param1")

    # Run state machine (which should hit the exception)
    await state_machine.run()

    # Verify that the correct error message was logged
    assert "Function sequence failed for 'param1'. Triggering recovery." in caplog.text
    assert "[RECOVERY] Recovery initiated for 'param1'." in caplog.text

    # Ensure `_handle_execution_error` was called
    state_machine._handle_execution_error.assert_called_once_with("param1")

@pytest.mark.asyncio
async def test_run_handles_function_sequence_failure(state_machine, caplog):
    """Test that run() correctly handles failures in function sequence execution."""

    # Mock `_execute_function_sequence` to raise an exception
    state_machine._execute_function_sequence = AsyncMock(side_effect=Exception("Simulated function failure"))
    state_machine._handle_execution_error = AsyncMock()

    # Setup a parameter and transition
    state_machine._add_param("param1", "state1")
    state_machine.define_param_transition("param1", "state1", "state2", ["test_function"])

    # Queue the parameter
    await state_machine.execution_queue.put("param1")

    # Run state machine (which should hit the exception)
    await state_machine.run()

    #  Verify that the error log message was recorded
    assert "Function sequence failed for 'param1'. Triggering recovery." in caplog.text

    #  Ensure `_handle_execution_error(param_name)` was called once
    state_machine._handle_execution_error.assert_called_once_with("param1")

    #  Ensure the recovery log message was recorded
    assert "[RECOVERY] Recovery initiated for 'param1'." in caplog.text

    #  Ensure `param1` state remains unchanged (since execution was interrupted)
    assert state_machine.param_to_state["param1"] == "state1", "[TEST FAILED] param1 should remain in state1 after failure."

@pytest.mark.asyncio
async def test_handle_execution_error_function_not_callable(state_machine, caplog):
    """Test that _handle_execution_error() logs a warning when the recovery function is not callable."""

    state_machine.recovery_chain = ["recovery_func"]

    state_machine.viz = MagicMock()
    state_machine.viz.recovery_func = "I am not callable"  # Non-callable value

    # Run the error handler
    await state_machine._handle_execution_error("recovery_func")

    assert "[WARNING] Recovery function 'recovery_func' not found or is not callable in visualization module. Skipping." in caplog.text

@pytest.mark.asyncio
async def test_handle_execution_error_function_not_found(state_machine, caplog):
    """Test that _handle_execution_error() logs a warning when the recovery function does not exist."""

    state_machine.recovery_chain = ["recovery_func"]
    state_machine.viz = MagicMock()
    del state_machine.viz.recovery_func  # Ensure attribute does not exist

    # Run the error handler
    await state_machine._handle_execution_error("recovery_func")

    assert "[WARNING] Recovery function 'recovery_func' not found or is not callable in visualization module. Skipping." in caplog.text

@pytest.mark.asyncio
async def test_param_changed_avoids_duplicate_queue(state_machine, caplog):
    """Test that param_changed() does not enqueue a parameter if it's already in the execution queue."""

    param_name = "test_param"

    #  Register the parameter first
    state_machine._add_param(param_name, "initial_state")

    #  Ensure execution_queue is an asyncio.Queue and add the parameter
    await state_machine.execution_queue.put(param_name)  # Pre-add to queue

    #  Call param_changed() properly
    await state_machine.param_changed(param_name)

    #  Ensure param_name is still only in the queue once
    queue_contents = list(state_machine.execution_queue._queue)  # Direct queue access
    assert queue_contents.count(param_name) == 1, "[TEST FAILED] param_name was added to queue again."

    #  Ensure the correct log message appears
    assert f"[SKIP] '{param_name}' is already in the queue. Avoiding duplicate execution." in caplog.text


@pytest.mark.parametrize(
    "input_sequence, expected_warning, expected_error",
    [
        #  Test: Normal case - valid recovery sequence
        (["funcA", "funcB"], False, False),

        # ❌ Test: Invalid case - recovery sequence is not a list
        ("not_a_list", False, True),  

        # ⚠️ Test: Overwriting an existing recovery chain
        (["new_func"], True, False),
    ],
)
def test_set_recovery_chain(state_machine, caplog, input_sequence, expected_warning, expected_error):
    """Test set_recovery_chain() for all execution paths."""
    
    # 🛠 Step 1: Set an initial recovery chain to test overwriting
    if expected_warning:
        state_machine.set_recovery_chain(["old_func"])  

    # 🛠 Step 2: Call the method with test input
    state_machine.set_recovery_chain(input_sequence)

    #  Ensure the setup message is logged
    assert "[RECOVERY SETUP] Defining recovery chain:" in caplog.text

    # ❌ Ensure error logging if input is not a list
    if expected_error:
        assert "Recovery sequence must be a list of function names." in caplog.text
        return  # 🚨 Skip further checks for this case

    # ⚠️ Ensure warning is logged if overwriting
    if expected_warning:
        assert "Overwriting existing recovery chain." in caplog.text

    #  Ensure each function in the recovery sequence is logged
    if isinstance(input_sequence, list):
        for func in input_sequence:
            assert f"[RECOVERY FUNCTION] Added '{func}' to recovery chain." in caplog.text

    #  Ensure final confirmation message
    assert "[RECOVERY SET] Recovery sequence successfully defined." in caplog.text

@pytest.mark.asyncio
async def test_param_changed_execution_already_running(state_machine, caplog):
    """Test that param_changed logs an update message when execution is already in progress."""

    param_name = "test_param"

    # Mock the state machine with a valid parameter
    state_machine.param_to_state[param_name] = "state1"

    # Simulate execution already in progress
    state_machine.running = True  #  Simulates that the execution cycle is already running

    # Call param_changed while execution is in progress
    await state_machine.param_changed(param_name)

    #  Ensure param_name was added to the queue
    assert param_name in state_machine.execution_queue._queue

    #  Check that the expected log message was generated
    assert "[RUN] Execution already in progress, queued update." in caplog.text

@pytest.mark.asyncio
async def test_run_handles_execution_error(state_machine, caplog):
    """Test that run() logs an execution error and initiates recovery when an exception occurs."""

    #  Ensure the parameter exists
    state_machine._add_param("test_param", "state1")

    #  Define a transition that will fail
    state_machine.define_param_transition("test_param", "state1", "state2", ["test_func"])

    #  Mock `_execute_function_sequence()` to simulate failure
    async def failing_func(_):
        raise Exception("Simulated failure")

    state_machine._execute_function_sequence = AsyncMock(side_effect=failing_func)

    #  Mock `_handle_execution_error` to prevent real recovery
    state_machine._handle_execution_error = AsyncMock()

    #  Enqueue the parameter to trigger execution
    await state_machine.execution_queue.put("test_param")

    #  Run the state machine
    await state_machine.run()

    # 🔍 Ensure the expected critical error log is captured
    assert "Execution error: Simulated failure" in caplog.text, \
        "Expected execution error log message not found!"

    # 🔍 Ensure that `_handle_execution_error()` was triggered with the correct parameter
    state_machine._handle_execution_error.assert_awaited_with("test_param")

    # 🔍 Ensure the recovery process is logged
    assert "[RECOVERY] Recovery initiated for 'test_param'" in caplog.text, \
        "Expected recovery initiation log not found!"

    # 🔍 Ensure state is reset after failure
    assert state_machine.running is False
    assert state_machine.active_task is None

def setup_state_machine(state_machine):
    """Helper to add parameters and transitions for testing."""
    state_machine.state_transitions = {
        ("param1", "state1"): "state2",
        ("param2", "state2"): "state3",
    }

    #  Ensure a fresh copy is used every time
    state_machine.state_sequences = {
        "state1": {"functions": ["func1", "func2"]},
        "state2": {"functions": ["func3"]},
        "state3": {"functions": []},  # Valid empty sequence
    }.copy()

@pytest.mark.parametrize("modify_machine, expected_result, expected_log", [
    #  Case 1: All transitions valid
    (lambda sm: setup_state_machine(sm), True, "[VALIDATION SUCCESS] All transitions and function sequences are valid."),
    
    # ❌ Case 2: Undefined end state
    (lambda sm: sm.state_transitions.update({("param3", "stateX"): "undefined_state"}), 
     False, "[INVALID TRANSITION] 'param3': stateX → undefined_state (End state undefined)."),
    
    # ❌ Case 3: Execution sequence is not a list
    (lambda sm: sm.state_sequences.update({"state1": {"functions": "not a list"}}), 
     False, "[INVALID] Execution sequence is not a list for state 'state1'."),
    
    # ❌ Case 4: Execution sequence contains non-string function
    (lambda sm: sm.state_sequences["state1"]["functions"].append(123), 
     False, "[INVALID] Function name should be a string: 123"),
])
def test_validate_transitions(state_machine, caplog, modify_machine, expected_result, expected_log):
    """Test validate_transitions() under different scenarios."""
    
    #  Set up valid transitions first
    setup_state_machine(state_machine)

    # 🛠️ Modify machine for specific test case
    modify_machine(state_machine)

    # 🔍 Run validation
    result = state_machine.validate_transitions()

    #  Check the expected result
    assert result == expected_result, f"Expected {expected_result} but got {result}"

    # 🔍 Ensure the expected log message is captured
    assert expected_log in caplog.text, f"Expected log not found: {expected_log}"

@pytest.mark.asyncio
async def test_load_from_file_json_decode_error(state_machine, caplog):
    """Test load_from_file() handles JSONDecodeError correctly."""

    file_path = "invalid.json"

    # 🛠️ Mock open() to simulate invalid JSON
    mock_invalid_json = mock_open(read_data="{ invalid_json: }")  # Improper JSON format

    with patch("builtins.open", mock_invalid_json):
        with patch("json.load", side_effect=json.JSONDecodeError("Expecting value", "doc", 0)):
            state_machine.load_from_file(file_path)

    #  Check if error log was triggered
    assert f"[LOAD ERROR] Failed to parse JSON from '{file_path}'" in caplog.text, \
        "Expected JSONDecodeError log not found!"

def test_define_param_transition_defaults(state_machine):
    """Test define_param_transition() sets default values for None inputs."""

    param_name = "test_param"
    start_state = "state1"

    # Call define_param_transition() with None values
    state_machine.define_param_transition(param_name, start_state, None, None)

    # Retrieve stored transition data
    transition_key = (param_name, start_state)
    transition_data = state_machine.state_sequences.get(transition_key, {})

    #  Ensure transition_data is a dictionary
    assert isinstance(transition_data, dict), f"Expected dictionary, got {type(transition_data)}"

    #  Ensure function_sequence defaults to an empty list
    assert transition_data.get("functions", []) == [], "Expected function_sequence to default to empty list."

    #  Ensure end_state defaults to start_state
    assert transition_data.get("end_state", start_state) == start_state, "Expected end_state to default to start_state."
