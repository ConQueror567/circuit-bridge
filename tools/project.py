"""Snapshot an electronics project, execute its testbenches, and check requirements."""
import argparse
import difflib
import hashlib
import json
import math
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

from assembly import inventory


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def write(path, data):
    temp = path.with_suffix(".tmp")
    temp.write_text(json.dumps(data, indent=2, allow_nan=False), encoding="utf-8")
    temp.replace(path)


def relative(root, name):
    p = (root / name).resolve()
    if Path(name).is_absolute() or not p.is_relative_to(root) or p == root:
        raise ValueError(f"Expected a path inside the project: {name}")
    return p.relative_to(root)


def finite(value):
    return type(value) in (float, int) and math.isfinite(value)


def validate(cases):
    ids = set()
    if not cases:
        raise ValueError("Define at least one test case")
    for case in cases:
        name = case["id"]
        if not re.fullmatch(r"[A-Za-z0-9_-]+", name) or name.casefold() in ids:
            raise ValueError(f"Invalid or duplicate case: {name}")
        ids.add(name.casefold())
        if case["engine"] != "matlab" or not case["checks"]:
            raise ValueError(f"Missing checks or unsupported engine in {name}")
        for metric, limits in case["checks"].items():
            bounds = [limits[k] for k in ("min","max") if k in limits]
            if (not re.fullmatch(r"[A-Za-z]\w*", metric) or not limits["unit"] or not bounds
                    or not all(finite(x) for x in bounds) or bounds != sorted(bounds)):
                raise ValueError(f"Invalid limits for {name}/{metric}")


def execute(case, folder, snapshot, run_dir, args):
    design = folder / "project"
    shutil.copytree(snapshot, design)
    entry = design / relative(design, case["entry"])
    if not entry.is_file():
        raise ValueError(f"Missing testbench {case['entry']}")
    values_path = folder / "measurements.json"
    env = dict(os.environ, CIRCUIT_BRIDGE_MEASUREMENTS=str(values_path), CIRCUIT_BRIDGE_ARTIFACTS=str(folder),
               CIRCUIT_BRIDGE_INSTANCES=str(run_dir / "instances.csv"))
    cmd = [args.matlab]
    if os.name == "nt":
        cmd.append("-wait")
    cmd += ["-batch", "run('" + entry.as_posix().replace("'", "''") + "')"]
    with (folder / "console.log").open("wb") as console:
        subprocess.run(cmd, cwd=entry.parent, env=env, stdout=console, stderr=subprocess.STDOUT,
                       check=True, timeout=args.timeout)
    return read(values_path)


def evaluate(checks, measured):
    rows = []
    for key, limits in checks.items():
        record = measured.get(key, {})
        value = record.get("value")
        if not finite(value) or record.get("unit") != limits["unit"]:
            raise ValueError(f"Missing or invalid measurement or wrong unit for {key}")
        ok = limits.get("min", -math.inf) <= value <= limits.get("max", math.inf)
        rows.append(dict(metric=key, value=value, **limits, status="pass" if ok else "fail"))
    return rows


def diff_sources(old, new, output):
    names = set(p.relative_to(old) for p in old.rglob("*") if p.is_file())
    names.update(p.relative_to(new) for p in new.rglob("*") if p.is_file())
    with output.open("w", encoding="utf-8") as out:
        for name in sorted(names):
            a, b = old / name, new / name
            before = a.read_bytes() if a.is_file() else b""
            after = b.read_bytes() if b.is_file() else b""
            if before == after:
                continue
            try:
                left, right = (s.decode("utf-8-sig").splitlines(True) for s in (before, after))
            except UnicodeDecodeError:
                out.write(f"Binary file changed: {name}\n")
            else:
                out.writelines(difflib.unified_diff(left, right, f"original/{name}", f"corrected/{name}"))


def verify(args):
    spec_path = Path(args.spec).resolve(strict=True)
    root = spec_path.parent
    spec = read(spec_path)
    validate(spec["cases"])
    output = Path(args.output).resolve()
    output.mkdir(parents=True, exist_ok=True)
    run_dir = Path(tempfile.mkdtemp(prefix="project-", dir=output))
    print(f"Run folder: {run_dir}", flush=True)
    snapshot = run_dir / "design"
    snapshot.mkdir()
    report = {"name": spec["name"], "status": "incomplete", "cases": []}
    write(run_dir / "report.json", report)
    try:
        sources = [*spec["inputs"], spec["assembly"], spec_path.name]
        if spec.get("design_inventory"):
            sources.append(spec["design_inventory"])
        paths = {relative(root, s) for s in sources}
        for path in sorted(paths):
            dest = snapshot / path
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(root / path, dest)
        frozen = {}
        for name in spec.get("verification_files", []):
            path = relative(snapshot, name)
            frozen[str(path)] = hashlib.sha256((snapshot / path).read_bytes()).hexdigest()
        contract = json.dumps([spec["name"], spec["cases"], frozen], sort_keys=True)
        report["contract_sha256"] = hashlib.sha256(contract.encode()).hexdigest()
        if args.baseline:
            old = Path(args.baseline).resolve(strict=True)
            baseline = read(old / "report.json")
            if baseline.get("contract_sha256") != report["contract_sha256"]:
                raise ValueError("Requirements or frozen verification files changed since the baseline")
            diff_sources(old / "design", snapshot, run_dir / "changes.diff")
            report["baseline"] = {"run": old.name, "status": baseline["status"], "cases": baseline["cases"]}
        design_export = snapshot / relative(snapshot, spec["design_inventory"]) if spec.get("design_inventory") else None
        report["assembly"] = inventory(read(snapshot / relative(snapshot, spec["assembly"])), run_dir, design_export)
        for index, case in enumerate(spec["cases"], 1):
            folder = run_dir / f"case-{index}-{case['id']}"
            folder.mkdir()
            result = {"id": case["id"], "engine": case["engine"], "evidence": folder.name}
            try:
                values = execute(case, folder, snapshot, run_dir, args)
                result["checks"] = evaluate(case["checks"], values)
                result["status"] = "pass" if all(r["status"] == "pass" for r in result["checks"]) else "fail"
            except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as exc:
                result.update(status="incomplete", error=str(exc))
            report["cases"].append(result)
            write(run_dir / "report.json", report)
        states = {c["status"] for c in report["cases"]}
        report["status"] = "incomplete" if "incomplete" in states else "fail" if "fail" in states else "pass"
    except (OSError, KeyError, ValueError, TypeError) as exc:
        report["error"] = str(exc)
    write(run_dir / "report.json", report)
    print(json.dumps(report, indent=2))
    return 0 if report["status"] == "pass" else 1


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("spec", help="Project manifest JSON file")
    parser.add_argument("--output", required=True, help="Folder for immutable run snapshots")
    parser.add_argument("--baseline", help="Earlier run to compare with the same acceptance contract")
    parser.add_argument("--matlab", default="matlab")
    parser.add_argument("--timeout", type=int, default=600, help="Seconds allowed for each case")
    raise SystemExit(verify(parser.parse_args()))
