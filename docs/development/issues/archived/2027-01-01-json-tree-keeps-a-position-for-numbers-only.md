# The JSON tree keeps the position of a number, and not that of any other value

> **RESOLVED — bayan 1.11.12 (2027-01-01).** Every value that the JSON parser makes keeps its place, always, with no option to
> set: `bayan_json_v_pos(v)` is where it begins and `bayan_json_v_end(v)` the offset just past it, which is the column that
> serde_json names for a string, a number, `true`, `false` and `null`. -1 for a value built by hand. The good-to-have is there
> too: `bayan_json_v_obj_key_pos(v, i, buf, len)` is where the name of the i-th pair begins, read back from the text. The repro
> has `bayan_json_v_pos` in `where()` and exits 0. See CHANGELOG [1.11.12] and
> [ADR 0020](../../../adr/0020-every-parsed-json-value-keeps-its-place.md).

**Status:** ✅ **RESOLVED** in bayan 1.11.12 (2027-01-01). Was 🟡 **OPEN** (feature request). Verified 2027-01-01 against bayan 1.11.11's `dist/bayan-json.cyr`, built with cyrius 6.7.24 on x86_64. The repro exits 1.
**Placement:** unpinned.
**Discovered:** 2027-01-01, by joshua's Rust → Cyrius port (phase 1.2), reading saved simulations and recordings as serde_json reads them.
**Reporter:** joshua 1.0.0 port (`joshua/docs/development/joshua-port-plan.md` §7, K9).
**Severity:** Low. Every document is read right. It decides how well an error message can say where a document is wrong.
**Affects:** bayan 1.11.11 and before, the tree parser (`bayan_json_v_parse_*`).

## Summary

For a text that is no JSON, bayan says at which byte it stopped (`bayan_json_state_error_pos`). For a number it says where the number stands (`bayan_json_v_num_pos`, 1.11.2). For a text, a list, an object, `true`, `false` and `null` no call says it.

A reader that wants a field of another kind than the document has finds out after the parse. serde_json then names the place: `invalid type: string "seven", expected u64 at line 4812 column 23`. Over bayan's tree, joshua can name the field, "`tick` has to be a whole number", and in a recording with thousands of frames there are thousands of `tick`s.

| Document | `bayan_json_v_num_pos` of `tick` |
|---|---|
| `{"tick":7}`, `{"tick":7.5}` | 8 |
| `{"tick":"seven"}`, `{"tick":null}`, `{"tick":true}`, `{"tick":[7]}`, `{"tick":{"is":7}}` | -1 |

## Where

`src/json.cyr`, 1.11.11: the parser stores a span in the reserved word (+16) of a number's cell (`_jp_parse_number_a`, `:2181`, with `_jp_span`, `:2057`). The cells of the other kinds have the same word, which the JSON parser leaves 0.

## Reproduction

[`repros/2027-01-01-json-tree-keeps-a-position-for-numbers-only.cyr`](repros/2027-01-01-json-tree-keeps-a-position-for-numbers-only.cyr), from the bayan root:

```sh
cyrius build docs/development/issues/archived/repros/2027-01-01-json-tree-keeps-a-position-for-numbers-only.cyr build/json-pos
./build/json-pos; echo "exit=$?"
# five of the seven rows say -1
# exit=1
```

## Ask

The same for every value that the JSON parser makes: where it begins, by a call such as `bayan_json_v_pos(v)`, and -1 for one that was built by hand, as for numbers today. The place of an object is enough for a field that is missing.

Good to have, and not needed: where the name of a pair begins, for a field that is there twice. A pair has no free word for it.

Whether it is always there or behind an option is bayan's to decide. joshua would set the option.

## Consumer side

joshua has no workaround. Its messages name the field, and have a line and a column only where bayan gives a position.
