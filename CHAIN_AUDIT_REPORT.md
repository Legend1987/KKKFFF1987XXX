# PS5-Kraken Exploit Chain — Full Path Audit Report

**Date:** 2026-12-25
**Scope:** End-to-end review from host.py variable injection → index.html script loading → main.js exploit execution → engine.js orchestration → payload.probe757.js kernel exploit → beacon reception → auto-HEN

---

## 1. Chain Overview

```
host.py (serve_inkjet_index)
  ↓ injects: AUTO_JAILBREAK, KRAKEN_ENGINE, HEN_AUTO_LOAD, POC_SCRIPT
index.html
  ↓ sets defaults if not injected, loads src/main.js
main.js (main → krakenGalberikMain)
  ↓ loads chain scripts: core.js, telemetry.js, rop.js, profiles.js, heap.js,
  ↓   fake.js, calibrate.js, engine.js, then fetches POC source
engine.js (krakenGalberikMain → autoCalibrate → runDirectActions)
  ↓ WebKit exploit: font UAF → OOB read → marker scan → Kraken adapter
  ↓ calls poc_prepare(), poc_run() × 193 rounds, poc_done() per round
payload.probe757.js (kernel exploit)
  ↓ GPU DMA → page table walk → credential forge → JIT/ELF loading
  ↓ sends P756$ beacon with verifyOk=1, rootFinal=1
host.py (beacon handler)
  ↓ URL-decodes tag, checks P756$ + verifyOk + rootFinal
  ↓ triggers start_auto_hen()
main.js (inkjetStartJailbreak → inkjetLoadHen)
  ↓ checks PS5_PROBE_SUCCESS === true
  ↓ if HEN_AUTO_LOAD === true → auto-loads HEN via socksrv port 9021
```

---

## 2. Variable Flow Tracing

### 2.1 `window.AUTO_JAILBREAK`
| Location | Action | Correct |
|----------|--------|---------|
| host.py:1356 | Injects `window.AUTO_JAILBREAK = true` when config enabled | ✓ |
| index.html:549-553 | Reads URL param `auto=1` only if `typeof === 'undefined'` | ✓ |
| main.js:2563 | `if (window.AUTO_JAILBREAK === true)` → auto-starts | ✓ |

### 2.2 `window.KRAKEN_ENGINE`
| Location | Action | Correct |
|----------|--------|---------|
| host.py:1358 | Injects `'galberik'` when EXPERIMENTAL_MODE | ✓ |
| main.js:79 | Reads for engine selection, default `'galberik'` | ✓ |

### 2.3 `window.HEN_AUTO_LOAD`
| Location | Action | Correct |
|----------|--------|---------|
| host.py:1360 | Injects `true` when EXPERIMENTAL_MODE | ✓ |
| index.html:554-555 | URL param `auto_hen=1` only if `typeof === 'undefined'` | ✓ |
| main.js:2528 | Strict check `=== true` for Inkjet auto-HEN | ✓ |
| probe757:1723 | Permissive check `!== false` for non-Inkjet direct load | ✓ |

### 2.4 `window.POC_SCRIPT`
| Location | Action | Correct |
|----------|--------|---------|
| host.py:1362 | Injects probe filename when ACTIVE_PROBE set | ✓ |
| index.html:541 | Defaults to `'payload.probe757.js'` if not string | ✓ |
| main.js:149-151 | Auto-selects `payload.probe1410.js` for FW 14.10 | ✓ |

### 2.5 `globalThis.PS5_PROBE_SUCCESS`
| Location | Action | Correct |
|----------|--------|---------|
| probe757:1709 | Set by `p756EmitFinal()` → `okAll` = ready ∧ verify ∧ root ∧ jx | ✓ |
| engine.js:820 | Read as `globalThis.PS5_PROBE_SUCCESS === true` | ✓ |
| main.js:2520 | Read as `result.ok && globalThis.PS5_PROBE_SUCCESS === true` | ✓ |

### 2.6 `P756$` Beacon Tag
| Location | Action | Correct |
|----------|--------|---------|
| probe757:1707 | `p756Sync('P756$', data)` sends final beacon | ✓ |
| telemetry.js:20 | `encodeURIComponent('P756$')` → URL `P756%24` | ✓ |
| host.py:1982 | `urllib.parse.unquote()` decodes back to `P756$` | ✓ (FIXED) |
| host.py:2003 | `tag in ("P756$", "P1410$")` matches | ✓ |

