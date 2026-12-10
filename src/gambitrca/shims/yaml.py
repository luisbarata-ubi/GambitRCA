"""Minimal shim: rca4tracing/common/logger.py imports yaml but does not use it on the code paths used here.
Avoids installing PyYAML. Any real use fails explicitly."""
def _no(*a, **k): raise RuntimeError('yaml is not available (Stage F shim)')
safe_load = load = dump = _no
class FullLoader: pass
