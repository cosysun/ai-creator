# Table-VideoSOP motion primitives (MIT)
Upstream: [一只桌子 / Table-VideoSOP](https://github.com/duoduoler-ops/Table-VideoSOP).
Fetched 2026-12-26 from main. Files preserved byte-for-byte:
- assets/motion/production-core/motion-kit.cjs — Git blob c175a7805718a14f6d20debfbcd6ed4a088e4679
- assets/motion/production-core/timing.cjs — Git blob 8f5ac46a2f9ad5e7069c536149bf3b186530d089
- LICENSE-CODE — Git blob c2809333114847d529183f3791c2c456cbc5ba82 (local LICENSE)

Local TypeScript declaration is our own. The surrounding project adopts these as
optional math primitives, **not** fixed style, duration, or animation approval
rules. Read input validation limitations; callers must supply ordered finite
event times and positive durations. No third-party character, footage, screenshot,
music, or visual layout has been imported.