---

## 3. Bugs Found

### 3.1 FIXED: Beacon URL-Decode Bug (Critical)

**Files:** `host.py:1982`, `Tester/server.py:415`

**Problem:** The PS5 browser sends beacon tags via `encodeURIComponent()` (telemetry.js:20), encoding `P756$` as `P756%24` in the URL path. The server was reading the tag without URL-decoding:
```python
# BEFORE (broken):
tag = parsed.path[len("/beacon/"):]          # got "P756%24"
```

The auto-HEN check at line 2003 compared against literal `"P756$"` and never matched.

**Fix applied:**
```python
# AFTER (fixed):
tag = urllib.parse.unquote(parsed.path[len("/beacon/"):])  # gets "P756$"
```

Same fix applied to Tester/server.py with `unquote()` import added.

**Impact:** This was the reason auto-HEN never triggered after a successful jailbreak. The exploit would succeed (PS5_PROBE_SUCCESS=true), the UI would show success, but the server never saw the matching beacon to push HEN automatically.

### 3.2 No Other Chain-Breaking Bugs Found

After tracing every variable and logical condition across all files in the chain, no additional bugs were found that would break the exploit flow.

---

## 4. Code Quality Notes (Non-Blocking)

### 4.1 `inkjetReport()` Fallback Path — No URL Encoding
**File:** `main.js:2112`
```js
xhr.open('POST', `/beacon/${tag}`, false);  // tag NOT encoded
```
When `send_beacon_sync` is unavailable, `inkjetReport()` sends the tag raw. Currently safe because `inkjetReport()` is only called with simple tags (HEN_PULL, PROBE_FAIL, GUIDE_CLOSED, etc.) that don't need encoding. The critical `P756$` tag is only sent through `p756Sync()` → `send_beacon_sync()` → `__krakenBeaconSync()` which always encodes.

### 4.2 `poc_finish` Not Defined in probe757
engine.js (line 819) calls `poc_finish()` after the probe loop, but payload.probe757.js doesn't define it. This is safely handled — engine.js guards the call with `typeof poc_finish === 'function'`. The final emission happens inside `poc_done()` via `p756EmitFinal()`.

### 4.3 Empty Stub Function
**File:** `payload.probe757.js:692`
```js
function p756SyncCalls(t, calls, q) { }  // unused stub
```

### 4.4 Redundant State Initialization
**File:** `payload.probe757.js:613`
`q.twentyTwo = false` is set three times in the same initialization block.

---

## 5. Exploit Chain Phases (Reference)

### Phase 1: Setup (Rounds 0-1)
- Smart-close detection (appcache fds)
- Open GPU device, shared memory, socket pair, /dev/zero, routing socket
- KASLR slide via routing table leak
- mmap pages, GPU DMA submit, first dup batch

### Phase 2: Heap Spray (Rounds 2-15)
- Dup batches to fill fd table (576 pages × 16KiB donors)
- COW + GPU write protection for page donations
- Donor free (shm truncate) → fd table cap growth across retired pages
- GPU DMA read-back to scan for exploitable state

### Phase 3: Exploitation (Rounds 16+)
- Tail page candidate selection, fd-table target probing
- Kernel credential read via ioctl on overlapping fd entries
- Root escalation: credential forge (uid=0, gid=0, capabilities)
- Page table walk for DMAP alias
- Kernel page write verification
- JIT credential patching
- Kernel pipe exploit for arbitrary kernel read/write
- ELF loader: loads probe757_payload.elf into RWX memory
- Native code execution

### Phase 4: Cleanup & Report
- Restore modified kernel page table entries
- Close fd duplicates
- Unmap GPU/DMA memory regions
- Send `P756$` final beacon with full status
- Set `globalThis.PS5_PROBE_SUCCESS`

---

## 6. Conclusion

The exploit chain is structurally sound. The only bug affecting execution success was the beacon URL-decode issue in host.py and Tester/server.py, which has been fixed. All variables flow correctly from server injection through JavaScript execution to beacon reception and auto-HEN trigger.
