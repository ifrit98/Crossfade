"""Run: one execution attempt and its typed result. execute() and replay().

Invariants: CF-08/09 (uncertainty and forward-check are typed states, never defaulted to a pass),
CF-10 (every run resolves to inputs, op version, code rev, env lock), CF-11 (failures persisted,
retries linked), CF-12 (outputs published before the run that references them), CF-13 (origin).

The operation runs in a child process under optional limits. Installed packs are a trust boundary,
not a sandbox: the child limits time and memory, not what the pack may touch.
"""

from __future__ import annotations

import hashlib
import importlib
import json
import os
import re
import signal
import subprocess
import sys
import traceback
import uuid
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from crossfade.packs import Operation, RegistryError, RunContext, assess
from crossfade.records import Record, Store
from crossfade.tasks import TaskSpec


class NotSupported(RuntimeError):
    """execute() refused to start because assess was not `supported`."""


class ReplayMismatch(RuntimeError):
    pass


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Quantity(_Strict):
    value: float
    units: str
    origin: Literal["upstream_asserted", "computed", "inferred"]


class ForwardCheck(_Strict):
    status: Literal["passed", "failed", "unavailable", "not_applicable"]
    residual: float | None = None
    threshold: float | None = None
    in_sample: bool | None = None


class Uncertainty(_Strict):
    kind: Literal[
        "posterior",
        "confidence_interval",
        "predictive_interval",
        "ensemble_summary",
        "unavailable",
        "not_applicable",
    ]
    estimand: str | None = None
    method: str | None = None
    version: str | None = None
    validated_on: list[dict[str, Any]] = []
    conditional_on_plugin: str | None = None
    payload_ref: str | None = None


class Result(_Strict):
    quantities: dict[str, Quantity] = {}
    outputs: list[str] = []
    answer: Literal["complete", "partial", "abstained", "unsupported"]
    applicability: Literal["in_scope", "out_of_scope", "unknown"] = "unknown"
    forward_check: ForwardCheck = ForwardCheck(status="unavailable")
    uncertainty: Uncertainty = Uncertainty(kind="unavailable")
    alternatives: list[dict[str, Any]] = []
    diagnostics: dict[str, Any] = {}


class Run(_Strict):
    schema_version: Literal[1, 2] = 1
    run_id: str
    task_id: str
    task_version: str
    task_hash: str | None = Field(default=None, pattern=r"^[0-9a-f]{64}$")
    op_id: str
    op_version: str
    inputs: list[str]
    params: dict[str, Any]
    assumptions_used: list[str] = []
    code_rev: str
    env_lock_hash: str
    seed: int | None = None
    path: Literal["reference", "learned", "output_only", "diagnostic"]
    started_at: datetime
    finished_at: datetime | None = None
    status: Literal["succeeded", "failed", "cancelled"]
    attempt_of: str | None = None
    error: str | None = None
    result: Result | None = None

    @model_validator(mode="after")
    def _require_snapshot(self):
        if self.schema_version == 2 and self.task_hash is None:
            raise ValueError("schema v2 requires a task hash")
        return self


class WorkerLimits(_Strict):
    """Limits on the worker process; None means no limit. The values are open (PRD-W0)."""

    wall_seconds: float | None = Field(default=None, gt=0)  # the child's whole life, imports too
    memory_bytes: int | None = Field(default=None, gt=0)  # address space, as RLIMIT_AS


# Git substitutes this value for commit archives only (see .gitattributes).
_ARCHIVE_REVISION = "$Format:%H$"


def _code_rev() -> str:
    root = Path(__file__).resolve().parents[1]
    if not (root / ".git").exists():
        return _ARCHIVE_REVISION if re.fullmatch(r"[0-9a-f]{40}", _ARCHIVE_REVISION) else "unknown"
    try:
        rev = subprocess.run(
            ["git", "rev-parse", "--short", "HEAD"],
            cwd=root,
            capture_output=True,
            text=True,
            check=True,
        ).stdout.strip()
        dirty = subprocess.run(
            ["git", "status", "--porcelain"], cwd=root, capture_output=True, text=True, check=True
        ).stdout.strip()
        return f"dirty:{rev}" if dirty else rev
    except Exception:
        return "unknown"


def _env_lock_hash() -> str:
    try:
        frozen = subprocess.run(
            [sys.executable, "-m", "pip", "freeze"], capture_output=True, text=True, check=True
        ).stdout
    except Exception:
        frozen = sys.version
    return hashlib.sha256(frozen.encode()).hexdigest()


def _path_for(op: Operation, record: Record, task: TaskSpec) -> str:
    if record.kind == "summary":
        return "output_only"
    return "learned" if op.is_model else "reference"


def _archive_task(store: Store, task: TaskSpec, scratch: Path) -> str:
    content = json.dumps(
        task.model_dump(mode="json"), sort_keys=True, separators=(",", ":")
    ).encode()
    digest = hashlib.sha256(content).hexdigest()
    path = store.root / "tasks" / f"{digest}.json"
    path.parent.mkdir(exist_ok=True)
    if path.exists():
        if path.read_bytes() != content:
            raise ReplayMismatch(f"{digest}: archived task digest mismatch")
    else:
        tmp = scratch / "task.json"
        tmp.write_bytes(content)
        os.replace(tmp, path)
    return digest


