---
name: extract-version
description: Extracts, validates, normalizes, and compares Semantic Versioning 2.0.0 strings with explicit ambiguity and error handling.
---

# Extract Version

Parse, extract, normalize, or compare versions under Semantic Versioning 2.0.0.
Return one JSON object and do not modify files or external systems.

## Inputs

- `operation`: `parse`, `extract`, or `compare`.
- `versionString`: required for `parse` and `extract`.
- `left` and `right`: required for `compare`.

Use `parse` when the complete trimmed input is one version. Use `extract` for mixed
text. Use `compare` for precedence. An optional lowercase `v` immediately before the
major version is accepted only as an input wrapper and is removed from normalized output.

## SemVer Grammar

After removing an accepted `v`, validate the complete candidate against this pattern:

```regex
^(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)(?:-((?:0|[1-9][0-9]*|[0-9A-Za-z-]*[A-Za-z-][0-9A-Za-z-]*)(?:\.(?:0|[1-9][0-9]*|[0-9A-Za-z-]*[A-Za-z-][0-9A-Za-z-]*))*))?(?:\+([0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*))?$
```

Apply all of these rules:

1. `major`, `minor`, and `patch` are non-negative decimal integers. Only zero itself
   may begin with `0`.
2. Prerelease and build metadata are dot-separated, non-empty identifiers containing
   only ASCII letters, digits, and hyphens.
3. A purely numeric prerelease identifier may not contain a leading zero. Build
   identifiers may contain leading zeros.
4. Preserve prerelease and build spelling exactly. Do not lowercase, reorder, or remove
   identifiers.
5. Reject incomplete or embedded matches such as `1.2`, `1.2.3.4`, `x1.2.3`,
   `1.2.3alpha`, `1.2.3-`, `1.2.3-alpha..1`, and `01.2.3`.

## Workflow

### 1. Check the operation and required fields

- If `operation` is unsupported, return `UNSUPPORTED_OPERATION`.
- If a required field is absent, empty, or not a string, return `INVALID_INPUT`.
- Trim surrounding whitespace before parsing. Preserve the untrimmed value in
  `original`.

### 2. Collect candidates

For `parse`, treat the complete trimmed input as one candidate.

For `extract`, scan for complete candidates that satisfy the grammar. A candidate must
not be immediately preceded by an ASCII letter, digit, dot, plus, or hyphen. It must not
be immediately followed by an ASCII letter, digit, plus, or hyphen. If a dot follows,
reject the candidate when that dot is followed by an ASCII letter, digit, or hyphen.
These boundaries prevent partial extraction from a longer version-like token while still
allowing ordinary sentence punctuation.

- No valid candidate: return `NO_VERSION_FOUND`.
- Exactly one valid candidate: continue.
- More than one distinct occurrence, including repeated equal versions: return
  `AMBIGUOUS_VERSION` with every occurrence and its zero-based start and end offsets.
  Never choose the first candidate silently.

### 3. Parse and validate

Remove one accepted lowercase `v`, then parse `major`, `minor`, `patch`, `prerelease`,
and `build`. Validate every identifier. Do not repair malformed input or coerce partial
versions.

Build `normalized` by joining the validated components without the optional `v`.
`semver` equals `normalized`.

### 4. Compare precedence

For `compare`, parse both complete inputs with the same rules, then:

1. Compare `major`, `minor`, and `patch` numerically in that order.
2. A version without prerelease identifiers has higher precedence than the same core
   version with prerelease identifiers.
3. Compare prerelease identifiers left to right:
   - numeric versus numeric: compare numerically;
   - numeric versus non-numeric: numeric has lower precedence;
   - non-numeric versus non-numeric: compare ASCII lexical order;
   - if all shared identifiers are equal, the shorter identifier list has lower
     precedence.
4. Ignore build metadata for precedence. Versions differing only in build metadata
   compare as equal.

Return `comparison` as `-1`, `0`, or `1` for left lower, equal, or higher precedence.

### 5. Validate the result

Before returning, confirm:

- the normalized value itself passes the strict grammar;
- numeric fields exactly match the normalized core version;
- optional fields are strings or `null`;
- extraction offsets reproduce each candidate from the original string;
- comparison is antisymmetric and build metadata did not affect precedence.

## Output

Successful `parse` or `extract`:

```json
{
  "operation": "parse",
  "valid": true,
  "major": 1,
  "minor": 2,
  "patch": 3,
  "prerelease": "rc.1",
  "build": "007",
  "original": "v1.2.3-rc.1+007",
  "matched": "v1.2.3-rc.1+007",
  "normalized": "1.2.3-rc.1+007",
  "semver": "1.2.3-rc.1+007"
}
```

Successful `compare`:

```json
{
  "operation": "compare",
  "valid": true,
  "left": "1.0.0-alpha.1",
  "right": "1.0.0-alpha.beta",
  "comparison": -1,
  "relation": "lower"
}
```

Any failure:

```json
{
  "operation": "extract",
  "valid": false,
  "error": {
    "code": "AMBIGUOUS_VERSION",
    "message": "Multiple semantic version occurrences were found.",
    "candidates": [
      {"value": "1.2.3", "start": 5, "end": 10},
      {"value": "2.0.0", "start": 15, "end": 20}
    ]
  },
  "original": "from 1.2.3 to 2.0.0"
}
```

Use only these error codes: `INVALID_INPUT`, `UNSUPPORTED_OPERATION`,
`NO_VERSION_FOUND`, `AMBIGUOUS_VERSION`, and `INVALID_SEMVER`.

## Validation Cases

Accept:

- `0.0.0`
- `v1.2.3`
- `1.0.0-alpha.1`
- `1.0.0-x-y-z.--`
- `1.0.0+001`
- `1.0.0-alpha+exp.sha.5114f85`

Reject:

- `01.2.3`, `1.02.3`, `1.2.03`
- `1.2`, `1.2.3.4`
- `1.0.0-01`
- `1.0.0-alpha..1`
- `1.0.0-alpha_1`
- `1.0.0+build..1`
- uppercase wrapper `V1.2.3`

Comparison order:

`1.0.0-alpha < 1.0.0-alpha.1 < 1.0.0-alpha.beta < 1.0.0-beta < 1.0.0-beta.2 < 1.0.0-beta.11 < 1.0.0-rc.1 < 1.0.0`

`1.0.0+build.1` and `1.0.0+build.2` have equal precedence.

## Dependencies and Effects

This Skill is instruction-only. It requires no script, package, runtime, CLI, API, MCP
server, browser, account, credential, network access, or paid service. It reads only the
provided strings and returns JSON. It does not install, write, overwrite, publish,
delete, upload, send, restart, or transact.
