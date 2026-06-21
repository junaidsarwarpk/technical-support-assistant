import json
from pathlib import Path

import pytest

from backend.config import CUSTOMER_ACTIONS_LOG, CUSTOMERS_CSV, RETENTION_RULES_JSON
from backend.tools.customer_tools import (
    calculate_retention_offer,
    get_customer_data,
    update_customer_status,
)


@pytest.fixture(autouse=True)
def cleanup_log():
    if CUSTOMER_ACTIONS_LOG.exists():
        CUSTOMER_ACTIONS_LOG.unlink()
    yield
    if CUSTOMER_ACTIONS_LOG.exists():
        CUSTOMER_ACTIONS_LOG.unlink()


def test_get_customer_data_found():
    result = get_customer_data.invoke({"email": "sarah.chen@email.com"})
    assert result["found"] is True
    assert result["customer_id"] == "CUST_001"
    assert result["tier"] == "premium"
    assert result["monthly_charge"] == 12.99


def test_get_customer_data_not_found():
    result = get_customer_data.invoke({"email": "nobody@example.com"})
    assert result["found"] is False
    assert "error" in result


def test_calculate_retention_offer_financial_premium():
    result = calculate_retention_offer.invoke(
        {"customer_tier": "premium", "reason": "can't afford the monthly cost"}
    )
    assert result["found"] is True
    assert result["category"] == "financial_hardship"
    assert len(result["offers"]) >= 1
    assert result["offers"][0]["type"] == "pause"


def test_calculate_retention_offer_overheating():
    result = calculate_retention_offer.invoke(
        {"customer_tier": "new", "reason": "phone keeps overheating"}
    )
    assert result["found"] is True
    assert result["sub_reason"] == "overheating"
    assert result["offers"][0]["type"] == "device_replacement"


def test_calculate_retention_offer_service_value():
    result = calculate_retention_offer.invoke(
        {"customer_tier": "premium", "reason": "never used care+"}
    )
    assert result["found"] is True
    assert result["category"] == "service_value"


def test_update_customer_status_logs_action():
    result = update_customer_status.invoke(
        {"customer_id": "CUST_001", "action": "cancel_care_plus"}
    )
    assert result["success"] is True
    assert CUSTOMER_ACTIONS_LOG.exists()
    lines = CUSTOMER_ACTIONS_LOG.read_text(encoding="utf-8").strip().split("\n")
    entry = json.loads(lines[-1])
    assert entry["customer_id"] == "CUST_001"
    assert entry["action"] == "cancel_care_plus"


def test_data_files_exist():
    assert CUSTOMERS_CSV.exists()
    assert RETENTION_RULES_JSON.exists()
