"""Integration tests for query execution API."""

import pytest
from fastapi.testclient import TestClient
from unittest.mock import patch, MagicMock
from sqlmodel import Session
from app.main import app
from app.database import get_session
from app.models.schemas import QueryInput, NaturalLanguageInput
from app.services.sql_validator import SqlValidationError


client = TestClient(app)


@pytest.fixture
def test_db_session():
    """Create a test database session."""
    from app.database import create_db_and_tables

    engine = create_db_and_tables()

    with Session(engine) as session:
        yield session

    # Cleanup is handled by session context


@pytest.fixture
def override_get_session(test_db_session):
    """Override the database session dependency."""
    def _get_session():
        return test_db_session
    return _get_session


@pytest.fixture
def test_client(override_get_session):
    """Create a test client with overridden database session."""
    app.dependency_overrides[get_session] = override_get_session
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture
def sample_database():
    """Sample database connection data."""
    return {
        "name": "test_db",
        "connectionString": "postgresql://user:pass@localhost:5432/testdb",
        "databaseType": "postgresql"
    }


@pytest.fixture
def setup_test_database(test_client, sample_database):
    """Create a test database for query testing."""
    response = test_client.put("/api/v1/dbs/test_db", json=sample_database)
    assert response.status_code == 200
    return response.json()


class TestQueryExecutionAPI:
    """Test cases for query execution API endpoints."""

    def test_execute_valid_select_query(self, test_client, setup_test_database):
        """Test executing a valid SELECT query."""
        query_data = {
            "query": "SELECT id, name FROM users LIMIT 10",
            "source": "manual"
        }

        # Mock the query execution since we don't have a real database
        with patch('app.services.query_wrapper.execute_query_with_service') as mock_execute:
            mock_execute.return_value = {
                "columns": ["id", "name"],
                "rows": [
                    {"id": 1, "name": "User 1"},
                    {"id": 2, "name": "User 2"}
                ],
                "rowCount": 2,
                "executionTime": 0.123
            }

            response = test_client.post("/api/v1/dbs/test_db/query", json=query_data)
            assert response.status_code == 200

            data = response.json()
            assert "columns" in data
            assert "rows" in data
            assert "rowCount" in data
            assert "executionTime" in data
            assert data["rowCount"] == 2

    def test_execute_query_with_sql_injection_protection(self, test_client, setup_test_database):
        """Test SQL injection protection."""
        # This should be blocked by SQL validation
        malicious_query = "SELECT * FROM users; DROP TABLE users; --"
        query_data = {
            "query": malicious_query,
            "source": "manual"
        }

        response = test_client.post("/api/v1/dbs/test_db/query", json=query_data)
        assert response.status_code == 400

        data = response.json()
        assert "detail" in data
        assert "validation" in data["detail"].lower() or "sql" in data["detail"].lower()

    def test_execute_non_select_query(self, test_client, setup_test_database):
        """Test that non-SELECT queries are rejected."""
        update_query = "UPDATE users SET name = 'test' WHERE id = 1"
        query_data = {
            "query": update_query,
            "source": "manual"
        }

        response = test_client.post("/api/v1/dbs/test_db/query", json=query_data)
        assert response.status_code == 400

        data = response.json()
        assert "Only SELECT statements are allowed" in str(data)

    def test_execute_query_with_limit_injection(self, test_client, setup_test_database):
        """Test automatic LIMIT injection."""
        query_without_limit = "SELECT * FROM users"
        query_data = {
            "query": query_without_limit,
            "source": "manual"
        }

        with patch('app.services.query_wrapper.execute_query_with_service') as mock_execute:
            # The query should be modified to include LIMIT
            def execute_with_limit_check(db_name, query, source):
                assert "LIMIT" in query.upper()
                assert "1000" in query  # Default limit
                return {
                    "columns": ["id", "name"],
                    "rows": [{"id": 1, "name": "Test"}],
                    "rowCount": 1,
                    "executionTime": 0.1
                }

            mock_execute.side_effect = execute_with_limit_check

            response = test_client.post("/api/v1/dbs/test_db/query", json=query_data)
            assert response.status_code == 200

    def test_execute_query_existing_limit_preserved(self, test_client, setup_test_database):
        """Test that existing LIMIT is preserved."""
        query_with_limit = "SELECT * FROM users LIMIT 50"
        query_data = {
            "query": query_with_limit,
            "source": "manual"
        }

        with patch('app.services.query_wrapper.execute_query_with_service') as mock_execute:
            def execute_with_preserved_limit(db_name, query, source):
                assert "LIMIT 50" in query.upper()
                assert query.upper().count("LIMIT") == 1  # Only one LIMIT
                return {
                    "columns": ["id", "name"],
                    "rows": [{"id": 1, "name": "Test"}],
                    "rowCount": 1,
                    "executionTime": 0.1
                }

            mock_execute.side_effect = execute_with_preserved_limit

            response = test_client.post("/api/v1/dbs/test_db/query", json=query_data)
            assert response.status_code == 200

    def test_execute_query_database_not_found(self, test_client):
        """Test executing query against non-existent database."""
        query_data = {
            "query": "SELECT * FROM users",
            "source": "manual"
        }

        response = test_client.post("/api/v1/dbs/nonexistent/query", json=query_data)
        assert response.status_code == 404

    def test_execute_query_invalid_json(self, test_client, setup_test_database):
        """Test executing query with invalid JSON."""
        response = test_client.post(
            "/api/v1/dbs/test_db/query",
            data="invalid json",
            headers={"Content-Type": "application/json"}
        )
        assert response.status_code == 422

    def test_execute_query_missing_fields(self, test_client, setup_test_database):
        """Test executing query with missing required fields."""
        # Missing query field
        incomplete_data = {
            "source": "manual"
        }

        response = test_client.post("/api/v1/dbs/test_db/query", json=incomplete_data)
        assert response.status_code == 422

        # Missing source field
        incomplete_data = {
            "query": "SELECT * FROM users"
        }

        response = test_client.post("/api/v1/dbs/test_db/query", json=incomplete_data)
        assert response.status_code == 422


