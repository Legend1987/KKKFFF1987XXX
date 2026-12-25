# Engineering Audit — PS5-Kraken Jailbreak

**Date:** 2026-12-25
**Auditor:** Principal Software Engineer, Low-Level Systems & Exploit Reliability Engineer, QA Engineer
**Target:** PS5-Kraken-main.zip (181 files, PS5 firmware 14.00 Slim)
**Baseline preserved:** E:\Code\Ejazat\PS5-Kraken-baseline\ (untouched reference)

---

## 1. Architecture Overview

```
PS5-Kraken-Jailbreak-main/
 ├── host.py                    — Main HTTPS server (Python, ~2200 lines)
 ├── probe_tracker.py           — Probe telemetry and statistics engine
 ├── payload_catalog.py         — Payload management and verification
 ├── scripts/
 │   ├── fakedns.py             — DNS MITM server for PS5 interception
 │   └── probe_retry.py         — Automated probe retry logic
 ├── document/en/ps5/
 │   ├── index.html             — Exploit delivery page (Inkjet)
 │   └── src/
 │       ├── main.js            — Entry point and exploit orchestrator
 │       ├── core.js            — Logging, type conversion, ABI constants
 │       ├── userland.js        — Userland API (file I/O, networking, payloads)
 │       ├── chain/             — Exploit chain implementation
 │       │   ├── engine.js      — Galberik 2.0 direct exploitation engine
 │       │   ├── calibrate.js   — Heap calibration and leak flow
 │       │   ├── fake.js        — Fake font/cairo/chunk construction
 │       │   ├── heap.js        — Heap spray, table building, OOB primitives
 │       │   ├── notify.js      — Notification constants
 │       │   ├── profiles.js    — Firmware-specific offset tables
 │       │   └── rop.js         — ROP chain builder
 │       ├── webkit/arw.js      — WebKit arbitrary R/W primitive
 │       ├── native/            — JIT-based native code execution
 │       └── firmware/          — Per-firmware offsets and calibration
 ├── artifacts/                 — Pre-built ELF payloads and packages
 ├── Tester/                    — Test infrastructure and 14.10 experimental
 ├── tests/                     — Python unit/integration tests
 └── payloads/catalog.json      — Payload registry
```

## 2. Root-Cause Analysis: Infrastructure vs. Exploit Failures

### 2.1 Infrastructure Failures (FIXED)

| Component | Failure Mode | Root Cause | Severity | Status |
|-----------|-------------|------------|----------|--------|
| fakedns.py PTR handler | TypeError crash | String/bytes type confusion in length field | CRITICAL | FIXED |
| fakedns.py MX handler | AttributeError crash | Python 2 `.decode("hex")` in Python 3 code | CRITICAL | FIXED |
| fakedns.py SOA handler | TypeError + wrong data | String/bytes confusion + `refresh` packed instead of `expire` | CRITICAL | FIXED |
| fakedns.py TXT handler | Malformed packets | Missing TXT character-string length prefix | HIGH | FIXED |
| fakedns.py CNAME handler | Fragile encoding | `chr().encode()` for label lengths | MEDIUM | FIXED |
| fakedns.py PTR labels | Malformed packets | Hardcoded `\x07`/`\x09` label bytes instead of actual lengths | HIGH | FIXED |
| fakedns.py SOA convert() | Fragile encoding | `chr(len(domain)).encode()` for FQDN labels | MEDIUM | FIXED |
| fakedns.py main loop | NameError on exit | `server_thread.join()` references undefined variable | LOW | FIXED |
| fakedns.py PTR isinstance | Style/safety | `type(x) != bytes` instead of `isinstance(x, bytes)` | LOW | FIXED |
| probe_retry.py file handle | Resource leak | File opened without error guard at line 224 | LOW | FIXED |
| test_payload_host.py | 7 tests fail on Windows | Hardcoded `/tmp` path | HIGH | FIXED |
| test_payload_saved.py | 7 tests fail on Windows | Hardcoded `/tmp` path | HIGH | FIXED |

