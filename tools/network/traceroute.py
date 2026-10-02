import asyncio
import re
import time
from typing import Any

from tools.common.base import DiagnosticTool


class TracerouteTool(DiagnosticTool):
    name = "traceroute"
    description = "Traces the network path to a destination."

    input_schema = {
        "type": "object",
        "properties": {
            "target": {
                "type": "string",
                "description": "Hostname or IP address to trace.",
            },
            "max_hops": {
                "type": "integer",
                "description": "Maximum number of network hops.",
                "default": 8,
                "minimum": 1,
                "maximum": 30,
            },
        },
        "required": ["target"],
    }

    async def execute(
        self,
        target: str,
        max_hops: int = 8,
    ) -> dict[str, Any]:

        start_time = time.perf_counter()

        if not target or len(target) > 253:
            return self.failure_result(
                target=target,
                error="Invalid target.",
            )

        if max_hops < 1 or max_hops > 30:
            return self.failure_result(
                target=target,
                error="max_hops must be between 1 and 30.",
            )

        command = [
            "traceroute",
            "-m",
            str(max_hops),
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
                error="Traceroute timed out.",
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
                error=error_output.strip() or "Traceroute failed.",
                data={
                    "raw_output": output,
                },
                evidence=output.strip() or None,
                duration_ms=round(duration_ms, 2),
            )

        hops = []

        for line in output.splitlines():
            match = re.match(
                r"^\s*(\d+)\s+(.*)",
                line,
            )

            if not match:
                continue

            hop_number = int(match.group(1))
            hop_data = match.group(2).strip()

            if hop_data.startswith("*"):
                hops.append(
                    {
                        "hop": hop_number,
                        "responded": False,
                    }
                )
                continue

            ip_match = re.search(
                r"\(([\d.]+)\)",
                hop_data,
            )

            latency_matches = re.findall(
                r"([\d.]+)\s*ms",
                hop_data,
            )

            hop = {
                "hop": hop_number,
                "responded": True,
            }

            if ip_match:
                hop["address"] = ip_match.group(1)

            if latency_matches:
                hop["latencies_ms"] = [
                    float(value)
                    for value in latency_matches
                ]

            hops.append(hop)

        return self.success_result(
            target=target,
            data={
                "hops": hops,
                "raw_output": output,
            },
            evidence=output.strip(),
            duration_ms=round(duration_ms, 2),
        )
