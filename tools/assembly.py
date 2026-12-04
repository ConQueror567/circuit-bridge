"""Expand physical assemblies and write a consolidated purchasing list."""
import csv
import re
from collections import defaultdict
from pathlib import Path
from urllib.parse import urlsplit


def write_csv(path, fields, rows):
    with Path(path).open("w", newline="", encoding="utf-8-sig") as out:
        writer = csv.DictWriter(out, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def inventory(assembly, folder, design_export=None):
    blocks, catalog = assembly["blocks"], assembly["catalog"]
    instances = []
    groups = defaultdict(list)

    def visit(block, prefix, parents):
        if block in parents:
            raise ValueError("Recursive assembly: " + " / ".join((*parents, block)))
        seen = set()
        for item in blocks[block]:
            ref = item["ref"]
            count = item.get("count", 1)
            if not re.fullmatch(r"[a-zA-Z0-9_.-]+", ref) or type(count) is not int or count < 1:
                raise ValueError(f"Invalid reference or quantity in {block}: {ref}")
            if ("block" in item) == ("part" in item):
                raise ValueError(f"{ref} needs exactly one part or block")
            for i in range(count):
                local = ref if count == 1 else f"{ref}{i+1}"
                if local.casefold() in seen:
                    raise ValueError(f"Duplicate reference {prefix}{local}")
                seen.add(local.casefold())
                path = prefix + local
                if "block" in item:
                    visit(item["block"], path + "/", (*parents, block))
                    continue
                key = item["part"]
                part = catalog[key]
                fit = item.get("fit", "install")
                if fit not in ("install", "dnp", "test_fixture"):
                    raise ValueError(f"Unknown fit state at {path}: {fit}")
                instances.append(dict(reference=path, part=key, value=part["value"], fit=fit))
                if fit == "install":
                    groups[key].append(path)

    visit(assembly["top"], "", ())
    write_csv(folder / "instances.csv", ["reference", "part", "value", "fit"], instances)
    fields = ["part", "quantity", "value", "package", "ratings", "manufacturer", "mpn", "supplier_url",
              "selection", "references"]
    rows = []
    for key, refs in sorted(groups.items()):
        part = catalog[key]
        row = {field: str(part.get(field, "")).strip() for field in fields[2:8]}
        source = urlsplit(row["supplier_url"])
        sourced = all(row.values()) and source.scheme == "https" and bool(source.netloc)
        rows.append(dict(row, part=key, quantity=len(refs), selection="specified" if sourced else "needs selection",
                         references=" ".join(refs)))
    write_csv(folder / "parts-to-buy.csv", fields, rows)
    summary = {"instances": len(instances), "to_buy": sum(len(refs) for refs in groups.values()),
               "coverage": "declared assembly", "unresolved": [r["part"] for r in rows if r["selection"] == "needs selection"]}
    if design_export:
        with design_export.open(encoding="utf-8-sig", newline="") as src:
            actual = {}
            for row in csv.DictReader(src):
                ref = row["reference"].strip().casefold()
                if not ref or ref in actual:
                    raise ValueError(f"Empty or duplicate reference in design export: {ref}")
                actual[ref] = (row["value"], row["fit"])
        planned = {r["reference"].casefold(): (str(r["value"]), r["fit"]) for r in instances}
        differences = [{"reference": ref, "design": actual.get(ref), "assembly": planned.get(ref)}
                       for ref in sorted(actual.keys() | planned.keys()) if actual.get(ref) != planned.get(ref)]
        summary.update(coverage="mismatch" if differences else "reconciled", differences=differences)
    return summary
