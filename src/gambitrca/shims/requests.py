"""Shim mínimo: rca4tracing/common/utils.py importa requests (pedidos HTTP) que não são usados aqui."""
def _no(*a, **k): raise RuntimeError('requests não está disponível (shim da Etapa F)')
get = post = put = delete = request = _no
