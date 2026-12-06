import os
import secrets

from dotenv import load_dotenv
from fastapi import Header, HTTPException

load_dotenv()


async def require_remediation_api_key(
    x_api_key: str | None = Header(default=None, alias="X-API-Key"),
) -> None:
    expected_key = os.getenv("REMEDIATION_API_KEY")

    if not expected_key:
        raise HTTPException(
            status_code=503,
            detail="Remediation authentication is not configured.",
        )

    if not x_api_key or not secrets.compare_digest(
        x_api_key,
        expected_key,
    ):
        raise HTTPException(
            status_code=401,
            detail="Invalid or missing API key.",
        )
