# Changelog — PS5-Kraken Engineering Improvements

**Date:** 2026-12-25
**Scope:** Defensive fixes to infrastructure scripts and test cross-platform compatibility.
**Policy:** 0 files deleted, 0 files moved, 0 files renamed, 0 files emptied.

---

## scripts/fakedns.py — 9 fixes

### FIX-1: CNAME length encoding (line 254/257)
- **Before:** `chr(len(label)).encode()` for label encoding, `chr(len(self.data)).encode()` with fragile single-byte padding for length
- **After:** `bytes([len(label)])` for labels, `struct.pack(">H", len(self.data))` for RDLENGTH
- **Severity:** MEDIUM — CNAME responses with labels >127 chars would produce corrupt packets

### FIX-2: PTR length field type confusion (line 275-278)
- **Before:** `self.length = chr(len(ptr_entry) + 2)` creates a string; `if self.length < "0xff"` does lexicographic comparison (always true for single char), then mixes bytes/string concatenation
- **After:** `self.length = struct.pack(">H", len(self.data))`
- **Severity:** CRITICAL — PTR responses were malformed on Python 3: string/bytes concatenation raises TypeError at runtime in `make_packet()`

### FIX-3: TXT record length and data structure (line 282-290)
- **Before:** `self.data = txt_record.encode()` without TXT length prefix byte; length field constructed with fragile `chr().encode()` padding and manual TXT-length byte append
- **After:** `self.data = bytes([len(txt_bytes)]) + txt_bytes` with proper TXT character-string length prefix; `self.length = struct.pack(">H", len(self.data))`
- **Severity:** HIGH — TXT responses violated RFC 1035 §3.3.14 (missing character-string length byte); receivers would misparse the record

### FIX-4: MX length field and get_domain() Python 3 crash (line 297-312)
- **Before:** `self.length = chr(len(txt_record) + 4)` with string comparison; `get_domain()` uses `st.decode("hex")` and `"".join()` on mixed str/bytes — both crash on Python 3
- **After:** `self.length = struct.pack(">H", len(self.data))`; `get_domain()` returns `b""` with `bytes([len(x)]) + x.encode()`
- **Severity:** CRITICAL — MX handler crashes with `AttributeError: 'str' object has no attribute 'decode'` on any MX query match in Python 3

### FIX-5: SOA packs refresh instead of expire (line 359)
- **Before:** `struct.pack('>I', self.refresh)` appears twice — the fourth field should be `self.expire`
- **After:** `struct.pack('>I', self.expire)`
- **Severity:** HIGH — SOA records return the refresh interval in the expire field, so DNS resolvers compute incorrect zone expiry

### FIX-6: SOA length field type confusion (line 363-367)
- **Before:** `self.length = chr(len(self.data))` then `if self.length < "0xff"` (string comparison) with mixed bytes/string concat
- **After:** `self.length = struct.pack(">H", len(self.data))`
- **Severity:** CRITICAL — same TypeError crash pattern as PTR

### FIX-7: Undefined server_thread reference (line 715)
- **Before:** `server_thread.join()` after `server.serve_forever()` — `server_thread` is never defined
- **After:** Line removed (unreachable after `serve_forever()` anyway, but would crash on KeyboardInterrupt cleanup)
- **Severity:** LOW — unreachable code, but would cause NameError if serve_forever were interrupted differently

### FIX-10: PTR record hardcoded DNS label lengths (lines 268-271)
- **Before:** `ptr_entry = b"\x07".join(ptr_split)` and `self.data = b"\x09" + ptr_entry + b"\x00"` — hardcoded `\x07` and `\x09` assume all labels are 7/9 bytes
- **After:** Proper DNS label encoding with `bytes([len(label)])` prefix per label, plus null terminator
- **Severity:** HIGH — PTR responses for domains with label lengths ≠7/9 produce malformed DNS packets

