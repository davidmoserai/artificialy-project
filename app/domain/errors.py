"""Errors raised when domain rules are violated."""


class DomainError(Exception):
    """Base class for all domain rule violations."""


class InvalidMapError(DomainError):
    """The tiles do not form a valid map."""


class InvalidStartError(DomainError):
    """The requested start position is not a walkable tile on the map."""
