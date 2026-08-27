import os

APP_TITLE = "Opportunity Hub CV Screener"
APP_VERSION = "v3.1.2"
APP_EDITION = "Final Micro-Hardening Release"
APP_SUBTITLE = f"{APP_TITLE} {APP_VERSION} - {APP_EDITION}"

# Database settings
DB_PATH = os.getenv("V3_DB_PATH", "cv_screener_v3.db")

# Default Scoring Weights
DEFAULT_WEIGHT_REQUIRED = 4.0
DEFAULT_WEIGHT_PREFERRED = 1.0
DEFAULT_WEIGHT_KNOCKOUT = 5.0

# Overall Score Composition (Mandatory vs Preferred)
MANDATORY_SCORE_WEIGHT = 0.80
PREFERRED_SCORE_WEIGHT = 0.20

# Configurable Batch Processing Settings
DEFAULT_BATCH_SIZE = 50
MAX_BATCH_SIZE = 200

# Session Lifetime (in seconds, e.g. 8 hours)
SESSION_LIFETIME_SECONDS = 8 * 3600

# Scoring Threshold Tiers
TIER_STRONG = 80.0
TIER_GOOD = 65.0
TIER_REVIEW = 50.0

# Evidence Multipliers
EVIDENCE_MULTIPLIERS = {
    "DIRECT": 1.0,
    "STRONG": 0.85,
    "PRESENT": 0.70,
    "WEAK": 0.40,
    "NEGATIVE": 0.0,
    "NOT_DEMONSTRATED": 0.0
}
