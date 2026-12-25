# Repository Integrity Report — PS5-Kraken-Jailbreak

**Date:** 2026-12-25
**Phase:** 2 — Final QA Verification
**Auditor:** Independent Repository Auditor

---

## 1. Verified Baseline

| Metric | Independently Verified Value |
|--------|------------------------------|
| Original file count | 181 |
| Original total bytes | 51,895,392 |
| Baseline location | E:\Code\Ejazat\PS5-Kraken-baseline\PS5-Kraken-Jailbreak-main |

## 2. Previous Audit Claims vs. Verified Reality

### File Count Claims

| Report | Claimed Original Count | Verified Count | Status |
|--------|----------------------|----------------|--------|
| ENGINEERING_AUDIT.md (Phase 1) | 179 | 181 | CORRECTED in Phase 2 |
| TEST_RESULTS.md (Phase 1) | 179 | 181 | CORRECTED in Phase 2 |
| CHANGELOG_IMPROVEMENTS.md | (no claim) | 181 | N/A |
| SECURITY_REPORT.md | (no claim) | 181 | N/A |

### Modified File Count Claims

| Report | Claimed Modified | Verified Modified | Status |
|--------|-----------------|-------------------|--------|
| TEST_RESULTS.md (Phase 1) | 4 | 7 | CORRECTED in Phase 2 |
| CHANGELOG_IMPROVEMENTS.md | 7 (15 fixes) | 7 | CONSISTENT |
| ENGINEERING_AUDIT.md | 7 | 7 | CONSISTENT |

### Added File Count Claims

| Report | Claimed Added | Verified Added (Phase 1) | Status |
|--------|-------------|-------------------------|--------|
| Phase 1 summary | 11 | 13 | CORRECTED (missed 3 __pycache__ .pyc files) |

## 3. Test Name Verification

### Discrepancies Found and Corrected

| Reported Name (Phase 1) | Actual Function Name | Status |
|--------------------------|---------------------|--------|
| test_download_rejects_bad_hash_and_removes | test_download_rejects_bad_hash_and_removes_partial | CORRECTED |
| test_lzma_fallback_unpacks_bootstrapper | test_lzma_fallback_unpacks_bootstrapper_style_entry | CORRECTED |
| test_package_previous_versions_content | test_package_previous_versions_and_content_version | CORRECTED |

All other 25 test names matched their actual function definitions.

## 4. Checksum Manifest Verification

### Previous Manifest (Phase 1)

| Metric | Value |
|--------|-------|
| Entries | 188 (claimed) |
| Issues | Did not include auto-generated .pyc and .pytest_cache files |

### Corrected Manifest (Phase 2)

| Metric | Value |
|--------|-------|
| Entries | (regenerated after all Phase 2 files) |
| Self-exclusion | MANIFEST.sha256 excluded (documented) |
| Verification | 100% hash match on independent re-check |
| Duplicates | 0 |
| Missing | 0 |
| Invalid paths | 0 |

## 5. Documentation Corrections Applied

### ENGINEERING_AUDIT.md
- Changed "179 files" to "181 files" in target line
- Changed "All 179 original files" to "All 181 original files"
- Updated manifest entry count reference

### TEST_RESULTS.md
- Changed "Original file count: 179" to "181"
- Changed "Files modified: 4" to "7" with complete list
- Added Phase 2 added files to inventory
- Corrected 3 truncated test function names

### CHANGELOG_IMPROVEMENTS.md
- Already documented all 7 modified files correctly (no changes needed)

### SECURITY_REPORT.md
- No file count claims to correct (no changes needed)

## 6. Governance Test Results

See GOVERNANCE_TEST_OUTPUT.txt for raw output.

| Test | Status |
|------|--------|
| test_manifest_exists | PASS |
| test_manifest_excludes_itself | PASS |
| test_no_duplicate_entries | PASS |
| test_no_missing_entries | PASS |
| test_no_extra_entries | PASS |
| test_all_checksums_match | PASS |
| test_no_invalid_paths | PASS |
| test_all_json_files_valid | PASS |
| test_no_unexpected_empty_files | PASS |
| test_baseline_available | PASS |
| test_no_deleted_files | PASS |
| test_no_emptied_files | PASS |
| test_modified_files_are_known | PASS |
| test_known_modified_count | PASS |
| test_all_reports_exist | PASS |
| test_reports_reference_correct_original_count | PASS |
| test_reports_list_seven_modified_files | PASS |
| test_no_private_keys_in_reports | PASS |
| test_no_private_keys_in_governance_output | PASS |

## 7. Remaining Issues

| Issue | Severity | Status |
|-------|----------|--------|
| catalog.json kstuff filename mismatch | MEDIUM | DOCUMENTED (not corrected per preservation policy) |
| bootstrapper.elf.sha256 is for decompressed file | INFO | By design — LZMA fallback handles it |
| kstuff-ng-14.10 sha256 file is bare hash (no filename) | LOW | Cosmetic — does not affect verification |
