from __future__ import annotations

import asyncio
import base64
import hashlib
import json
import math
import os
import signal
import shutil
import tempfile
import time
from pathlib import Path
from typing import Any

from .contracts import SysMLDiagnostic, SysMLValidationResult
from .validator import (
    SysMLValidator,
    SysMLValidatorError,
    SysMLValidatorTimeoutError,
)


class PilotSubprocessValidator(SysMLValidator):
    """Call the pinned OMG Pilot wrapper via a warm persistent JVM daemon (with one-shot fallback)."""

    def __init__(
        self,
        tooling_dir: str | Path | None = None,
        *,
        timeout_seconds: float | None = None,
        use_daemon: bool | None = None,
    ) -> None:
        self._tooling_dir = (
            Path(tooling_dir)
            if tooling_dir is not None
            else _default_tooling_dir()
        ).resolve()
        self._timeout_seconds = (
            timeout_seconds
            if timeout_seconds is not None
            else _validator_timeout_from_env()
        )
        if (
            not math.isfinite(self._timeout_seconds)
            or self._timeout_seconds <= 0
        ):
            raise ValueError("timeout_seconds must be a finite positive number.")
        if use_daemon is None:
            env_flag = os.getenv("SYSML_AGENT_VALIDATOR_DAEMON", "1").strip().lower()
            self._use_daemon = env_flag not in {"0", "false", "no", "off"}
        else:
            self._use_daemon = use_daemon

        self._daemon_proc: asyncio.subprocess.Process | None = None
        self._daemon_loop: asyncio.AbstractEventLoop | None = None
        self._daemon_lock: asyncio.Lock | None = None

    def _get_daemon_lock(self) -> asyncio.Lock:
        loop = asyncio.get_running_loop()
        if self._daemon_loop is not loop or self._daemon_lock is None:
            self._daemon_proc = None
            self._daemon_loop = loop
            self._daemon_lock = asyncio.Lock()
        return self._daemon_lock

    async def warmup(self) -> None:
        """Pre-warm the persistent JVM + SysML v2 standard library in the background."""
        if not self._use_daemon:
            return
        lock = self._get_daemon_lock()
        async with lock:
            await self._ensure_daemon_locked()

    async def aclose(self) -> None:
        proc = self._daemon_proc
        self._daemon_proc = None
        if proc is not None and proc.returncode is None:
            await _terminate_process(proc)

    async def validate(self, source: str) -> SysMLValidationResult:
        if not source.strip():
            source_bytes = source.encode("utf-8")
            return SysMLValidationResult(
                valid=False,
                diagnostics=(
                    SysMLDiagnostic(
                        severity="error",
                        kind="syntax",
                        message="SysML source is empty.",
                        source="sysml-agent-validator",
                    ),
                ),
                source_sha256=hashlib.sha256(source_bytes).hexdigest(),
                duration_ms=0.0,
            )

        started_at = time.perf_counter()
        source_bytes = source.encode("utf-8")
        if len(source_bytes) > 128 * 1024:
            raise SysMLValidatorError("SysML source exceeds the 128 KiB limit.")
        source_sha256 = hashlib.sha256(source_bytes).hexdigest()

        # Fast path: persistent warm JVM daemon (~50-120ms vs ~4200ms cold JVM)
        if self._use_daemon and type(self)._command is PilotSubprocessValidator._command:
            try:
                return await self._validate_via_daemon(
                    source_bytes=source_bytes,
                    source_sha256=source_sha256,
                    started_at=started_at,
                )
            except (SysMLValidatorTimeoutError, asyncio.CancelledError):
                raise
            except Exception:
                # Fall back transparently to isolated one-shot subprocess if daemon pipe broke
                pass

        return await self._validate_oneshot(
            source_bytes=source_bytes,
            source_sha256=source_sha256,
            started_at=started_at,
        )

    async def _ensure_daemon_locked(self) -> asyncio.subprocess.Process:
        if self._daemon_proc is not None and self._daemon_proc.returncode is None:
            return self._daemon_proc

        process_options: dict[str, Any] = {"limit": 8 * 1024 * 1024}
        if os.name != "nt":
            process_options["start_new_session"] = True

        proc = await asyncio.create_subprocess_exec(
            *self._daemon_command(),
            stdin=asyncio.subprocess.PIPE,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.DEVNULL,
            **process_options,
        )
        try:
            assert proc.stdout is not None
            ready_line = await asyncio.wait_for(
                proc.stdout.readline(),
                timeout=self._timeout_seconds,
            )
            if not ready_line:
                raise SysMLValidatorError("Validator daemon exited before ready handshake.")
            handshake = json.loads(ready_line.decode("utf-8", errors="replace").strip())
            if handshake.get("status") != "ready":
                raise SysMLValidatorError(f"Unexpected daemon handshake: {handshake}")
        except asyncio.TimeoutError as exc:
            await _terminate_process(proc)
            raise SysMLValidatorTimeoutError(
                f"OMG Pilot validator daemon startup exceeded {self._timeout_seconds:g}s."
            ) from exc
        except BaseException:
            await _terminate_process(proc)
            raise

        self._daemon_proc = proc
        return proc

    async def _validate_via_daemon(
        self,
        *,
        source_bytes: bytes,
        source_sha256: str,
        started_at: float,
    ) -> SysMLValidationResult:
        lock = self._get_daemon_lock()
        async with lock:
            proc = await self._ensure_daemon_locked()
            assert proc.stdin is not None and proc.stdout is not None
            req_line = (
                json.dumps(
                    {"source_base64": base64.b64encode(source_bytes).decode("ascii")},
                    separators=(",", ":"),
                )
                + "\n"
            ).encode("utf-8")

            try:
                proc.stdin.write(req_line)
                await proc.stdin.drain()
                resp_bytes = await asyncio.wait_for(
                    proc.stdout.readline(),
                    timeout=self._timeout_seconds,
                )
            except asyncio.TimeoutError as exc:
                self._daemon_proc = None
                await _terminate_process(proc)
                raise SysMLValidatorTimeoutError(
                    "OMG Pilot validator exceeded its "
                    f"{self._timeout_seconds:g}s per-call timeout."
                ) from exc
            except asyncio.CancelledError:
                self._daemon_proc = None
                await _terminate_process(proc)
                raise
            except BaseException:
                self._daemon_proc = None
                await _terminate_process(proc)
                raise

            if not resp_bytes:
                self._daemon_proc = None
                await _terminate_process(proc)
                raise SysMLValidatorError("Validator daemon closed stdout unexpectedly.")

            raw = resp_bytes.decode("utf-8", errors="replace").strip()
            revisions = _load_validator_revisions(self._tooling_dir)
            duration_ms = (time.perf_counter() - started_at) * 1000
            return parse_validation_payload(
                raw,
                validator_revision=revisions[0],
                library_revision=revisions[1],
                source_sha256=source_sha256,
                duration_ms=duration_ms,
            )

    async def _validate_oneshot(
        self,
        *,
        source_bytes: bytes,
        source_sha256: str,
        started_at: float,
    ) -> SysMLValidationResult:
        fd, temp_name = tempfile.mkstemp(
            prefix="sysml-agent-",
            suffix=".sysml",
        )
        os.close(fd)
        temp_path = Path(temp_name)
        process: asyncio.subprocess.Process | None = None

        try:
            # Write the exact UTF-8 bytes whose hash is returned to the caller.
            temp_path.write_bytes(source_bytes)
            process_options = {}
            if os.name != "nt":
                process_options["start_new_session"] = True
            process = await asyncio.create_subprocess_exec(
                *self._command(temp_path),
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                **process_options,
            )
            try:
                stdout_bytes, stderr_bytes = await asyncio.wait_for(
                    _bounded_output(process),
                    timeout=self._timeout_seconds,
                )
            except asyncio.TimeoutError as exc:
                await _terminate_process(process)
                raise SysMLValidatorTimeoutError(
                    "OMG Pilot validator exceeded its "
                    f"{self._timeout_seconds:g}s per-call timeout."
                ) from exc
            except asyncio.CancelledError:
                await _terminate_process(process)
                raise

            stdout = stdout_bytes.decode(
                "utf-8",
                errors="replace",
            ).strip()

            if process.returncode not in {0, 1}:
                raise SysMLValidatorError(
                    f"OMG Pilot validator failed with exit code {process.returncode}."
                )

            revisions = _load_validator_revisions(self._tooling_dir)
            duration_ms = (time.perf_counter() - started_at) * 1000
            result = parse_validation_payload(
                stdout,
                validator_revision=revisions[0],
                library_revision=revisions[1],
                source_sha256=source_sha256,
                duration_ms=duration_ms,
            )
            expected_exit_code = 0 if result.valid else 1
            if process.returncode != expected_exit_code:
                raise SysMLValidatorError(
                    "OMG Pilot exit code does not match its JSON result: "
                    f"exit={process.returncode}, valid={result.valid}."
                )
            return result
        finally:
            if process is not None and process.returncode is None:
                await _terminate_process(process)
            temp_path.unlink(missing_ok=True)

    def _runtime_paths(self) -> tuple[str, Path, Path, Path]:
        pilot_version = _load_pilot_version(self._tooling_dir)
        bundle = self._tooling_dir.parent.parent / ".tools" / f"sysml-pilot-{pilot_version}" / "sysml"
        classes = self._tooling_dir / "build" / "classes"
        jars = sorted(bundle.glob("jupyter-sysml-kernel-*-all.jar"))
        executable = shutil.which("java")
        if not executable or not jars or not classes.is_dir() or not (bundle / "sysml.library").is_dir():
            raise SysMLValidatorError("Pilot runtime is unavailable; run the validator bootstrap first.")
        return executable, classes, jars[0], bundle / "sysml.library"

    def _daemon_command(self) -> list[str]:
        executable, classes, jar, library_dir = self._runtime_paths()
        return [
            executable,
            "-Xmx512m",
            "-XX:MaxMetaspaceSize=256m",
            "-XX:+ExitOnOutOfMemoryError",
            "-Dfile.encoding=UTF-8",
            "-cp",
            os.pathsep.join((str(classes), str(jar))),
            "io.github.huaiguo.sysmlvalidator.ValidatorMain",
            "--library",
            str(library_dir),
            "--daemon",
        ]

    def _command(self, source_path: Path) -> list[str]:
        # Execute Java directly so timeout/cancellation always owns the JVM.
        executable, classes, jar, library_dir = self._runtime_paths()
        return [
            executable,
            "-Xmx512m",
            "-XX:MaxMetaspaceSize=256m",
            "-XX:+ExitOnOutOfMemoryError",
            "-Dfile.encoding=UTF-8",
            "-cp",
            os.pathsep.join((str(classes), str(jar))),
            "io.github.huaiguo.sysmlvalidator.ValidatorMain",
            "--library",
            str(library_dir),
            "--file",
            str(source_path),
        ]


