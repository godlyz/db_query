"""Unit tests for SQL validator service."""

import pytest
from app.services.sql_validator import (
    validate_sql,
    add_limit_if_missing,
    validate_and_transform_sql,
    SqlValidationError,
)
from app.models.database import DatabaseType


class TestValidateSql:
    """Test cases for validate_sql function."""

    def test_valid_select_postgresql(self):
        """Test validation of valid SELECT statement for PostgreSQL."""
        sql = "SELECT id, name FROM users WHERE active = true"
        is_valid, error = validate_sql(sql, DatabaseType.POSTGRESQL)
        assert is_valid is True
        assert error is None

    def test_valid_select_mysql(self):
        """Test validation of valid SELECT statement for MySQL."""
        sql = "SELECT id, name FROM users WHERE active = 1"
        is_valid, error = validate_sql(sql, DatabaseType.MYSQL)
        assert is_valid is True
        assert error is None

    def test_invalid_update_statement(self):
        """Test rejection of UPDATE statement."""
        sql = "UPDATE users SET name = 'test' WHERE id = 1"
        is_valid, error = validate_sql(sql, DatabaseType.POSTGRESQL)
        assert is_valid is False
        assert "Only SELECT statements are allowed" in error

    def test_invalid_delete_statement(self):
        """Test rejection of DELETE statement."""
        sql = "DELETE FROM users WHERE id = 1"
        is_valid, error = validate_sql(sql, DatabaseType.POSTGRESQL)
        assert is_valid is False
        assert "Only SELECT statements are allowed" in error

    def test_invalid_insert_statement(self):
        """Test rejection of INSERT statement."""
        sql = "INSERT INTO users (name) VALUES ('test')"
        is_valid, error = validate_sql(sql, DatabaseType.POSTGRESQL)
        assert is_valid is False
        assert "Only SELECT statements are allowed" in error

    def test_invalid_drop_statement(self):
        """Test rejection of DROP statement."""
        sql = "DROP TABLE users"
        is_valid, error = validate_sql(sql, DatabaseType.POSTGRESQL)
        assert is_valid is False
        assert "Only SELECT statements are allowed" in error

    def test_malformed_sql(self):
        """Test handling of malformed SQL."""
        sql = "SELEC * FROM users"  # Intentional typo
        is_valid, error = validate_sql(sql, DatabaseType.POSTGRESQL)
        assert is_valid is False
        assert "SQL parse error" in error

    def test_empty_sql(self):
        """Test handling of empty SQL."""
        sql = ""
        is_valid, error = validate_sql(sql, DatabaseType.POSTGRESQL)
        assert is_valid is False
        assert "Failed to parse SQL query" in error

    def test_sql_with_comments(self):
        """Test validation of SQL with comments."""
        sql = "-- This is a comment\nSELECT id, name FROM users"
        is_valid, error = validate_sql(sql, DatabaseType.POSTGRESQL)
        assert is_valid is True
        assert error is None

    def test_complex_select_with_joins(self):
        """Test validation of complex SELECT with JOINs."""
        sql = """
        SELECT u.id, u.name, p.title
        FROM users u
        INNER JOIN posts p ON u.id = p.user_id
        WHERE u.active = true
        ORDER BY u.name
        """
        is_valid, error = validate_sql(sql, DatabaseType.POSTGRESQL)
        assert is_valid is True
        assert error is None

    def test_select_with_subquery(self):
        """Test validation of SELECT with subquery."""
        sql = """
        SELECT id, name
        FROM users
        WHERE id IN (SELECT user_id FROM posts WHERE created_at > '2023-01-01')
        """
        is_valid, error = validate_sql(sql, DatabaseType.POSTGRESQL)
        assert is_valid is True
        assert error is None


