import logging
import asyncio
import pytest
import param
import os
import sys
import json
from alg_graphs.state_transitions import ParamStateMachine, logger

from unittest.mock import Mock, MagicMock, AsyncMock, patch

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
def state_machine(mock_viz):
    """Creates a fresh instance of ParamStateMachine with a mocked viz object."""
    return ParamStateMachine(mock_viz)

# 1️⃣ Initialization Tests
def test_initialization(state_machine):
    """Ensure that the state machine initializes with the correct default values."""
    assert state_machine.current_state == state_machine.State.INIT
    assert state_machine.execution_queue.qsize() == 0
    assert state_machine.running is False

# 2️⃣ Parameter Management Tests
def test_add_param(state_machine):
    """Verify that parameters are correctly added."""
    state_machine.add_param("param1", "state1")
    assert state_machine.param_to_state["param1"] == "state1"

def test_add_param_overwrite_warning(state_machine, caplog):
    """Ensure that adding an existing parameter logs a warning."""
    state_machine.add_param("param1", "state1")
    state_machine.add_param("param1", "state2")  # Overwriting
    assert "WARNING" in caplog.text
    assert "Parameter 'param1' is already registered" in caplog.text

# 3️⃣ State Transition Tests
def test_define_param_transition(state_machine):
    """Check if transitions are correctly registered."""
    state_machine.define_param_transition("param1", "state1", "state2", ["test_function"])
    assert ("param1", "state1") in state_machine.state_transitions
    assert state_machine.state_sequences["state1"]["functions"] == ["test_function"]

@pytest.mark.asyncio
async def test_param_changed_enqueue(state_machine, caplog):
    """Ensure param_changed enqueues execution properly."""
    
    state_machine.add_param("param1", "state1")  # Ensure param1 is registered before triggering change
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

@pytest.mark.asyncio
async def test_execute_function_sequence(state_machine, mock_viz, caplog):
    """Test that function sequences are executed correctly."""
    
    state_machine.state_sequences["state1"] = {"functions": ["test_function"]}
    await state_machine._execute_function_sequence(["test_function"])
    
    mock_viz.test_function.assert_called_once()
    assert "[COMPLETE] Function sequence execution finished." in caplog.text, "[TEST FAILED] Expected function execution completion message."

@pytest.mark.asyncio
async def test_execute_function_sequence_failure(state_machine, caplog):
    """Test handling function execution failure."""

    caplog.set_level(logging.DEBUG, logger="ParamStateMachine")

    logger = logging.getLogger("ParamStateMachine")
    logger.propagate = True  # Ensure logs propagate to caplog

    # ✅ Remove existing handlers to avoid conflicts
    for handler in logger.handlers[:]:
        logger.removeHandler(handler)

    # ✅ Add caplog.handler explicitly
    logger.addHandler(caplog.handler)

    print("\n🔍 Active log handlers before test (after attaching caplog.handler):")
    for handler in logger.handlers:
        print(f"  - {handler}")

    # ✅ Define a real function that raises an exception
    async def failing_function():
        raise Exception("Function Error")

    state_machine.viz.test_function = failing_function  # Assign real function

    print("🟢 DEBUG: Real function `test_function` set to raise an exception!")

    # ✅ Add a parameter and execution chain
    state_machine.add_param("param1", "state1")
    state_machine.define_param_transition("param1", "state1", "state2", ["test_function"])

    print("🟢 DEBUG: Defined param1 with transition to state2 via test_function")

    # ✅ Call param_changed() to queue execution
    print("🟢 DEBUG: Calling param_changed('param1') to trigger execution...")
    await state_machine.param_changed("param1")

    # ✅ Ensure all logs are captured before assertion
    await asyncio.sleep(0.5)  # Short delay to allow async logs to appear
    sys.stdout.flush()
    sys.stderr.flush()

    # ✅ Print captured logs for debugging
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
    
    state_machine.add_param("param1", "state1")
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

    # Simulate function failure
    mock_viz.test_function.side_effect = Exception("Simulated Execution Failure")

    state_machine.add_param("param1", "state1")
    state_machine.define_param_transition("param1", "state1", "state2", ["test_function"])

    await state_machine.execution_queue.put("param1")  # Queue a parameter
    await state_machine.run()

    assert "[CRITICAL] Execution error in function: test_function | Simulated Execution Failure" in caplog.text
    assert 'Execution error in function: test_function | Simulated Execution Failure' in caplog.text

@pytest.mark.asyncio
async def test_run_resets_running_state(state_machine, caplog):
    """Ensure run() resets the running state after execution."""
    
    state_machine.add_param("param1", "state1")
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
    state_machine.add_param("param1", "state1")
    state_machine.add_param("param2", "state1")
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
    """Ensure invalid transitions (e.g., None start state) are handled safely."""
    state_machine.define_param_transition("param1", None, "state2", ["test_function"])

    assert "[ERROR] Invalid transition definition for param1" in caplog.text, "[TEST FAILED] Expected invalid transition error."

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
    assert "[ERROR] Function 'test_function' encountered an execution error: Test Error" in caplog.text
    assert "Exception: Test Error" in caplog.text  # Ensure the exception traceback is captured
    assert "[TRACEBACK] Full error details:" in caplog.text

    # Reset logs
    caplog.clear()

    # Case 2: Execution Error without Function Name
    await state_machine._handle_execution_error(Exception("Unhandled Test Error"))
    assert "[ERROR] Unhandled execution error: Unhandled Test Error" in caplog.text
    assert "[TRACEBACK] Full error details:" in caplog.text

    # Reset logs
    caplog.clear()

    # Case 3: Error Handling with a Recovery Sequence
    state_machine.viz = Mock()
    state_machine.viz.recover_func = Mock()
    state_machine.recovery_chain = ["recover_func"]

    await state_machine._handle_execution_error(Exception("Test Error"))
    assert "[INFO] [RECOVERY] Initiating recovery sequence." in caplog.text
    assert "[RECOVERY] Executing recovery function: recover_func" in caplog.text
    assert "[RECOVERY COMPLETE] Recovery sequence executed successfully." in caplog.text

    # Ensure the recovery function was actually called
    state_machine.viz.recover_func.assert_called_once()

    # Reset logs
    caplog.clear()

    # Case 4: Recovery Function Fails
    state_machine.viz.recover_func.side_effect = Exception("Recovery Failed")

    await state_machine._handle_execution_error(Exception("Test Error"))

    assert "[INFO] [RECOVERY] Initiating recovery sequence." in caplog.text
    assert "[CRITICAL] Recovery sequence failed: Recovery Failed" in caplog.text

    # Reset logs
    caplog.clear()

    # Case 5: No Recovery Sequence Defined
    state_machine.recovery_chain = []

    await state_machine._handle_execution_error(Exception("Test Error"))

    assert "[RECOVERY] No recovery sequence defined. Execution will not be retried." in caplog.text


