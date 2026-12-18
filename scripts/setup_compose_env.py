"""Generate local Docker Compose credentials."""

import argparse
import os
import secrets
from pathlib import Path


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()

    if not 1 <= args.port <= 65535:
        parser.error("Invalid port number.")

    target = Path(__file__).resolve().parents[1] / ".env"
    password = secrets.token_hex(24)

    values = {
        "APP_CONFIG": "production",
        "SECRET_KEY": secrets.token_hex(32),
        "JWT_SECRET": secrets.token_hex(32),
        "JWT_SECRET_KEY": secrets.token_hex(32),
        "JWT_ACCESS_TOKEN_EXPIRES_SECONDS": "3600",
        "POSTGRES_DB": "gti_performance",
        "POSTGRES_USER": "gti",
        "POSTGRES_PASSWORD": password,
        "DATABASE_URL": (
            "postgresql+psycopg://"
            f"gti:{password}@db:5432/gti_performance"
        ),
        "HOST_PORT": str(args.port),
        "PORT": "8000",
    }

    try:
        fd = os.open(
            target,
            os.O_WRONLY | os.O_CREAT | os.O_EXCL,
            0o600,
        )
    except FileExistsError:
        raise SystemExit(
            ".env already exists. No changes made."
        ) from None

    with os.fdopen(fd, "w", encoding="utf-8") as stream:
        for key, value in values.items():
            stream.write(f"{key}={value}\n")

    print("PASS: Local environment generated.")
    print(f"Host port: {args.port}")


if __name__ == "__main__":
    main()