def _persist_run(store: Store, run: Run) -> None:
    """Write the run JSON via temp file and atomic rename, then the index row. Outputs were
    already published by the run context, so a crash before this leaves orphan outputs, never a
    run referencing missing outputs (CF-12)."""
    path = store.root / "runs" / f"{run.run_id}.json"
    tmp = store.root / "tmp" / f"{run.run_id}.json"
    tmp.write_text(run.model_dump_json(indent=1))
    os.replace(tmp, path)
    store.db.execute(
        "INSERT OR REPLACE INTO runs VALUES (?,?,?,?,?)",
        (run.run_id, run.task_id, run.op_id, run.status, str(path)),
    )
    store.db.commit()


def _pack_of(op: Operation) -> str:
    """The imported pack module whose OPERATIONS holds this op, for the worker to import."""
    for name, mod in list(sys.modules.items()):
        ops = getattr(mod, "__dict__", {}).get("OPERATIONS")
        if isinstance(ops, list | tuple) and any(o is op for o in ops):
            return name
    raise RegistryError(f"{op.op_id}: not listed in any imported pack's OPERATIONS")


# The child takes the parent's sys.path first, so it imports the same code as the parent.
_BOOT = (
    "import json, sys; job = json.load(sys.stdin); sys.path[:] = job['sys_path']; "
    "from crossfade.runs import _worker; _worker(job)"
)


def _limit_memory(nbytes: int) -> None:
    try:
        import resource

        resource.setrlimit(resource.RLIMIT_AS, (nbytes, resource.getrlimit(resource.RLIMIT_AS)[1]))
    except (ImportError, ValueError, OSError) as e:  # never run unlimited instead
        raise RuntimeError(f"memory limit memory_bytes={nbytes} could not be set: {e}") from e


def _worker(job: dict[str, Any]) -> None:
    """Child process: apply the memory limit, import the op from its pack as registry() does,
    run it, and write {"result": ...} or {"error": ...} to result.json in the scratch dir."""
    scratch, mem = Path(job["scratch"]), job["memory_bytes"]
    try:
        if mem is not None:
            _limit_memory(mem)
        op = next(
            o for o in importlib.import_module(job["pack"]).OPERATIONS if o.op_id == job["op_id"]
        )
        ctx = RunContext(Store(Path(job["store"])), job["seed"], scratch, job["run_id"])
        task, record = TaskSpec.model_validate(job["task"]), Record.model_validate(job["record"])
        params = op.params_model.model_validate_json(job["params"], by_name=True)
        result = op.run(task, record, params, ctx)
        result = Result.model_validate(result.model_dump() | {"outputs": ctx.outputs})
        out = {"result": result.model_dump(mode="json")}
    except Exception as e:  # noqa: BLE001 - any op failure is a failed run, persisted
        limited = isinstance(e, MemoryError) and mem is not None
        note = f"under memory limit memory_bytes={mem}: " if limited else ""
        out = {"error": f"{note}{type(e).__name__}: {e}\n{traceback.format_exc()}"}
    tmp = scratch / "result.json.tmp"
    tmp.write_text(json.dumps(out))
    os.replace(tmp, scratch / "result.json")


def _work(job: dict[str, Any], wall_seconds: float | None) -> tuple[Result | None, str | None]:
    """Run the worker in a child process. Returns (result, None) or (None, why it failed)."""
    proc = subprocess.Popen([sys.executable, "-c", _BOOT], stdin=subprocess.PIPE)
    try:
        proc.communicate(json.dumps(job).encode(), timeout=wall_seconds)
    except subprocess.TimeoutExpired:
        return None, f"wall-clock limit wall_seconds={wall_seconds} exceeded; worker killed"
    finally:
        if proc.poll() is None:  # timed out, or the parent was interrupted
            proc.kill()
            proc.wait()
    reply = Path(job["scratch"]) / "result.json"
    out = json.loads(reply.read_text()) if reply.exists() else {}
    if "error" in out:
        return None, out["error"]
    rc = proc.returncode
    if rc == 0 and "result" in out:
        return Result.model_validate(out["result"]), None
    how = f"exit code {rc}"
    if rc < 0:
        how = "signal " + next((s.name for s in signal.Signals if s == -rc), str(-rc))
    return None, f"worker exited {'after writing its result' if out else 'without a result'}: {how}"


