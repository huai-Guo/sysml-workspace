"""Local RQ1 audit hook, also usable without pytest or backend dependencies."""

import ipaddress
import os
import sys


def audit(event, args):
    if event == "open" and isinstance(args[0], (str, bytes, os.PathLike)):
        path = os.fsdecode(args[0]).lower()
        if any(
            name in path
            for name in (
                "split2a_blind_sysmbench",
                "split2b_blind_revise",
                "split1_dev_val",
            )
        ):
            raise PermissionError("RQ1 isolation: held-out input access forbidden")
        mode = args[1] or ""
        flags = args[2] if len(args) > 2 else 0
        writing = any(c in mode for c in "wax+") or bool(
            flags & (os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC | os.O_APPEND)
        )
        if path.endswith("coder2_filled.csv") and writing:
            raise PermissionError("RQ1 isolation: independent human ratings reserved")
    if event in ("socket.connect", "socket.getaddrinfo"):
        address = args[1] if event == "socket.connect" else (args[0],)
        if isinstance(address, tuple):
            host = address[0]
            try:
                local = ipaddress.ip_address(host).is_loopback
            except ValueError:
                local = host == "localhost"
            if not local:
                raise PermissionError(
                    "RQ1 offline verification: external connection forbidden"
                )


sys.addaudithook(audit)