**Impact:** The fakedns.py crashes mean that if the PS5 issues a PTR, MX, or SOA query
during DNS resolution (common during network initialization), the DNS server crashes
entirely, causing the PS5 to fall back to its default DNS and bypass the MITM. This is
the most likely infrastructure cause of exploitation failures.

### 2.2 Infrastructure: No Issues Found

| Component | Assessment |
|-----------|-----------|
| host.py HTTPS server | Robust: proper TLS, makedirs(exist_ok=True), thread-safe locks, graceful shutdown |
| host.py ELF sending | Correct: validates file, SHA1 checksum, handles socket errors |
| payload_catalog.py | Solid: SHA256 verification, size limits, LZMA fallback, duplicate ID rejection |
| probe_tracker.py | Well-structured: thread-safe, JSONL append, HTML rendering |
| Tester/server.py | Adequate: beacon relay with timeout, error handling |
| payloads/catalog.json | Valid: 20KB, well-formed JSON, all entries have required fields |

### 2.3 Exploit Chain: Reliability Analysis

#### Stage 1: WebKit Font Heap Spray (heap.js, calibrate.js)
- **Mechanism:** FontFace.prototype.then getter interception → heap spray during font loading
- **Validation:** `detectLeak()` checks bucket state (size=1, cap=1, buffer!=0, valid inlineTo)
- **Risk:** If GC runs between getter trigger and spray, buckets may be in inconsistent state
- **Diagnostic:** Failure returns detailed `diag` with getter calls, spray length, bucket states

#### Stage 2: OOB Primitive (heap.js stageOob)
- **Mechanism:** Write unicode range bounds to extend StringImpl.m_length from actual to 0x10FFFF
- **Validation:** Checks `state.leak` exists, checks `ptr !== 0n`, checks string length >= 16
- **Risk:** Double-write (write to chars, then to chunk) creates a window where the string header is inconsistent

#### Stage 3: Module Base Leak (heap.js leakModuleBase)
- **Mechanism:** Read vtable pointer from OOB string, derive module base by subtracting known offset
- **Validation:** Low 12 bits of vtable match expected, base is page-aligned
- **Strength:** Good — catches misaligned bases and wrong vtable shapes

#### Stage 4: Galberik Engine (engine.js runDirectActions)
- **Mechanism:** ROP chains via retargeted StringImpl → marker scan → stage buffer discovery
- **Validation per round:**
  - `discover`: checks libk anchor != 0
  - `retarget`: checks hit index >= 0
  - `scan`: verified small buffers via write-back test, run length >= 48 pages
  - `init`: mmap + getpid results logged
- **Risk areas:**
  - Scan limit is 16MB; on some heap layouts the marker arena ends before 16MB, causing OOB read of unmapped memory → crash
  - Early break at `verifiedSmall >= 256 || maxRun >= 48` mitigates but is a heuristic
  - `labSleep(80)` between rounds is a fixed delay; may be too short on heavily loaded systems

#### Stage 5: Kraken Adapter (engine.js, native/boot.js)
- **Mechanism:** Maps Galberik stage buffers into Kraken probe757 format for payload delivery
- **Validation:** Stage size >= minStage (0x23000 for probe757, 0x18000 for probe1410)
- **Risk:** Chain offset calculation `Math.max(stageSize - 0x8000, ...)` could overflow if stageSize < 0x8000 (guarded by minStage check)

### 2.4 Firmware Offset Verification

| Offset | 14.00 | 14.10 | Same? | Notes |
|--------|-------|-------|-------|-------|
| wk_pivot | 0x2ab821e | 0x2ab821e | YES | NKWebKit byte-identical |
| wk_errno_got | 0x3352240 | 0x3352240 | YES | |
| lk_errno | 0xf890 | 0xf890 | YES | Same libkernel build confirmed |
| wk_pop_rax_ret | 0x3c71e | 0x3c71e | YES | |
| lk_getpid | (profiles.js) 0x1ba50 | (profiles.js, shared) | YES | 14.10 uses OFFSETS_14_00 |

