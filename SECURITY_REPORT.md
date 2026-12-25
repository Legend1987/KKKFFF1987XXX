# Security Report — PS5-Kraken Jailbreak

**Date:** 2026-12-25
**Scope:** Infrastructure and exploit chain security analysis for PS5 firmware 14.00
**Target:** PS5 Slim, firmware 14.00 (reference comparison with 14.10)

---

## 1. Certificate Security

| Item | Status | Notes |
|------|--------|-------|
| localhost.pem self-signed | OK | Valid 2022-2032, RSA, SHA-256 signature |
| Private key bundled in PEM | ADVISORY | Expected for local dev server; key should not be shared |
| No SAN for manuals.playstation.net | ADVISORY | PS5 browser ignores SAN mismatch on user guide domain |
| Auto-generation fallback | OK | `ensure_cert()` generates new cert if missing, with error handling |

## 2. Network Infrastructure

### fakedns.py
- **Fixed:** 11 bugs causing malformed DNS packets or Python 3 crashes (see CHANGELOG_IMPROVEMENTS.md)
- **Remaining concern:** DNS forwarding to `8.8.8.8` by default exposes PS5's DNS queries to upstream resolver; `--noforward` mitigates
- **Input validation:** Domain names from DNS queries are used in regex matching and print statements — no injection risk (binary protocol, regex is pre-compiled)

### host.py
- **TLS:** Binds on 0.0.0.0:443 with self-signed cert; appropriate for local MITM setup
- **Path traversal:** `RequestHandler` extends `SimpleHTTPRequestHandler` with `directory=ROOT` — the base class handles path normalization
- **CORS:** No CORS headers added; not needed for PS5 user guide interception
- **ELF sending:** `send_to_elfldr()` connects to PS5_IP:9021 and streams raw ELF bytes; validates file existence and SHA1 before send
- **Console file name validation:** `CONSOLE_FILE_NAME_RE = re.compile(r"^[A-Za-z0-9._@+-]{1,96}$")` — strict whitelist, no path traversal

### Tester/server.py
- **Beacon relay:** Forwards beacon data to configurable RELAY_URL; data is URL-encoded but not sanitized for content — appropriate for telemetry
- **Port binding:** Uses configurable ports with fallback; no privilege escalation needed if ports >1024

## 3. Exploit Chain Security Analysis

### WebKit Exploitation (arw.js, engine.js)
- **Heap spray:** Uses FontFace/CSS font loading to trigger use-after-free in WebKit's font shaping
- **OOB read/write:** Achieved via StringImpl manipulation — rewrites string header to extend bounds
- **Stage validation:** Multiple checks before proceeding: leak chunk non-null, OOB base aligned, module base page-aligned, stage buffer verified via marker write-back test
- **No invented offsets:** All ROP gadgets and vtable offsets reference firmware-dump-verified addresses

### ROP Chain (rop.js, engine.js)
- **Gadget validation:** `requireOffsets()` checks all 17 required gadgets before chain construction
- **Clean exit:** Every ROP chain ends with `cleanTail()` returning to a stable state (pop r14 -> leave -> ret)
- **Syscall wrapping:** Uses libkernel's syscall wrapper (not raw syscall instruction) for ABI compatibility

### Native Execution (native/boot.js, native/call.js)
- **JIT page:** Uses `jitshm_create` + `jitshm_alias` for RWX pages — the standard PS5 JIT exploit path
- **Payload loading:** ELF payloads are loaded via TCP from the host, not from internet sources
- **Sandboxing:** Runs within WebKit sandbox; kernel exploit (kstuff) is a separate ELF payload

## 4. Supply Chain / Artifact Integrity

| Check | Result |
|-------|--------|
| SHA256 matches for local artifacts | 7 PASS, 0 FAIL, 12 download-only SKIP |
| Bootstrapper LZMA → decompressed SHA256 | PASS (verified via catalog LZMA fallback) |
| No unexpected binaries in archive | PASS — all ELFs are documented and checksummed |
| No obfuscated JavaScript | PASS — all JS is readable source |
| No external resource loading at runtime | PASS — only local assets; remote catalog fetch is opt-in |
| kstuff-ng-14.10 sha256 file is bare hash | NOTE — missing filename in sha256 file, cosmetic |

## 5. Firmware Isolation (14.00 vs 14.10)

| Aspect | 14.00 | 14.10 | Isolation |
|--------|-------|-------|-----------|
| Offsets file | firmware/offsets/14.00.js | firmware/offsets/14.10.js | SEPARATE FILES |
| Calibration | firmware/calibration/14.00.js | firmware/calibration/14.10.js | SEPARATE FILES |
| Profile selection | profiles.js OFFSETS_14_00 | profiles.js OFFSETS_14_00 (shared) | SHARED — 14.10 reuses 14.00 offsets |
| Probe script | payload.probe757.js | payload.probe1410.js | SEPARATE |
| Tester package | (main server) | Tester/experimental-14.10/ | SEPARATE |

**Key finding:** 14.10 shares all WebKit offsets with 14.00 (NKWebKit LOAD segments are
byte-identical per the offset file comments). The libkernel build also matches (errno offset
0xf890). This sharing is intentional and verified, not an accidental mix.

## 6. Recommendations

1. **No action needed on fakedns.py** — all critical bugs fixed in this audit
2. **Consider adding SAN to cert** — `openssl req -addext "subjectAltName=DNS:manuals.playstation.net"` in `ensure_cert()` for stricter TLS stacks
3. **Rate-limit beacon relay** — `Tester/server.py` forwards all beacons without throttling; a misbehaving PS5 could flood the relay
4. **Pin relay URL** — RELAY_URL is configurable via environment variable; validate it starts with `https://` before use
5. **Fix kstuff catalog path** — catalog.json references `kstuff-ng-14.00-notf-fpkgp2-p3-mprotect-clean.elf` but actual file is `kstuff-ng-14.00-notf-fpkgp2-p3.elf`; causes runtime FileNotFoundError
6. **`ssl._create_unverified_context()`** — Used in `tester_host.py` for relay connections; acceptable for experimental code but should use proper verification in production