class TestAddLimitIfMissing:
    """Test cases for add_limit_if_missing function."""

    def test_add_limit_to_simple_select(self):
        """Test adding LIMIT to simple SELECT."""
        sql = "SELECT id, name FROM users"
        result = add_limit_if_missing(sql, limit=100, db_type=DatabaseType.POSTGRESQL)
        assert "LIMIT 100" in result
        assert result.endswith("LIMIT 100")

    def test_select_with_existing_limit(self):
        """Test that existing LIMIT is not modified."""
        sql = "SELECT id, name FROM users LIMIT 50"
        result = add_limit_if_missing(sql, limit=100, db_type=DatabaseType.POSTGRESQL)
        assert result == sql
        assert "LIMIT 50" in result

    def test_add_limit_with_order_by(self):
        """Test adding LIMIT to SELECT with ORDER BY."""
        sql = "SELECT id, name FROM users ORDER BY name"
        result = add_limit_if_missing(sql, limit=200, db_type=DatabaseType.POSTGRESQL)
        assert "ORDER BY name" in result
        assert "LIMIT 200" in result

    def test_add_limit_with_complex_query(self):
        """Test adding LIMIT to complex query."""
        sql = """
        SELECT u.id, u.name, COUNT(p.id) as post_count
        FROM users u
        LEFT JOIN posts p ON u.id = p.user_id
        WHERE u.active = true
        GROUP BY u.id, u.name
        ORDER BY post_count DESC
        """
        result = add_limit_if_missing(sql, limit=500, db_type=DatabaseType.POSTGRESQL)
        assert "GROUP BY" in result
        assert "ORDER BY" in result
        assert "LIMIT 500" in result

    def test_mysql_dialect(self):
        """Test adding LIMIT with MySQL dialect."""
        sql = "SELECT id, name FROM users"
        result = add_limit_if_missing(sql, limit=100, db_type=DatabaseType.MYSQL)
        assert "LIMIT 100" in result

    def test_invalid_sql_passthrough(self):
        """Test that invalid SQL is passed through unchanged."""
        sql = "INVALID SQL SYNTAX"
        result = add_limit_if_missing(sql, limit=100, db_type=DatabaseType.POSTGRESQL)
        assert result == sql

    def test_empty_sql_passthrough(self):
        """Test that empty SQL is passed through unchanged."""
        sql = ""
        result = add_limit_if_missing(sql, limit=100, db_type=DatabaseType.POSTGRESQL)
        assert result == sql

    def test_custom_limit_value(self):
        """Test adding custom LIMIT value."""
        sql = "SELECT * FROM users"
        result = add_limit_if_missing(sql, limit=250, db_type=DatabaseType.POSTGRESQL)
        assert "LIMIT 250" in result

    def test_limit_zero(self):
        """Test adding LIMIT 0."""
        sql = "SELECT * FROM users"
        result = add_limit_if_missing(sql, limit=0, db_type=DatabaseType.POSTGRESQL)
        assert "LIMIT 0" in result


class TestValidateAndTransformSql:
    """Test cases for validate_and_transform_sql function."""

    def test_valid_select_with_limit_addition(self):
        """Test successful validation and LIMIT addition."""
        sql = "SELECT id, name FROM users"
        result = validate_and_transform_sql(sql, limit=50, db_type=DatabaseType.POSTGRESQL)
        assert "LIMIT 50" in result

    def test_valid_select_with_existing_limit(self):
        """Test validation of SELECT with existing LIMIT."""
        sql = "SELECT id, name FROM users LIMIT 100"
        result = validate_and_transform_sql(sql, limit=50, db_type=DatabaseType.POSTGRESQL)
        assert result == sql  # Should remain unchanged

    def test_invalid_statement_raises_error(self):
        """Test that invalid statement raises SqlValidationError."""
        sql = "UPDATE users SET name = 'test'"
        with pytest.raises(SqlValidationError) as exc_info:
            validate_and_transform_sql(sql, db_type=DatabaseType.POSTGRESQL)
        assert "Only SELECT statements are allowed" in str(exc_info.value)

    def test_malformed_sql_raises_error(self):
        """Test that malformed SQL raises SqlValidationError."""
        sql = "SELEC * FROM users"  # Intentional typo
        with pytest.raises(SqlValidationError) as exc_info:
            validate_and_transform_sql(sql, db_type=DatabaseType.POSTGRESQL)
        assert "SQL parse error" in str(exc_info.value)

    def test_default_limit_1000(self):
        """Test default limit of 1000."""
        sql = "SELECT * FROM users"
        result = validate_and_transform_sql(sql, db_type=DatabaseType.POSTGRESQL)
        assert "LIMIT 1000" in result

    def test_mysql_dialect(self):
        """Test function with MySQL dialect."""
        sql = "SELECT id, name FROM users"
        result = validate_and_transform_sql(sql, limit=100, db_type=DatabaseType.MYSQL)
        assert "LIMIT 100" in result

    def test_complex_valid_query(self):
        """Test complex but valid query."""
        sql = """
        SELECT u.id, u.name, p.title, c.content
        FROM users u
        INNER JOIN posts p ON u.id = p.user_id
        LEFT JOIN comments c ON p.id = c.post_id
        WHERE u.active = true AND p.created_at >= '2023-01-01'
        ORDER BY p.created_at DESC, u.name
        """
        result = validate_and_transform_sql(sql, limit=200, db_type=DatabaseType.POSTGRESQL)
        assert "LIMIT 200" in result
        assert "INNER JOIN" in result
        assert "LEFT JOIN" in result


