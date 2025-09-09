import sys
import os
import tempfile
import pytest
from unittest.mock import patch
from datetime import datetime

# Ensure project root is in sys.path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from etl.transformation import transform_and_load   # ✅ use transformation.py


@pytest.fixture
def sample_csv_file():
    """Create a temporary CSV file for testing."""
    content = """21/08/2025 14:30,Main Branch,,Latte - 2.5,10.0,Cash,extra
21/08/2025 15:00,Second Branch,,Cappuccino - 3.0,15.0,Card,extra
21/08/2025 16:00,Invalid Branch,,BadItem,20.0,Cash,extra
,,,,,,
"""
    tmp = tempfile.NamedTemporaryFile(delete=False, mode="w", suffix=".csv")
    tmp.write(content)
    tmp.close()
    yield tmp.name
    os.unlink(tmp.name)


@patch("etl.transformation.get_or_create_branch")
@patch("etl.transformation.get_or_create_product")
@patch("etl.transformation.insert_order")
@patch("etl.transformation.insert_order_item")
def test_transform_and_load(
    mock_insert_order_item,
    mock_insert_order,
    mock_get_or_create_product,
    mock_get_or_create_branch,
    sample_csv_file,
):
    # Mock return values
    mock_get_or_create_branch.side_effect = ["branch-uuid-1", "branch-uuid-2", "branch-uuid-3"]
    mock_insert_order.side_effect = ["order-uuid-1", "order-uuid-2", "order-uuid-3"]
    mock_get_or_create_product.side_effect = ["prod-uuid-1", "prod-uuid-2"]

    # Run function
    transform_and_load(sample_csv_file)

    # --- Branch and Order creation ---
    assert mock_get_or_create_branch.call_count == 3
    assert mock_insert_order.call_count == 3

    # First row: Latte - 2.5
    mock_get_or_create_product.assert_any_call("Latte", 2.5)
    mock_insert_order_item.assert_any_call("order-uuid-1", "prod-uuid-1", 1, 2.5)

    # Second row: Cappuccino - 3.0
    mock_get_or_create_product.assert_any_call("Cappuccino", 3.0)
    mock_insert_order_item.assert_any_call("order-uuid-2", "prod-uuid-2", 1, 3.0)

    # Third row: "BadItem" → skipped (no " - ")
    assert "BadItem" not in [call[0][0] for call in mock_get_or_create_product.call_args_list]

    # Last row is empty → skipped
    assert mock_get_or_create_branch.call_count == 3  # not 4


def test_transform_and_load_skips_invalid_file(tmp_path):
    """Ensure function handles empty/invalid CSV gracefully."""
    file_path = tmp_path / "empty.csv"
    file_path.write_text(",,,,,,\n")  # only invalid row

    with patch("etl.transformation.get_or_create_branch") as mock_branch:
        transform_and_load(str(file_path))
        mock_branch.assert_not_called()