class TestNaturalLanguageToSQL:
    """Test cases for natural language to SQL conversion."""

    def test_natural_language_query_success(self, test_client, setup_test_database):
        """Test successful natural language to SQL conversion."""
        nl_data = {
            "query": "显示所有用户的名字和邮箱",
            "source": "natural"
        }

        with patch('app.services.nl2sql.nl2sql_service') as mock_nl2sql:
            mock_nl2sql.return_value = "SELECT name, email FROM users"

            with patch('app.services.query_wrapper.execute_query_with_service') as mock_execute:
                mock_execute.return_value = {
                    "columns": ["name", "email"],
                    "rows": [
                        {"name": "User 1", "email": "user1@example.com"},
                        {"name": "User 2", "email": "user2@example.com"}
                    ],
                    "rowCount": 2,
                    "executionTime": 0.456
                }

                response = test_client.post("/api/v1/dbs/test_db/query/natural", json=nl_data)
                assert response.status_code == 200

                data = response.json()
                assert "columns" in data
                assert "rows" in data
                assert "generatedSql" in data
                assert data["generatedSql"] == "SELECT name, email FROM users"

    def test_natural_language_query_with_context(self, test_client, setup_test_database):
        """Test natural language query with database context."""
        nl_data = {
            "query": "查找订单数量最多的用户",
            "source": "natural"
        }

        with patch('app.services.nl2sql.nl2sql_service') as mock_nl2sql:
            # Mock the service to include database metadata in context
            mock_nl2sql.return_value = (
                "SELECT u.name, COUNT(o.id) as order_count "
                "FROM users u LEFT JOIN orders o ON u.id = o.user_id "
                "GROUP BY u.id, u.name ORDER BY order_count DESC LIMIT 10"
            )

            with patch('app.services.query_wrapper.execute_query_with_service') as mock_execute:
                mock_execute.return_value = {
                    "columns": ["name", "order_count"],
                    "rows": [{"name": "User 1", "order_count": 15}],
                    "rowCount": 1,
                    "executionTime": 0.234
                }

                response = test_client.post("/api/v1/dbs/test_db/query/natural", json=nl_data)
                assert response.status_code == 200

                data = response.json()
                assert "JOIN" in data["generatedSql"]
                assert "GROUP BY" in data["generatedSql"]

    def test_natural_language_query_english(self, test_client, setup_test_database):
        """Test natural language query in English."""
        nl_data = {
            "query": "Find all users created in the last 30 days",
            "source": "natural"
        }

        with patch('app.services.nl2sql.nl2sql_service') as mock_nl2sql:
            mock_nl2sql.return_value = (
                "SELECT * FROM users "
                "WHERE created_at >= CURRENT_DATE - INTERVAL '30 days'"
            )

            with patch('app.services.query_wrapper.execute_query_with_service') as mock_execute:
                mock_execute.return_value = {
                    "columns": ["id", "name", "created_at"],
                    "rows": [],
                    "rowCount": 0,
                    "executionTime": 0.123
                }

                response = test_client.post("/api/v1/dbs/test_db/query/natural", json=nl_data)
                assert response.status_code == 200

                data = response.json()
                assert "created_at" in data["generatedSql"]
                assert "INTERVAL" in data["generatedSql"]

    def test_natural_language_query_api_failure(self, test_client, setup_test_database):
        """Test handling of OpenAI API failure."""
        nl_data = {
            "query": "显示所有用户",
            "source": "natural"
        }

        with patch('app.services.nl2sql.nl2sql_service') as mock_nl2sql:
            mock_nl2sql.side_effect = Exception("OpenAI API error")

            response = test_client.post("/api/v1/dbs/test_db/query/natural", json=nl_data)
            assert response.status_code == 500

            data = response.json()
            assert "detail" in data
            assert "api" in data["detail"].lower() or "error" in data["detail"].lower()

    def test_natural_language_query_invalid_sql(self, test_client, setup_test_database):
        """Test handling of invalid SQL generated from natural language."""
        nl_data = {
            "query": "删除所有用户数据",  # Should generate DELETE (invalid)
            "source": "natural"
        }

        with patch('app.services.nl2sql.nl2sql_service') as mock_nl2sql:
            mock_nl2sql.return_value = "DELETE FROM users"  # Invalid (not SELECT)

            response = test_client.post("/api/v1/dbs/test_db/query/natural", json=nl_data)
            assert response.status_code == 400

            data = response.json()
            assert "Only SELECT statements are allowed" in str(data)


