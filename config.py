import os


BASE_DIR = os.path.abspath(os.path.dirname(__file__))
DATABASE_DIR = os.path.join(BASE_DIR, "database")
DATABASE_PATH = os.path.join(DATABASE_DIR, "auth_ledger.db")

SECRET_KEY = os.environ.get("IOT_CHAIN_FLASK_SECRET", "academic-prototype-local-secret")
HASH_ALGORITHM = "sha256"
FRESHNESS_WINDOW_SECONDS = 60
INITIAL_PREVIOUS_HASH = "GENESIS"

DEFAULT_ADMIN_USERNAME = os.environ.get("IOT_CHAIN_ADMIN_USER", "admin")
DEFAULT_ADMIN_PASSWORD = os.environ.get("IOT_CHAIN_ADMIN_PASSWORD", "admin123")
DEFAULT_ADMIN_ROLE = "security_admin"
LOCAL_API_KEY = os.environ.get("IOT_CHAIN_API_KEY", "local-gateway-api-key")
TWO_FACTOR_ENABLED = os.environ.get("IOT_CHAIN_2FA", "1") == "1"
TWO_FACTOR_EXPIRY_SECONDS = 180
