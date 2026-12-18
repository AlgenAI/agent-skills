from contextlib import contextmanager

from . import config


@contextmanager
def span(name, capture=False, **attrs):
    payload = {"name": name}
    if capture:
        payload.update(attrs)  # includes the full prompt
    yield
    if config.TRACING_ENABLED:
        _export(config.TRACING_ENDPOINT, payload)


def _export(endpoint, payload):
    pass  # sends payload to the observability vendor