def parse_validation_payload(
    raw: str,
    *,
    validator_revision: str | None = None,
    library_revision: str | None = None,
    source_sha256: str | None = None,
    duration_ms: float | None = None,
) -> SysMLValidationResult:
    if not raw:
        raise SysMLValidatorError(
            "Validator returned empty stdout."
        )

    try:
        payload = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise SysMLValidatorError(
            f"Validator stdout was not JSON: {raw[:500]}"
        ) from exc

    if not isinstance(payload, dict):
        raise SysMLValidatorError(
            "Validator JSON payload must be an object."
        )

    diagnostics_raw = payload.get("diagnostics")
    if not isinstance(diagnostics_raw, list):
        raise SysMLValidatorError(
            "Validator diagnostics must be a list."
        )

    diagnostics = tuple(
        _parse_diagnostic(item)
        for item in diagnostics_raw
    )
    validator = payload.get("validator")
    validator = (
        validator
        if isinstance(validator, dict)
        else {}
    )

    valid = payload.get("valid")
    if not isinstance(valid, bool):
        raise SysMLValidatorError(
            "Validator payload is missing boolean valid."
        )
    if any(d.kind == "internal" for d in diagnostics):
        raise SysMLValidatorError("Validator reported an internal failure.")
    if valid and any(d.severity == "error" for d in diagnostics):
        raise SysMLValidatorError("Validator success contradicts error diagnostics.")
    model = payload.get("model")
    if model is not None and (not valid or not isinstance(model, dict)
            or model.get("schema_version") != "1" or not isinstance(model.get("entities"), list)
            or not isinstance(model.get("relations"), list)):
        raise SysMLValidatorError("Invalid semantic model payload.")

    partial_model = payload.get("partial_model")
    if partial_model is not None and (
        not isinstance(partial_model, dict)
        or partial_model.get("schema_version") != "1"
        or not isinstance(partial_model.get("entities"), list)
        or not isinstance(partial_model.get("relations"), list)
    ):
        partial_model = None

    return SysMLValidationResult(
        valid=valid,
        diagnostics=diagnostics,
        validator_name=_optional_str(
            validator.get("name")
        ),
        validator_version=_optional_str(
            validator.get("version")
        ),
        validator_tag=_optional_str(
            validator.get("tag")
        ),
        validator_revision=validator_revision,
        library_revision=library_revision,
        source_sha256=source_sha256,
        duration_ms=duration_ms,
        semantic_model=model,
        partial_model=partial_model,
    )


