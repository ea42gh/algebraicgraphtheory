import asyncio
import pytest
import param
from alg_graphs.state_transitions import ParamStateMachine

class MockParamModel(param.Parameterized):
    """Mock model integrating with ParamStateMachine for testing."""
    node_color = param.Integer(default=3)
    edge_color = param.Integer(default=5)

    def __init__(self, state_machine, **params):
        super().__init__(**params)
        self.state_machine = state_machine
        self.state_machine.add_param("node_color", "STATE_A")
        self.state_machine.add_param("edge_color", "STATE_B")
        self.calls = []  # Track executed functions
        self.param.watch(self.param_changed, ["node_color", "edge_color"])

    def param_changed(self, event):
        """Simulates triggering execution when a parameter changes."""
        self.state_machine.trigger_param(event.name, self.state_machine.current_state)

    async def _set_node_color(self):
        """Mock function to simulate execution."""
        await asyncio.sleep(0.05)
        self.calls.append("_set_node_color")

    async def _update_nodes(self):
        """Mock function to simulate execution."""
        await asyncio.sleep(0.05)
        self.calls.append("_update_nodes")

    async def view(self):
        """Mock function to simulate visualization update."""
        await asyncio.sleep(0.05)
        self.calls.append("view")

@pytest.fixture
def state_machine():
    """Provides a fresh instance of ParamStateMachine for each test."""
    return ParamStateMachine()

@pytest.mark.asyncio
async def test_trigger_execution(state_machine):
    """Test triggering an execution chain."""
    async def sample_function():
        await asyncio.sleep(0.01)

    state_machine.add_execution_chain("node_color", "STATE_A", "STATE_B", [sample_function])
    state_machine.trigger_param("node_color", "STATE_A")
    await asyncio.sleep(0.05)
    assert state_machine.current_state == "STATE_B"

@pytest.mark.asyncio
async def test_mock_model_execution():
    """Test that MockParamModel triggers correct execution chains."""
    sm = ParamStateMachine()
    model = MockParamModel(sm)
    
    sm.add_execution_chain("node_color", "STATE_A", "STATE_B", [model._set_node_color, model._update_nodes, model.view])
    
    model.trigger_param("node_color")
    await asyncio.sleep(0.2)

    assert model.calls == ["_set_node_color", "_update_nodes", "view"]

@pytest.mark.asyncio
async def test_validation(state_machine):
    """Test validation returns True when state machine is correctly set up."""
    async def sample_function(): pass
    state_machine.add_execution_chain("node_color", "STATE_A", "STATE_B", [sample_function])
    state_machine.add_execution_chain("edge_color", "STATE_B", "STATE_C", [sample_function])
    assert state_machine.validate()

@pytest.mark.asyncio
async def test_recovery_chain(state_machine):
    """Test recovery chain execution after failure."""
    async def failing_function():
        raise RuntimeError("Intentional failure")

    async def recovery_function():
        await asyncio.sleep(0.01)
        state_machine.current_state = "RECOVERED"

    state_machine.add_execution_chain("node_color", "STATE_A", "STATE_B", [failing_function])
    state_machine.set_recovery_chain([recovery_function], "RECOVERED")

    state_machine.trigger_param("node_color", "STATE_A")
    await asyncio.sleep(0.05)

    assert state_machine.current_state == "RECOVERED"

@pytest.mark.asyncio
async def test_save_and_load(state_machine, tmp_path):
    """Test saving and loading state machine."""
    test_file = tmp_path / "test_state.json"
    async def sample_function(): pass

    state_machine.add_execution_chain("node_color", "STATE_A", "STATE_B", [sample_function])
    state_machine.save_to_file(str(test_file))

    loaded_sm = ParamStateMachine.load_from_file(str(test_file))
    assert loaded_sm.execution_chains == state_machine.execution_chains

@pytest.mark.asyncio
async def test_queue_persistence(state_machine, tmp_path):
    """Test saving, loading, and resuming execution."""
    test_file = tmp_path / "state_machine.json"
    async def sample_function():
        await asyncio.sleep(0.01)

    state_machine.add_execution_chain("node_color", "STATE_A", "STATE_B", [sample_function])
    state_machine.save_to_file(str(test_file))

    loaded_sm = ParamStateMachine.load_from_file(str(test_file))
    loaded_sm.trigger_param("node_color", "STATE_A")
    await asyncio.sleep(0.05)

    assert loaded_sm.current_state == "STATE_B"

@pytest.mark.asyncio
async def test_trigger_non_existent_param(state_machine):
    """Test triggering a non-existent parameter raises an error."""
    with pytest.raises(KeyError):
        state_machine.trigger_param("invalid_param", "STATE_A")

@pytest.mark.asyncio
async def test_empty_execution_chain(state_machine):
    """Test an empty execution chain does nothing."""
    state_machine.add_execution_chain("node_color", "STATE_A", "STATE_B", [])
    state_machine.trigger_param("node_color", "STATE_A")

    await asyncio.sleep(0.05)
    assert state_machine.current_state is None  # Should not transition

@pytest.mark.asyncio
async def test_interrupted_execution(state_machine):
    """Test recovery after an interrupted execution."""
    async def sample_function():
        await asyncio.sleep(0.01)

    state_machine.add_execution_chain("node_color", "STATE_A", "STATE_B", [sample_function])
    state_machine.trigger_param("node_color", "STATE_A")

    # Interrupt execution before completion
    task = asyncio.create_task(state_machine.process_queue())
    await asyncio.sleep(0.01)
    task.cancel()

    # Ensure recovery works
    state_machine.trigger_param("node_color", "STATE_A")
    await asyncio.sleep(0.05)
    assert state_machine.current_state == "STATE_B"

