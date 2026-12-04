---
name: circuit-bridge
description: Build, simulate, verify, or repair a user-defined electronics project in MATLAB. Produce corrected circuit files, measurement evidence, and a bill of materials. Also use for shared MATLAB desktop tasks.
---

Use the MATLAB connector for the shared desktop and the bundled MATLAB runner for repeatable project verification.

For a MATLAB demonstration the user wants to watch, run the actual testbench through the MATLAB connector in a visible desktop. Open a named figure and call `drawnow` before computation, update it from fresh results as each design finishes, and leave the comparison open. Check for the figure and its measured results before reporting success. The project runner uses batch MATLAB for repeatable evidence. A batch log or saved plot alone does not demonstrate a visible run.

### Build and verify a project

1. Translate the brief into a testable specification. Capture power rails, loads, signal ranges, operating corners, units and acceptable limits. Use stated assumptions for reversible choices. Ask when an unknown materially changes the design or its acceptance criteria.
2. For a new design, author a runnable circuit or model in the user's project folder and a separate testbench. For an existing circuit, copy its source tree including sheets, symbols, models and relative includes. Preserve original editable formats. For a large design, map the hierarchy, define block interfaces, and run block, interface and full-system tests. Include realistic loading, tolerances, startup and fault cases when the brief requires them.
3. Create a project manifest and physical assembly using [the project format](PROJECTS.md). In MATLAB, generate checks from measured outputs of the model. Keep the circuit source independent of the acceptance limits. List any unavailable models and untested conditions.
4. Run the bundled Run-Project.ps1 in the user's workspace. For an existing circuit, capture the baseline first. For a failing case, inspect its log, trace the first failing node or interface, change the smallest justified part of the design in a working copy, then run the full suite using -Baseline. Keep the baseline checks and verification files fixed. Iterate while evidence supports a repair. State the specific blocker if measurements still fail. Do not mark a simulator error or missing dependency as a passed test.
5. Derive the physical inventory from the final editable design. For CAD projects export reference, value and fit state and reconcile it with the assembly. Count purchased IC packages once even if their models contain many simulated devices. Record board connectors and other fitted items that are absent from electrical models. Mark virtual sources, test fixtures and unpopulated parts explicitly. For each physical item look up an appropriate MPN, package, ratings, tolerance and supplier product page. Check necessary electrical and mechanical constraints against manufacturer data. Leave unsubstantiated selections unresolved. Quote prices or stock only if checked for the user's market and quantity.
6. Deliver the runnable design snapshot and required dependencies, a short explanation of the changes, measurements and limits for each requested condition, the before/after diff and the CSV purchasing list. Describe simulation scope, BOM coverage and outstanding parts separately. Group repeated blocks in the explanation while retaining full instance references in the files.

For MATLAB, verify the connected release and current folder. Use functions or uniquely named variables for temporary data. Preserve open figures and existing workspace values. If attachment fails, ask the user to run `shareMATLABSession()` in the MATLAB window they intend to use.
