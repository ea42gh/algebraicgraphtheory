import asyncio
import json
import logging
import os
import traceback
from typing import Any, Awaitable, Callable, Dict, Optional

import networkx as nx
import param

from .state_machine_validation import ValidationMixin
from .state_machine_visualization import VisualizationMixin
from .state_machine_wiring import WiringMixin


def setup_logging(level=None, enable_file=False):
    """Configures structured logging for both pytest and running apps."""
    logger = logging.getLogger("ParamStateMachine")
    env_level = os.getenv("ALG_GRAPHS_LOG_LEVEL", "WARNING").upper()
    level = level or getattr(logging, env_level, logging.WARNING)
    logger.setLevel(level)

    is_pytest = os.getenv("PYTEST_RUNNING", False) or os.getenv("PYTEST_CURRENT_TEST") is not None

    if logger.hasHandlers():
        logger.handlers.clear()

    if is_pytest:
        logger.propagate = True
        return logger

    console_handler = logging.StreamHandler()
    console_formatter = logging.Formatter("[%(levelname)s] %(message)s")
    console_handler.setLevel(level)
    console_handler.setFormatter(console_formatter)
    logger.addHandler(console_handler)

    if not os.getenv("PYTEST_RUNNING", False) and (enable_file or os.getenv("ALG_GRAPHS_LOG_FILE", "0") == "1"):
        file_handler = logging.FileHandler("state_machine.log", mode="w", encoding="utf-8")
        file_handler.setLevel(logging.DEBUG)
        file_formatter = logging.Formatter("%(asctime)s [%(levelname)s] %(message)s", datefmt="%Y-%m-%d %H:%M:%S")
        file_handler.setFormatter(file_formatter)
        logger.addHandler(file_handler)

    logger.propagate = False
    return logger


logger = logging.getLogger("ParamStateMachine")


def log_exception(exception, msg=""):
    """Logs exceptions with stack trace."""
    logger.critical(f"{msg} | {str(exception)}")
    logger.critical(traceback.format_exc())


Scheduler = Callable[[Awaitable[Any]], Any]
EventHook = Callable[[Dict[str, Any]], None]


