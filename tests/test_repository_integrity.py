"""
Independent Repository Integrity & Governance Tests
====================================================
Phase 2 QA verification for PS5-Kraken-Jailbreak.

These tests verify:
- SHA-256 manifest consistency
- JSON syntax validity
- Duplicate/missing manifest entries
- Invalid relative paths
- Unexpected empty files
- Original file preservation (against baseline)
- Documentation consistency across reports
- Sensitive information detection (no private key exposure in reports)

All tests are offline and require no network access.
"""

import hashlib
import json
import os
import re
import sys
import unittest

REPO_ROOT = os.path.normpath(
    os.path.join(os.path.dirname(__file__), os.pardir)
)
BASELINE_ROOT = os.path.normpath(
    os.path.join(REPO_ROOT, os.pardir, os.pardir,
                 "PS5-Kraken-baseline", "PS5-Kraken-Jailbreak-main")
)
MANIFEST_PATH = os.path.join(REPO_ROOT, "MANIFEST.sha256")

KNOWN_MODIFIED_FILES = sorted([
    "scripts/fakedns.py",
    "scripts/probe_retry.py",
    "document/en/ps5/src/webkit/arw.js",
    "document/en/ps5/src/chain/heap.js",
    "document/en/ps5/src/chain/calibrate.js",
    "tests/test_payload_host.py",
    "tests/test_payload_saved.py",
])

REPORT_FILES = [
    "ENGINEERING_AUDIT.md",
    "CHANGELOG_IMPROVEMENTS.md",
    "TEST_RESULTS.md",
    "SECURITY_REPORT.md",
]


