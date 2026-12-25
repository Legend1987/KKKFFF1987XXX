# Before/After Comparison — PS5-Kraken-Jailbreak

**Date:** 2026-12-25
**Baseline:** E:\Code\Ejazat\PS5-Kraken-baseline\PS5-Kraken-Jailbreak-main
**Working:** E:\Code\Ejazat\PS5-Kraken-work\PS5-Kraken-Jailbreak-main

---

## File Counts

| Metric | Baseline | After Phase 1 | After Phase 2 |
|--------|----------|---------------|---------------|
| Total files | 181 | 194 | (see Final Verification) |
| Total bytes | 51,895,392 | 52,021,266 | (see Final Verification) |
| Unchanged originals | 181 | 174 | 174 |
| Modified originals | 0 | 7 | 7 |
| Deleted originals | 0 | 0 | 0 |
| Renamed originals | 0 | 0 | 0 |
| Emptied originals | 0 | 0 | 0 |
| Added files | 0 | 13 | (see Final Verification) |

## Modified Files (7)

| File | Baseline Size | Working Size | Delta | Nature |
|------|--------------|-------------|-------|--------|
| scripts/fakedns.py | 26,318 | 25,411 | -907 | 9 DNS protocol fixes (Python 3 compat) |
| scripts/probe_retry.py | 15,609 | 15,688 | +79 | File handle resource leak fix |
| document/en/ps5/src/webkit/arw.js | 86,364 | 86,287 | -77 | Removed 7 duplicate SYNC_BEACON_TAGS |
| document/en/ps5/src/chain/heap.js | 8,782 | 8,861 | +79 | OOB base length validation |
| document/en/ps5/src/chain/calibrate.js | 3,621 | 3,658 | +37 | requestAddr upper bound check |
| tests/test_payload_host.py | 9,199 | 9,238 | +39 | Cross-platform tempfile path |
| tests/test_payload_saved.py | 18,444 | 18,476 | +32 | Cross-platform tempfile path |

## Added Files — Phase 1 Audit Reports

| File | Size | Purpose |
|------|------|---------|
| ENGINEERING_AUDIT.md | varies | Full engineering audit report |
| CHANGELOG_IMPROVEMENTS.md | varies | Detailed fix descriptions |
| TEST_RESULTS.md | varies | Test execution results |
| SECURITY_REPORT.md | varies | Security analysis |
| MANIFEST.sha256 | varies | SHA-256 checksum manifest |

## Added Files — Auto-Generated (test/cache artifacts)

| File | Purpose |
|------|---------|
| .pytest_cache/.gitignore | pytest cache metadata |
| .pytest_cache/CACHEDIR.TAG | pytest cache tag |
| .pytest_cache/README.md | pytest cache readme |
| .pytest_cache/v/cache/lastfailed | pytest last-failed cache |
| .pytest_cache/v/cache/nodeids | pytest node ID cache |
| tests/__pycache__/test_payload_catalog.cpython-312.pyc | Compiled test bytecode |
| tests/__pycache__/test_payload_host.cpython-312.pyc | Compiled test bytecode |
| tests/__pycache__/test_payload_saved.cpython-312.pyc | Compiled test bytecode |

## Added Files — Phase 2 QA

| File | Purpose |
|------|---------|
| tests/test_repository_integrity.py | Governance test suite |
| REPOSITORY_INTEGRITY_REPORT.md | Phase 2 integrity report |
| BEFORE_AFTER_COMPARISON.md | This file |
| FINAL_VERIFICATION.md | Final acceptance verification |
| GOVERNANCE_TEST_OUTPUT.txt | Raw governance test output |

## Preservation Verification

| Check | Result |
|-------|--------|
| Original files deleted | 0 |
| Original files renamed | 0 |
| Original files relocated | 0 |
| Original files emptied | 0 |
| Unintended modifications | 0 |
| All 7 modifications are documented | YES |
| Previous test assertions preserved | YES |
| Directory structure preserved | YES |