class ParamStateMachine(ValidationMixin, VisualizationMixin, WiringMixin):
    """Finite State Machine for controlling execution order."""

    class State:
        INIT = "INIT"

    def __init__(
        self,
        viz: Any,
        *,
        trigger_mode: str = "auto",
        action_debounce_s: float = 0.25,
        auto_run: bool = True,
        on_start: Optional[Callable[[], None]] = None,
        on_finish: Optional[Callable[[], None]] = None,
        on_error: Optional[Callable[[Any, Any, Any, Exception], None]] = None,
        on_transition: Optional[Callable[[Any, Any, Any], None]] = None,
        strict: bool = False,
        configure_logging: bool = True,
        max_steps_per_run: Optional[int] = None,
        yield_every: int = 0,
        scheduler: Optional[Scheduler] = None,
        event_hook: Optional[EventHook] = None,
    ):
        global logger
        if configure_logging:
            logger = setup_logging()
        logger.info("[INIT] =================================================  initializing ParamStateMachine.")
        self.viz = viz

        if os.getenv("PYTEST_RUNNING", False) or os.getenv("PYTEST_CURRENT_TEST") is not None:
            if logger.hasHandlers():
                logger.handlers.clear()
            logger.setLevel(logging.DEBUG)
            logger.propagate = True

        self.number_of_tries = 1

        self._initialize_state()

        self._lock = asyncio.Lock()
        self.action_params = set()
        self._last_action_ts = {}
        self.action_debounce_s = float(action_debounce_s)
        self.trigger_mode = trigger_mode
        self.auto_run = bool(auto_run)
        self.on_start = on_start
        self.on_finish = on_finish
        self.on_error = on_error
        self.on_transition = on_transition
        self.strict = bool(strict)
        self.max_steps_per_run = max_steps_per_run
        self.yield_every = int(yield_every) if yield_every else 0
        self.scheduler = scheduler
        self.event_hook = event_hook
        self._missing_functions = set()

        logger.info("[INIT] ParamStateMachine initialization complete.")
        self.verify_consistency()

    @staticmethod
    def configure_logging(level=None, enable_file=False):
        global logger
        logger = setup_logging(level=level, enable_file=enable_file)
        return logger

    def _emit_event(self, kind: str, **data: Any) -> None:
        if self.event_hook is None:
            return
        payload = {"event": kind, **data}
        try:
            self.event_hook(payload)
        except Exception:
            logger.exception("[HOOK ERROR] event_hook failed.")

    def _schedule(self, coro: Awaitable[Any]) -> Any:
        if self.scheduler is not None:
            return self.scheduler(coro)
        try:
            loop = asyncio.get_running_loop()
            loop.create_task(coro)
            return
        except RuntimeError:
            asyncio.run(coro)

    def _initialize_state(self) -> None:
        self.states = set(["READY"])
        self.param_to_state = {}
        self.state_sequences = {}
        self.state_transitions = {}
        self.pending_updates = set()
        self.execution_graph = nx.DiGraph()

        self.current_state = self.State.INIT

        self.execution_queue = asyncio.Queue()
        self.running = False
        self.trigger_function = None
        self._param_watchers = {}
        self._action_originals = {}

        self.recovery_chain = []
        self.recovery_sequence = self.recovery_chain

        logger.info("[STATE RESET] All state variables have been initialized.")

    def _ensure_state_entry(self, state: str) -> bool:
        if not isinstance(state, str) or not state:
            logger.error(f"[INVALID STATE] Cannot ensure state '{state}'. Must be a valid string.")
            return False
        if state not in self.states:
            logger.info(f"[AUTO-REGISTER] State '{state}' was missing. Adding it.")
        self.states.add(state)
        return True

    def _add_param(self, param_name: str, state: str) -> bool:
        if not isinstance(param_name, str) or not param_name:
            logger.error(f"[INVALID PARAM] Cannot register parameter '{param_name}'. Must be a valid string.")
            return False
        if not isinstance(state, str) or not state:
            logger.error(f"[INVALID STATE] Cannot register parameter '{param_name}' with state '{state}'. Must be a valid string.")
            return False

        if param_name in self.param_to_state and self.param_to_state[param_name] != state:
            logger.info(
                f"Parameter '{param_name}' is already registered. Overwriting the current state '{self.param_to_state[param_name]}' with '{state}'"
            )

        self.param_to_state[param_name] = state
        self._ensure_state_entry(state)

        if (param_name, state) not in self.state_transitions:
            self.state_transitions[(param_name, state)] = state

        logger.info(f"[SUCCESS] Parameter '{param_name}' registered with state '{state}'.")
        return True

    def set_param_state(self, param_name: str, state: str) -> bool:
        """Public API to register a parameter with its initial state."""
        return self._add_param(param_name, state)

    def _cleanup_execution_graph(self, param: str, start_state: str) -> None:
        transition_key = (param, start_state)
        if transition_key not in self.state_sequences:
            return

        old_data = self.state_sequences.get(transition_key, {})
        old_functions = old_data.get("functions", [])
        old_end_state = old_data.get("end_state", start_state)

        if old_functions:
            for i in range(len(old_functions) - 1):
                if self.execution_graph.has_edge(old_functions[i], old_functions[i + 1]):
                    self.execution_graph.remove_edge(old_functions[i], old_functions[i + 1])
            if self.execution_graph.has_edge(old_functions[-1], old_end_state):
                self.execution_graph.remove_edge(old_functions[-1], old_end_state)
        else:
            if self.execution_graph.has_edge(start_state, old_end_state):
                self.execution_graph.remove_edge(start_state, old_end_state)

        for func in old_functions:
            if func in self.execution_graph and self.execution_graph.degree(func) == 0:
                self.execution_graph.remove_node(func)

    def add_execution_chain(
        self,
        param: str,
        start_state: Optional[str] = None,
        function_sequence: Optional[list] = None,
        end_state: Optional[str] = None,
        priority: Optional[int] = None,
    ) -> bool:
        graph_only = False
        if isinstance(start_state, list) and function_sequence is None and end_state is None:
            function_sequence = start_state
            start_state = "READY"
            graph_only = True

        start_state = start_state or "READY"
        end_state = end_state or start_state
        priority = 0 if priority is None else priority
        function_sequence = [] if function_sequence is None else function_sequence

        if not isinstance(param, str) or not param:
            if self.strict:
                raise ValueError(f"Invalid param: {param}")
            logger.error(f"[INVALID PARAM] Cannot register parameter '{param}'. Must be a valid string.")
            return False

        if isinstance(function_sequence, str):
            if self.strict:
                raise ValueError("Function sequence must be a list.")
            logger.error("[INVALID SEQUENCE] Function sequence must be a list.")
            return False
        if not isinstance(function_sequence, list):
            if self.strict:
                raise ValueError("Function sequence must be a list.")
            logger.error("[INVALID SEQUENCE] Function sequence must be a list.")
            return False
        for func in function_sequence:
            if isinstance(func, (list, tuple)):
                if not func or any(not isinstance(sub, str) for sub in func):
                    if self.strict:
                        raise ValueError("Parallel steps must contain only function name strings.")
                    logger.error("[INVALID SEQUENCE] Parallel steps must contain only function name strings.")
                    return False
            elif not isinstance(func, str):
                if self.strict:
                    raise ValueError("Function sequence must contain only strings.")
                logger.error("[INVALID SEQUENCE] Function sequence must contain only strings.")
                return False

        self._add_param(param, start_state)
        self._ensure_state_entry(start_state)
        self._ensure_state_entry(end_state)

        if (param, start_state) in self.state_sequences:
            logger.info(f"[GRAPH CLEANUP] Cleaning up old dependencies for (param='{param}', state='{start_state}').")
            self._cleanup_execution_graph(param, start_state)
            logger.info(f"[GRAPH CLEANUP] Removed old dependencies for ({param}, {start_state}).")

        self.state_sequences[(param, start_state)] = {
            "functions": function_sequence,
            "function_sequence": function_sequence,
            "end_state": end_state,
            "priority": priority,
        }
        self.state_transitions[(param, start_state)] = end_state

        def _function_exists(func_name: str) -> bool:
            if hasattr(self.viz, "__dict__") and func_name in self.viz.__dict__:
                return callable(self.viz.__dict__.get(func_name))
            if hasattr(type(self.viz), func_name):
                return callable(getattr(type(self.viz), func_name))
            if hasattr(self, func_name):
                return callable(getattr(self, func_name))
            return False

        edges_added = 0
        if not function_sequence:
            logger.info("[GRAPH UPDATE] No functions provided for execution graph update.")
            if not self.execution_graph.has_edge(start_state, end_state):
                self.execution_graph.add_edge(start_state, end_state)
                edges_added += 1
        else:
            steps = []
            for step in function_sequence:
                if isinstance(step, (list, tuple)):
                    steps.append(list(step))
                else:
                    steps.append([step])

            for step in steps:
                for func in step:
                    if not _function_exists(func) and func not in self._missing_functions:
                        logger.warning(f"[MISSING FUNCTION] '{func}' not found in execution graph.")
                        self._missing_functions.add(func)
                    self.execution_graph.add_node(func)

            for i in range(len(steps) - 1):
                for u in steps[i]:
                    for v in steps[i + 1]:
                        if not self.execution_graph.has_edge(u, v):
                            self.execution_graph.add_edge(u, v)
                            edges_added += 1

            if not graph_only:
                for last in steps[-1]:
                    if not self.execution_graph.has_edge(last, end_state):
                        self.execution_graph.add_edge(last, end_state)
                        edges_added += 1

        if edges_added > 0:
            logger.info(f"[GRAPH UPDATE] {edges_added} new edges added to execution graph.")
        else:
            logger.info("[GRAPH UPDATE] No new edges added; all connections existed.")

        logger.info(f"[SUCCESS] Execution chain for (param='{param}', state='{start_state}') → '{end_state}' registered with priority {priority}.")
        return True

    def define_param_transition(self, param_name: str, start_state: str, end_state: str, function_sequence: list) -> bool:
        if start_state is None:
            logger.error(f"Invalid transition definition: param={param_name}, start_state=None")
            return False
        end_state = end_state or start_state
        function_sequence = [] if function_sequence is None else function_sequence
        return self.add_execution_chain(param_name, start_state, function_sequence, end_state)

    def set_recovery_chain(self, recovery_sequence: list) -> bool:
        if not isinstance(recovery_sequence, list):
            logger.error("[RECOVERY ERROR] Expected a list for recovery chain")
            return False

        if getattr(self, "recovery_chain", []):
            logger.warning(f"[WARNING] Overwriting existing recovery chain: {self.recovery_chain} → {recovery_sequence}")

        logger.info(f"[RECOVERY SETUP] Defining recovery chain: {recovery_sequence}")
        self.recovery_chain = []
        for func in recovery_sequence:
            self.recovery_chain.append(func)
            logger.info(f"[RECOVERY FUNCTION] Added '{func}' to recovery chain.")

        self.recovery_sequence = self.recovery_chain
        logger.info("[RECOVERY SET] Recovery sequence successfully defined.")
        return True

    async def param_changed(self, param_name: str) -> None:
        logger.debug(f"[PARAM CHANGE] Detected change in parameter '{param_name}'.")

        if param_name not in self.param_to_state:
            logger.warning(f"[IGNORE] Unknown parameter: '{param_name}'. No action taken.")
            return

        if param_name in self.action_params:
            import time
            now = time.monotonic()
            last = self._last_action_ts.get(param_name, 0.0)
            if now - last < self.action_debounce_s:
                logger.info(f"[SKIP] '{param_name}' action debounced.")
                return
            self._last_action_ts[param_name] = now

        if not await self.enqueue(param_name):
            return

        if self.running:
            logger.info("[RUN] Execution already in progress, queued update.")
        else:
            if self.auto_run and not (os.getenv("PYTEST_RUNNING", False) or os.getenv("PYTEST_CURRENT_TEST") is not None):
                await self.run()

    async def enqueue(self, param_name: str) -> bool:
        if param_name in self.pending_updates:
            logger.info(f"[SKIP] '{param_name}' is already pending. Avoiding duplicate execution.")
            return False

        self.pending_updates.add(param_name)
        await self.execution_queue.put(param_name)
        logger.info(f"[QUEUED] Execution for '{param_name}' has been added to the queue.")
        self._emit_event("enqueued", param=param_name)
        return True

    async def flush(self) -> None:
        await self.run()

    async def run(self) -> None:
        async with self._lock:
            if self.running:
                logger.info("[RUN] Already running. Exiting.")
                return

            self.running = True
            param_name = None
            current_state = None
            end_state = None
            if self.on_start:
                try:
                    self.on_start()
                except Exception:
                    logger.exception("[HOOK ERROR] on_start failed.")
            self._emit_event("run_start")
            try:
                steps = 0
                while not self.execution_queue.empty():
                    param_name = await self.execution_queue.get()
                    self.pending_updates.discard(param_name)
                    current_state = self.param_to_state.get(param_name, "READY")
                    transition_key = (param_name, current_state)

                    if transition_key not in self.state_sequences:
                        logger.warning(f"[SKIP] No transition defined for ('{param_name}', '{current_state}'). Skipping execution.")
                        continue

                    transition_data = self.state_sequences[transition_key]
                    function_sequence = transition_data.get("functions", [])
                    end_state = transition_data.get("end_state", current_state)

                    try:
                        if function_sequence:
                            await self._execute_function_sequence(function_sequence)
                        else:
                            logger.info("[EXECUTION PASS] state transition. No functions to execute")
                    except Exception as e:
                        logger.critical(f"Execution error: {e}")
                        logger.error(f"Function sequence failed for '{param_name}'. Triggering recovery.")
                        logger.info(f"[RECOVERY] Recovery initiated for '{param_name}'.")
                        if self.on_error:
                            try:
                                self.on_error(param_name, current_state, end_state, e)
                            except Exception:
                                logger.exception("[HOOK ERROR] on_error failed.")
                        await self._handle_execution_error(param_name)
                        continue

                    self.param_to_state[param_name] = end_state
                    self.current_state = end_state
                    if self.on_transition:
                        try:
                            self.on_transition(param_name, current_state, end_state)
                        except Exception:
                            logger.exception("[HOOK ERROR] on_transition failed.")
                    self._emit_event("transition", param=param_name, start_state=current_state, end_state=end_state)

                    steps += 1
                    if self.yield_every and steps % self.yield_every == 0:
                        await asyncio.sleep(0)
                    if self.max_steps_per_run is not None and steps >= self.max_steps_per_run:
                        logger.info("[RUN] Reached max_steps_per_run; yielding remaining work.")
                        break

                logger.info("[RUN COMPLETE] Execution cycle finished.")
            except Exception as e:
                logger.critical(f"Execution error: {e}")
                if param_name is not None:
                    logger.info(f"[RECOVERY] Recovery initiated for '{param_name}'.")
                if self.on_error:
                    try:
                        self.on_error(param_name, current_state, end_state, e)
                    except Exception:
                        logger.exception("[HOOK ERROR] on_error failed.")
                if param_name is not None:
                    await self._handle_execution_error(param_name)
            finally:
                self.running = False
                if self.on_finish:
                    try:
                        self.on_finish()
                    except Exception:
                        logger.exception("[HOOK ERROR] on_finish failed.")
                self._emit_event("run_end")
                logger.info("[RUN END] Execution finished. Resetting state.")

    async def _execute_function_sequence(self, function_sequence: list) -> None:
        if not function_sequence:
            logger.info("[EXECUTION PASS] state transition. No functions to execute")
            return

        async def _run_one(func_name, allow_thread):
            func = getattr(self.viz, func_name, None) or getattr(self, func_name, None)
            if func is None:
                if func_name not in self._missing_functions:
                    logger.error(f"[MISSING FUNCTION] '{func_name}' not found in visualization module.")
                    self._missing_functions.add(func_name)
                return
            if not callable(func):
                logger.warning(f"[NON-CALLABLE] '{func_name}' is not callable. Skipping.")
                return
            try:
                result = func()
                if asyncio.iscoroutine(result):
                    await result
                elif allow_thread:
                    await asyncio.to_thread(func)
                logger.info(f"[SUCCESS] Executed function: {func_name}")
            except Exception as e:
                logger.error(f"[FUNCTION ERROR] Execution failed for '{func_name}': {e}")
                await self._handle_function_error(e, func_name)
                raise

        for step in function_sequence:
            if isinstance(step, (list, tuple)):
                await asyncio.gather(*[_run_one(name, allow_thread=True) for name in step])
            else:
                await _run_one(step, allow_thread=False)

    async def _handle_function_error(self, error: Exception, function_name: str) -> None:
        logger.critical(f"Execution error in function: {function_name} | {error}")
        logger.debug(f"[TRACEBACK] {traceback.format_exc()}")
        await self._run_recovery_chain()

    async def _handle_param_error(self, param_name: str) -> None:
        logger.critical(f"Execution error in function: {param_name} | {Exception('Unknown Error')}")
        logger.debug(f"[TRACEBACK] {traceback.format_exc()}")
        await self._run_recovery_chain()

    async def _run_recovery_chain(self) -> None:
        if not getattr(self, "recovery_chain", []):
            logger.info("[RECOVERY] No recovery sequence defined. Execution will not be retried.")
            return

        logger.info("[RECOVERY] Initiating default recovery sequence.")

        executed_any = False
        for recovery_func in self.recovery_chain:
            func = getattr(self.viz, recovery_func, None) or getattr(self, recovery_func, None)
            if not func or not callable(func):
                logger.warning(
                    f"[WARNING] Recovery function '{recovery_func}' not found or is not callable in visualization module. Skipping."
                )
                continue
            try:
                logger.info(f"[RECOVERY] Executing '{recovery_func}'")
                result = func()
                if asyncio.iscoroutine(result):
                    await result
                logger.info(f"[RECOVERY COMPLETE] Recovery function '{recovery_func}' executed successfully.")
                executed_any = True
            except Exception as e:
                logger.critical(f"[RECOVERY ERROR] Failed '{recovery_func}': {e}")

        if not executed_any:
            logger.info("[RECOVERY] No recovery sequence defined. Execution will not be retried.")

    async def _handle_execution_error(self, error_or_param: Any, function_name: Optional[str] = None) -> None:
        if isinstance(error_or_param, str) and function_name is None:
            await self._handle_param_error(error_or_param)
            return
        error = error_or_param
        function_name = function_name or "Unknown Function"
        await self._handle_function_error(error, function_name)

    def reset_state_machine(self) -> None:
        try:
            if hasattr(self, "viz") and hasattr(self.viz, "param"):
                try:
                    self._unset_param_triggers()
                except Exception:
                    pass
        except Exception:
            pass
        self._initialize_state()

    def save_configuration_to_file(self, file_path: str) -> None:
        try:
            state_data = {
                "state_transitions": {
                    f"{k[0]}|{k[1]}": v for k, v in self.state_transitions.items() if isinstance(k, tuple)
                },
                "param_to_state": self.param_to_state,
                "state_sequences": {
                    f"{k[0]}|{k[1]}": {
                        "functions": v.get("functions", []),
                        "end_state": v.get("end_state", k[1]),
                        "priority": v.get("priority", 0),
                    }
                    for k, v in self.state_sequences.items()
                    if isinstance(k, tuple)
                },
                "recovery_chain": self.recovery_chain,
            }
            with open(file_path, "w") as f:
                json.dump(state_data, f, indent=4, sort_keys=True)
            logger.info(f"[SAVE SUCCESS] State machine successfully saved to '{file_path}'.")
        except Exception as e:
            logger.critical(f"[SAVE ERROR] Failed to save state machine to '{file_path}': {e}")

    def load_configuration_from_file(self, filename: str) -> bool:
        try:
            with open(filename, "r") as file:
                data = json.load(file)

            self.reset_state_machine()

            self.state_transitions.update({
                tuple(key.split("|")): value for key, value in data.get("state_transitions", {}).items()
            })

            sequences = {
                tuple(key.split("|")): {
                    "functions": value.get("functions", []),
                    "end_state": value.get("end_state", key.split("|")[1]),
                    "priority": value.get("priority", 0),
                }
                for key, value in data.get("state_sequences", {}).items()
            }

            for (param, start_state), seq in sequences.items():
                self.add_execution_chain(
                    param,
                    start_state,
                    seq.get("functions", []),
                    seq.get("end_state", start_state),
                    priority=seq.get("priority", 0),
                )

            self.recovery_chain = data.get("recovery_chain", [])
            self.recovery_sequence = self.recovery_chain

            logger.info("[LOAD COMPLETE] State machine loaded successfully.")
            return True
        except (FileNotFoundError, json.JSONDecodeError, ValueError, KeyError, TypeError) as e:
            logger.critical(f"[LOAD ERROR] Failed to load state machine from '{filename}': {e}")
            return False
