from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
INSTANCE_DIR = BASE_DIR / "instance"
DATABASE = INSTANCE_DIR / "recruitment.db"
SECRET_KEY = "change-this-demo-secret-before-deployment"
REQUIRED_FIELDS = ["application_id", "role", "status", "submitted_date", "reviewer_role"]
VALID_STATUSES = {"open", "pending", "closed"}
# Proposed project assumption: the brief does not prescribe exact transitions.
ALLOWED_TRANSITIONS = {
    "open": {"pending", "closed"},
    "pending": {"open", "closed"},
    "closed": set(),
}
