"""Collectors that bring new data points in. Each returns points and never sends anything."""


class NotWired(RuntimeError):
    """A source is switched on in config.json but its credential is not in the environment."""


class ReadFailed(RuntimeError):
    """A source is wired but the read did not succeed. Unknown, never zero."""
