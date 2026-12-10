"""Minimal shim: rca4tracing/common/utils.py imports requests (HTTP requests), which are not used here."""
def _no(*a, **k): raise RuntimeError('requests is not available (Stage F shim)')
get = post = put = delete = request = _no
