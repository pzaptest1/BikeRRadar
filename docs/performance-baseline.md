# Synthetic host CLI performance baseline — 15 December 2026

Command: `make benchmark`

| Setting | Value |
|---|---|
| Platform | macOS 13.6, x86_64 |
| Python | 3.14.7 |
| Scenario | multiple, 150 m model cutoff, seed 7, noise disabled |
| Frames per replay | 201 |
| Repeats | 25 |
| p50 replay wall time | 13.423 ms |
| p90 replay wall time | 24.086 ms |
| p95 replay wall time | 25.686 ms |
| p50 wall time per frame | 66.780 us |
| p90 wall time per frame | 119.829 us |
| p95 wall time per frame | 127.791 us |

Wall time includes starting the host CLI process, parsing text records, assessment, and emitting JSON. Per-frame values divide that full batch time by 201; they are not isolated assessor execution time. These measurements are machine- and load-specific, provide no pass/fail threshold, and are not an embedded real-time or safety claim. Re-run `make benchmark` to compare changes on the same host.