class TestQueryHistory:
    """Test cases for query history management."""

    def test_get_query_history_empty(self, test_client, setup_test_database):
        """Test getting query history when empty."""
        with patch('app.services.query.get_query_history') as mock_history:
            mock_history.return_value = []

            response = test_client.get("/api/v1/dbs/test_db/history")
            assert response.status_code == 200

            data = response.json()
            assert isinstance(data, list)
            assert len(data) == 0

    def test_get_query_history_with_data(self, test_client, setup_test_database):
        """Test getting query history with existing data."""
        with patch('app.services.query.get_query_history') as mock_history:
            mock_history.return_value = [
                {
                    "id": 1,
                    "query": "SELECT * FROM users LIMIT 10",
                    "source": "manual",
                    "executionTime": 0.123,
                    "rowCount": 10,
                    "timestamp": "2023-01-01T12:00:00Z"
                },
                {
                    "id": 2,
                    "query": "SELECT name, email FROM users",
                    "source": "natural",
                    "executionTime": 0.456,
                    "rowCount": 25,
                    "timestamp": "2023-01-01T12:05:00Z"
                }
            ]

            response = test_client.get("/api/v1/dbs/test_db/history")
            assert response.status_code == 200

            data = response.json()
            assert isinstance(data, list)
            assert len(data) == 2

            # Check camelCase formatting
            first_item = data[0]
            assert "executionTime" in first_item
            assert "rowCount" in first_item
            assert "timestamp" in first_item
            assert "execution_time" not in first_item
            assert "row_count" not in first_item

    def test_get_query_history_database_not_found(self, test_client):
        """Test getting query history for non-existent database."""
        response = test_client.get("/api/v1/dbs/nonexistent/history")
        assert response.status_code == 404