def execute(
    store: Store,
    task: TaskSpec,
    op: Operation,
    record: Record,
    params: dict[str, Any],
    seed: int | None = None,
    attempt_of: str | None = None,
    limits: WorkerLimits | None = None,
) -> Run:
    """Assess, then run the op in a child process under `limits`, then publish. Every worker
    failure (an exception, the wall-clock limit, the child's death) is a persisted failed run."""
    a = assess(op, task, record, params)
    if a.status != "supported":
        raise NotSupported(f"{op.op_id} on {record.id}: {a.status}: {a.reasons} {a.missing}")
    limits = limits or WorkerLimits()
    pack = _pack_of(op)
    run_id = "run_" + uuid.uuid4().hex
    scratch = store.root / "tmp" / run_id
    scratch.mkdir(parents=True, exist_ok=True)
    base = dict(
        schema_version=2,
        task_hash=_archive_task(store, task, scratch),
        run_id=run_id,
        task_id=task.task_id,
        task_version=task.version,
        op_id=op.op_id,
        op_version=op.version,
        inputs=[record.id],
        params=params,
        seed=seed,
        code_rev=_code_rev(),
        env_lock_hash=_env_lock_hash(),
        path=_path_for(op, record, task),
        started_at=datetime.now(UTC),
        attempt_of=attempt_of,
        assumptions_used=[k for k, v in task.params.items() if v.is_assumption and k in params],
    )
    job = {
        "sys_path": sys.path,
        "store": str(store.root),
        "pack": pack,
        "op_id": op.op_id,
        "task": task.model_dump(mode="json"),
        "record": record.model_dump(mode="json"),
        # pydantic's JSON round trip of what the caller set (by field name, Json fields kept as
        # JSON strings); defaults come from the child's own model, as they did in the parent
        "params": op.params_model.model_validate(params).model_dump_json(
            round_trip=True, exclude_unset=True
        ),
        "seed": seed,
        "run_id": run_id,
        "scratch": str(scratch),
        "memory_bytes": limits.memory_bytes,
    }
    try:
        result, error = _work(job, limits.wall_seconds)
    except Exception as e:  # noqa: BLE001 - starting the worker or reading its reply failed
        result, error = None, f"worker transport: {type(e).__name__}: {e}\n{traceback.format_exc()}"
    if error is None:
        run = Run(**base, status="succeeded", finished_at=datetime.now(UTC), result=result)
    else:
        run = Run(**base, status="failed", finished_at=datetime.now(UTC), error=error)
    _persist_run(store, run)
    return run


def load_run(store: Store, run_id: str) -> Run:
    run = Run.model_validate_json((store.root / "runs" / f"{run_id}.json").read_bytes())
    if run.run_id != run_id:
        raise ReplayMismatch(f"{run_id}: stored run identity differs ({run.run_id})")
    return run


def load_run_task(store: Store, run: Run) -> TaskSpec:
    """Resolve the executed task, checking its identity and the v2 snapshot digest."""
    if run.task_hash is None:  # schema v1 recorded the installed task's name and version only
        from crossfade.tasks import load

        task = load(_task_path(run.task_id, run.task_version))
    else:
        content = (store.root / "tasks" / f"{run.task_hash}.json").read_bytes()
        if hashlib.sha256(content).hexdigest() != run.task_hash:
            raise ReplayMismatch(f"{run.run_id}: archived task digest mismatch")
        task = TaskSpec.model_validate_json(content)
    if (task.task_id, task.version) != (run.task_id, run.task_version):
        raise ReplayMismatch(f"{run.run_id}: task identity mismatch")
    return task


def replay(store: Store, run_id: str, reg: dict[str, Operation]) -> Run:
    """Re-execute with the same inputs, params and seed; compare outputs by the op's contract.
    Only exact replay is defined: an op of any other determinism is refused before it runs."""
    prior = load_run(store, run_id)
    op = reg[prior.op_id]
    if op.version != prior.op_version:
        raise ReplayMismatch(f"{prior.op_id}: version {op.version} != recorded {prior.op_version}")
    if op.determinism != "exact":
        raise NotImplementedError(
            f"{prior.op_id}: determinism {op.determinism!r}: the tolerance comparison is not "
            "defined yet (open in PRD-W0), so the run is not replayed"
        )
    task = load_run_task(store, prior)
    record = store.get(prior.inputs[0])
    if prior.status == "succeeded" and prior.result:
        for output in prior.result.outputs:
            store.get(output)
    new = execute(store, task, op, record, prior.params, seed=prior.seed, attempt_of=run_id)
    if prior.status == "succeeded":
        verify_exact_result(store, prior, new)
    return new


def verify_exact_result(store: Store, prior: Run, new: Run) -> None:
    """Verify the entire typed result, including ordered output record identities."""
    ids = f"{prior.run_id} -> {new.run_id}"
    if (
        prior.status != "succeeded"
        or new.status != "succeeded"
        or not prior.result
        or not new.result
    ):
        raise ReplayMismatch(f"{ids}: cannot verify results ({prior.status}, {new.status})")
    before, after = prior.result.model_dump(mode="json"), new.result.model_dump(mode="json")
    changed = [
        k
        for k in before
        if json.dumps(before[k], sort_keys=True) != json.dumps(after[k], sort_keys=True)
    ]
    if changed:
        raise ReplayMismatch(f"{ids}: exact result differs in {', '.join(changed)}")
    for output in new.result.outputs:
        store.get(output)


def _task_path(task_id: str, version: str) -> str:
    from pathlib import Path

    here = Path(__file__).resolve().parents[1] / "tasks"
    return str(here / f"{task_id}.v{version}.yaml")
