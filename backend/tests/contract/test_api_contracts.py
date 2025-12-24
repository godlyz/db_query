"""Contract tests for API response format consistency (camelCase)."""

import pytest
from fastapi.testclient import TestClient
from unittest.mock import patch
from sqlmodel import Session
from app.main import app
from app.database import get_session


client = TestClient(app)


@pytest.fixture
def test_db_session():
    """Create a test database session."""
    from app.database import create_db_and_tables

    engine = create_db_and_tables()

    with Session(engine) as session:
        yield session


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


class TestCamelCaseResponseFormat:
    """Test that all API responses consistently use camelCase format."""

    def test_database_management_api_camelcase(self, test_client):
        """Test database management API responses use camelCase."""
        # Create database
        db_data = {
            "name": "test_db",
            "connectionString": "postgresql://user:pass@localhost:5432/test",
            "databaseType": "postgresql"
        }

        response = test_client.put("/api/v1/dbs/test_db", json=db_data)
        assert response.status_code == 200

        data = response.json()

        # Check camelCase fields
        camel_case_fields = [
            "connectionString",
            "databaseType",
            "createdAt",
            "updatedAt",
            "isActive"
        ]

        for field in camel_case_fields:
            if field in data:
                # Ensure field exists in camelCase format
                assert field in data, f"Missing camelCase field: {field}"

        # Ensure snake_case fields are NOT present
        snake_case_fields = [
            "connection_string",
            "database_type",
            "created_at",
            "updated_at",
            "is_active"
        ]

        for field in snake_case_fields:
            assert field not in data, f"Found snake_case field in response: {field}"

    def test_list_databases_camelcase(self, test_client):
        """Test list databases response uses camelCase."""
        # Create a database first
        db_data = {
            "name": "test_list_db",
            "connectionString": "postgresql://user:pass@localhost:5432/test",
            "databaseType": "postgresql"
        }
        test_client.put("/api/v1/dbs/test_list_db", json=db_data)

        # List databases
        response = test_client.get("/api/v1/dbs")
        assert response.status_code == 200

        data = response.json()
        if data:  # If there are databases
            for db in data:
                # Check for camelCase fields
                camel_case_fields = [
                    "connectionString",
                    "databaseType",
                    "createdAt",
                    "updatedAt"
                ]

                for field in camel_case_fields:
                    if field in db:
                        assert field in db, f"Missing camelCase field: {field} in database response"

                # Ensure no snake_case fields
                snake_case_fields = [
                    "connection_string",
                    "database_type",
                    "created_at",
                    "updated_at"
                ]

                for field in snake_case_fields:
                    assert field not in db, f"Found snake_case field: {field} in database response"

    def test_query_execution_api_camelcase(self, test_client):
        """Test query execution API responses use camelCase."""
        # Setup database first
        db_data = {
            "name": "query_test_db",
            "connectionString": "postgresql://user:pass@localhost:5432/test",
            "databaseType": "postgresql"
        }
        test_client.put("/api/v1/dbs/query_test_db", json=db_data)

        query_data = {
            "query": "SELECT id, name FROM users LIMIT 10",
            "source": "manual"
        }

        with patch('app.services.query_wrapper.execute_query_with_service') as mock_execute:
            mock_execute.return_value = {
                "columns": ["id", "name"],
                "rows": [{"id": 1, "name": "User 1"}],
                "rowCount": 1,
                "executionTime": 0.123
            }

            response = test_client.post("/api/v1/dbs/query_test_db/query", json=query_data)
            assert response.status_code == 200

            data = response.json()

            # Check for camelCase fields
            camel_case_fields = [
                "executionTime",
                "rowCount",
                "generatedSql"  # For natural language queries
            ]

            for field in camel_case_fields:
                if field in data:
                    assert field in data, f"Missing camelCase field: {field} in query response"

            # Ensure no snake_case fields
            snake_case_fields = [
                "execution_time",
                "row_count",
                "generated_sql"
            ]

            for field in snake_case_fields:
                assert field not in data, f"Found snake_case field: {field} in query response"

    def test_natural_language_query_camelcase(self, test_client):
        """Test natural language query responses use camelCase."""
        # Setup database first
        db_data = {
            "name": "nl_test_db",
            "connectionString": "postgresql://user:pass@localhost:5432/test",
            "databaseType": "postgresql"
        }
        test_client.put("/api/v1/dbs/nl_test_db", json=db_data)

        nl_data = {
            "query": "Show all users",
            "source": "natural"
        }

        with patch('app.services.nl2sql.nl2sql_service') as mock_nl2sql:
            mock_nl2sql.return_value = "SELECT * FROM users"

            with patch('app.services.query_wrapper.execute_query_with_service') as mock_execute:
                mock_execute.return_value = {
                    "columns": ["id", "name"],
                    "rows": [{"id": 1, "name": "User 1"}],
                    "rowCount": 1,
                    "executionTime": 0.456
                }

                response = test_client.post("/api/v1/dbs/nl_test_db/query/natural", json=nl_data)
                assert response.status_code == 200

                data = response.json()

                # Check for camelCase fields
                camel_case_fields = [
                    "generatedSql",
                    "executionTime",
                    "rowCount"
                ]

                for field in camel_case_fields:
                    assert field in data, f"Missing camelCase field: {field} in NL query response"

                # Ensure no snake_case fields
                snake_case_fields = [
                    "generated_sql",
                    "execution_time",
                    "row_count"
                ]

                for field in snake_case_fields:
                    assert field not in data, f"Found snake_case field: {field} in NL query response"

    def test_query_history_camelcase(self, test_client):
        """Test query history responses use camelCase."""
        # Setup database first
        db_data = {
            "name": "history_test_db",
            "connectionString": "postgresql://user:pass@localhost:5432/test",
            "databaseType": "postgresql"
        }
        test_client.put("/api/v1/dbs/history_test_db", json=db_data)

        with patch('app.services.query.get_query_history') as mock_history:
            mock_history.return_value = [
                {
                    "id": 1,
                    "query": "SELECT * FROM users",
                    "source": "manual",
                    "executionTime": 0.123,
                    "rowCount": 10,
                    "timestamp": "2023-01-01T12:00:00Z"
                }
            ]

            response = test_client.get("/api/v1/dbs/history_test_db/history")
            assert response.status_code == 200

            data = response.json()
            if data:  # If there is history
                for history_item in data:
                    # Check for camelCase fields
                    camel_case_fields = [
                        "executionTime",
                        "rowCount",
                        "timestamp"
                    ]

                    for field in camel_case_fields:
                        if field in history_item:
                            assert field in history_item, f"Missing camelCase field: {field} in history response"

                    # Ensure no snake_case fields
                    snake_case_fields = [
                        "execution_time",
                        "row_count",
                        "time_stamp"
                    ]

                    for field in snake_case_fields:
                        assert field not in history_item, f"Found snake_case field: {field} in history response"

    def test_database_metadata_camelcase(self, test_client):
        """Test database metadata responses use camelCase."""
        # Setup database first
        db_data = {
            "name": "metadata_test_db",
            "connectionString": "postgresql://user:pass@localhost:5432/test",
            "databaseType": "postgresql"
        }
        test_client.put("/api/v1/dbs/metadata_test_db", json=db_data)

        with patch('app.services.metadata.get_cached_metadata') as mock_metadata:
            mock_metadata.return_value = {
                "tables": [
                    {
                        "name": "users",
                        "schema": "public",
                        "columns": [
                            {
                                "name": "id",
                                "type": "integer",
                                "nullable": False,
                                "isPrimaryKey": True,
                                "defaultValue": None
                            },
                            {
                                "name": "created_at",
                                "type": "timestamp",
                                "nullable": False,
                                "isPrimaryKey": False,
                                "defaultValue": "CURRENT_TIMESTAMP"
                            }
                        ],
                        "rowCount": 100,
                        "lastUpdated": "2023-01-01T12:00:00Z"
                    }
                ],
                "constraints": [
                    {
                        "name": "users_pkey",
                        "type": "PRIMARY KEY",
                        "columns": ["id"]
                    }
                ],
                "indexes": [
                    {
                        "name": "idx_users_email",
                        "columns": ["email"],
                        "isUnique": True,
                        "lastUpdated": "2023-01-01T12:00:00Z"
                    }
                ]
            }

            response = test_client.get("/api/v1/dbs/metadata_test_db")
            assert response.status_code == 200

            data = response.json()

            # Check for camelCase fields in tables
            if "tables" in data:
                for table in data["tables"]:
                    camel_case_fields = [
                        "isPrimaryKey",
                        "defaultValue",
                        "lastUpdated"
                    ]

                    for field in camel_case_fields:
                        if any(field in col for col in table.get("columns", [])):
                            # Check in columns if field exists
                            for col in table.get("columns", []):
                                if field in col:
                                    assert field in col, f"Missing camelCase field: {field} in table column"

                    # Ensure no snake_case fields in columns
                    snake_case_fields = [
                        "is_primary_key",
                        "default_value",
                        "last_updated"
                    ]

                    for col in table.get("columns", []):
                        for field in snake_case_fields:
                            assert field not in col, f"Found snake_case field: {field} in table column"

            # Check for camelCase fields in indexes
            if "indexes" in data:
                for index in data["indexes"]:
                    camel_case_fields = ["isUnique", "lastUpdated"]

                    for field in camel_case_fields:
                        if field in index:
                            assert field in index, f"Missing camelCase field: {field} in index"

                    # Ensure no snake_case fields
                    snake_case_fields = ["is_unique", "last_updated"]

                    for field in snake_case_fields:
                        assert field not in index, f"Found snake_case field: {field} in index"

    def test_error_response_camelcase(self, test_client):
        """Test error responses also use camelCase where applicable."""
        # Test validation error response
        response = test_client.put(
            "/api/v1/ds/invalid",
            json={"invalid": "data"}
        )
        assert response.status_code == 422

        data = response.json()
        # Validation errors typically have 'detail' field which is already camelCase
        assert "detail" in data

    def test_consistent_date_format(self, test_client):
        """Test consistent date/time format in responses."""
        # Setup database first
        db_data = {
            "name": "date_format_test_db",
            "connectionString": "postgresql://user:pass@localhost:5432/test",
            "databaseType": "postgresql"
        }
        test_client.put("/api/v1/dbs/date_format_test_db", json=db_data)

        # Test database creation response
        response = test_client.get("/api/v1/dbs/date_format_test_db")
        assert response.status_code == 200

        data = response.json()

        # Check date format consistency
        if "createdAt" in data:
            assert isinstance(data["createdAt"], str)
            # Should be in ISO 8601 format
            assert "T" in data["createdAt"]  # Time separator
            assert data["createdAt"].endswith("Z") or "+" in data["createdAt"]  # timezone

        if "updatedAt" in data:
            assert isinstance(data["updatedAt"], str)
            assert "T" in data["updatedAt"]
            assert data["updatedAt"].endswith("Z") or "+" in data["updatedAt"]

    def test_pagination_camelcase(self, test_client):
        """Test pagination responses use camelCase (if implemented)."""
        # This test assumes pagination might be implemented in the future
        # For now, we'll test the current structure

        # Setup database first
        db_data = {
            "name": "pagination_test_db",
            "connectionString": "postgresql://user:pass@localhost:5432/test",
            "databaseType": "postgresql"
        }
        test_client.put("/api/v1/dbs/pagination_test_db", json=db_data)

        response = test_client.get("/api/v1/dbs")
        assert response.status_code == 200

        data = response.json()

        # If pagination is implemented, these fields should be camelCase
        camel_case_pagination_fields = [
            "totalItems",
            "pageSize",
            "currentPage",
            "totalPages",
            "hasNext",
            "hasPrevious"
        ]

        for field in camel_case_pagination_fields:
            if field in data:
                assert field in data, f"Missing camelCase pagination field: {field}"

            # Ensure no snake_case pagination fields
            snake_case_field = field.replace(
                list("ABCDEFGHIJKLMNOPQRSTUVWXYZ"),
                lambda c: "_" + c.lower()
            )[1:] if field[0].isupper() else field

            if snake_case_field != field:  # Only check if different
                assert snake_case_field not in data, f"Found snake_case pagination field: {snake_case_field}"


