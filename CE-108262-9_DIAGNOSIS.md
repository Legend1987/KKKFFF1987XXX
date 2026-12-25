# CE-108262-9 Kernel Panic — Root Cause Diagnosis

**Date:** 2026-12-25
**Error:** CE-108262-9 (System Software Error) on PS5 after jailbreak completion
**Symptom:** Kernel panic when WebKit process exits + freeze on home screen return

---

## 1. Root Cause: Unreversed Kernel Object Corruption in Cleanup

The `cleanup` phase in `payload.probe757.js` (line 1461-1491) closes fds and unmaps memory, but **does NOT reverse the kernel structure modifications** made during the `kprep` (kernel pipe preparation) phase.

### What kprep modifies (line 2543-2548):

```javascript
q.kpWr = [
  // 1. Links master socket's inp to victim's inp — creates overlap
  { addr: q.kpInpM + 0x10n, val: q.kpInpV + 0x10n },

  // 2. Overwrites master socket tclass with magic marker 0x13370000
  { addr: q.kpInpM + 0xc0n, val: (q.kpTcOld8 & 0xffffffff00000000n) | 0x13370000n },

  // 3. Increments master file ref count
  { addr: q.kpFileM, val: (q.kpCntM8 & 0xffffffff00000000n) | cntM },

  // 4. Increments victim file ref count
  { addr: q.kpFileV, val: (q.kpCntV8 & 0xffffffff00000000n) | cntV },
];
```

### What cleanup does (line 1476):

```javascript
const init = [q.gcFd, q.shmFd, q.shm2Fd, q.xferFd, q.drainFd,
              q.drain2Fd, q.sv0, q.sv1, q.zeroFd];
```

### What cleanup MISSES:

| Fd/Resource | Value (from log) | In cleanup? | Kernel state |
|-------------|-------------------|-------------|--------------|
| `kpMaster` | 8236 | **NO** | inp corrupted (linked to victim) |
| `kpVictim` | 8237 | **NO** | ref count incremented |
| `kpPipe0` | 8234 | **NO** | kdata primitive pipe |
| `kpPipe1` | 8235 | **NO** | kdata primitive pipe |
| `jxExecFd` | (JIT shm) | **NO** | JIT code mapping |
| `jxWriteFd` | (JIT alias) | **NO** | JIT write alias |
| `rtmFd` | (routing) | **NO** | routing socket |

The bulk close loop (line 1464-1470) closes fds from `q.firstDup` to `q.lastDup` (range ends at fd 8233). The kprep fds are 8234-8237 — **outside this range**.

---

## 2. Crash Sequence

When the WebKit process exits after cleanup:

1. **Kernel closes remaining open fds** (8234-8237+)
2. **Master socket teardown** (fd 8236):
   - Kernel follows `inp->inp_laddr` (offset 0x10) which now points to victim's inp
   - This creates a **double-free**: both master and victim teardown try to free the same inp structures
3. **Invalid tclass** (`0x13370000`) at `kpInpM + 0xc0`:
   - Socket cleanup code reads tclass for protocol-specific teardown
   - Invalid value causes assertion failure or unexpected code path
4. **Ref count mismatch** on file structures:
   - Incremented counts prevent proper cleanup or cause use-after-free
5. → **Kernel panic: CE-108262-9**

---

## 3. Evidence from Server Log

```
P756K  ... kpM=8236|kpV=8237|kpP=8234,8235|kpipe=0xffffee5602eccfc0
P756CL ... fds=8214|mP=1|mP2=1|mDST=1|mCMD=1|mSRC=1|mBIG=0|err=22
```

- `fds=8214`: Bulk close covered fds in dup range only
- `cleanup=8234|rangeEnd=8233`: Cleanup range ends at 8233, kp fds start at 8234
- `err=22` (EINVAL): Persistent throughout — likely from corrupted kernel state

---

## 4. Additional Notes

### `jxRetOk=0`, `jxPidOk=0`, etc. are NOT bugs
These fields are initialized to `false` (line 644-654) and **never set to `true`** anywhere in the code. They are unused diagnostic placeholders, not failure indicators. The actual JIT success is tracked by `jxOk` (= `jxImageOk && jxEntryOk`), which is `true`.

### `dlOk=0` is cosmetic
The `dlsym` verification call returned 0 output but the entry point itself succeeded (`entryOk=1`, `CODEEXEC=1`). The ELF loaded, resolved 24 symbols via NID table, and ran. `dlOk` tests an optional optimization path.

### `err=22` throughout
EINVAL (errno 22) is set by the last syscall in each round. This starts appearing from the `rootR` phase onward, likely from one of the credential manipulation syscalls. It's a side effect, not the panic trigger.

---

## 5. Fix Applied

All three levels of the fix have been implemented in `payload.probe757.js`:

### A. Read original inp linkage during kprep (line 2539)

Changed `r_tclass` read to also capture the original `kpInpM + 0x10` value:
```javascript
setRd(q.kpInpM + 0xc0n, q.kpInpM + 0x10n)  // was: setRd(q.kpInpM + 0xc0n, q.kpInpM + 0xc0n)
```
Saved as `q.kpInpOrig10` in the r_tclass handler (line 2542).

### B. `kprestore` phase added (lines 1462-1490)

New phase runs after `restore_targets`, before `cleanup`. Uses the same GPU DMA + fchown write mechanism as kprep to reverse all 4 kernel modifications:
1. Restore inp linkage: original value → `kpInpM + 0x10`
2. Restore tclass: `kpTcOld8` → `kpInpM + 0xc0` (removes 0x13370000)
3. Restore master file ref count: `kpCntM8` → `kpFileM`
4. Restore victim file ref count: `kpCntV8` → `kpFileV`

Then closes all leaked kp/jx fds (kpPipe0, kpPipe1, kpMaster, kpVictim, jxExecFd, jxWriteFd).

### C. Safety net in cleanup init list (line 1506)

Added kp/jx fds to the cleanup init close list as fallback for cases where kprestore was skipped.

### D. Telemetry

- `P756KP` beacon now reports `inpOrig=` value
- `P756KR` beacon added for kprestore phase confirmation
- `P756$` final beacon now includes `kpRestore=1|0`

---

## 6. Phase flow (after fix)

```
restore_targets → kprestore (reverse kernel writes + close kp/jx fds) → cleanup (close remaining fds + munmap)
```

If kprestore conditions are not met (kpInpOrig10 == 0 or kpMaster < 0), it falls through directly to cleanup with the leaked fds in the init list as a safety net.
