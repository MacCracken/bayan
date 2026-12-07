# The tree parser's nesting cap of 128 refuses documents serde_json reads, when the deep part is a member serde skips

> **RESOLVED — bayan 1.11.2 (2026-12-07).** A caller-set cap landed:
> `bayan_json_v_parse_opts(_a)` and `bayan_json_stream_parse_opts` take a `max_depth` (0 for the
> default 128), clamped to `JSON_MAX_DEPTH_CEILING`, 4,096, whose note gives the stack each level
> takes. The default stays 128. The skip parse was not built: it needs the caller's field list
> inside the parser. See CHANGELOG [1.11.2].

**Status:** ✅ **RESOLVED** in bayan 1.11.2 (2026-12-07). Was 🟡 **OPEN**. Verified 2026-11-15 against bayan 1.11.1 (`965298d`), as bundled in the cyrius 6.7.18 stdlib.
This is a request, not a defect: a depth cap is a sound default for untrusted input and should stay.
**Placement:** unpinned.
**Discovered:** 2026-11-15, by soorat's Rust → Cyrius port (M0 probe P9, then M3 part c's glTF loader:
`soorat/docs/development/port-parity.md` §1.6 and §4.8).
**Reporter:** soorat 2.0.0 port (`soorat/docs/development/soorat-port-plan.md` §10, ledger L23; soorat ADR 0002 #14).
**Severity:** Low. Only adversarial or machine-generated documents nest this deep.
**Affects:** bayan 1.11.1, the tree parser (`bayan_json_v_parse_*`).

## Summary

bayan refuses any document nested deeper than 128 levels. serde_json has the same default recursion limit (128) for
values it builds, but a serde-derived reader that *skips* a member (an unknown field, or gltf-json's `extras` without
its feature) consumes it without the limit. So a glTF file whose `extras` hold objects nested 200 deep loads in Rust
(soorat 1.2.0, gltf 1.4.1) and is refused by bayan; 100 deep loads in both.

## Reproduction

`soorat/tests/golden/gltf/deep_nesting.glb` (200 levels in `extras`) and `nesting_100.glb` (100), built by
`soorat/scripts/oracle/src/m_gltf.rs`. Through `bayan_json_v_parse_buf_a`, the first returns 0 and the second a tree.

## Proposed fix

None needed by default. A consumer that mirrors serde's skip-without-limit would need either a caller-set depth cap or
a way to skip a member's value without building it (a "skip" parse of an ignored subtree). soorat names the two rows
(ADR 0002 #14) and needs nothing until a real asset hits the cap.

## Also hit by pramana (2026-11-15, bayan 1.11.1)

8 of the 1,495 serde_json documents in pramana's replay (`pramana/docs/development/port-parity.md` §6.3, probe P7) nest past 128 levels inside a member the type doesn't
read. pramana accepts the refusal (its ADR 007 row 16) and keeps the cap. The skip parse proposed above would read
them. The duplicate-key issue lists the family.
