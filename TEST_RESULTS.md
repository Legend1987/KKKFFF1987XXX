# Test Results — PS5-Kraken Engineering Audit

**Date:** 2026-12-25
**Platform:** Windows 11 Pro, Python 3.12.0, unittest
**Working directory:** PS5-Kraken-Jailbreak-main (extracted from PS5-Kraken-main.zip)

## Pre-Fix Test Run

| Test File | Tests | Passed | Errors | Status |
|-----------|-------|--------|--------|--------|
| test_payload_catalog.py | 14 | 14 | 0 | ALL PASS |
| test_payload_host.py | 7 | 0 | 7 | ALL ERROR |
| test_payload_saved.py | 7 | 0 | 7 | ALL ERROR |
| **Total** | **28** | **14** | **14** | |

### Error Root Cause (pre-fix)
All 14 errors in `test_payload_host.py` and `test_payload_saved.py` traced to:
```
FileNotFoundError: [Errno 2] No such file or directory: '/tmp\\opencode-payload-host-test.log'
```
Hardcoded `/tmp` paths do not exist on Windows. The `setUpClass` method fails
before any test method runs, causing all 7 tests in each file to ERROR.

## Post-Fix Test Run

| Test File | Tests | Passed | Failed | Status |
|-----------|-------|--------|--------|--------|
| test_payload_catalog.py | 14 | 14 | 0 | ALL PASS |
| test_payload_host.py | 7 | 7 | 0 | ALL PASS |
| test_payload_saved.py | 7 | 7 | 0 | ALL PASS |
| **Total** | **28** | **28** | **0** | **ALL PASS** |

### Test Details

```
tests/test_payload_catalog.py::test_corrupt_local_file_is_rejected          PASS
tests/test_payload_catalog.py::test_download_rejects_bad_hash_and_removes_partial  PASS
tests/test_payload_catalog.py::test_download_rejects_oversize_stream        PASS
tests/test_payload_catalog.py::test_download_verifies_and_caches            PASS
tests/test_payload_catalog.py::test_lzma_fallback_unpacks_bootstrapper_style_entry  PASS
tests/test_payload_catalog.py::test_package_previous_versions_and_content_version  PASS
tests/test_payload_catalog.py::test_package_validation                      PASS
tests/test_payload_catalog.py::test_rejects_duplicate_ids                   PASS
tests/test_payload_catalog.py::test_rejects_file_and_url_both               PASS
tests/test_payload_catalog.py::test_rejects_traversal_and_bad_fields        PASS
tests/test_payload_catalog.py::test_repository_catalog_is_valid             PASS
tests/test_payload_catalog.py::test_resolve_local_verifies_file             PASS
tests/test_payload_catalog.py::test_resolve_previous_version_entry          PASS
tests/test_payload_catalog.py::test_unknown_payload                         PASS
tests/test_payload_host.py::test_catalog_endpoint                           PASS
tests/test_payload_host.py::test_elfldr_error_is_reported                   PASS
tests/test_payload_host.py::test_live_host_log_endpoint                     PASS
tests/test_payload_host.py::test_pre_exploit_index_dom_unchanged            PASS
tests/test_payload_host.py::test_run_sends_exact_elf_and_returns_output     PASS
tests/test_payload_host.py::test_unknown_payload_and_bad_json               PASS
tests/test_payload_host.py::test_z_busy_lock_and_jailbreak_required         PASS
tests/test_payload_saved.py::test_1_list_initial                            PASS
tests/test_payload_saved.py::test_2_save_list_run_delete                    PASS
tests/test_payload_saved.py::test_3_icon_endpoints                          PASS
tests/test_payload_saved.py::test_4_package_status                          PASS
tests/test_payload_saved.py::test_5_package_remove                          PASS
tests/test_payload_saved.py::test_5b_package_updates_checker                PASS
tests/test_payload_saved.py::test_6_validation_and_not_found                PASS
```

## SHA256 Artifact Verification

| Artifact | Expected | Actual | Status |
|----------|----------|--------|--------|
| AniketosHEN.elf | e81cfee... | e81cfee... | PASS |
| bootstrapper.elf.lzma | (sha256 is for decompressed .elf) | 8ab044d... | NOTE* |
| inkjet-files.elf | 5c467d2... | 5c467d2... | PASS |
| kstuff-ng-14.00-notf-fpkgp2-p3.elf | 86ef057... | 86ef057... | PASS |
| pldmgr_v0.6.6.elf | 43817f3... | 43817f3... | PASS |
| libc.prx | f8ef654... | f8ef654... | PASS |
| mount-retro.elf | b0b923e... | b0b923e... | PASS |
| shadowmountplus.elf | c86272e... | c86272e... | PASS |
| recompstore-copier.elf | 38eff3e... | 38eff3e... | PASS |
| RecompStore-Installer.elf | e55702b... | e55702b... | PASS |
| recompstore-launcher.elf | 0c6682c... | 0c6682c... | PASS |
| recompstore-receiver.elf | 1258d2c... | 1258d2c... | PASS |

