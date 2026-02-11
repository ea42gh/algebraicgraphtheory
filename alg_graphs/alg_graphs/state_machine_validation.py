import logging

logger = logging.getLogger("ParamStateMachine")


class ValidationMixin:
    def _validate_parameter(self, param, function_errors):
        if not isinstance(param, str):
            logger.error(f"[VALIDATION ERROR] Expected param to be a string, got {type(param).__name__}: {param}")
            return False

        if param not in self.param_to_state:
            if param in self.state_sequences:
                logger.info(f"Parameter '{param}' was auto-registered. No action needed.")
                return True

            logger.error(f"[PROVISIONING ERROR] Parameter '{param}' is not registered.")
            function_errors.append(param)
            return False

        start_state = self.param_to_state[param]
        if isinstance(start_state, str):
            transition_key = (param, start_state)

            has_transition = transition_key in self.state_transitions
            has_execution_sequence = transition_key in self.state_sequences and bool(self.state_sequences[transition_key]["functions"])

            if has_transition or has_execution_sequence:
                logger.info(f"[VALIDATION PASS] Parameter '{param}' in state '{start_state}' is correctly registered.")
                return True

        logger.warning(f"[VALIDATION ERROR] Parameter '{param}' has neither a valid transition nor execution sequence.")
        function_errors.append(param)
        return False

    def _validate_transition(self, param, start_state, invalid_transitions):
        if param not in self.param_to_state or self.param_to_state[param] != start_state:
            logger.error(f"[PROVISIONING ERROR] Parameter '{param}' is not in state '{start_state}'.")
            invalid_transitions.append((param, start_state))
            return False

        transition_key = (param, start_state)

        if transition_key not in self.state_transitions:
            if transition_key in self.state_sequences:
                logger.warning(f"Parameter '{param}' in state '{start_state}' has no explicit transition but was auto-registered.")
                return True

            logger.error(f"[PROVISIONING ERROR] No transition defined for '{param}' from '{start_state}'.")
            invalid_transitions.append(transition_key)
            return False

        next_state = self.state_transitions[transition_key]
        if not next_state or next_state not in self.states:
            logger.error(f"[PROVISIONING ERROR] Invalid or missing next state '{next_state}' for transition '{param}' from '{start_state}'.")
            invalid_transitions.append(transition_key)
            return False

        logger.info(f"[VALIDATION PASS] Valid transition: ('{param}', '{start_state}') → '{next_state}'")
        return True

    def _validate_execution_chain(self, param, start_state):
        logger.debug(f"[VALIDATE] Checking execution chain for ('{param}', '{start_state}').")

        if (param, start_state) not in self.state_sequences:
            logger.warning(f"[VALIDATION WARNING] No execution sequence found for ('{param}', '{start_state}').")
            return False

        sequence_data = self.state_sequences[(param, start_state)]
        function_sequence = sequence_data.get("functions", [])

        if not function_sequence:
            logger.info(f"[VALIDATION PASS] ('{param}', '{start_state}') is a valid state-only transition.")
            return True

        invalid_functions = []
        for func_name in function_sequence:
            func = getattr(self.viz, func_name, None) or getattr(self, func_name, None)
            if not func or not callable(func):
                invalid_functions.append(func_name)

        if invalid_functions:
            logger.error(f"[VALIDATION ERROR] Invalid function(s) in execution sequence: {invalid_functions}")
            return False

        logger.info(f"[VALIDATION SUCCESS] Execution chain for ('{param}', '{start_state}') is valid.")
        return True

    def _finalize_consistency_check(self, missing_states, invalid_transitions, execution_issues, function_errors):
        total_issues = len(missing_states) + len(invalid_transitions) + len(execution_issues) + len(function_errors)

        if total_issues > 0:
            logger.warning(
                f"[PROVISIONING FAILED] {len(missing_states)} missing states, "
                f"{len(invalid_transitions)} invalid transitions, "
                f"{len(execution_issues)} execution issues, "
                f"{len(function_errors)} function errors."
            )

            for param, state in missing_states:
                logger.error(f"[CONSISTENCY ERROR] Parameter '{param}' is missing required state '{state}'.")

            for param, state in invalid_transitions:
                logger.error(f"[CONSISTENCY ERROR] Invalid transition found for ('{param}', '{state}').")

            for param, state in execution_issues:
                logger.error(f"[CONSISTENCY ERROR] Execution chain error in ('{param}', '{state}').")

            for func in function_errors:
                logger.error(f"[CONSISTENCY ERROR] Function '{func}' is invalid or missing.")

            return False

        logger.info("[PROVISIONING SUCCESS] All state transitions and function sequences are valid.")
        return True

    def _validate_function_sequence(self, function_sequence):
        if function_sequence is None or len(function_sequence) == 0:
            return True

        if isinstance(function_sequence, str):
            return False

        for func in function_sequence:
            if isinstance(func, (list, tuple)):
                if not func or any(not isinstance(sub, str) for sub in func):
                    return False
            elif not isinstance(func, str):
                return False

        return True

    def validation_report(self):
        report = {"valid": True, "invalid_transitions": [], "invalid_sequences": []}

        for (param, start_state), end_state in self.state_transitions.items():
            if start_state not in self.states:
                report["valid"] = False
                report["invalid_transitions"].append({
                    "param": param,
                    "start_state": start_state,
                    "end_state": end_state,
                    "reason": "start_state_undefined",
                })
                continue
            if end_state not in self.states:
                report["valid"] = False
                report["invalid_transitions"].append({
                    "param": param,
                    "start_state": start_state,
                    "end_state": end_state,
                    "reason": "end_state_undefined",
                })

        for key, sequence in self.state_sequences.items():
            state_name = key[1]
            functions = sequence.get("functions", [])
            if not isinstance(functions, list):
                report["valid"] = False
                report["invalid_sequences"].append({
                    "key": key,
                    "reason": "functions_not_list",
                    "state": state_name,
                })
                continue
            for func in functions:
                if isinstance(func, (list, tuple)):
                    if not func or any(not isinstance(sub, str) for sub in func):
                        report["valid"] = False
                        report["invalid_sequences"].append({
                            "key": key,
                            "reason": "function_not_string",
                            "state": state_name,
                            "value": func,
                        })
                elif not isinstance(func, str):
                    report["valid"] = False
                    report["invalid_sequences"].append({
                        "key": key,
                        "reason": "function_not_string",
                        "state": state_name,
                        "value": func,
                    })

        return report

    def validate_transitions(self, report=False):
        validation = self.validation_report()
        if self.strict and not report and not validation["valid"]:
            raise ValueError("State machine validation failed. Use validation_report() for details.")
        if not validation["valid"]:
            for item in validation["invalid_transitions"]:
                if item["reason"] == "start_state_undefined":
                    logger.error(
                        f"[INVALID TRANSITION] '{item['param']}': {item['start_state']} → {item['end_state']} (Start state undefined)."
                    )
                elif item["reason"] == "end_state_undefined":
                    logger.error(
                        f"[INVALID TRANSITION] '{item['param']}': {item['start_state']} → {item['end_state']} (End state undefined)."
                    )
            for item in validation["invalid_sequences"]:
                if item["reason"] == "functions_not_list":
                    logger.error(
                        f"[INVALID] Execution sequence is not a list for state '{item['state']}'."
                    )
                elif item["reason"] == "function_not_string":
                    logger.error(f"[INVALID] Function name should be a string: {item['value']}")

        if validation["valid"]:
            logger.info("[VALIDATION SUCCESS] All transitions and function sequences are valid.")

        return validation if report else validation["valid"]

    def verify_consistency(self):
        logger.info("[VERIFY] Running state machine consistency check...")

        if not self.validate_transitions():
            return False

        for param, state in self.param_to_state.items():
            if state not in self.states:
                logger.error(f"[VERIFY ERROR] Parameter '{param}' references undefined state '{state}'.")
                return False

        for func_name in self.recovery_sequence:
            func = getattr(self.viz, func_name, None) or getattr(self, func_name, None)
            if not func or not callable(func):
                logger.error(f"[VERIFY ERROR] Recovery function '{func_name}' is not callable or missing.")
                return False

        orphaned_states = self.states - {key[1] for key in self.state_transitions.keys()}
        orphaned_states.discard(self.State.INIT)
        if self.state_transitions and orphaned_states:
            if self.strict:
                raise ValueError(f"Orphaned states without transitions: {orphaned_states}")
            logger.warning(f"[VERIFY WARNING] The following states have no transitions: {orphaned_states}")

        logger.info("[VERIFY SUCCESS] State machine consistency check passed.")
        return True

