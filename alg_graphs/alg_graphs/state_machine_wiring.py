import asyncio
import logging
import param

logger = logging.getLogger("ParamStateMachine")


class WiringMixin:
    def _get_transitions_params(self):
        return set(self.param_to_state.keys())

    def _unset_param_triggers(self):
        if not hasattr(self.viz, "param"):
            raise AttributeError("`viz` must have a `param` attribute to modify watches.")

        watched_params = self._get_transitions_params()

        reset_param = getattr(self, "reset_param", None)
        if isinstance(reset_param, str):
            watched_params.discard(reset_param)

        for param_name in watched_params:
            watcher = self._param_watchers.pop(param_name, None)
            if watcher is not None:
                self.viz.param.unwatch(watcher)
        self.trigger_function = None
        for param_name, orig in self._action_originals.items():
            setattr(self.viz, param_name, orig)
        self._action_originals.clear()

        logger.info(f"[WATCH REMOVED] Unset watches for params: {watched_params}")

    def setup_param_triggers(self, trigger_function_name=None):
        import functools

        if self._param_watchers or self._action_originals:
            self._unset_param_triggers()

        if trigger_function_name is not None and not hasattr(self.viz, trigger_function_name):
            raise ValueError(f"[ERROR] Function '{trigger_function_name}' not found in {self.viz}.")
        if not hasattr(self.viz, "param"):
            raise AttributeError("`viz` must have a `param` attribute to set up watches.")

        self.trigger_function = getattr(self.viz, trigger_function_name) if trigger_function_name else None
        watch_params = set(self.param_to_state.keys())

        param_collection = {k: v for k, v in self.viz.param.objects().items() if k in watch_params}
        self.action_params = {k for k, v in param_collection.items() if isinstance(v, param.Action)}

        def _handler(param_name, event):
            self._schedule(self.param_changed(param_name))

            if self.trigger_function is getattr(self.viz, "trigger_statemachine", None):
                return

            try:
                loop = asyncio.get_running_loop()
            except RuntimeError:
                return

            try:
                if self.trigger_function is None:
                    return
                result = self.trigger_function(param_name, event)
                if asyncio.iscoroutine(result):
                    loop.create_task(result)
            except Exception:
                logger.exception("[TRIGGER ERROR] Trigger function failed.")

        for param_name, param_obj in param_collection.items():
            is_action = isinstance(param_obj, param.Action)

            if is_action:
                if self.trigger_mode in ("auto", "direct", "watch"):
                    if param_name not in self._action_originals:
                        self._action_originals[param_name] = getattr(self.viz, param_name, None)

                    def _action_wrapper(*args, _param_name=param_name, _orig=self._action_originals[param_name], **kwargs):
                        if callable(_orig):
                            try:
                                _orig(*args, **kwargs)
                            except TypeError:
                                _orig()
                        return _handler(_param_name, None)

                    setattr(self.viz, param_name, _action_wrapper)
            else:
                if self.trigger_mode in ("auto", "watch"):
                    callback = functools.partial(_handler, param_name)
                    watcher = self.viz.param.watch(callback, param_name)
                    self._param_watchers[param_name] = watcher

        logger.info(f"[WATCH SETUP] Watching params: {watch_params}")

    def wiring_state(self):
        return {
            "watch_params": sorted(self._get_transitions_params()),
            "watchers": sorted(self._param_watchers.keys()),
            "actions_wrapped": sorted(self._action_originals.keys()),
            "trigger_mode": self.trigger_mode,
            "trigger_function": getattr(self.trigger_function, "__name__", None)
            if self.trigger_function is not None
            else None,
        }