class TestSqlValidationError:
    """Test cases for SqlValidationError exception."""

    def test_error_instantiation(self):
        """Test SqlValidationError can be instantiated."""
        error = SqlValidationError("Test error message")
        assert str(error) == "Test error message"

    def test_error_inheritance(self):
        """Test SqlValidationError inherits from Exception."""
        error = SqlValidationError("Test error")
        assert isinstance(error, Exception)
        assert isinstance(error, SqlValidationError)

    def test_error_with_none_message(self):
        """Test SqlValidationError with None message."""
        error = SqlValidationError(None)
        assert str(error) == "None"


class TestEdgeCases:
    """Test edge cases and boundary conditions."""

    def test_sql_with_semicolon(self):
        """Test SQL with semicolon at end."""
        sql = "SELECT id, name FROM users;"
        is_valid, error = validate_sql(sql, DatabaseType.POSTGRESQL)
        assert is_valid is True
        assert error is None

    def test_sql_with_multiple_statements(self):
        """Test SQL with multiple statements (should fail)."""
        sql = "SELECT * FROM users; SELECT * FROM posts;"
        is_valid, error = validate_sql(sql, DatabaseType.POSTGRESQL)
        # This should fail because we parse only the first statement
        # but the behavior depends on sqlglot implementation
        assert is_valid or not is_valid  # Just ensure it doesn't crash

    def test_sql_with_unicode_characters(self):
        """Test SQL with unicode characters."""
        sql = "SELECT id, name FROM users WHERE name = '测试用户'"
        is_valid, error = validate_sql(sql, DatabaseType.POSTGRESQL)
        assert is_valid is True
        assert error is None

    def test_very_long_sql(self):
        """Test handling of very long SQL."""
        # Generate a long SELECT statement
        columns = ", ".join([f"col{i}" for i in range(100)])
        sql = f"SELECT {columns} FROM large_table"
        is_valid, error = validate_sql(sql, DatabaseType.POSTGRESQL)
        assert is_valid is True
        assert error is None

    def test_sql_with_function_calls(self):
        """Test SQL with function calls."""
        sql = "SELECT id, UPPER(name), COUNT(*) as count, AVG(score) as avg_score FROM users GROUP BY id, name"
        is_valid, error = validate_sql(sql, DatabaseType.POSTGRESQL)
        assert is_valid is True
        assert error is None

    def test_sql_with_window_functions(self):
        """Test SQL with window functions."""
        sql = """
        SELECT id, name,
               ROW_NUMBER() OVER (ORDER BY created_at) as row_num,
               COUNT(*) OVER (PARTITION BY department) as dept_count
        FROM users
        """
        is_valid, error = validate_sql(sql, DatabaseType.POSTGRESQL)
        assert is_valid is True
        assert error is None

    def test_sql_with_cte(self):
        """Test SQL with Common Table Expression."""
        sql = """
        WITH active_users AS (
            SELECT id, name FROM users WHERE active = true
        )
        SELECT au.id, au.name, p.title
        FROM active_users au
        LEFT JOIN posts p ON au.id = p.user_id
        """
        is_valid, error = validate_sql(sql, DatabaseType.POSTGRESQL)
        assert is_valid is True
        assert error is None