class TestQueryAPIErrorHandling:
    """Test cases for query API error handling."""

    def test_malformed_sql_handling(self, test_client, setup_test_database):
        """Test handling of malformed SQL."""
        malformed_query = "SELEC * FORM users"  # Intentionally malformed
        query_data = {
            "query": malformed_query,
            "source": "manual"
        }

        response = test_client.post("/api/v1/dbs/test_db/query", json=query_data)
        assert response.status_code == 400

        data = response.json()
        assert "detail" in data
        assert "parse" in str(data).lower() or "sql" in str(data).lower()

    def test_database_connection_error(self, test_client, setup_test_database):
        """Test handling of database connection errors."""
        query_data = {
            "query": "SELECT * FROM users",
            "source": "manual"
        }

        with patch('app.services.query_wrapper.execute_query_with_service') as mock_execute:
            mock_execute.side_effect = Exception("Connection failed")

            response = test_client.post("/api/v1/dbs/test_db/query", json=query_data)
            assert response.status_code == 500

            data = response.json()
            assert "detail" in data

    def test_query_timeout_handling(self, test_client, setup_test_database):
        """Test handling of query timeout."""
        query_data = {
            "query": "SELECT * FROM very_large_table",  # Assume this times out
            "source": "manual"
        }

        with patch('app.services.query_wrapper.execute_query_with_service') as mock_execute:
            mock_execute.side_effect = TimeoutError("Query timeout")

            response = test_client.post("/api/v1/dbs/test_db/query", json=query_data)
            assert response.status_code == 408  # Request Timeout

    def test_empty_query_handling(self, test_client, setup_test_database):
        """Test handling of empty query."""
        query_data = {
            "query": "",
            "source": "manual"
        }

        response = test_client.post("/api/v1/dbs/test_db/query", json=query_data)
        assert response.status_code == 400

        data = response.json()
        assert "detail" in data

    def test_extremely_large_query(self, test_client, setup_test_database):
        """Test handling of extremely large query."""
        large_query = "SELECT " + ", ".join([f"col{i}" for i in range(1000)]) + " FROM large_table"
        query_data = {
            "query": large_query,
            "source": "manual"
        }

        # This should pass validation but may hit size limits
        with patch('app.services.query_wrapper.execute_query_with_service') as mock_execute:
            mock_execute.return_value = {
                "columns": ["col1", "col2"],
                "rows": [],
                "rowCount": 0,
                "executionTime": 0.001
            }

            response = test_client.post("/api/v1/dbs/test_db/query", json=query_data)
            # Either succeeds or fails due to size limits
            assert response.status_code in [200, 413, 422]


class TestQueryAPIResponseFormat:
    """Test cases for query API response format consistency."""

    def test_camel_case_in_query_response(self, test_client, setup_test_database):
        """Test that query responses use camelCase format."""
        query_data = {
            "query": "SELECT id, name FROM users",
            "source": "manual"
        }

        with patch('app.services.query_wrapper.execute_query_with_service') as mock_execute:
            mock_execute.return_value = {
                "columns": ["id", "name"],
                "rows": [{"id": 1, "name": "Test"}],
                "rowCount": 1,
                "executionTime": 0.123
            }

            response = test_client.post("/api/v1/dbs/test_db/query", json=query_data)
            assert response.status_code == 200

            data = response.json()
            assert "executionTime" in data
            assert "rowCount" in data
            assert "execution_time" not in data
            assert "row_count" not in data

    def test_camel_case_in_nl_response(self, test_client, setup_test_database):
        """Test that natural language responses use camelCase format."""
        nl_data = {
            "query": "Show users",
            "source": "natural"
        }

        with patch('app.services.nl2sql.nl2sql_service') as mock_nl2sql:
            mock_nl2sql.return_value = "SELECT * FROM users"

            with patch('app.services.query_wrapper.execute_query_with_service') as mock_execute:
                mock_execute.return_value = {
                    "columns": ["id", "name"],
                    "rows": [{"id": 1, "name": "Test"}],
                    "rowCount": 1,
                    "executionTime": 0.456
                }

                response = test_client.post("/api/v1/dbs/test_db/query/natural", json=nl_data)
                assert response.status_code == 200

                data = response.json()
                assert "generatedSql" in data
                assert "executionTime" in data
                assert "rowCount" in data
                assert "generated_sql" not in data
                assert "execution_time" not in data
                assert "row_count" not in data

    def test_camel_case_in_history_response(self, test_client, setup_test_database):
        """Test that history responses use camelCase format."""
        with patch('app.services.query.get_query_history') as mock_history:
            mock_history.return_value = [
                {
                    "id": 1,
                    "query": "SELECT * FROM users",
                    "source": "manual",
                    "execution_time": 0.123,  # This should be converted
                    "row_count": 10,          # This should be converted
                    "timestamp": "2023-01-01T12:00:00Z"
                }
            ]

            response = test_client.get("/api/v1/dbs/test_db/history")
            assert response.status_code == 200

            data = response.json()
            first_item = data[0]
            assert "executionTime" in first_item
            assert "rowCount" in first_item
            assert "timestamp" in first_item
            assert "execution_time" not in first_item
            assert "row_count" not in first_item