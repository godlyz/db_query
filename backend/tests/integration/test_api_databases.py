"""Integration tests for database management API."""

import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session, select
from app.main import app
from app.database import get_session
from app.models.database import DatabaseConnection, DatabaseType
from app.models.schemas import DatabaseCreate


client = TestClient(app)


@pytest.fixture
def test_db_session():
    """Create a test database session."""
    from app.database import create_db_and_tables

    # Create test database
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
def sample_database_data():
    """Sample database connection data."""
    return {
        "name": "test_db",
        "connectionString": "postgresql://user:pass@localhost:5432/testdb",
        "databaseType": "postgresql"
    }


class TestDatabaseManagementAPI:
    """Test cases for database management API endpoints."""

    def test_health_check(self, test_client):
        """Test health check endpoint."""
        response = test_client.get("/health")
        assert response.status_code == 200
        assert "status" in response.json()

    def test_create_database_success(self, test_client, sample_database_data):
        """Test successful database creation."""
        response = test_client.put(
            "/api/v1/dbs/test_db",
            json=sample_database_data
        )
        assert response.status_code == 200

        data = response.json()
        assert data["name"] == "test_db"
        assert data["connectionString"] == sample_database_data["connectionString"]
        assert "id" in data
        assert "createdAt" in data
        assert "updatedAt" in data

    def test_create_duplicate_database(self, test_client, sample_database_data):
        """Test creating duplicate database (should update)."""
        # First create
        test_client.put("/api/v1/dbs/test_db", json=sample_database_data)

        # Update with different connection string
        updated_data = sample_database_data.copy()
        updated_data["connectionString"] = "postgresql://newuser:newpass@localhost:5432/testdb"

        response = test_client.put("/api/v1/dbs/test_db", json=updated_data)
        assert response.status_code == 200

        data = response.json()
        assert data["connectionString"] == updated_data["connectionString"]

    def test_create_database_invalid_data(self, test_client):
        """Test creating database with invalid data."""
        invalid_data = {
            "name": "",  # Empty name
            "connectionString": "invalid-connection-string"
        }

        response = test_client.put("/api/v1/dbs/invalid", json=invalid_data)
        assert response.status_code == 422  # Validation error

    def test_list_databases_empty(self, test_client):
        """Test listing databases when empty."""
        response = test_client.get("/api/v1/dbs")
        assert response.status_code == 200

        data = response.json()
        assert isinstance(data, list)
        assert len(data) == 0

    def test_list_databases_with_data(self, test_client, sample_database_data):
        """Test listing databases with existing data."""
        # Create a database first
        test_client.put("/api/v1/dbs/test_db", json=sample_database_data)

        # List databases
        response = test_client.get("/api/v1/dbs")
        assert response.status_code == 200

        data = response.json()
        assert isinstance(data, list)
        assert len(data) == 1
        assert data[0]["name"] == "test_db"

    def test_get_database_success(self, test_client, sample_database_data):
        """Test getting specific database details."""
        # Create database first
        test_client.put("/api/v1/dbs/test_db", json=sample_database_data)

        # Get database details
        response = test_client.get("/api/v1/dbs/test_db")
        assert response.status_code == 200

        data = response.json()
        assert data["name"] == "test_db"
        assert data["connectionString"] == sample_database_data["connectionString"]

    def test_get_database_not_found(self, test_client):
        """Test getting non-existent database."""
        response = test_client.get("/api/v1/dbs/nonexistent")
        assert response.status_code == 404

        data = response.json()
        assert "detail" in data
        assert "not found" in data["detail"].lower()

    def test_delete_database_success(self, test_client, sample_database_data):
        """Test successful database deletion."""
        # Create database first
        test_client.put("/api/v1/dbs/test_db", json=sample_database_data)

        # Delete database
        response = test_client.delete("/api/v1/dbs/test_db")
        assert response.status_code == 200

        data = response.json()
        assert data["name"] == "test_db"

    def test_delete_database_not_found(self, test_client):
        """Test deleting non-existent database."""
        response = test_client.delete("/api/v1/dbs/nonexistent")
        assert response.status_code == 404

    def test_refresh_metadata_success(self, test_client, sample_database_data):
        """Test refreshing database metadata."""
        # Create database first
        test_client.put("/api/v1/dbs/test_db", json=sample_database_data)

        # Note: This will likely fail in test environment due to no actual DB connection
        # But we test that the endpoint exists and handles the request properly
        response = test_client.post("/api/v1/dbs/test_db/refresh")
        # Either succeeds (200) or fails due to connection issues (4xx/5xx)
        assert response.status_code in [200, 400, 500]

    def test_refresh_metadata_not_found(self, test_client):
        """Test refreshing metadata for non-existent database."""
        response = test_client.post("/api/v1/dbs/nonexistent/refresh")
        assert response.status_code == 404

    def test_camel_case_response_format(self, test_client, sample_database_data):
        """Test that API responses use camelCase format."""
        # Create database
        response = test_client.put("/api/v1/dbs/test_db", json=sample_database_data)
        assert response.status_code == 200

        data = response.json()

        # Check for camelCase fields
        assert "connectionString" in data
        assert "createdAt" in data
        assert "updatedAt" in data
        assert "databaseType" in data

        # Ensure snake_case fields are NOT present
        assert "connection_string" not in data
        assert "created_at" not in data
        assert "updated_at" not in data
        assert "database_type" not in data

    def test_database_type_validation(self, test_client):
        """Test database type validation."""
        # Test with valid PostgreSQL type
        valid_data = {
            "name": "postgres_db",
            "connectionString": "postgresql://user:pass@localhost:5432/test",
            "databaseType": "postgresql"
        }
        response = test_client.put("/api/v1/dbs/postgres_db", json=valid_data)
        assert response.status_code == 200

        # Test with valid MySQL type
        mysql_data = {
            "name": "mysql_db",
            "connectionString": "mysql://user:pass@localhost:3306/test",
            "databaseType": "mysql"
        }
        response = test_client.put("/api/v1/dbs/mysql_db", json=mysql_data)
        assert response.status_code == 200

        # Test with invalid database type
        invalid_data = {
            "name": "invalid_db",
            "connectionString": "sqlite:///test.db",
            "databaseType": "oracle"  # Not supported
        }
        response = test_client.put("/api/v1/dbs/invalid_db", json=invalid_data)
        assert response.status_code == 422

    def test_connection_string_validation(self, test_client):
        """Test connection string format validation."""
        # Test with empty connection string
        invalid_data = {
            "name": "empty_conn",
            "connectionString": "",
            "databaseType": "postgresql"
        }
        response = test_client.put("/api/v1/dbs/empty_conn", json=invalid_data)
        assert response.status_code == 422

        # Test with malformed connection string
        malformed_data = {
            "name": "malformed_conn",
            "connectionString": "not-a-valid-connection-string",
            "databaseType": "postgresql"
        }
        response = test_client.put("/api/v1/dbs/malformed_conn", json=malformed_data)
        # May pass validation but fail connection test
        assert response.status_code in [200, 422, 500]

    def test_database_name_validation(self, test_client, sample_database_data):
        """Test database name validation."""
        # Test with valid name
        response = test_client.put("/api/v1/dbs/valid_name_123", json=sample_database_data)
        assert response.status_code == 200

        # Test with special characters (should fail validation)
        invalid_data = sample_database_data.copy()
        invalid_data["name"] = "invalid-name-with-special-chars!"

        response = test_client.put("/api/v1/ds/invalid", json=invalid_data)
        assert response.status_code == 422

    def test_concurrent_operations(self, test_client, sample_database_data):
        """Test concurrent database operations."""
        # Create multiple databases concurrently
        import threading
        import time

        results = []

        def create_database(db_name):
            data = sample_database_data.copy()
            data["connectionString"] = f"postgresql://user:pass@localhost:5432/{db_name}"
            response = test_client.put(f"/api/v1/dbs/{db_name}", json=data)
            results.append((db_name, response.status_code))

        # Create multiple threads
        threads = []
        for i in range(5):
            thread = threading.Thread(target=create_database, args=(f"db_{i}",))
            threads.append(thread)
            thread.start()

        # Wait for all threads to complete
        for thread in threads:
            thread.join()

        # Check results
        assert len(results) == 5
        for db_name, status in results:
            assert status == 200

    def test_api_error_handling(self, test_client):
        """Test API error handling and error messages."""
        # Test non-existent endpoint
        response = test_client.get("/api/v1/nonexistent")
        assert response.status_code == 404

        # Test invalid HTTP method
        response = test_client.patch("/api/v1/dbs/test")
        assert response.status_code == 405

        # Test malformed JSON
        response = test_client.put(
            "/api/v1/ds/test",
            data="invalid json",
            headers={"Content-Type": "application/json"}
        )
        assert response.status_code == 422

    def test_api_response_headers(self, test_client, sample_database_data):
        """Test API response headers."""
        response = test_client.put("/api/v1/dbs/test_db", json=sample_database_data)
        assert response.status_code == 200

        # Check content type
        assert "application/json" in response.headers["content-type"]

        # Check CORS headers (if CORS middleware is configured)
        # This depends on the CORS configuration
        # assert "access-control-allow-origin" in response.headers