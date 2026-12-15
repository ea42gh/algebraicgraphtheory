# Notebook conventions

Lesson order: objectives/prerequisites, engineering question, notation and
assumptions, short derivation, worked experiment, interactive exploration,
numerical checks, exercises, takeaways, and references.

Seed generators and randomized layouts. Define `nodes = list(G.nodes())` once,
pass `nodelist=nodes` to conversions, and align signals with that order. Arrays
represent column signals even when stored with NumPy shape `(n,)`.

Default: `A[i, j]` is the weight of edge i to j. For simple undirected graphs
with nonnegative weights use `D = diag(A.sum(axis=1))` and `L = D - A`.
For real signals, `x.T @ L @ x` equals the sum over each undirected edge once
of `w_ij * (x_i - x_j)**2`. State special handling for loops, isolates,
normalized Laplacians, complex signals, or directed graphs before using formulas
that require it.

Use `eigh` for the real symmetric Laplacian, ascending eigenvalues, orthonormal
columns `U`, analysis `U.T.conj() @ x`, and synthesis `U @ x_hat`. Repeated
eigenvalues permit different bases and eigenvector signs are arbitrary. Do not
apply this convention unchanged to nonsymmetric adjacency matrices. Explain
whether a directed shift aggregates incoming or outgoing edges.

Assert mathematical properties with tolerances. Label plots with quantity,
scale, and units where applicable. Color alone should not carry the explanation.
Use small generated graphs; keep downloads and expensive optional experiments
outside the default execution path. Cite adapted derivations, figures, and code.

Use Python kernel metadata, stable cell IDs, cleared outputs, installed imports,
and no hidden state. Exercises should not break restart-and-run-all execution.
