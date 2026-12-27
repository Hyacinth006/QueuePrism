"""Offline evaluation of shared review queues."""
def __getattr__(name):
    if name in ('audit','evaluate','paired_ci'):
        from . import core
        return getattr(core,name)
    if name == 'scan':
        from .budget_scan import scan
        return scan
    if name == 'load':
        from .inputs import load
        return load
    if name in ('decompose', 'report'):
        from . import queue_report
        return getattr(queue_report, name)
    raise AttributeError(name)
