import pytest
from unittest.mock import patch, MagicMock
from etl.db_utils import connect_db

def test_connect_db_context_manager():
    """Test connect_db context manager yields a connection and closes it."""
    mock_conn = MagicMock()

    try:
        # Patch psycopg2.connect to return our mock connection
        # Patch os.getenv to return dummy DB credentials
        with patch("etl.db_utils.psycopg2.connect", return_value=mock_conn) as mock_connect, \
             patch("etl.db_utils.os.getenv", side_effect=lambda key: "dummy_value"):

            print("🔹 Testing connect_db context manager...")
            with connect_db() as conn:
                # Inside the context manager, it should yield the mock connection
                assert conn == mock_conn

            # After context manager exits, close() should have been called
            mock_conn.close.assert_called_once()

            # psycopg2.connect should have been called exactly once
            mock_connect.assert_called_once()

            # Optional: check that it was called with dummy DB credentials
            args, kwargs = mock_connect.call_args
            assert kwargs["dbname"] == "dummy_value"
            assert kwargs["user"] == "dummy_value"
            assert kwargs["password"] == "dummy_value"
            assert kwargs["host"] == "dummy_value"
            assert kwargs["port"] == "dummy_value"

            print("✅ connect_db context manager test passed!")

    except AssertionError as e:
        print("❌ connect_db context manager test failed:", e)
        raise
