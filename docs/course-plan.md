# Graduate graph signal processing course

Prerequisites: linear algebra, probability, discrete-time signals and systems,
and basic Python/NumPy. Working plan: twelve lecture/lab modules. Only 00 and 01
are implemented in the new series during initial setup.

| Module | Learning outcome | Engineering experiment |
| --- | --- | --- |
| 00 | Verify environment, viewer, and node ordering | Small sensor network |
| 01 | Represent graph signals and derive quadratic variation | Smooth versus alternating measurements |
| 02 | Compare adjacency, degree, incidence, and Laplacian operators | Flow and conservation |
| 03 | Derive the Laplacian Fourier transform and Parseval identity | Frequencies on paths and cycles |
| 04 | Define adjacency shifts and relate cycles to the DFT | Circular delay |
| 05 | Design polynomial and spectral graph filters | Sensor denoising |
| 06 | Interpret diffusion and graph regularization | Heat flow and Tikhonov estimation |
| 07 | Analyze sampling and bandlimited reconstruction | Sensor placement and conditioning |
| 08 | Localize filters and build multiscale representations | Local anomaly detection |
| 09 | Estimate incomplete/noisy graph signals | Missing measurements and baselines |
| 10 | Examine graph construction and directed assumptions | Neighborhood and weight sensitivity |
| 11 | Complete an application project | Traffic, power, or environmental data |

Each lesson needs a small worked example, an experiment, mathematical checks,
and exercises requiring derivation and interpretation. Use the shared viewer
when it improves understanding.

Root notebooks 01–03 provide graph representation and Perron–Frobenius source
material; 04 introduces GSP; 05–09 explore shifts, factorizations, reordering,
and adjacency filtering. Review assumptions before adapting them; retain originals.

The capstone must specify graph construction, signal units, noise model, data
split, baseline, metric, parameter selection, and limitations. Neural networks
and graph learning are optional extensions after the signal processing core.