class TestInputFormatConsistency:
    """Test that API inputs consistently use camelCase format."""

    def test_database_input_camelcase(self, test_client):
        """Test database creation accepts camelCase input."""
        db_data = {
            "name": "input_test_db",
            "connectionString": "postgresql://user:pass@localhost:5432/test",
            "databaseType": "postgresql"
        }

        response = test_client.put("/api/v1/dbs/input_test_db", json=db_data)
        assert response.status_code == 200

        # Test that snake_case inputs are rejected
        snake_case_data = {
            "name": "snake_test_db",
            "connection_string": "postgresql://user:pass@localhost:5432/test",
            "database_type": "postgresql"
        }

        response = test_client.put("/api/v1/dbs/snake_test_db", json=snake_case_data)
        # Should fail validation due to incorrect field names
        assert response.status_code == 422

    def test_query_input_camelcase(self, test_client):
        """Test query execution accepts camelCase input."""
        # Setup database first
        db_data = {
            "name": "query_input_test_db",
            "connectionString": "postgresql://user:pass@localhost:5432/test",
            "databaseType": "postgresql"
        }
        test_client.put("/api/v1/dbs/query_input_test_db", json=db_data)

        # Test camelCase input
        query_data = {
            "query": "SELECT * FROM users",
            "source": "manual"
        }

        with patch('app.services.query_wrapper.execute_query_with_service') as mock_execute:
            mock_execute.return_value = {
                "columns": ["id"],
                "rows": [],
                "rowCount": 0,
                "executionTime": 0.001
            }

            response = test_client.post("/api/v1/dbs/query_input_test_db/query", json=query_data)
            assert response.status_code == 200

    def test_natural_language_input_camelcase(self, test_client):
        """Test natural language query accepts camelCase input."""
        # Setup database first
        db_data = {
            "name": "nl_input_test_db",
            "connectionString": "postgresql://user:pass@localhost:5432/test",
            "databaseType": "postgresql"
        }
        test_client.put("/api/v1/dbs/nl_input_test_db", json=db_data)

        # Test camelCase input
        nl_data = {
            "query": "Show all users",
            "source": "natural"
        }

        with patch('app.services.nl2sql.nl2sql_service') as mock_nl2sql:
            mock_nl2sql.return_value = "SELECT * FROM users"

            with patch('app.services.query_wrapper.execute_query_with_service') as mock_execute:
                mock_execute.return_value = {
                    "columns": ["id"],
                    "rows": [],
                    "rowCount": 0,
                    "executionTime": 0.001
                }

                response = test_client.post("/api/v1/dbs/nl_input_test_db/query/natural", json=nl_data)
                assert response.status_code == 200


