import asyncio
import re
import time
from typing import Any

from tools.common.base import DiagnosticTool


class DNSLookupTool(DiagnosticTool):
    name = "dns_lookup"
    description = "Resolves a domain name using DNS."

    input_schema = {
        "type": "object",
        "properties": {
            "target": {
                "type": "string",
                "description": "Domain name to resolve.",
            },
            "record_type": {
                "type": "string",
                "description": "DNS record type to query.",
                "enum": ["A", "AAAA", "MX", "NS", "TXT", "CNAME"],
                "default": "A",
            },
        },
        "required": ["target"],
    }

    async def execute(
        self,
        target: str,
        record_type: str = "A",
    ) -> dict[str, Any]:

        start_time = time.perf_counter()

        if not target or len(target) > 253:
            return self.failure_result(
                target=target,
                error="Invalid domain.",
            )

        allowed_types = {
            "A",
            "AAAA",
            "MX",
            "NS",
            "TXT",
            "CNAME",
        }

        record_type = record_type.upper()

        if record_type not in allowed_types:
            return self.failure_result(
                target=target,
                error=f"Unsupported record type: {record_type}",
            )

        command = [
            "dig",
            "+short",
            target,
            record_type,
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
                target=target,
                error="DNS lookup timed out.",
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
                error=error_output or "DNS lookup failed.",
                data={
                    "raw_output": output,
                },
                evidence=output or None,
                duration_ms=round(duration_ms, 2),
            )

        records = [
            line.strip()
            for line in output.splitlines()
            if line.strip()
        ]

        success = bool(records)

        return self.success_result(
            target=target,
            data={
                "record_type": record_type,
                "records": records,
                "raw_output": output,
            },
            evidence=output or "No DNS records found.",
            duration_ms=round(duration_ms, 2),
        )