async def _bounded_output(process: asyncio.subprocess.Process) -> tuple[bytes, bytes]:
    async def read(stream, limit):
        chunks = bytearray()
        while block := await stream.read(65536):
            chunks.extend(block)
            if len(chunks) > limit:
                raise SysMLValidatorError("Validator output exceeds its size limit.")
        return bytes(chunks)
    readers = [asyncio.create_task(read(process.stdout, 4 * 1024 * 1024)),
               asyncio.create_task(read(process.stderr, 512 * 1024))]
    try:
        stdout, stderr = await asyncio.gather(*readers)
        await process.wait()
        return stdout, stderr
    finally:
        for reader in readers:
            reader.cancel()
        await asyncio.gather(*readers, return_exceptions=True)


def _parse_diagnostic(value: Any) -> SysMLDiagnostic:
    if not isinstance(value, dict):
        raise SysMLValidatorError(
            "Validator diagnostic must be an object."
        )

    severity = value.get("severity")
    kind = value.get("kind")
    message = value.get("message")

    if severity not in {
        "error",
        "warning",
        "info",
        "ignore",
    }:
        raise SysMLValidatorError(
            f"Unsupported diagnostic severity: {severity}"
        )
    if kind not in {
        "syntax",
        "semantic",
        "internal",
    }:
        raise SysMLValidatorError(
            f"Unsupported diagnostic kind: {kind}"
        )
    if not isinstance(message, str):
        raise SysMLValidatorError(
            "Diagnostic message must be a string."
        )

    return SysMLDiagnostic(
        severity=severity,
        kind=kind,
        message=message,
        line=_optional_int(value.get("line")),
        column=_optional_int(value.get("column")),
        offset=_optional_int(value.get("offset")),
        length=_optional_int(value.get("length")),
        code=_optional_str(value.get("code")),
        source=(
            _optional_str(value.get("source"))
            or "omg-pilot"
        ),
    )


