"""Shim mínimo: rca4tracing/common/logger.py importa yaml mas não o usa nos caminhos usados aqui.
Evita instalar o pacote PyYAML. Qualquer uso real falha de forma explícita."""
def _no(*a, **k): raise RuntimeError('yaml não está disponível (shim da Etapa F)')
safe_load = load = dump = _no
class FullLoader: pass
