"""W0 increments 4-6: execute, replay, T0 and summary runs, the subprocess worker.
PRD-W0 AT-01, 02, 03, 04, 05, 06, 10, 11, 12, 13, 19, 22, 23, 24, 27.

AT-04 and AT-05 value checks happen at run time (answer=unsupported), because assess never
opens the payload (contract 01 section 3). Parameter checks (negative reference) are at assess.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from datetime import date
from decimal import Decimal
from pathlib import Path
from subprocess import Popen

import numpy as np
import pytest
from conftest import profile_dataset, profile_manifest
from pydantic import BaseModel, ValidationError

from crossfade import runs as runs_mod
from crossfade.packs import Assessment, RegistryError, registry
from crossfade.records import ureg
from crossfade.runs import Run, WorkerLimits, execute, replay
from crossfade.tasks import load

ROOT = Path(__file__).resolve().parents[1]
REG = registry(ROOT / "crossfade.toml")
T0 = load(ROOT / "tasks" / "profile.weighted_rms_width.v0.1.yaml")
SUMMARY = load(ROOT / "tasks" / "summary.compare.v0.1.yaml")
GOLDEN = json.loads((ROOT / "fixtures" / "t0_golden.json").read_text())
T0_OP = REG["profile.weighted_rms_width"]
REF = {"reference_time": 2.0, "reference_time_units": "ms"}
MEM = 2**31  # a test value only; the limit values are open (PRD-W0)

# A pack whose operations misbehave in the worker. The worker imports it by name, so it lives in
# a directory on sys.path rather than in this module.
MISBEHAVING_PACK = """
import atexit, datetime, os, signal, time
from pydantic import BaseModel, ConfigDict, Field, Json
from crossfade.packs import Assessment
from crossfade.runs import Result

class Params(BaseModel):
    model_config = ConfigDict(extra="forbid")
    nbytes: int = 0

class TypedParams(BaseModel):  # types whose plain JSON dump doesn't validate back
    model_config = ConfigDict(extra="forbid", strict=True)
    day: datetime.date = datetime.date(2026, 1, 1)
    pair: tuple[int, int] = (0, 0)
    blob: Json[list[int]] = "[]"
    width: float = Field(default=0.0, alias="Width")

def raises(params, ctx):
    raise RuntimeError("worker exploded")

def hangs(params, ctx):
    time.sleep(3600)

def publishes_then_dies(params, ctx):
    manifest = {"kind": "summary", "source_system": "test", "capability_label": "C0"}
    ctx.put({"run": ctx.run_id}, manifest)
    os.kill(os.getpid(), signal.SIGKILL)

def exits(params, ctx):
    os._exit(3)

def allocates(params, ctx):
    bytes(params.nbytes)

def returns_malformed(params, ctx):
    return Result.model_construct(answer="bogus")  # skips validation

def garbles_reply(params, ctx):
    (ctx.scratch / "result.json").write_text("{not json")
    os._exit(0)

def echoes(params, ctx):
    return Result(answer="partial", diagnostics={"seed": ctx.seed, "params": repr(params)})

def dies_after_replying(params, ctx):
    atexit.register(os.kill, os.getpid(), signal.SIGKILL)  # runs after the reply is written
    return Result(answer="partial")

class Op:
    version = "0.1"
    preconditions = []
    params_model = Params
    transform_class = "none"
    determinism = "exact"
    tolerance = None
    is_model = False

    def __init__(self, fn, params_model=Params):
        self.op_id, self.fn, self.params_model = f"test.{fn.__name__}", fn, params_model

    def assess(self, task, record, params):
        return Assessment(status="supported")

    def run(self, task, record, params, ctx):
        return self.fn(params, ctx)

