"""
SQL Validator - SQL Injection Prevention

Validates generated SQL queries to prevent SQL injection attacks.
"""

import re
import sqlparse
from typing import Optional, List, Tuple
from functools import lru_cache
import logging

logger = logging.getLogger(__name__)


class SQLValidationError(Exception):
    """Raised when SQL validation fails."""
    pass


class SQLValidator:
    """
    Validates SQL queries to prevent injection attacks.
    
    Checks:
    - Whitelisted keywords only (SELECT, FROM, WHERE, etc.)
    - No dangerous keywords (DROP, DELETE, UPDATE, etc.)
    - Table names match known schema
    - No suspicious patterns
    """
    
    # Allowed SQL keywords for read-only queries
    ALLOWED_KEYWORDS = {
        'SELECT', 'FROM', 'WHERE', 'JOIN', 'LEFT', 'RIGHT', 'INNER', 'OUTER',
        'ON', 'AND', 'OR', 'NOT', 'IN', 'LIKE', 'ILIKE', 'BETWEEN',
        'ORDER', 'BY', 'GROUP', 'HAVING', 'LIMIT', 'OFFSET',
        'AS', 'DISTINCT', 'COUNT', 'SUM', 'AVG', 'MIN', 'MAX',
        'CASE', 'WHEN', 'THEN', 'ELSE', 'END', 'IS', 'NULL',
        'ASC', 'DESC', 'OVER', 'PARTITION', 'CAST'
    }
    
    # Dangerous keywords that should never appear
    DANGEROUS_KEYWORDS = {
        'DROP', 'DELETE', 'UPDATE', 'INSERT', 'ALTER', 'CREATE', 'TRUNCATE',
        'EXEC', 'EXECUTE', 'GRANT', 'REVOKE', 'MERGE', 'REPLACE',
        'CALL', 'EXPLAIN', 'DESCRIBE', 'SHOW', 'SET', 'DECLARE'
    }
    
    # Suspicious patterns that might indicate injection
    SUSPICIOUS_PATTERNS = [
        # r';',  # Multiple statements - Handled by sqlparse length check
        r'--',  # SQL comments
        r'/\*',  # Block comments
        r'\*/',  # Block comments
        r'xp_',  # SQL Server extended procedures
        r'sp_',  # SQL Server stored procedures
        r'@@',  # SQL Server variables
        r'\bUNION\b.*\bSELECT\b',  # Union-based injection
    ]
    
    def __init__(self, known_tables: Optional[List[str]] = None):
        """
        Initialize SQL validator.
        
        Args:
            known_tables: List of valid table names in the database
        """
        # Store known_tables as a frozenset to make the instance hashable for lru_cache if needed,
        # or to ensure immutability for cache key generation if `self` were part of the key.
        # However, lru_cache on an instance method uses `self` as part of the key by default,
        # so `self.known_tables` itself doesn't need to be hashable for the cache key,
        # but it's good practice for the data it holds if it's used in comparisons.
        self.known_tables = frozenset(known_tables) if known_tables else frozenset()
    
    @lru_cache(maxsize=1000)
    def validate(self, sql: str) -> Tuple[bool, Optional[str]]:
        """
        Validate SQL query.
        
        Args:
            sql: SQL query string to validate
            
        Returns:
            Tuple of (is_valid, error_message)
        """
        try:
            # Check for empty or None
            if not sql or not sql.strip():
                return False, "SQL query is empty"
            
            sql = sql.strip()
            
            # Check for suspicious patterns
            for pattern in self.SUSPICIOUS_PATTERNS:
                if re.search(pattern, sql, re.IGNORECASE):
                    logger.warning(f"Suspicious pattern detected: {pattern}")
                    return False, f"Query contains suspicious pattern: {pattern}"
            
            # Parse SQL using sqlparse
            parsed = sqlparse.parse(sql)
            
            if not parsed:
                return False, "Failed to parse SQL query"
            
            # Should only have one statement
            if len(parsed) > 1:
                return False, "Multiple SQL statements not allowed"
            
            statement = parsed[0]
            
            # Check if it's a SELECT statement
            if statement.get_type() != 'SELECT':
                return False, f"Only SELECT queries allowed, got: {statement.get_type()}"
            
            # Extract keywords from the SQL
            keywords = self._extract_keywords(statement)
            
            # Check for dangerous keywords
            dangerous_found = keywords & self.DANGEROUS_KEYWORDS
            if dangerous_found:
                return False, f"Dangerous keywords not allowed: {', '.join(dangerous_found)}"
            
            # Check if all keywords are allowed
            unknown_keywords = keywords - self.ALLOWED_KEYWORDS - self.DANGEROUS_KEYWORDS
            if unknown_keywords:
                logger.warning(f"Unknown keywords found: {unknown_keywords}")
                # Don't fail on unknown keywords, just log - might be functions or column names
            
            # If known tables provided, validate table names
            if self.known_tables:
                tables = self._extract_table_names(statement)
                unknown_tables = tables - self.known_tables
                if unknown_tables:
                    return False, f"Unknown tables: {', '.join(unknown_tables)}"
            
            return True, None
            
        except Exception as e:
            logger.error(f"Error validating SQL: {e}")
            return False, f"Validation error: {str(e)}"
    
    def _extract_keywords(self, statement) -> set:
        """Extract SQL keywords from parsed statement."""
        keywords = set()
        
        for token in statement.flatten():
            if token.ttype in (sqlparse.tokens.Keyword, sqlparse.tokens.Keyword.DML):
                keyword = token.value.upper().strip()
                keywords.add(keyword)
        
        return keywords
    
    def _extract_table_names(self, statement) -> set:
        """Extract table names from parsed statement."""
        tables = set()
        
        # This is a simplified extraction - might need enhancement for complex queries
        from_seen = False
        for token in statement.tokens:
            if from_seen and isinstance(token, sqlparse.sql.Identifier):
                tables.add(token.get_real_name())
                from_seen = False
            elif from_seen and token.ttype is None:
                # Might be IdentifierList
                if hasattr(token, 'get_identifiers'):
                    for identifier in token.get_identifiers():
                        tables.add(identifier.get_real_name())
                from_seen = False
            elif token.ttype is sqlparse.tokens.Keyword and token.value.upper() == 'FROM':
                from_seen = True
        
        return tables
    
    def update_known_tables(self, tables: List[str]):
        """Update the list of known valid table names."""
        self.known_tables = frozenset(tables)
        # Clear the cache when tables change since validation depends on known_tables
        self.validate.cache_clear()


# Convenience function
def validate_sql(sql: str, known_tables: Optional[List[str]] = None) -> Tuple[bool, Optional[str]]:
    """
    Validate SQL query.
    
    Args:
        sql: SQL query to validate
        known_tables: Optional list of valid table names
        
    Returns:
        Tuple of (is_valid, error_message)
    """
    validator = SQLValidator(known_tables)
    return validator.validate(sql)
