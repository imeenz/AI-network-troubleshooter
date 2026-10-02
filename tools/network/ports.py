import asyncio
import re
import time
from typing import Any

from tools.common.base import DiagnosticTool


class PortCheckTool(DiagnosticTool):
    name = "port_check"
    description = "Checks TCP ports on a target using Nmap."

    input_schema = {
        "type": "object",
        "properties": {
            "target": {
                "type": "string",
                "description": "Hostname or IP address to scan.",
            },
            "ports": {
                "type": "string",
                "description": "TCP ports or port ranges to check.",
                "default": "22,80,443",
            },
        },
        "required": ["target"],
    }

    async def execute(
        self,
        target: str,
        ports: str = "22,80,443",
    ) -> dict[str, Any]:

        start_time = time.perf_counter()

        if not target or len(target) > 253:
            return self.failure_result(
                target=target,
                error="Invalid target.",
            )

        if not ports or not re.fullmatch(
            r"\d+(?:-\d+)?(?:,\d+(?:-\d+)?)*",
            ports,
        ):
            return self.failure_result(
                target=target,
                error="Invalid port specification.",
            )

        command = [
            "nmap",
            "-Pn",
            "-p",
            ports,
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
                timeout=60,
            )

        except asyncio.TimeoutError:
            process.kill()

            duration_ms = (
                time.perf_counter() - start_time
            ) * 1000

            return self.failure_result(
                target=target,
                error="Port scan timed out.",
                duration_ms=round(duration_ms, 2),
            )

        output = stdout.decode(errors="replace")
        error_output = stderr.decode(errors="replace")

        duration_ms = (
            time.perf_counter() - start_time
        ) * 1000

        if process.returncode != 0:
            return self.failure_result(
                target=target,
                error=error_output.strip() or "Nmap scan failed.",
                data={
                    "raw_output": output,
                },
                evidence=output.strip() or None,
                duration_ms=round(duration_ms, 2),
            )

        results = []

        for line in output.splitlines():
            match = re.match(
                r"^(\d+)/(tcp|udp)\s+(\w+)\s+(.+)$",
                line.strip(),
            )

            if not match:
                continue

            results.append(
                {
                    "port": int(match.group(1)),
                    "protocol": match.group(2),
                    "state": match.group(3),
                    "service": match.group(4).strip(),
                }
            )

        return self.success_result(
            target=target,
            data={
                "ports": results,
                "raw_output": output,
            },
            evidence=output.strip(),
            duration_ms=round(duration_ms, 2),
        )
