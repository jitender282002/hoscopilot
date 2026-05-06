class DatabaseError(Exception):
    """Base class for all database-related errors."""

    pass


class DatabaseIntegrityError(DatabaseError):
    """Foreign key, unique, constraint violations."""

    pass


class DatabaseUnavailableError(DatabaseError):
    """Database cannot be reached, connection pool issues."""

    pass


class RecordNotFound(DatabaseError):
    """A requested record does not exist."""

    pass


class DuplicateRecordError(DatabaseIntegrityError):
    """A record already exists when expecting a unique insert."""

    pass
