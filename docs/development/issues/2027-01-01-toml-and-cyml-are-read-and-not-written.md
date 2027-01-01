# TOML and CYML are read, and there is no call that writes them

**Status:** 🟡 **OPEN** (feature request). Checked 2027-01-01 against bayan 1.11.11: of the public `bayan_toml_*` and `bayan_cyml_*` none gives a document as a text.
**Placement:** unpinned.
**Discovered:** 2027-01-01, by joshua's Rust → Cyrius port, ahead of its scenes (phase 4.2).
**Reporter:** joshua 1.0.0 port (`joshua/docs/development/joshua-port-plan.md` §7, K12).
**Severity:** Low. joshua needs it in phase 4.2, and kiran has written its own.
**Affects:** bayan 1.11.11 and before. JSON has `bayan_json_v_build(_a)` and the pretty form.

## Summary

A game reads its levels from TOML or CYML, and its editor saves them again. bayan reads both. To write one, bayan has the hardest piece, `bayan_toml_escape(_a)`, and each program puts the rest together by itself: keys, tables and lists of tables, in an order in which they can be read back.

- **kiran 2.0.3** has done so: `KiranWriter` and `_kiran_put_*` in `src/table.cyr`, `_kiran_toml_put*` and the CYML forms in `src/scene.cyr`.
- **joshua 0.2.0** in Rust uses `toml::to_string_pretty` (`Scene::to_toml`), and its port is about to need the same.

## Ask

**For TOML:** a call that writes a tree, `bayan_toml_v_build(_a)`, as `bayan_json_v_build(_a)` does for JSON. `bayan_toml_v_parse` already gives such a tree.

- What it writes, `bayan_toml_v_parse` reads as the same tree: dates and times with their kind, integers and floats told apart, infinities and NaN as TOML spells them.
- In a table the plain values come before the tables in it, or they would belong to the last one of these.
- A list of tables is written as `[[name]]`, and any other list in one line, as `to_string_pretty` and kiran have it.
- What TOML can't say is refused and not changed: a `null`, and a root that is no table.

**For CYML:** the same for a document with entries, `bayan_cyml_doc_*`: its header, and each entry with its header and its body. A body that the reader would take for the next entry is refused. kiran checks that by itself today (`_kiran_cyml_text_breaks`).

No repro: there is nothing to run.

## Consumer side

joshua waits for it, and doesn't write its own.
