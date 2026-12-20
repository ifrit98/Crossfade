#!/bin/sh
# Run in Linux CI with real Docker. Compare independent builds, never fresh attempt IDs.
set -eu
parent=$(mktemp -d)
for name in first second; do
    python3 experiments/first_comparison/container/produce.py "$parent/$name release"
done
python3 - "$parent" <<'PY'
import hashlib
import json
import subprocess
import sys
from pathlib import Path

root = Path(sys.argv[1])
builds = []
for name in ("first", "second"):
    release = root / f"{name} release"
    manifest = json.loads((release / "retained/runtime.json").read_bytes())
    assert manifest["revision"] == subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
    assert manifest["uv_lock_sha256"] == hashlib.sha256(Path("uv.lock").read_bytes()).hexdigest()
    with (release / "image.tar").open("rb") as archive:
        assert manifest.pop("image_archive_sha256") == hashlib.file_digest(archive, "sha256").hexdigest()
    seals = manifest.pop("predictions_sha256")
    assert set(seals) == {"default", "adversarial"}
    for example, seal in seals.items():
        data = (release / "bundles" / example / "predictions.json").read_bytes()
        assert hashlib.sha256(data).hexdigest() == seal
        assert json.loads(data)["software"] == manifest["software"]
    builds.append(manifest)
    print(name, manifest["image_digest"], manifest["image_id"])
assert builds[0] == builds[1], "independent image builds differ"
PY
