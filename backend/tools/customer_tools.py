import csv
import json
from datetime import datetime, timezone
from typing import Any

from langchain_core.tools import tool

from backend.config import (
    CUSTOMER_ACTIONS_LOG,
    CUSTOMERS_CSV,
    REASON_ALIASES,
    RETENTION_RULES_JSON,
    TIER_KEY_MAP,
)


def _normalize_reason(reason: str) -> tuple[str, str | None]:
    reason_lower = reason.lower().strip()
    for key, aliases in REASON_ALIASES.items():
        if any(alias in reason_lower for alias in aliases):
            if "." in key:
                category, sub = key.split(".", 1)
                return category, sub
            return key, None
    return reason_lower, None


def _load_retention_rules() -> dict[str, Any]:
    with open(RETENTION_RULES_JSON, encoding="utf-8") as f:
        return json.load(f)


@tool
def get_customer_data(email: str) -> dict:
    """Load customer profile from customers.csv by email address."""
    email_normalized = email.strip().lower()
    try:
        with open(CUSTOMERS_CSV, encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for row in reader:
                if row["email"].strip().lower() == email_normalized:
                    return {
                        "found": True,
                        "customer_id": row["customer_id"],
                        "email": row["email"],
                        "phone": row["phone"],
                        "name": row["name"],
                        "plan_type": row["plan_type"],
                        "monthly_charge": float(row["monthly_charge"]),
                        "signup_date": row["signup_date"],
                        "status": row["status"],
                        "total_spent": float(row["total_spent"]),
                        "support_tickets_count": int(row["support_tickets_count"]),
                        "account_health_score": int(row["account_health_score"]),
                        "tenure_months": int(row["tenure_months"]),
                        "tier": row["tier"],
                        "device": row["device"],
                        "purchase_date": row["purchase_date"],
                    }
        return {"found": False, "error": f"No customer found with email: {email}"}
    except FileNotFoundError:
        return {"found": False, "error": "Customer database not available"}
    except Exception as exc:
        return {"found": False, "error": str(exc)}


@tool
def calculate_retention_offer(customer_tier: str, reason: str) -> dict:
    """Generate retention offers using retention_rules.json based on tier and cancellation reason."""
    try:
        rules = _load_retention_rules()
        category, sub_reason = _normalize_reason(reason)
        tier_key = TIER_KEY_MAP.get(customer_tier.lower().strip(), "regular_customers")

        if category == "product_issues" and sub_reason:
            offers = rules.get("product_issues", {}).get(sub_reason, [])
            if not offers:
                return {
                    "found": False,
                    "error": f"No offers for product issue: {sub_reason}",
                }
            return {
                "found": True,
                "category": category,
                "sub_reason": sub_reason,
                "customer_tier": customer_tier,
                "offers": offers,
            }

        if category == "service_value":
            offers = rules.get("service_value", {}).get("care_plus_premium", [])
            return {
                "found": True,
                "category": category,
                "customer_tier": customer_tier,
                "offers": offers,
            }

        category_data = rules.get(category)
        if not category_data:
            return {"found": False, "error": f"Unknown reason category: {reason}"}

        offers = category_data.get(tier_key, [])
        if not offers:
            return {
                "found": False,
                "error": f"No offers for tier '{customer_tier}' and reason '{category}'",
            }

        return {
            "found": True,
            "category": category,
            "customer_tier": customer_tier,
            "tier_key": tier_key,
            "offers": offers,
        }
    except FileNotFoundError:
        return {"found": False, "error": "Retention rules file not available"}
    except Exception as exc:
        return {"found": False, "error": str(exc)}


@tool
def update_customer_status(customer_id: str, action: str) -> dict:
    """Process cancellations or account changes by logging to customer_actions.log."""
    try:
        entry = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "customer_id": customer_id,
            "action": action,
            "status": "logged",
        }
        with open(CUSTOMER_ACTIONS_LOG, "a", encoding="utf-8") as f:
            f.write(json.dumps(entry) + "\n")
        return {"success": True, **entry}
    except Exception as exc:
        return {"success": False, "error": str(exc)}
