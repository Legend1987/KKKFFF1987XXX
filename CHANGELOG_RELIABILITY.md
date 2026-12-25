# Reliability Improvements

This change set preserves the exploit chain, firmware offsets, payload binaries,
and original application flow. It only improves infrastructure observability and
test discovery.

## Changes

- Added `log_exception()` to make recoverable infrastructure failures visible.
- Replaced silent beacon-relay failures with contextual error logging.
- Added `pytest.ini` so the repository's tests are discovered consistently.
- Recognized the actual kstuff success message emitted by the console.
- Preserved final success when cleanup reports a non-fatal errno, while
  recording a separate cleanup warning.
- Kept the existing final HEN readiness check on TCP 9048.

## Scope intentionally unchanged

- WebKit and kernel exploit code.
- Firmware offsets, ROP chains, and payload binaries.
- Payload selection and execution semantics.
