# VeloRadar — repository instructions

Context: bike ESP32 radar project. Owner intends to develop a bicycle rear-approach radar and tail light in VS Code/Codex, using Docker, Git and virtual-first development.

- Read README.md and docs/{requirements,architecture,hardware-assumptions,threat-model,roadmap,test-plan}.md before making architectural changes.
- Phase 1 only unless owner explicitly advances scope. Keep radar, platform, transport and lighting behind boundaries. Do not hard-code C4001, ESP-IDF, ESP-NOW or ANT+ in the portable core.
- Core: C++17, deterministic, fixed-capacity, explicit SI units and monotonic milliseconds; no sockets, heap allocations, OS dependencies or device headers in assessment. Positive closing speed means decreasing range. Do not label range / radial closing speed as guaranteed collision time.
- No detection is not "road clear". Missing, unhealthy, invalid and stale data must be explicit faults; never silently convert them to no-target frames. Preserve visibility of faults in the UI.
- Use test-first changes for behavior; test boundaries, malformed frames, timestamp errors, no data, multiple targets and negative speeds. Run make test; if Docker available also docker compose run --rm lab make test. Record what was actually run.
- Python simulator and web visualization must consume compiled engine results, not duplicate the threat algorithm. Clearly distinguish truth and measurements; synthetic output does not validate real-world safety.
- Use no online services, telemetry, external JS or hidden secrets. Keep the lab loopback-only by default. Never expose its development server publicly.
- No purchase, hardware pinout, battery design, radio compliance, interoperability, safety guarantee or road testing assumption without verification and explicit scope. Do not use a prototype as a standalone safety aid.
- Keep changes small; update requirements/assumptions/tests with corresponding changes. Explain architectural decisions and unverified tests. Do not invent hardware measurements.
- Git: no secrets, build output or capture logs. Do not publish, push or commit on behalf of owner without authorization. Maintain existing user work.