CORE_API_VERSION = 1
FNS = (raises, hangs, publishes_then_dies, exits, allocates, garbles_reply, dies_after_replying)
OPERATIONS = [Op(f) for f in (*FNS, returns_malformed)] + [Op(echoes, TypedParams)]
"""


@pytest.fixture(scope="module")
def bad(tmp_path_factory):
    root = tmp_path_factory.mktemp("packs")
    (root / "misbehaving_pack").mkdir()
    (root / "misbehaving_pack" / "__init__.py").write_text(MISBEHAVING_PACK)
    (root / "crossfade.toml").write_text('[packs]\nlist = ["misbehaving_pack"]\n')
    with pytest.MonkeyPatch.context() as mp:
        mp.syspath_prepend(str(root))
        yield registry(root / "crossfade.toml")


@pytest.fixture
def workers(monkeypatch):
    """The worker processes execute() starts; other subprocesses pass through."""
    started, popen = [], subprocess.Popen

    def spy(args, *a, **k):
        proc = popen(args, *a, **k)
        if args[-1:] == [runs_mod._BOOT]:
            started.append(proc)
        return proc

    monkeypatch.setattr(subprocess, "Popen", spy)
    return started


def _rlimit_as_probe(nbytes: int) -> str:
    """Whether a child process can cap its address space at nbytes, and is refused past it."""
    code = (
        "import resource, sys; n = int(sys.argv[1]); "
        "resource.setrlimit(resource.RLIMIT_AS, (n, resource.getrlimit(resource.RLIMIT_AS)[1])); "
        "print('set', flush=True); bytes(4 * n)"
    )
    p = subprocess.run([sys.executable, "-c", code, str(nbytes)], capture_output=True, text=True)
    if "set" not in p.stdout:
        return "unsettable"
    return "enforced" if "MemoryError" in p.stderr else "not enforced"


RLIMIT_AS = _rlimit_as_probe(MEM)


def _q(run: Run, name: str) -> float:
    return run.result.quantities[name].value


def test_w0_at01_golden_profile(store, golden_ms):
    rec = store.put(golden_ms, profile_manifest())
    run = execute(store, T0, T0_OP, rec, REF)
    assert run.status == "succeeded" and run.result.answer == "complete"
    for k, v in GOLDEN["expected"].items():
        assert _q(run, k) == pytest.approx(v, rel=GOLDEN["tolerance_rel"])
    assert run.result.quantities["mean_delay"].units == "ms"
    assert run.result.quantities["mean_delay"].origin == "computed"
    assert run.result.uncertainty.kind == "not_applicable"
    assert run.result.forward_check.status == "not_applicable"
    assert run.path == "reference"


def test_w0_at02_seconds_and_milliseconds_agree(store, golden_ms, golden_s):
    a = execute(store, T0, T0_OP, store.put(golden_ms, profile_manifest()), REF)
    b = execute(
        store,
        T0,
        T0_OP,
        store.put(golden_s, profile_manifest()),
        {"reference_time": 0.002, "reference_time_units": "s"},
    )
    u = ureg()
    b_ms = (_q(b, "mean_delay") * u(b.result.quantities["mean_delay"].units)).to("ms").magnitude
    assert b_ms == pytest.approx(_q(a, "mean_delay"))
    assert _q(a, "normalized_width") == pytest.approx(_q(b, "normalized_width"))
    assert store.get(a.inputs[0]).coords["delay"].units == "ms"
    assert store.get(b.inputs[0]).coords["delay"].units == "s"


def test_w0_at03_masked_invalid_entry_is_excluded_and_counted(store):
    ds = profile_dataset([0.0, 2.0, 5.0], [1.0, 1.0, np.nan], "ms", valid=[True, True, False])
    run = execute(store, T0, T0_OP, store.put(ds, profile_manifest()), REF)
    assert run.result.answer == "complete"
    assert _q(run, "n_used") == 2 and _q(run, "n_excluded") == 1
    assert _q(run, "rms_width") == pytest.approx(1.0)


def test_w0_at04_unmasked_invalid_entry_is_refused(store):
    ds = profile_dataset([0.0, 2.0, 5.0], [1.0, 1.0, np.nan], "ms")
    run = execute(store, T0, T0_OP, store.put(ds, profile_manifest()), REF)
    assert run.status == "succeeded" and run.result.answer == "unsupported"
    assert any("nonfinite" in r and "2" in r for r in run.result.diagnostics["reasons"])


@pytest.mark.parametrize("bad", [np.nan, np.inf])
def test_w0_at04_unmasked_nonfinite_delay_is_refused(store, bad):
    ds = profile_dataset([0.0, 2.0, bad], [1.0, 1.0, 1.0], "ms")
    run = execute(store, T0, T0_OP, store.put(ds, profile_manifest()), REF)
    assert run.status == "succeeded" and run.result.answer == "unsupported"
    assert run.result.diagnostics["reasons"] == ["nonfinite:delay[2]"]


def test_w0_at04_masked_nonfinite_delay_is_excluded_and_counted(store):
    ds = profile_dataset([0.0, 2.0, np.nan], [1.0, 1.0, 1.0], "ms", valid=[True, True, False])
    run = execute(store, T0, T0_OP, store.put(ds, profile_manifest()), REF)
    assert run.result.answer == "complete"
    assert _q(run, "n_used") == 2 and _q(run, "n_excluded") == 1
    assert _q(run, "rms_width") == pytest.approx(1.0)


def test_w0_at05_zero_total_weight_and_negative_weight_refused(store):
    zero_rec = store.put(profile_dataset([0.0, 2.0], [0.0, 0.0], "ms"), profile_manifest())
    neg_rec = store.put(profile_dataset([0.0, 2.0], [1.0, -1.0], "ms"), profile_manifest())
    zero = execute(store, T0, T0_OP, zero_rec, REF)
    neg = execute(store, T0, T0_OP, neg_rec, REF)
    assert zero.result.answer == "unsupported"
    assert any("zero_total_weight" in r for r in zero.result.diagnostics["reasons"])
    assert neg.result.answer == "unsupported"
    assert any("negative_weight" in r for r in neg.result.diagnostics["reasons"])


def test_w0_at06_missing_reference_time_gives_partial(store, golden_ms):
    run = execute(store, T0, T0_OP, store.put(golden_ms, profile_manifest()), {})
    assert run.result.answer == "partial"
    assert "normalized_width" not in run.result.quantities
    assert _q(run, "rms_width") == pytest.approx(1.0)


def test_execute_refuses_when_assess_is_not_supported(store, golden_ms):
    rec = store.put(golden_ms, profile_manifest())
    with pytest.raises(runs_mod.NotSupported, match="reference_time"):
        execute(store, T0, T0_OP, rec, {"reference_time": -1.0, "reference_time_units": "ms"})


def test_w0_at10_worker_failure_is_persisted_without_result(store, golden_ms, bad):
    rec = store.put(golden_ms, profile_manifest())
    op = bad["test.raises"]
    run = execute(store, T0, op, rec, {})
    assert run.status == "failed" and run.result is None and "exploded" in run.error
    assert "Traceback" in run.error
    assert (store.root / "runs" / f"{run.run_id}.json").exists()
    retry = execute(store, T0, op, rec, {}, attempt_of=run.run_id)
    assert retry.attempt_of == run.run_id and retry.run_id != run.run_id


def test_w0_at22_wall_clock_limit_kills_hung_worker(store, golden_ms, bad, workers):
    rec = store.put(golden_ms, profile_manifest())
    t0 = time.monotonic()
    run = execute(store, T0, bad["test.hangs"], rec, {}, limits=WorkerLimits(wall_seconds=1))
    assert time.monotonic() - t0 < 10
    assert run.status == "failed" and run.result is None
    assert "wall-clock limit" in run.error and "wall_seconds=1.0" in run.error
    [worker] = workers
    assert worker.returncode is not None  # reaped, so the pid is free
    with pytest.raises(ProcessLookupError):
        os.kill(worker.pid, 0)


def test_w0_at23_worker_killed_by_signal_leaves_orphan_output(store, golden_ms, bad):
    rec = store.put(golden_ms, profile_manifest())
    run = execute(store, T0, bad["test.publishes_then_dies"], rec, {})
    assert run.status == "failed" and run.result is None
    assert "SIGKILL" in run.error
    orphans = store.verify()["orphan_outputs"]
    assert len(orphans) == 1 and store.get(orphans[0]).produced_by_run == run.run_id


def test_outputs_of_succeeded_runs_are_not_orphans(store, golden_ms):
    first = execute(store, T0, T0_OP, store.put(golden_ms, profile_manifest()), REF)
    replay(store, first.run_id, REG)  # the replay reuses the output record
    assert first.result.outputs and store.verify()["orphan_outputs"] == []


def test_params_valid_in_python_but_not_json_reach_the_worker(store, golden_ms):
    params = {"reference_time": Decimal("2"), "reference_time_units": "ms"}
    run = execute(store, T0, T0_OP, store.put(golden_ms, profile_manifest()), params)
    assert run.status == "succeeded", run.error
    assert _q(run, "normalized_width") == pytest.approx(0.5)


def test_params_reach_the_worker_as_the_op_validated_them(store, golden_ms, bad):
    """Strict types, a Json field and an alias, none of which survive a plain JSON dump."""
    op = bad["test.echoes"]
    params = {"day": date(2026, 11, 2), "pair": (1, 2), "blob": "[1, 2]", "Width": 3.5}
    run = execute(store, T0, op, store.put(golden_ms, profile_manifest()), params)
    assert run.status == "succeeded", run.error
    assert run.result.diagnostics["params"] == repr(op.params_model.model_validate(params))


def test_seed_reaches_the_worker_on_execute_and_replay(store, golden_ms, bad):
    rec = store.put(golden_ms, profile_manifest())
    params = {"Width": 1.0}
    first = execute(store, T0, bad["test.echoes"], rec, params, seed=7)
    assert first.result.diagnostics["seed"] == 7
    again = replay(store, first.run_id, bad)
    assert again.seed == 7 and again.status == "succeeded", again.error
    assert again.result.diagnostics["seed"] == 7


def test_malformed_result_is_a_failed_run(store, golden_ms, bad):
    run = execute(
        store, T0, bad["test.returns_malformed"], store.put(golden_ms, profile_manifest()), {}
    )
    assert run.status == "failed" and run.result is None
    assert "ValidationError" in run.error and "answer" in run.error


def test_worker_exit_without_result_names_exit_code(store, golden_ms, bad):
    rec = store.put(golden_ms, profile_manifest())
    run = execute(store, T0, bad["test.exits"], rec, {})
    assert run.status == "failed" and run.result is None and "exit code 3" in run.error


def test_parent_interrupt_kills_and_reaps_worker_first(store, golden_ms, bad, workers, monkeypatch):
    communicate = Popen.communicate  # the class itself; `workers` has wrapped subprocess.Popen

    def interrupted(self, *a, **k):
        if self.args[-1:] == [runs_mod._BOOT]:
            raise KeyboardInterrupt
        return communicate(self, *a, **k)

    monkeypatch.setattr(Popen, "communicate", interrupted)
    rec = store.put(golden_ms, profile_manifest())
    with pytest.raises(KeyboardInterrupt):
        execute(store, T0, bad["test.hangs"], rec, {})
    [worker] = workers
    assert worker.returncode is not None
    with pytest.raises(ProcessLookupError):
        os.kill(worker.pid, 0)
    assert not list((store.root / "runs").glob("*.json"))


def test_worker_that_cannot_start_is_a_failed_run(store, golden_ms, monkeypatch):
    popen = subprocess.Popen

    def refuse(args, *a, **k):
        if args[-1:] == [runs_mod._BOOT]:
            raise OSError(24, "Too many open files")
        return popen(args, *a, **k)

    monkeypatch.setattr(subprocess, "Popen", refuse)
    run = execute(store, T0, T0_OP, store.put(golden_ms, profile_manifest()), REF)
    assert run.status == "failed" and run.result is None and "Too many open files" in run.error
    assert (store.root / "runs" / f"{run.run_id}.json").exists()


def test_unreadable_worker_reply_is_a_failed_run(store, golden_ms, bad):
    run = execute(
        store, T0, bad["test.garbles_reply"], store.put(golden_ms, profile_manifest()), {}
    )
    assert run.status == "failed" and run.result is None and "JSONDecodeError" in run.error


def test_worker_death_after_its_reply_fails_the_run(store, golden_ms, bad):
    rec = store.put(golden_ms, profile_manifest())
    run = execute(store, T0, bad["test.dies_after_replying"], rec, {})
    assert run.status == "failed" and run.result is None
    assert "after writing its result" in run.error and "SIGKILL" in run.error


def test_op_within_wall_clock_limit_succeeds(store, golden_ms):
    rec = store.put(golden_ms, profile_manifest())
    run = execute(store, T0, T0_OP, rec, REF, limits=WorkerLimits(wall_seconds=60))
    assert run.status == "succeeded" and _q(run, "rms_width") == pytest.approx(1.0)


@pytest.mark.skipif(RLIMIT_AS == "unsettable", reason=f"RLIMIT_AS at {MEM} bytes is {RLIMIT_AS}")
def test_op_within_memory_limit_succeeds(store, golden_ms):
    rec = store.put(golden_ms, profile_manifest())
    limits = WorkerLimits(memory_bytes=8 * MEM)  # roomy: this checks a limit doesn't fail the run
    run = execute(store, T0, T0_OP, rec, REF, limits=limits)
    assert run.status == "succeeded" and _q(run, "rms_width") == pytest.approx(1.0)


@pytest.mark.skipif(RLIMIT_AS != "enforced", reason=f"RLIMIT_AS at {MEM} bytes is {RLIMIT_AS}")
def test_w0_at24_memory_limit_fails_runaway_worker(store, golden_ms, bad):
    rec = store.put(golden_ms, profile_manifest())
    limits = WorkerLimits(memory_bytes=MEM)
    run = execute(store, T0, bad["test.allocates"], rec, {"nbytes": 4 * MEM}, limits=limits)
    assert run.status == "failed" and run.result is None
    assert f"memory_bytes={MEM}" in run.error or "signal" in run.error


def test_memory_error_under_a_memory_limit_names_the_limit(store, golden_ms, bad, monkeypatch):
    """AT-24's MemoryError path, run in-process so it is covered where RLIMIT_AS can't be set."""
    monkeypatch.setattr(runs_mod, "_limit_memory", lambda nbytes: None)
    rec = store.put(golden_ms, profile_manifest())
    scratch = store.root / "tmp" / "run_inprocess"
    scratch.mkdir()
    job = {
        "store": str(store.root),
        "pack": "misbehaving_pack",
        "op_id": "test.allocates",
        "task": T0.model_dump(mode="json"),
        "record": rec.model_dump(mode="json"),
        "params": json.dumps({"nbytes": 2**62}),  # no allocator grants this, limit or not
        "seed": None,
        "run_id": "run_inprocess",
        "scratch": str(scratch),
        "memory_bytes": MEM,
    }
    runs_mod._worker(job)
    error = json.loads((scratch / "result.json").read_text())["error"]
    assert error.startswith(f"under memory limit memory_bytes={MEM}: MemoryError")


@pytest.mark.skipif(RLIMIT_AS != "unsettable", reason=f"RLIMIT_AS at {MEM} bytes is {RLIMIT_AS}")
def test_memory_limit_that_cannot_be_set_fails_the_run(store, golden_ms):
    rec = store.put(golden_ms, profile_manifest())
    run = execute(store, T0, T0_OP, rec, REF, limits=WorkerLimits(memory_bytes=MEM))
    assert run.status == "failed" and run.result is None
    assert f"memory limit memory_bytes={MEM} could not be set" in run.error


def test_limits_must_be_positive():
    with pytest.raises(ValidationError):
        WorkerLimits(wall_seconds=0)
    with pytest.raises(ValidationError):
        WorkerLimits(memory_bytes=-1)


def test_execute_refuses_op_not_listed_by_a_pack(store, golden_ms):
    class Unlisted:
        op_id = "test.unlisted"
        version = "0.1"
        preconditions: list[str] = []
        transform_class = "none"
        determinism = "exact"
        tolerance = None
        is_model = False

        class params_model(BaseModel):
            pass

        def assess(self, task, record, params):
            return Assessment(status="supported")

        def run(self, task, record, params, ctx):  # pragma: no cover
            raise NotImplementedError

    rec = store.put(golden_ms, profile_manifest())
    with pytest.raises(RegistryError, match="test.unlisted"):
        execute(store, T0, Unlisted(), rec, {})
    assert not list((store.root / "runs").glob("*.json"))


def test_w0_at11_interrupted_publication_leaves_orphan_not_run(store, golden_ms, monkeypatch):
    rec = store.put(golden_ms, profile_manifest())

    def die(*a, **k):
        raise KeyboardInterrupt

    monkeypatch.setattr(runs_mod, "_persist_run", die)
    with pytest.raises(KeyboardInterrupt):
        execute(store, T0, T0_OP, rec, REF)
    assert not list((store.root / "runs").glob("*.json"))
    assert store.db.execute("SELECT COUNT(*) FROM runs").fetchone()[0] == 0
    assert store.verify()["orphan_outputs"]


def test_w0_at12_replay_reproduces_outputs(store, golden_ms):
    rec = store.put(golden_ms, profile_manifest())
    first = execute(store, T0, T0_OP, rec, REF)
    again = replay(store, first.run_id, REG)
    assert again.attempt_of == first.run_id and again.run_id != first.run_id
    assert [store.get(o).byte_hash for o in again.result.outputs] == [
        store.get(o).byte_hash for o in first.result.outputs
    ]
    assert again.result.quantities == first.result.quantities


def test_w0_at27_tolerance_replay_refuses_before_executing(store, golden_ms, monkeypatch):
    first = execute(store, T0, T0_OP, store.put(golden_ms, profile_manifest()), REF)
    monkeypatch.setattr(T0_OP, "determinism", "tolerance")
    with pytest.raises(NotImplementedError, match="tolerance comparison is not defined yet"):
        replay(store, first.run_id, REG)
    assert [p.stem for p in (store.root / "runs").glob("*.json")] == [first.run_id]
    assert store.db.execute("SELECT COUNT(*) FROM runs").fetchone()[0] == 1


@pytest.mark.parametrize(
    ("field", "replacement", "difference"),
    [
        ("value", 5.0, "quantities"),
        ("origin", "computed", "quantities"),
        ("answer", "abstained", "answer"),
        ("applicability", "out_of_scope", "applicability"),
    ],
)
def test_exact_replay_checks_inline_result_even_without_outputs(
    store, field, replacement, difference
):
    rec = store.put(
        {"assertions": [{"name": "value", "value": 4.0, "units": "ms"}]},
        {
            "kind": "summary",
            "source_system": "fixture",
            "capability_label": "C0",
            "capabilities": ["upstream_asserted"],
        },
    )
    first = execute(store, SUMMARY, REG["summary.import"], rec, {})
    assert first.result.outputs == []
    target = first.result.quantities["value"] if difference == "quantities" else first.result
    setattr(target, field, replacement)
    runs_mod._persist_run(store, first)
    with pytest.raises(runs_mod.ReplayMismatch, match=difference):
        replay(store, first.run_id, REG)


def test_exact_replay_checks_output_identity(store, golden_ms):
    first = execute(store, T0, T0_OP, store.put(golden_ms, profile_manifest()), {})
    output = store.get(first.result.outputs[0])
    other = store.put(store.load_payload(output), output.model_dump() | {"source_system": "other"})
    assert other.byte_hash == output.byte_hash and other.id != output.id
    first.result.outputs = [other.id]
    runs_mod._persist_run(store, first)
    with pytest.raises(runs_mod.ReplayMismatch, match="outputs"):
        replay(store, first.run_id, REG)


def test_w0_at09_replay_checks_original_outputs_before_reexecution(store, golden_ms):
    original = execute(store, T0, T0_OP, store.put(golden_ms, profile_manifest()), {})
    (output,) = original.result.outputs
    (store.root / "records" / f"{output}.json").unlink()
    assert store.verify()["mismatches"] == [output]
    with pytest.raises(FileNotFoundError, match=output):
        replay(store, original.run_id, REG)
    assert [p.stem for p in (store.root / "runs").glob("*.json")] == [original.run_id]


def test_w0_at09_replay_refuses_misidentified_run(store, golden_ms):
    original = execute(store, T0, T0_OP, store.put(golden_ms, profile_manifest()), {})
    path = store.root / "runs" / f"{original.run_id}.json"
    data = json.loads(path.read_text())
    data["run_id"] = "run_" + "0" * 32
    path.write_text(json.dumps(data))
    assert store.verify()["mismatches"] == [original.run_id]
    with pytest.raises(runs_mod.ReplayMismatch, match="run identity"):
        replay(store, original.run_id, REG)


@pytest.mark.parametrize("damage", ["missing", "changed"])
def test_w0_at09_verify_reports_broken_task_snapshot(store, golden_ms, damage):
    original = execute(store, T0, T0_OP, store.put(golden_ms, profile_manifest()), {})
    snapshot = store.root / "tasks" / f"{original.task_hash}.json"
    if damage == "missing":
        snapshot.unlink()
    else:
        snapshot.write_text("{}")
    assert store.verify()["mismatches"] == [original.run_id]


def test_replay_loads_the_executed_task_and_checks_its_digest(store, golden_ms, monkeypatch):
    task = T0.model_copy(update={"question": "portable task"})
    first = execute(store, task, T0_OP, store.put(golden_ms, profile_manifest()), {})
    monkeypatch.setattr(runs_mod, "_task_path", lambda *args: "missing.yaml")
    again = replay(store, first.run_id, REG)
    assert again.task_hash == first.task_hash
    (store.root / "tasks" / f"{first.task_hash}.json").write_text(T0.model_dump_json())
    with pytest.raises(runs_mod.ReplayMismatch, match="task digest"):
        replay(store, first.run_id, REG)


def test_v1_replay_uses_installed_task(store, golden_ms):
    first = execute(store, T0, T0_OP, store.put(golden_ms, profile_manifest()), {})
    path = store.root / "runs" / f"{first.run_id}.json"
    data = json.loads(path.read_text())
    data.pop("task_hash")
    data["schema_version"] = 1
    path.write_text(json.dumps(data))
    assert replay(store, first.run_id, REG).schema_version == 2


def test_code_revision_follows_the_executed_checkout(tmp_path, monkeypatch):
    if not (ROOT / ".git").exists():
        pytest.skip("source archive without git metadata")
    monkeypatch.chdir(tmp_path)
    expected = subprocess.check_output(
        ["git", "-C", str(ROOT), "rev-parse", "--short", "HEAD"], text=True
    ).strip()
    assert runs_mod._code_rev().removeprefix("dirty:") == expected


def test_w0_at19_output_is_descriptors_only_anchor(store, golden_ms):
    rec = store.put(golden_ms, profile_manifest())
    run = execute(store, T0, T0_OP, rec, REF)
    out = store.get(run.result.outputs[0])
    assert out.kind == "anchor_estimate" and out.anchor.anchor_kind == "descriptors_only"
    assert out.payload_kind == "structured" and out.parents == [rec.id]
    assert out.produced_by_run == run.run_id
    assert set(out.anchor.descriptors) >= {"mean_delay", "rms_width"}
    assert store.load_payload(out) == {
        "descriptors": {name: value.value for name, value in out.anchor.descriptors.items()}
    }


def _summary(store, assertions):
    return store.put(
        {"assertions": assertions},
        {
            "kind": "summary",
            "source_system": "legacy",
            "capability_label": "C0",
            "capabilities": ["upstream_asserted"],
        },
    )


def test_w0_at13_summary_import_keeps_upstream_semantics(store):
    rec = _summary(store, [{"name": "range", "value": 12.5, "units": "km", "confidence": 0.7}])
    run = execute(store, SUMMARY, REG["summary.import"], rec, {})
    assert run.path == "output_only"
    assert run.result.answer == "complete"
    q = run.result.quantities["range"]
    assert q.origin == "upstream_asserted" and q.value == 12.5 and q.units == "km"
    assert run.result.uncertainty.kind == "not_applicable"
    assert run.result.diagnostics["upstream_confidence"] == {"range": 0.7}


def test_w0_at13_missing_units_do_not_become_dimensionless(store):
    assertions = [
        {"name": "range", "value": 12.5, "confidence": 0.7},
        {"name": "ratio", "value": 2, "units": "1", "confidence": 0.8},
    ]
    rec = _summary(store, assertions)
    run = execute(store, SUMMARY, REG["summary.import"], rec, {})
    assert run.status == "succeeded" and run.result.answer == "partial"
    assert set(run.result.quantities) == {"ratio"}
    assert run.result.quantities["ratio"].units == "1"
    assert run.result.diagnostics["reasons"] == ["missing_units:range"]
    assert run.result.diagnostics["upstream_confidence"] == {"range": 0.7, "ratio": 0.8}
    assert run.result.uncertainty.kind == "not_applicable"
    assert store.load_payload(store.get(rec.id)) == {"assertions": assertions}
    assert replay(store, run.run_id, REG).result == run.result


@pytest.mark.parametrize(
    ("assertions", "reasons"),
    [
        ([], ["no_assertions"]),
        (
            [
                {"name": "a", "value": 1},
                {"name": "b", "value": 2, "units": None},
                {"name": "c", "value": 3, "units": "  "},
                {"name": "d", "value": 4, "units": 1},
            ],
            ["missing_units:a", "missing_units:b", "missing_units:c", "missing_units:d"],
        ),
    ],
)
def test_w0_at13_no_usable_assertions_is_unsupported(store, assertions, reasons):
    rec = _summary(store, assertions)
    run = execute(store, SUMMARY, REG["summary.import"], rec, {})
    assert run.status == "succeeded" and run.result.answer == "unsupported"
    assert run.result.quantities == {}
    assert run.result.diagnostics["reasons"] == reasons


def test_w0_at13_repeated_names_cannot_mix_values_and_confidence(store):
    assertions = [
        {"name": "range", "value": 12.5, "units": "km", "confidence": 0.7},
        {"name": "ratio", "value": 2, "units": "1", "confidence": 0.8},
        {"name": "range", "value": 5, "confidence": 0.1},
    ]
    rec = _summary(store, assertions)
    run = execute(store, SUMMARY, REG["summary.import"], rec, {})
    assert run.result.answer == "partial"
    assert set(run.result.quantities) == {"ratio"}
    assert run.result.diagnostics["upstream_confidence"] == {"ratio": 0.8}
    assert run.result.diagnostics["reasons"] == ["duplicate_name:range", "missing_units:range"]
    assert store.load_payload(store.get(rec.id)) == {"assertions": assertions}
    assert replay(store, run.run_id, REG).result == run.result


def test_w0_at13_repeated_labeled_assertions_do_not_silently_overwrite(store):
    rec = _summary(
        store,
        [{"name": "width", "value": 1, "units": "ms"}, {"name": "width", "value": 2, "units": "s"}],
    )
    run = execute(store, SUMMARY, REG["summary.import"], rec, {})
    assert run.result.answer == "unsupported"
    assert run.result.quantities == {}
    assert run.result.diagnostics["reasons"] == ["duplicate_name:width"]


@pytest.mark.parametrize("old_version", ["0.1", "0.2"])
def test_w0_at13_replay_requires_original_summary_operation(store, old_version):
    rec = _summary(store, [{"name": "ratio", "value": 1, "units": "1"}])
    run = execute(store, SUMMARY, REG["summary.import"], rec, {})
    run.op_version = old_version
    runs_mod._persist_run(store, run)
    with pytest.raises(runs_mod.ReplayMismatch, match=f"version .* != recorded {old_version}"):
        replay(store, run.run_id, REG)


def test_run_json_rejects_unknown_fields(store, golden_ms):
    run = execute(store, T0, T0_OP, store.put(golden_ms, profile_manifest()), REF)
    data = json.loads((store.root / "runs" / f"{run.run_id}.json").read_text())
    data["surprise"] = 1
    from pydantic import ValidationError

    with pytest.raises(ValidationError):
        Run.model_validate(data)
