from pathlib import Path

APP_NAME = "Network Troubleshooting and Diagnostic Assistant"
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
REPORTS_DIR = BASE_DIR / "reports"
DATA_DIR.mkdir(exist_ok=True)
REPORTS_DIR.mkdir(exist_ok=True)
DB_PATH = DATA_DIR / "diagnostics.db"
DEFAULT_TARGET = "example.com"
PING_COUNT = 4
COMMAND_TIMEOUT = 20
