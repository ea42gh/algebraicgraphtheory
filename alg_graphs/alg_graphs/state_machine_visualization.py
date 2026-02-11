import logging

logger = logging.getLogger("ParamStateMachine")


class VisualizationMixin:
    def show_state_machine(self, html=False, markdown=False):
        output = ["# State Machine Overview"]
        for param in sorted(self.param_to_state.keys()):
            output.append(f"{param}")

            transitions = []
            for key, seq in self.state_sequences.items():
                if key[0] == param:
                    transitions.append((key[1], seq))

            transitions.sort(key=lambda x: x[0])
            for idx, (state, seq) in enumerate(transitions):
                prefix = "└──" if idx == len(transitions) - 1 else "├──"
                functions = seq.get("functions", [])
                end_state = seq.get("end_state", state)
                output.append(f"   {prefix} {state} → {repr(functions)} → {end_state}")

        text = "\n".join(output)
        if html:
            return f"<pre>{text}</pre>"
        if markdown:
            return "```\n" + text + "\n```"
        return text

    def visualize(self, format="dot", include_states=True):
        lines = ["digraph ParamStateMachine {"]
        if include_states:
            for state in sorted(self.states):
                lines.append(f"  \"{state}\";")
            # Add edges from start states to first step to make states visible in the graph
            for (param, start_state), seq in self.state_sequences.items():
                functions = seq.get("functions", [])
                end_state = seq.get("end_state", start_state)
                if not functions:
                    lines.append(f"  \"{start_state}\" -> \"{end_state}\";")
                    continue
                first = functions[0]
                if isinstance(first, (list, tuple)):
                    for fn in first:
                        lines.append(f"  \"{start_state}\" -> \"{fn}\";")
                else:
                    lines.append(f"  \"{start_state}\" -> \"{first}\";")
        for node in self.execution_graph.nodes():
            lines.append(f"  \"{node}\";")
        for u, v in self.execution_graph.edges():
            lines.append(f"  \"{u}\" -> \"{v}\";")
        lines.append("}")
        dot = "\n".join(lines)

        if format == "dot":
            return dot
        if format == "graphviz":
            try:
                import graphviz  # type: ignore
            except Exception as e:
                raise ImportError("graphviz is required for format='graphviz'") from e
            return graphviz.Source(dot)
        if format == "panel":
            try:
                import panel as pn  # type: ignore
            except Exception as e:
                raise ImportError("panel is required for format='panel'") from e
            return pn.pane.Markdown(f"```dot\n{dot}\n```")

        raise ValueError("format must be one of: 'dot', 'graphviz', 'panel'")

    def debug_execution_flow(self):
        lines = ["# Execution Flow Debug"]
        node_count = len(self.execution_graph.nodes())
        edge_count = len(self.execution_graph.edges())
        lines.append(f"Nodes: {node_count}")
        lines.append(f"Edges: {edge_count}")
        if edge_count == 0:
            lines.append("No execution dependencies found.")
        else:
            for start, end in self.execution_graph.edges():
                lines.append(f"{start} → {end}")
        return "\n".join(lines)

    def debug_state(self):
        lines = ["# State Machine Debug Output", ""]

        lines.append("## Parameters and States")
        if self.param_to_state:
            for param, states in self.param_to_state.items():
                lines.append(f"  {param}: {states}")
        else:
            lines.append("  ❌ No parameters registered.")

        lines.append("")
        lines.append("## State Transitions")
        if self.state_transitions:
            for (param, start_state), end_state in self.state_transitions.items():
                lines.append(f"  ({param}, {start_state}) → {end_state}")
        else:
            lines.append("  ❌ No state transitions defined.")

        lines.append("")
        lines.append("## Execution Sequences")
        if self.state_sequences:
            for (param, state), sequence_data in self.state_sequences.items():
                function_sequence = sequence_data.get("functions", [])
                lines.append(f"  ({param}, {state}): {function_sequence}")
        else:
            lines.append("  ❌ No function sequences registered.")

        lines.append("")
        lines.append("## Execution Graph")
        if self.execution_graph.nodes:
            lines.append(f"  Nodes: {list(self.execution_graph.nodes)}")
            lines.append(f"  Edges: {list(self.execution_graph.edges)}")
        else:
            lines.append("  ❌ Execution graph is empty.")

        lines.append("")
        lines.append("## Recovery Sequence")
        if self.recovery_sequence:
            lines.append(f"  {self.recovery_sequence}")
        else:
            lines.append("  ❌ No recovery sequence defined.")

        lines.append("")
        lines.append("# Debug Complete")
        return "\n".join(lines)