### FIX-11: SOA convert() uses chr() instead of bytes() (line 328)
- **Before:** `chr(len(domain)).encode()` — UTF-8 character byte representation ≠ integer for lengths ≥128
- **After:** `bytes([len(domain)])` — exact byte value
- **Severity:** MEDIUM — SOA MNAME/RNAME with labels ≥128 bytes produce corrupt label length prefixes

---

## scripts/probe_retry.py — 1 fix

### FIX-12: File handle resource leak (line 224)
- **Before:** `f = HOST_LOG.open('rb')` with no error guard — file descriptor leaks on exception
- **After:** try/except block with `f.close()` on error
- **Severity:** LOW — resource leak only on exception during initial log read

---

## tests/test_payload_host.py — 1 fix

### FIX-8: Hardcoded /tmp path (line 123)
- **Before:** `open(os.path.join("/tmp", "opencode-payload-host-test.log"), "w+")`
- **After:** `open(os.path.join(tempfile.gettempdir(), "opencode-payload-host-test.log"), "w+")`
- **Severity:** HIGH — all 7 tests in this file fail on Windows with FileNotFoundError

---

## tests/test_payload_saved.py — 1 fix

### FIX-9: Hardcoded /tmp path (line 252)
- **Before:** `open("/tmp/opencode-payload-saved-test.log", "w+")`
- **After:** `open(os.path.join(tempfile.gettempdir(), "opencode-payload-saved-test.log"), "w+")`
- **Severity:** HIGH — all 7 tests in this file fail on Windows with FileNotFoundError

---

## document/en/ps5/src/webkit/arw.js — 1 fix

### FIX-13: Duplicate SYNC_BEACON_TAGS entries (lines 2187-2193)
- **Before:** P416-P422 entries appeared twice in SYNC_BEACON_TAGS object (lines 2181-2186 and 2187-2193)
- **After:** Removed duplicate block (7 lines deleted)
- **Severity:** LOW — duplicate object keys in JavaScript: later value silently overwrites earlier; no functional impact but indicates copy-paste error

---

## document/en/ps5/src/chain/heap.js — 1 fix

### FIX-14: Missing bounds check in stageOob() (line 278)
- **Before:** `if (ptr === 0n && str.length >= 16) fail(...)` — if str.length < 16, reads from undefined charCodeAt positions silently returning NaN → 0n, treated as "no base" rather than failing
- **After:** Separate checks: `if (str.length < 16) fail('Leak string too short...')` then `if (ptr === 0n) fail('Unable to derive OOB base')`
- **Severity:** MEDIUM — prevents silent failure when leaked string is shorter than expected

---

## document/en/ps5/src/chain/calibrate.js — 1 fix

### FIX-15: Missing upper bound on requestAddr (line 63)
- **Before:** Only checked `requestAddr === 0n` for invalid address
- **After:** Added `requestAddr > 0xFFFFFFFFFFFFFFFFn` check to catch wrapped BigInt addresses
- **Severity:** LOW — defensive guard against BigInt arithmetic overflow in address computation

---

## Summary

| Severity | Count |
|----------|-------|
| CRITICAL | 3 (PTR, MX, SOA length fields) |
| HIGH | 5 (TXT structure, SOA expire, PTR label encoding, test paths ×2) |
| MEDIUM | 3 (CNAME encoding, SOA convert, heap.js bounds check) |
| LOW | 4 (unreachable code, file handle leak, arw.js duplicates, calibrate.js range check) |
| **Total** | **15 fixes across 7 files** |

### Impact on Exploit Chain Reliability
The fakedns.py fixes ensure the DNS MITM server produces valid DNS responses for all
record types. Before these fixes, any PTR, MX, or SOA query matching a rule would crash
the DNS server on Python 3, potentially disrupting the PS5's DNS resolution during the
exploit setup phase. TXT responses were structurally invalid. These are infrastructure
failures that prevent the exploit from even reaching the WebKit stage.

The exploit chain fixes (heap.js, calibrate.js, arw.js) add defensive guards that
improve diagnostic clarity when the exploit fails — instead of silent failures or
misleading error messages, the chain now fails fast with descriptive errors at the
exact point of failure.
