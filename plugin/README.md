# Circuit Bridge

Circuit Bridge connects Codex and Claude Code to a shared MATLAB desktop on Windows. It builds circuit models, runs load and component comparisons, checks measured results against limits, and produces purchasing lists from a design.

After installing the plugin with the source repository's Windows setup script, run `shareMATLABSession()` in the MATLAB window you want to use. In Claude Code, try `/circuit-bridge:simulate` followed by a model name. In Codex, select `$circuit-bridge:simulate` and enter the same request. Ask to see the results in MATLAB to open a figure in the shared desktop.

The installed package includes a divider-bank example and its acceptance checks. [Project format and example runner](skills/circuit-bridge/PROJECTS.md)