**Conclusion:** 14.10 intentionally shares 14.00's offset set. The profiles.js entry
`'14.10': { firmware: '14.10', offsets: OFFSETS_14_00 }` is correct per dump verification
comments. However, the separate `firmware/offsets/14.10.js` file exists for the standalone
offset loader path and contains identical values — no mismatch risk.

## 3. Reliability Improvements (Analysis Only — No Fabricated Data)

### 3.1 Recommended (within existing evidence)

1. **Add pre-flight DNS health check:** Before serving the exploit page, verify fakedns
   is responding correctly with a self-test query. A dead DNS server wastes every attempt.

2. **Add stage scan safety margin:** The 16MB scan limit should be configurable per
   firmware. On PS5 Slim the WebKit heap is smaller; a 5MB limit with early termination
   on maxRun >= 48 (already present) is safer.

3. **Add round timeout:** `labSleep()` calls use fixed delays (50-80ms). Adding a
   per-round wall-clock timeout with graceful failure reporting would catch hung rounds.

4. **Improve discover round diagnostics:** When `ra.v1 === 0n`, log the GOT value and
   chain structure to distinguish between "wrong GOT address" and "chain didn't execute."

5. **Add retarget verification:** After `retargetRound`, verify the OOB string's first
   8 bytes match the expected basePtr value, not just that `hit >= 0`.

### 3.2 Not Recommended

- Increasing spray counts (wastes memory, increases GC pressure)
- Adding retry loops around heap spray (the PS5 browser's heap state is deterministic
  per session; if the spray fails, the heap layout is wrong for this run)
- Changing ROP gadget addresses (these are dump-verified; changing them breaks correctness)

## 4. Files Modified

| File | Lines Changed | Nature |
|------|--------------|--------|
| scripts/fakedns.py | ~40 lines | 11 fixes: DNS packet construction, Python 3 compat, isinstance, label encoding |
| scripts/probe_retry.py | +4 / -1 | File handle error guard |
| document/en/ps5/src/webkit/arw.js | -7 lines | Removed 7 duplicate P416-P422 entries in SYNC_BEACON_TAGS |
| document/en/ps5/src/chain/heap.js | +2 / -1 | Added length validation before OOB base derivation |
| document/en/ps5/src/chain/calibrate.js | +1 / -1 | Added upper bound check on requestAddr |
| tests/test_payload_host.py | -1 / +2 | Cross-platform: tempfile.gettempdir() |
| tests/test_payload_saved.py | -1 / +1 | Cross-platform: tempfile.gettempdir() |

### Exploit Chain Fixes (This Audit)

| ID | File | Severity | Description |
|----|------|----------|-------------|
| FIX-A1 | scripts/fakedns.py:263 | LOW | `type(x) != bytes` → `isinstance(x, bytes)` |
| FIX-A2 | scripts/fakedns.py:268-272 | HIGH | PTR: proper DNS label length encoding per label |
| FIX-A3 | scripts/fakedns.py:328 | MEDIUM | SOA convert(): `chr().encode()` → `bytes([])` |
| FIX-A4 | scripts/probe_retry.py:224 | LOW | File handle error guard (try/except/close) |
| FIX-A5 | webkit/arw.js:2187-2193 | LOW | Removed duplicate SYNC_BEACON_TAGS entries |
| FIX-A6 | chain/heap.js:278 | MEDIUM | Bounds check on str.length before OOB base read |
| FIX-A7 | chain/calibrate.js:63 | LOW | Upper bound check on requestAddr (≤ 64-bit max) |

## 5. Integrity Confirmation

- **0** files deleted
- **0** files moved
- **0** files renamed
- **0** files emptied or truncated
- **All 181 original files** preserved with original content (174 unchanged, 7 modified in-place)
- **All prior functionality** preserved — no behavioral changes except fixing crashes and adding guards
- **28 original tests PASS** after fixes; governance suite added in Phase 2
- **MANIFEST.sha256** generated for full verification (see MANIFEST.sha256 for current entry count)