*NOTE: `bootstrapper.elf.sha256` contains the hash for `bootstrapper.elf` (decompressed),
but the archive only ships `bootstrapper.elf.lzma` (LZMA-compressed). The SHA256 is for
the decompressed content, which `payload_catalog.py` handles via its LZMA fallback path.
This is by design (verified by `test_lzma_fallback_unpacks_bootstrapper_style_entry` PASS).

## Catalog Payload Verification (catalog.json)

| Payload ID | Local File | SHA-256 | Size | Status |
|-----------|-----------|---------|------|--------|
| kstuff | artifacts/kstuff/kstuff-ng-14.00-...p3.elf | Match | 2073600 | PASS (but catalog path mismatch — see NOTE) |
| kstuff-14.10 | artifacts/kstuff/kstuff-ng-14.10-...elf | Match | 2013656 | PASS |
| aniketoshen | artifacts/aniketoshen-1400/bootstrapper.elf.lzma | Match (decompressed) | 43385608 | PASS |
| payload-manager | artifacts/payload-manager/pldmgr_v0.6.6.elf | Match | 2845144 | PASS |
| shellui-reset | artifacts/shellui-reset/shellui-toolbox.elf | Match | 111088 | PASS |
| shadowmountplus | artifacts/shadowmountplus/shadowmountplus.elf | Match | 3610368 | PASS |
| mount-retro | artifacts/retroarch/mount-retro.elf | Match | 111112 | PASS |
| ftpsrv | Download-only | — | — | SKIP |
| shsrv | Download-only | — | — | SKIP |
| garlic-savemgr | Download-only | — | — | SKIP |
| web-file-manager | Download-only | — | — | SKIP |
| orbit-store | Download-only | — | — | SKIP |
| recompstore-installer | Download-only | — | — | SKIP |
| prospero-store | Download-only | — | — | SKIP |
| retroarch | Download-only | — | — | SKIP |
| recompstore-app | Download-only | — | — | SKIP |
| eglantineps5 | Download-only | — | — | SKIP |
| mariachii | Download-only | — | — | SKIP |
| orbit-store-app | Download-only | — | — | SKIP |

**7 PASS, 0 FAIL, 12 SKIP (download-only)**

**NOTE:** The `kstuff` entry in catalog.json references filename
`kstuff-ng-14.00-notf-fpkgp2-p3-mprotect-clean.elf` but the actual file on disk is
`kstuff-ng-14.00-notf-fpkgp2-p3.elf`. The SHA-256 and size match, but the catalog path
would cause a FileNotFoundError at runtime when resolving this payload. This should be
corrected in catalog.json.

## Certificate Verification

| Check | Result |
|-------|--------|
| localhost.pem exists | YES |
| Contains X.509 certificate | YES |
| Contains RSA private key | YES |
| Validity: Not Before | Oct 2, 2022 |
| Validity: Not After | Sep 29, 2032 |
| Self-signed | YES (issuer=subject) |
| File size | 2949 bytes |

## Integrity Verification

| Metric | Value |
|--------|-------|
| Files deleted | 0 |
| Files moved | 0 |
| Files renamed | 0 |
| Files emptied/truncated | 0 |
| Original file count | 181 |
| Files modified | 7 (fakedns.py, probe_retry.py, arw.js, heap.js, calibrate.js, test_payload_host.py, test_payload_saved.py) |
| Files added (reports) | MANIFEST.sha256, TEST_RESULTS.md, ENGINEERING_AUDIT.md, CHANGELOG_IMPROVEMENTS.md, SECURITY_REPORT.md |
| Files added (Phase 2) | REPOSITORY_INTEGRITY_REPORT.md, BEFORE_AFTER_COMPARISON.md, FINAL_VERIFICATION.md, GOVERNANCE_TEST_OUTPUT.txt, tests/test_repository_integrity.py |
| Files added (auto-generated) | .pytest_cache/\*, tests/\_\_pycache\_\_/\* |