def _default_tooling_dir() -> Path:
    configured = os.getenv(
        "SYSML_AGENT_VALIDATOR_DIR"
    )
    if configured:
        return Path(configured)

    candidate = (
        Path.cwd()
        / "tooling"
        / "sysml-validator"
    )
    if candidate.exists():
        return candidate

    raise SysMLValidatorError(
        "Validator tooling directory was not found. "
        "Run from the repository root or set "
        "SYSML_AGENT_VALIDATOR_DIR."
    )


def _validator_timeout_from_env() -> float:
    raw = os.getenv("SYSML_AGENT_VALIDATOR_TIMEOUT_SECONDS", "60")
    try:
        timeout_seconds = float(raw)
    except ValueError as exc:
        raise ValueError(
            "SYSML_AGENT_VALIDATOR_TIMEOUT_SECONDS must be numeric."
        ) from exc
    return timeout_seconds


def _load_validator_revisions(tooling_dir: Path) -> tuple[str, str]:
    lock_path = tooling_dir / "upstream.lock.json"
    try:
        lock = json.loads(lock_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise SysMLValidatorError(
            f"Could not read pinned validator metadata: {lock_path}"
        ) from exc

    if not isinstance(lock, dict):
        raise SysMLValidatorError(
            "Pinned validator metadata must be a JSON object."
        )
    validator_revision = _optional_str(lock.get("commit"))
    library_revision = _optional_str(
        lock.get("libraryCommit") or lock.get("commit")
    )
    if not validator_revision or not library_revision:
        raise SysMLValidatorError(
            "Pinned validator metadata is missing validator/library revisions."
        )
    return validator_revision, library_revision


def _load_pilot_version(tooling_dir: Path) -> str:
    lock_path = tooling_dir / "upstream.lock.json"
    try:
        lock = json.loads(lock_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise SysMLValidatorError(
            f"Could not read pinned validator metadata: {lock_path}"
        ) from exc

    if not isinstance(lock, dict):
        raise SysMLValidatorError(
            "Pinned validator metadata must be a JSON object."
        )
    pilot_version = _optional_str(lock.get("pilotVersion"))
    if not pilot_version:
        raise SysMLValidatorError(
            "Pinned validator metadata is missing pilotVersion."
        )
    return pilot_version


async def _terminate_process(
    process: asyncio.subprocess.Process,
) -> None:
    if process.returncode is not None:
        return
    if os.name == "nt":
        taskkill = shutil.which("taskkill")
        if taskkill:
            try:
                killer = await asyncio.create_subprocess_exec(
                    taskkill,
                    "/PID",
                    str(process.pid),
                    "/T",
                    "/F",
                    stdout=asyncio.subprocess.DEVNULL,
                    stderr=asyncio.subprocess.DEVNULL,
                )
                await killer.wait()
            except OSError:
                pass
    else:
        try:
            os.killpg(process.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass

    if process.returncode is None:
        try:
            process.kill()
        except ProcessLookupError:
            pass
    await process.wait()


def _optional_int(value: Any) -> int | None:
    return value if type(value) is int else None


def _optional_str(value: Any) -> str | None:
    return value if isinstance(value, str) else None
