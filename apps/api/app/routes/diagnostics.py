
from typing import Any

from fastapi import APIRouter, HTTPException

from tools.registry import ToolRegistry

router = APIRouter(
    prefix="/diagnostics",
    tags=["diagnostics"],
)

registry = ToolRegistry()


@router.get("/tools")
async def list_diagnostic_tools() -> list[dict[str, Any]]:
    return registry.list_tools()


@router.post("/{tool_name}")
async def execute_diagnostic(
    tool_name: str,
    arguments: dict[str, Any],
) -> dict[str, Any]:
    try:
        return await registry.execute(
            tool_name,
            **arguments,
        )
    except ValueError as error:
        raise HTTPException(
            status_code=404,
            detail=str(error),
        ) from error
    except TypeError as error:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid tool arguments: {error}",
        ) from error
    except Exception:
        # Avoid leaking internal exception details to API clients.
        raise HTTPException(
            status_code=502,
            detail="Diagnostic tool execution failed.",
        ) from None
