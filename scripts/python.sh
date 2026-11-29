#!/bin/bash
# Development host helper; not installed on the handheld.
# Uses the system interpreter when available, then common Windows locations.
if command -v python3 >/dev/null 2>&1; then
    exec python3 "$@"
fi
if command -v python >/dev/null 2>&1; then
    exec python "$@"
fi
if command -v py >/dev/null 2>&1; then
    exec py -3 "$@"
fi
echo 'Python 3 is required on the build host.' >&2
exit 1
