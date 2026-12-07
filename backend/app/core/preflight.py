"""Startup preflight check for InterviewGPT backend."""
import re
import secrets
import sys

from app.core.config import BASE_DIR, get_settings
from app.core.database import Base, check_db_connection, engine
import app.models  # noqa: F401


def _ensure_jwt_secret(env_path) -> None:
    """Auto-generate a secure random JWT_SECRET_KEY in backend/.env if it is still a placeholder."""
    settings = get_settings()
    is_placeholder = (
        not settings.JWT_SECRET_KEY
        or settings.JWT_SECRET_KEY.startswith("replace-with-")
        or settings.JWT_SECRET_KEY.startswith("change-this-")
    )
    if not is_placeholder:
        return

    new_secret = secrets.token_hex(32)
    text = env_path.read_text(encoding="utf-8")
    if re.search(r"^JWT_SECRET_KEY=.*$", text, flags=re.MULTILINE):
        text = re.sub(
            r"^JWT_SECRET_KEY=.*$",
            f"JWT_SECRET_KEY={new_secret}",
            text,
            flags=re.MULTILINE,
        )
    else:
        text = text.rstrip() + f"\nJWT_SECRET_KEY={new_secret}\n"
    env_path.write_text(text, encoding="utf-8")
    get_settings.cache_clear()
    print("[INFO] Generated a secure random JWT_SECRET_KEY in backend/.env.")


def run_preflight() -> int:
    env_path = BASE_DIR / ".env"
    if not env_path.exists():
        print("[ERROR] backend/.env is missing.")
        return 1

    _ensure_jwt_secret(env_path)
    settings = get_settings()
    errors = []

    if "YOUR_MYSQL_PASSWORD" in settings.DATABASE_URL:
        errors.append(
            "DATABASE_URL still contains 'YOUR_MYSQL_PASSWORD'. Update backend/.env with your shared Hosted MySQL or local MySQL connection string."
        )

    if settings.AI_PROVIDER == "gemini":
        if not settings.GEMINI_API_KEY or settings.GEMINI_API_KEY == "your-gemini-api-key":
            errors.append(
                "GEMINI_API_KEY is missing or still set to 'your-gemini-api-key' in backend/.env."
            )
    elif settings.AI_PROVIDER == "groq":
        if not settings.GROQ_API_KEY or settings.GROQ_API_KEY == "your-groq-api-key":
            errors.append(
                "GROQ_API_KEY is missing or still set to 'your-groq-api-key' in backend/.env."
            )

    if errors:
        print("\n[CONFIGURATION ERROR] Please update backend/.env before launching:")
        for idx, msg in enumerate(errors, start=1):
            print(f"  {idx}. {msg}")
        return 1

    if not check_db_connection():
        is_local_db = "127.0.0.1" in settings.DATABASE_URL or "localhost" in settings.DATABASE_URL
        print("\n[DATABASE ERROR] Could not connect to MySQL using DATABASE_URL in backend/.env.")
        if is_local_db:
            print(
                "  - DATABASE_URL is currently pointing to local MySQL (127.0.0.1/localhost).\n"
                "  - If running on a friend's laptop, either:\n"
                "    (a) Set DATABASE_URL in backend/.env to a shared Hosted MySQL database (recommended so both laptops share accounts), OR\n"
                "    (b) Start MySQL Server 8.0 locally on this laptop and create the 'interviewgpt' database."
            )
        else:
            print(
                "  - Verify your internet connection and that your Hosted MySQL credentials, host, port, and SSL settings in backend/.env are correct."
            )
        return 1

    # Ensure all tables exist without modifying or deleting any existing records
    Base.metadata.create_all(bind=engine)
    print("[OK] Configuration, AI provider, and MySQL database connection verified.")
    return 0


if __name__ == "__main__":
    sys.exit(run_preflight())
