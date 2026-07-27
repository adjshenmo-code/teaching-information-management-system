from typing import Any

SENSITIVE_KEYS = {
    "password",
    "old_password",
    "new_password",
    "initial_password",
    "password_hash",
    "token",
    "authorization",
    "cookie",
    "csrf",
    "database_url",
}


def sanitize(value: Any) -> Any:
    if isinstance(value, dict):
        return {
            str(key): "[REDACTED]" if str(key).lower() in SENSITIVE_KEYS else sanitize(item)
            for key, item in value.items()
        }
    if isinstance(value, list):
        return [sanitize(item) for item in value[:100]]
    if isinstance(value, str):
        return value[:2000].replace("\r", "\\r").replace("\n", "\\n")
    return value