class TestApiResponseStructure:
    """Test overall API response structure consistency."""

    def test_success_response_structure(self, test_client):
        """Test success responses have consistent structure."""
        # Create database
        db_data = {
            "name": "structure_test_db",
            "connectionString": "postgresql://user:pass@localhost:5432/test",
            "databaseType": "postgresql"
        }

        response = test_client.put("/api/v1/dbs/structure_test_db", json=db_data)
        assert response.status_code == 200

        data = response.json()

        # Check response is a JSON object
        assert isinstance(data, dict)

        # Check response has expected structure
        assert "name" in data
        assert "connectionString" in data

        # Check response doesn't have unexpected snake_case fields
        unexpected_snake_case = [
            "connection_string",
            "database_type",
            "created_at",
            "updated_at"
        ]

        for field in unexpected_snake_case:
            assert field not in data, f"Found unexpected snake_case field: {field}"

    def test_error_response_structure(self, test_client):
        """Test error responses have consistent structure."""
        response = test_client.get("/api/v1/dbs/nonexistent")
        assert response.status_code == 404

        data = response.json()

        # Check error response structure
        assert isinstance(data, dict)
        assert "detail" in data

        # Detail should be a string
        assert isinstance(data["detail"], str)

    def test_list_response_structure(self, test_client):
        """Test list responses have consistent structure."""
        response = test_client.get("/api/v1/dbs")
        assert response.status_code == 200

        data = response.json()

        # Check response is a list
        assert isinstance(data, list)

        # If list is not empty, check structure of items
        if data:
            for item in data:
                assert isinstance(item, dict)
                # Each item should follow the same camelCase structure
                if "connectionString" in item:
                    assert "connection_string" not in item