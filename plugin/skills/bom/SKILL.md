---
name: bom
description: Generate a purchasing bill of materials from a circuit's schematic, netlist or physical assembly.
---

Use the physical inventory guidance in [Circuit Bridge](../circuit-bridge/SKILL.md). Resolve the specific circuit revision, including any requested substitutions. Expand repeated assemblies, consolidate like parts and retain the reference designators. Return a purchasing CSV with quantities, ratings, part numbers and source links where verified. Flag unresolved selections and distinguish modeled loads from fitted hardware. Use the current design files or an existing run's matching assembly when the user only needs the BOM.
