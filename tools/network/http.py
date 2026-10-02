import asyncio
import re
import time
from typing import Any

from tools.common.base import DiagnosticTool


class HTTPCheckTool(DiagnosticTool):
    name = "http_check"
    description = "Checks HTTP/HTTPS endpoint availability and response."

    input_schema = {
        "type": "object",
        "properties": {
            "target": {
                "type": "string",
                "description": "HTTP or HTTPS URL to check.",
            },
            "timeout": {
                "type": "integer",
                "description": "Maximum request time in seconds.",
                "default": 10,
                "minimum": 1,
                "maximum": 30,
            },
        },
        "required": ["target"],
    }

    async def execute(
        self,
        target: str,
        timeout: int = 10,
    ) -> dict[str, Any]:

        start_time = time.perf_counter()

        if not target:
            return self.failure_result(
                target=target,
                error="Invalid URL.",
            )

        if not re.match(r"^https?://", target):
            return self.failure_result(
                target=target,
                error="URL must start with http:// or https://.",
            )

        if timeout < 1 or timeout > 30:
            return self.failure_result(
                target=target,
                error="Timeout must be between 1 and 30 seconds.",
            )

        command = [
            "curl",
            "-I",
            "-L",
            "-s",
            "-o",
            "/dev/null",
            "-w",
            "%{http_code} %{time_total} %{url_effective}",
            "--max-time",
            str(timeout),
            target,
        ]

        try:
            process = await asyncio.create_subprocess_exec(
                *command,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )

            stdout, stderr = await asyncio.wait_for(
                process.communicate(),
                timeout=timeout + 5,
            )

        except asyncio.TimeoutError:
            process.kill()

            duration_ms = (
                time.perf_counter() - start_time
            ) * 1000

            return self.failure_result(
                target=target,
                error="HTTP check timed out.",
                duration_ms=round(duration_ms, 2),
            )

        output = stdout.decode(errors="replace").strip()
        error_output = stderr.decode(errors="replace").strip()

        duration_ms = (
            time.perf_counter() - start_time
        ) * 1000

        if process.returncode != 0:
            return self.failure_result(
                target=target,
                error=error_output or "HTTP request failed.",
                duration_ms=round(duration_ms, 2),
            )

        parts = output.split(" ", 2)

        if len(parts) != 3:
            return self.failure_result(
                target=target,
                error="Failed to parse curl response.",
                data={
                    "raw_output": output,
                },
                evidence=output or None,
                duration_ms=round(duration_ms, 2),
            )

        status_code = int(parts[0])
        response_time_ms = float(parts[1]) * 1000
        final_url = parts[2]

        return self.success_result(
            target=target,
            data={
                "status_code": status_code,
                "response_time_ms": round(response_time_ms, 2),
                "final_url": final_url,
            },
            evidence=output,
            duration_ms=round(duration_ms, 2),
        )
