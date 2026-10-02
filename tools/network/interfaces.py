import asyncio
import json
import time
from typing import Any

from tools.common.base import DiagnosticTool


class InterfaceTool(DiagnosticTool):
    name = "interfaces"
    description = "Lists network interfaces, states, and IP addresses."

    input_schema = {
        "type": "object",
        "properties": {},
    }

    async def execute(self) -> dict[str, Any]:

        start_time = time.perf_counter()

        command = [
            "ip",
            "-j",
            "addr",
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
                error="Interface inspection timed out.",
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
                or "Failed to inspect interfaces.",
                data={
                    "raw_output": output,
                },
                evidence=output.strip() or None,
                duration_ms=round(duration_ms, 2),
            )

        try:
            interfaces = json.loads(output)
        except json.JSONDecodeError:
            return self.failure_result(
                error="Failed to parse ip JSON output.",
                evidence=output.strip() or None,
                duration_ms=round(duration_ms, 2),
            )

        results = []

        for interface in interfaces:
            addresses = []

            for address in interface.get("addr_info", []):
                local = address.get("local")
                prefix = address.get("prefixlen")

                if local:
                    addresses.append(
                        f"{local}/{prefix}"
                        if prefix is not None
                        else local
                    )

            results.append(
                {
                    "name": interface.get("ifname"),
                    "state": interface.get("operstate"),
                    "mtu": interface.get("mtu"),
                    "addresses": addresses,
                }
            )

        return self.success_result(
            data={
                "interfaces": results,
                "raw_output": output,
            },
            evidence=output.strip(),
            duration_ms=round(duration_ms, 2),
        )
