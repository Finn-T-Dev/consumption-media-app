"""Clients for external media databases: one module per service.

They translate each service's data into our own schemas, so nothing else in the app
depends on how RAWG or TMDB (or a future TV or book service) names things.
"""


class ProviderError(Exception):
    """The service is unreachable, rejected our request or sent something unexpected."""


class ProviderNotFoundError(Exception):
    """The service works, but has nothing at this ID or page."""