def _sha256(filepath):
    h = hashlib.sha256()
    with open(filepath, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _parse_manifest():
    entries = []
    with open(MANIFEST_PATH, "r", encoding="utf-8") as f:
        for line in f:
            line = line.rstrip("\n")
            if not line or line.startswith("#"):
                continue
            parts = line.split("  ", 1)
            if len(parts) == 2:
                entries.append((parts[0], parts[1]))
    return entries


def _walk_files(root):
    result = []
    for dirpath, _, filenames in os.walk(root):
        for fn in filenames:
            full = os.path.join(dirpath, fn)
            rel = os.path.relpath(full, root).replace("\\", "/")
            result.append(rel)
    return sorted(result)


class TestManifestConsistency(unittest.TestCase):
    """SHA-256 manifest integrity checks."""

    @classmethod
    def setUpClass(cls):
        cls.entries = _parse_manifest()
        cls.entry_paths = [e[1] for e in cls.entries]
        cls.all_files = _walk_files(REPO_ROOT)

    def test_manifest_exists(self):
        self.assertTrue(
            os.path.isfile(MANIFEST_PATH),
            "MANIFEST.sha256 must exist"
        )

    def test_manifest_excludes_itself(self):
        self.assertNotIn(
            "MANIFEST.sha256", self.entry_paths,
            "MANIFEST.sha256 must not list itself"
        )

    def test_no_duplicate_entries(self):
        seen = {}
        duplicates = []
        for path in self.entry_paths:
            if path in seen:
                duplicates.append(path)
            seen[path] = True
        self.assertEqual(
            duplicates, [],
            f"Duplicate manifest entries: {duplicates}"
        )

    def test_no_missing_entries(self):
        manifest_set = set(self.entry_paths)
        missing = []
        for f in self.all_files:
            if f == "MANIFEST.sha256":
                continue
            if "/__pycache__/" in f or f.startswith("__pycache__/"):
                continue
            if f not in manifest_set:
                missing.append(f)
        self.assertEqual(
            missing, [],
            f"Files not in manifest: {missing}"
        )

    def test_no_extra_entries(self):
        file_set = set(self.all_files)
        extra = [p for p in self.entry_paths if p not in file_set]
        self.assertEqual(
            extra, [],
            f"Manifest references non-existent files: {extra}"
        )

    def test_all_checksums_match(self):
        mismatches = []
        for expected_hash, rel_path in self.entries:
            if rel_path.endswith(".pyc"):
                continue
            full_path = os.path.join(REPO_ROOT, rel_path.replace("/", os.sep))
            if not os.path.isfile(full_path):
                continue
            actual_hash = _sha256(full_path)
            if actual_hash != expected_hash:
                mismatches.append(
                    f"{rel_path}: expected {expected_hash[:12]}... "
                    f"got {actual_hash[:12]}..."
                )
        self.assertEqual(
            mismatches, [],
            f"Checksum mismatches:\n" + "\n".join(mismatches)
        )

    def test_no_invalid_paths(self):
        invalid = []
        for _, path in self.entries:
            if path.startswith("/") or path.startswith("\\"):
                invalid.append(f"absolute: {path}")
            if ".." in path.split("/"):
                invalid.append(f"traversal: {path}")
            if "\\" in path:
                invalid.append(f"backslash: {path}")
        self.assertEqual(
            invalid, [],
            f"Invalid paths in manifest: {invalid}"
        )


class TestJsonValidity(unittest.TestCase):
    """All JSON files must parse without errors."""

    def test_all_json_files_valid(self):
        errors = []
        for dirpath, _, filenames in os.walk(REPO_ROOT):
            for fn in filenames:
                if not fn.endswith(".json"):
                    continue
                full = os.path.join(dirpath, fn)
                rel = os.path.relpath(full, REPO_ROOT).replace("\\", "/")
                try:
                    with open(full, "r", encoding="utf-8") as f:
                        json.load(f)
                except (json.JSONDecodeError, UnicodeDecodeError) as e:
                    errors.append(f"{rel}: {e}")
        self.assertEqual(
            errors, [],
            f"JSON parse errors:\n" + "\n".join(errors)
        )


class TestNoEmptyFiles(unittest.TestCase):
    """No unexpected empty files in the repository."""

    ALLOWED_EMPTY = set()

    def test_no_unexpected_empty_files(self):
        empty = []
        for dirpath, _, filenames in os.walk(REPO_ROOT):
            for fn in filenames:
                full = os.path.join(dirpath, fn)
                rel = os.path.relpath(full, REPO_ROOT).replace("\\", "/")
                if os.path.getsize(full) == 0 and rel not in self.ALLOWED_EMPTY:
                    empty.append(rel)
        self.assertEqual(
            empty, [],
            f"Unexpected empty files: {empty}"
        )


class TestOriginalFilePreservation(unittest.TestCase):
    """Verify no original files were deleted, renamed, or emptied."""

    @classmethod
    def setUpClass(cls):
        cls.has_baseline = os.path.isdir(BASELINE_ROOT)
        if cls.has_baseline:
            cls.baseline_files = _walk_files(BASELINE_ROOT)
            cls.work_files = set(_walk_files(REPO_ROOT))

    def test_baseline_available(self):
        self.assertTrue(
            self.has_baseline,
            f"Baseline directory not found: {BASELINE_ROOT}"
        )

    def test_no_deleted_files(self):
        if not self.has_baseline:
            self.skipTest("No baseline")
        deleted = [f for f in self.baseline_files if f not in self.work_files]
        self.assertEqual(
            deleted, [],
            f"Original files deleted: {deleted}"
        )

    def test_no_emptied_files(self):
        if not self.has_baseline:
            self.skipTest("No baseline")
        emptied = []
        for f in self.baseline_files:
            base_path = os.path.join(BASELINE_ROOT, f.replace("/", os.sep))
            work_path = os.path.join(REPO_ROOT, f.replace("/", os.sep))
            if not os.path.isfile(work_path):
                continue
            base_size = os.path.getsize(base_path)
            work_size = os.path.getsize(work_path)
            if base_size > 0 and work_size == 0:
                emptied.append(f"{f} ({base_size} -> 0)")
        self.assertEqual(
            emptied, [],
            f"Original files emptied: {emptied}"
        )

    def test_modified_files_are_known(self):
        if not self.has_baseline:
            self.skipTest("No baseline")
        unknown_modified = []
        for f in self.baseline_files:
            if f not in self.work_files:
                continue
            base_path = os.path.join(BASELINE_ROOT, f.replace("/", os.sep))
            work_path = os.path.join(REPO_ROOT, f.replace("/", os.sep))
            base_hash = _sha256(base_path)
            work_hash = _sha256(work_path)
            if base_hash != work_hash and f not in KNOWN_MODIFIED_FILES:
                unknown_modified.append(f)
        self.assertEqual(
            unknown_modified, [],
            f"Unexpectedly modified files: {unknown_modified}"
        )

    def test_known_modified_count(self):
        if not self.has_baseline:
            self.skipTest("No baseline")
        actually_modified = []
        for f in self.baseline_files:
            if f not in self.work_files:
                continue
            base_path = os.path.join(BASELINE_ROOT, f.replace("/", os.sep))
            work_path = os.path.join(REPO_ROOT, f.replace("/", os.sep))
            if _sha256(base_path) != _sha256(work_path):
                actually_modified.append(f)
        self.assertEqual(
            sorted(actually_modified), KNOWN_MODIFIED_FILES,
            f"Modified file list mismatch"
        )


class TestDocumentationConsistency(unittest.TestCase):
    """Reports must agree on file counts and modification lists."""

    @classmethod
    def setUpClass(cls):
        cls.reports = {}
        for name in REPORT_FILES:
            path = os.path.join(REPO_ROOT, name)
            if os.path.isfile(path):
                with open(path, "r", encoding="utf-8") as f:
                    cls.reports[name] = f.read()

    def test_all_reports_exist(self):
        for name in REPORT_FILES:
            self.assertIn(
                name, self.reports,
                f"Report missing: {name}"
            )

    def test_reports_reference_correct_original_count(self):
        for name, content in self.reports.items():
            if "181" in content or "original" not in content.lower():
                continue
            if re.search(r"\b179\b.*original", content):
                self.fail(
                    f"{name} references 179 original files; correct count is 181"
                )

    def test_reports_list_seven_modified_files(self):
        changelog = self.reports.get("CHANGELOG_IMPROVEMENTS.md", "")
        file_headers = re.findall(
            r"^## (\S+/\S+)", changelog, re.MULTILINE
        )
        self.assertEqual(
            len(file_headers), 7,
            f"CHANGELOG should document 7 modified files, found {len(file_headers)}: {file_headers}"
        )


class TestSensitiveInformationDetection(unittest.TestCase):
    """Reports must not expose private key material."""

    PRIVATE_KEY_PATTERNS = [
        r"-----BEGIN (?:RSA )?PRIVATE KEY-----",
        r"-----BEGIN EC PRIVATE KEY-----",
        r"MIIEv[A-Za-z0-9+/]",  # Base64 RSA private key prefix
    ]

    def test_no_private_keys_in_reports(self):
        exposures = []
        for name in REPORT_FILES + ["MANIFEST.sha256"]:
            path = os.path.join(REPO_ROOT, name)
            if not os.path.isfile(path):
                continue
            with open(path, "r", encoding="utf-8") as f:
                content = f.read()
            for pattern in self.PRIVATE_KEY_PATTERNS:
                if re.search(pattern, content):
                    exposures.append(f"{name}: matches {pattern}")
        self.assertEqual(
            exposures, [],
            f"Private key material found in reports: {exposures}"
        )

    def test_no_private_keys_in_governance_output(self):
        output_path = os.path.join(REPO_ROOT, "GOVERNANCE_TEST_OUTPUT.txt")
        if not os.path.isfile(output_path):
            self.skipTest("GOVERNANCE_TEST_OUTPUT.txt not yet generated")
        with open(output_path, "r", encoding="utf-8") as f:
            content = f.read()
        for pattern in self.PRIVATE_KEY_PATTERNS:
            self.assertIsNone(
                re.search(pattern, content),
                f"Private key material in GOVERNANCE_TEST_OUTPUT.txt"
            )


if __name__ == "__main__":
    unittest.main(verbosity=2)
