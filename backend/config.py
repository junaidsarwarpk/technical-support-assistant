import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

ROOT_DIR = Path(__file__).resolve().parent.parent
CUSTOMERS_CSV = ROOT_DIR / "customers.csv"
RETENTION_RULES_JSON = ROOT_DIR / "retention_rules.json"
POLICY_DOCUMENTS_DIR = ROOT_DIR / "policy_documents"
CUSTOMER_ACTIONS_LOG = ROOT_DIR / "customer_actions.log"
FAISS_INDEX_DIR = Path(__file__).resolve().parent / "rag" / "faiss_index"

GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
GROQ_MODEL = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")

TIER_KEY_MAP = {
    "premium": "premium_customers",
    "regular": "regular_customers",
    "new": "new_customers",
}

REASON_ALIASES = {
    "financial_hardship": ["financial_hardship", "afford", "money", "cost", "expensive", "budget"],
    "product_issues.overheating": ["overheat", "hot", "heat", "overheating"],
    "product_issues.battery_issues": ["battery", "drain", "charge"],
    "service_value": ["value", "never used", "unused", "worth", "benefit", "care+"],
}
