import asyncio
import re
import time
from typing import Any

from tools.common.base import DiagnosticTool


class PingTool(DiagnosticTool):
    name = "ping"
    description = "Checks whether a host is reachable using ICMP."

    input_schema = {
        "type": "object",
        "properties": {
            "target": {
                "type": "string",
                "description": "Hostname or IP address to ping.",
            },
            "count": {
                "type": "integer",
                "description": "Number of ICMP echo requests.",
                "default": 4,
                "minimum": 1,
                "maximum": 10,
            },
            "timeout": {
                "type": "integer",
                "description": "Timeout per request in seconds.",
                "default": 5,
                "minimum": 1,
                "maximum": 30,
            },
        },
        "required": ["target"],
    }

    async def execute(
        self,
        target: str,
        count: int = 4,
        timeout: int = 5,
    ) -> dict[str, Any]:

        start_time = time.perf_counter()

        if not target or len(target) > 253:
            return self.failure_result(
                target=target,
                error="Invalid target.",
            )

        if count < 1 or count > 10:
            return self.failure_result(
                target=target,
                error="Count must be between 1 and 10.",
            )

        if timeout < 1 or timeout > 30:
            return self.failure_result(
                target=target,
                error="Timeout must be between 1 and 30 seconds.",
            )

        command = [
            "ping",
            "-c",
            str(count),
            "-W",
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
                timeout=(timeout * count) + 5,
            )

        except asyncio.TimeoutError:
            process.kill()

            duration_ms = (
                time.perf_counter() - start_time
            ) * 1000

            return self.failure_result(
                target=target,
                error="Ping execution timed out.",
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
                error=error_output.strip() or "Host unreachable.",
                data={
                    "raw_output": output,
                },
                evidence=output.strip() or None,
                duration_ms=round(duration_ms, 2),
            )

        packet_match = re.search(
            r"(\d+) packets transmitted, (\d+) received",
            output,
        )

        latency_match = re.search(
            r"=\s*([\d.]+)/([\d.]+)/([\d.]+)/([\d.]+)\s*ms",
            output,
        )

        data: dict[str, Any] = {
            "raw_output": output,
        }

        if packet_match:
            data["packets_sent"] = int(packet_match.group(1))
            data["packets_received"] = int(packet_match.group(2))

        if latency_match:
            data["latency"] = {
                "min_ms": float(latency_match.group(1)),
                "avg_ms": float(latency_match.group(2)),
                "max_ms": float(latency_match.group(3)),
                "mdev_ms": float(latency_match.group(4)),
            }

        return self.success_result(
            target=target,
            data=data,
            evidence=output.strip(),
            duration_ms=round(duration_ms, 2),
        )
