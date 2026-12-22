# TMDL Expansion: Testing Rigor & Validation Criteria

This reference document defines the technical criteria used by the `tmdl-model-expander` test suite ([`scripts/test_model_expansion.py`](../scripts/test_model_expansion.py)), detailing what constitutes **Passing vs. Failing**, and how the test design mathematically and architecturally prevents both **false positives** (silent rubber-stamping) and **impossible/flaky failures** (brittle environment false alarms).

---

## 1. Passing vs. Failing Criteria

The test suite evaluates 5 distinct validation phases. Each phase enforces strict boolean assertions:

| Stage | Target Scope | Passing Criteria (Hard Assertions) | Failure Triggers |
| :--- | :--- | :--- | :--- |
| **Stage 1: Semantic Model Audit** | Target model (`crossfilter_sales`) | • `table_coverage_pct == 100.0`<br/>• `column_coverage_pct == 100.0`<br/>• `measure_coverage_pct == 100.0`<br/>• `all_lineage_tags_valid == True` | Any table, column, or measure lacks a preceding `/// ` doc-comment, or any `lineageTag` deviates from RFC 4122 UUID v4. |
| **Stage 2: Line Endings & Encoding** | Physical file integrity | • Byte offset 0 does not start with UTF-8 BOM (`\xef\xbb\xbf`)<br/>• Raw byte stream contains Windows CRLF (`\r\n`) | Files saved with UTF-8 BOM (which can break headless CLI pipelines) or Unix LF line endings (triggering Power BI Desktop recovery prompts on Windows). |
| **Stage 3: Parser Compatibility** | Repository first-party parser | • `extract_m_and_sql.py` exits with code `0`<br/>• Output confirms all 6 M scripts successfully extracted | Syntax errors, broken M block fences, or malformed table declarations that cause the state-machine parser to fail. |
| **Stage 4: Negative Control & Expansion** | Dynamic synthetic mock table | • **Negative Baseline:** `before["table_coverage_pct"] == 0.0` and `before["column_coverage_pct"] == 0.0`<br/>• **Post-Expansion:** `after == 100.0` across tables, columns, and measures | **False positive detection:** If the auditor lazily passes un-documented tables as 100%, or fails to detect newly injected measures. |
| **Stage 5: CLI Subprocess Execution** | Toolchain integration | • `inspect_tmdl_model.py <path> --json` exits with code `0`<br/>• Output deserializes as valid JSON with expected summary metrics | Unhandled runtime exceptions, CLI argument parsing failures, or malformed JSON serialization. |

---

## 2. Preventing False Positives (Guaranteeing Meaningful Tests)

A **false positive** occurs when a test succeeds despite broken or incomplete underlying functionality. The test suite incorporates three defense layers:

### A. Negative Control Testing (Stage 4)
The test dynamically provisions a synthetic, un-documented TMDL table in an isolated temporary directory. It explicitly asserts:
```python
assert before["table_coverage_pct"] == 0.0
assert before["column_coverage_pct"] == 0.0
```
If the auditor had a regression causing it to return `100.0%` unconditionally, or if it failed to detect missing doc-comments, Stage 4 immediately throws an `AssertionError`. Only after injecting `/// ` doc-comments and a measure does it assert `100.0%`.

### B. Strict RFC 4122 UUID Validation
`lineageTag` attributes are not merely checked for presence or non-empty strings. They are validated against a strict RFC 4122 UUID v4 regular expression:
```regex
^[0-9a-f]{8}-[0-9a-f]{4}-[1-5][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$
```
Dummy placeholders (e.g. `"TODO"`, `"12345"`, or duplicate malformed GUIDs) immediately cause a hard test failure.

### C. Independent Parser Cross-Validation (Stage 3)
The test does not rely solely on its own internal parser. It executes the repository's independent line-by-line state-machine parser ([`extract_m_and_sql.py`](../../../../products/pbip-workbench/feat/lineage-and-sql-explorer/delivery/extract_m_and_sql.py)). If any measure or doc-comment modification corrupted Power Query M partition boundaries or table structures, this parser catches the regression.

---

## 3. Preventing Impossible & Flaky Failures (Guaranteeing Robustness)

An **impossible failure** (or flaky false failure) occurs when a test fails due to environmental conditions, platform quirks, or test interference rather than real defects. The test suite is designed with zero-flakiness guarantees:

### A. Path-Independent Resolution
All paths are resolved relative to the test script's location (`pathlib.Path(__file__).resolve().parent.parent.parent`). No absolute paths (such as `C:\Users\...` or machine-specific mount points) are used, ensuring identical execution across developer workstations, GitHub Actions runners, or containerized environments.

### B. Complete Local / Offline Execution
The test suite has zero network dependencies. It does not call GitHub APIs, external endpoints, or package registries. There are no timeouts, connection drops, or rate limits that could trigger artificial failures.

### C. OS Code Page & Console Encoding Isolation
On Windows workstations, standard output streams frequently default to legacy code pages (e.g. `cp1252`), which can crash Python with a `UnicodeEncodeError` when emitting Unicode characters (such as `✓`). The auditor explicitly reconfigures `sys.stdout` to UTF-8 and uses ASCII status indicators (`[OK]` and `[MISSING]`), eliminating encoding-related test crashes.

### D. Sandboxed Tempdir Isolation
All synthetic generation and parser extraction tests operate strictly within Python's `tempfile.TemporaryDirectory()`. Test assets are created and destroyed in memory/temp storage, guaranteeing that no test run leaves dirty state in the Git working tree or conflicts with concurrent test runs.

---

## 4. How to Replicate and Run the Test Suite

Run the test suite directly from the repository root:

```bash
python .agents/skills/tmdl-model-expander/scripts/test_model_expansion.py
```

Expected output upon complete verification:
```
=================================================================
  RUNNING TMDL-MODEL-EXPANDER SKILL TEST SUITE
=================================================================
[1/5] Testing TMDL audit against crossfilter_sales.SemanticModel...
      Passed! Tables: 6/6, Columns: 71/71, Measures: 39/39
[2/5] Testing CRLF line endings and UTF-8 encoding...
      Passed! All tables use clean UTF-8 without BOM and CRLF line endings.
[3/5] Testing compatibility with extract_m_and_sql.py...
      Passed! extract_m_and_sql.py successfully parsed all 6 TMDL tables.
[4/5] Testing synthetic mock table expansion...
      Passed! Mock table successfully expanded and verified.
[5/5] Testing inspect_tmdl_model.py CLI execution...
      Passed! CLI runs and produces valid JSON output.
=================================================================
  ALL TESTS PASSED SUCCESSFULLY!
=================================================================
```
