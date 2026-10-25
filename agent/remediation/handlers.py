
"""Allowlisted DNS diagnostics and guarded DNS-cache remediation."""

import asyncio
import ipaddress
import re
import shutil
import socket
from typing import Any


class RemediationHandler:
    """Run explicitly allowlisted DNS actions."""

    ALLOWED_ACTIONS = {"dns_lookup", "flush_dns_cache"}

    HOSTNAME_LABEL = re.compile(
        r"^[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?$"
    )

    async def execute(
        self,
        action: str,
        target: str,
    ) -> dict[str, Any]:
        if action not in self.ALLOWED_ACTIONS:
            raise ValueError("Action is not allowlisted.")

        if action == "flush_dns_cache":
            return await self._flush_dns_cache()

        return await self._dns_lookup(target)

    async def _dns_lookup(self, target: str) -> dict[str, Any]:
        if not isinstance(target, str) or not target.strip():
            raise ValueError("A target hostname is required.")

        target = target.strip().rstrip(".")

        if len(target) > 253:
            raise ValueError("Hostname is too long.")

        try:
            ipaddress.ip_address(target)
        except ValueError:
            pass
        else:
            raise ValueError("Target must be a hostname, not an IP address.")

        if any(
            not self.HOSTNAME_LABEL.fullmatch(label)
            for label in target.split(".")
        ):
            raise ValueError("Target hostname is invalid.")

        try:
            results = await asyncio.wait_for(
                asyncio.get_running_loop().getaddrinfo(
                    target,
                    None,
                    type=socket.SOCK_STREAM,
                ),
                timeout=5.0,
            )
        except asyncio.TimeoutError as exc:
            raise RuntimeError("DNS lookup timed out.") from exc
        except socket.gaierror as exc:
            raise RuntimeError("DNS lookup failed.") from exc

        addresses = sorted({item[4][0] for item in results})

        return {
            "status": "completed",
            "action": "dns_lookup",
            "target": target,
            "addresses": addresses,
            "message": (
                "Read-only DNS lookup completed; "
                "no system changes were made."
            ),
        }

    async def _flush_dns_cache(self) -> dict[str, Any]:
        """Flush only a verified supported cache; never alter resolver config."""

        if shutil.which("resolvectl"):
            try:
                process = await asyncio.create_subprocess_exec(
                    "resolvectl",
                    "flush-caches",
                    stdout=asyncio.subprocess.PIPE,
                    stderr=asyncio.subprocess.PIPE,
                )
                _, stderr = await asyncio.wait_for(
                    process.communicate(),
                    timeout=5.0,
                )
            except asyncio.TimeoutError as exc:
                raise RuntimeError(
                    "DNS-cache flush timed out."
                ) from exc

            if process.returncode != 0:
                raise RuntimeError(
                    "DNS-cache flush failed: "
                    + stderr.decode(errors="replace").strip()
                )

            return {
                "status": "completed",
                "action": "flush_dns_cache",
                "message": "DNS cache flushed successfully.",
            }

        # Do not install services or edit /etc/resolv.conf automatically.
        raise RuntimeError(
            "No supported DNS-cache flush utility is available. "
            "No system changes were made."
        )

