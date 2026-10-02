import asyncio
import json
import time
from typing import Any

from tools.common.base import DiagnosticTool


class RouteTableTool(DiagnosticTool):
    name = "routes"
    description = "Lists the system routing table and default gateway."

    input_schema = {
        "type": "object",
        "properties": {},
    }

    async def execute(self) -> dict[str, Any]:

        start_time = time.perf_counter()

        command = [
            "ip",
            "-j",
            "route",
        ]

        try:
            process = await asyncio.create_subprocess_exec(
                *command,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )

            stdout, stderr = await asyncio.wait_for(
                process.communicate(),
                timeout=10,
            )

        except asyncio.TimeoutError:
            process.kill()

            duration_ms = (
                time.perf_counter() - start_time
            ) * 1000

            return self.failure_result(
                error="Route table inspection timed out.",
                duration_ms=round(duration_ms, 2),
            )

        output = stdout.decode(errors="replace")
        error_output = stderr.decode(errors="replace")

        duration_ms = (
            time.perf_counter() - start_time
        ) * 1000

        if process.returncode != 0:
            return self.failure_result(
                error=error_output.strip()
                or "Failed to inspect routing table.",
                data={
                    "raw_output": output,
                },
                evidence=output.strip() or None,
                duration_ms=round(duration_ms, 2),
            )

        try:
            routes = json.loads(output)
        except json.JSONDecodeError:
            return self.failure_result(
                error="Failed to parse ip route JSON output.",
                evidence=output.strip() or None,
                duration_ms=round(duration_ms, 2),
            )

        default_routes = [
            route
            for route in routes
            if route.get("dst") == "default"
        ]

        return self.success_result(
            data={
                "routes": routes,
                "default_routes": default_routes,
                "raw_output": output,
            },
            evidence=output.strip(),
            duration_ms=round(duration_ms, 2),
        )
