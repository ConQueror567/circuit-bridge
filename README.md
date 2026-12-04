<img src="plugin/skills/circuit-bridge/assets/icon.png" width="96" height="96" alt="Circuit Bridge icon">

# Circuit Bridge

Build, simulate, and troubleshoot electronic circuits in a MATLAB desktop on your Windows PC from Codex or Claude Code. Compare component values under the same loads, check measurements against limits, and export a parts list tied to the tested design.

## Install on Windows

You need 64-bit Windows on x64, a licensed MATLAB installation (R2023a or later for desktop sharing), and either Codex CLI or Claude Code. Put MATLAB on your PATH so `matlab -batch` works. Models that use Simulink require Simulink. The verification runner also uses Python 3.10 or newer, discoverable through `python` or `uv`.

1. On GitHub, choose **Code → Download ZIP** and extract it, or clone the repository using its HTTPS URL. Open PowerShell in the directory containing `Setup.ps1`.
2. Run the setup once. It downloads the pinned MathWorks connector, verifies its SHA-256 digest, installs the session-sharing toolbox, and builds the plugin for your machine.

   ```powershell
   .\Setup.ps1 -SetupMatlabToolbox
   ```

3. In the Command Window of the **MATLAB desktop you want to use**, enter the following. Share the session again after starting a new MATLAB desktop.

   ```matlab
   bridgeCheck = 42;
   shareMATLABSession()
   ```

4. From the same PowerShell directory, install in your preferred client.

   **Codex**

   ```powershell
   codex plugin marketplace add .\.local\marketplace
   codex plugin add circuit-bridge@circuit-bridge-local
   ```

   **Claude Code**

   ```powershell
   claude plugin marketplace add .\.local\marketplace
   claude plugin install circuit-bridge@circuit-bridge-local
   ```

5. Open a new chat and ask **“Use Circuit Bridge to read the value of bridgeCheck from my shared MATLAB desktop.”** An answer of **42** confirms the client reached the intended workspace.

Keep the checkout or extracted folder in place. Setup writes a machine-specific marketplace under `.local/marketplace` and downloads the connector to `%LOCALAPPDATA%\CircuitBridge\runtime`. On upgrade, update the source, run `.\Setup.ps1`, then run `codex plugin add circuit-bridge@circuit-bridge-local` or `claude plugin update circuit-bridge@circuit-bridge-local`. Register the marketplace again if you move the folder.

## Commands

In Claude Code, type the slash command followed by your request. In Codex, type `$` and select the corresponding skill, or use `/skills` in the CLI. Commands can refer to the model already under discussion.

| Task | Claude Code | Codex skill |
| --- | --- | --- |
| Build an editable circuit and testbench | `/circuit-bridge:build` | `$circuit-bridge:build` |
| Run a model and show waveforms | `/circuit-bridge:simulate` | `$circuit-bridge:simulate` |
| Check measurements against limits | `/circuit-bridge:verify` | `$circuit-bridge:verify` |
| Compare component values or designs | `/circuit-bridge:compare` | `$circuit-bridge:compare` |
| Diagnose a failure and test a repaired copy | `/circuit-bridge:repair` | `$circuit-bridge:repair` |
| Export a purchasing list for a specific revision | `/circuit-bridge:bom` | `$circuit-bridge:bom` |

For example, with a buck converter model open in your project, enter `/circuit-bridge:compare L1 at 68 µH and 100 µH under identical loads. Show the voltage ripple and peak current in MATLAB.`

## In the MATLAB desktop

These captures come from a three-zone lighting project run in MATLAB R2026b with Simulink. Each LED zone draws from the same buck converter. The model exposes L1 as a parameter, which lets Circuit Bridge change the inductor while keeping the load schedule and controller gains fixed.

![Simulink model showing the sampled controller, buck converter, three LED zones and L1 parameter](docs/screenshots/lighting-model.png)

The MATLAB comparison figure shows the rail as the lights turn on, the peak inductor current, and the rail at half brightness. In this run, changing L1 from 68 to 100 µH reduced full-load ripple from **25.8 to 17.5 mV peak-to-peak**. The minimum rail voltage during turn-on also fell, from **4.626 to 4.586 V**. Both values matter when deciding which inductor to build with.

![MATLAB figure comparing 68 and 100 microhenry inductors during turn-on and dimming](docs/screenshots/inductor-comparison.png)

## Run the included example

The included divider bank has 1,024 channels and runs in base MATLAB. Open a chat in the repository folder and enter `/circuit-bridge:verify Run examples/divider-bank/project.json and show me the voltage limits and measured values.` In Codex, select `$circuit-bridge:verify` and use the same request.

To run the same testbench directly from PowerShell:

```powershell
.\Run-Project.ps1 .\examples\divider-bank\project.json -OutputDirectory .\runs
```

Expect six passing checks, a nominal output of 2.500 V, and supply current of 0.256 A. The runner prints its unique run folder. Open `report.json` for measured values and limits, `design/` for a snapshot of the inputs, and `parts-to-buy.csv` for the purchasing list. Review rows marked **needs selection** before ordering. Simulation results apply to the modeled conditions. Validate the physical build on the bench.

For a repair comparison, give the runner the corrected project and the earlier run folder using `-Baseline`. It preserves the original verification contract and reports the design changes. [Project format and measurement schema](plugin/skills/circuit-bridge/PROJECTS.md)

## Troubleshooting

- **MATLAB cannot find `shareMATLABSession`.** Run setup with `-SetupMatlabToolbox` for that MATLAB installation, then share its desktop.
- **Desktop attachment fails.** Reissue `shareMATLABSession()` in the intended window and restart the client session. Approval prompts for MATLAB tool calls appear in the client. MATLAB executes code with your Windows account's permissions.
- **The commands are missing.** Check that local setup completed and that your client registered the generated `.local/marketplace` directory. Open a fresh chat after installation.
- **The batch example cannot find MATLAB.** Run `Get-Command matlab` in the same PowerShell window and add your installation's `bin` directory to PATH if necessary.

## Contributors

Created and maintained by [@ConQueror567](https://github.com/ConQueror567).

## Contributing

Run `python -m unittest discover -s tests` for the offline runner tests. With a MATLAB license, also run the divider-bank example above. GitHub Actions checks the Windows package and command files on pushes and pull requests. When reporting a problem, include the client, MATLAB release, command and a small reproducible example that you can share publicly.

## License

The Circuit Bridge source, skills, examples and icon are distributed under the [MIT License](LICENSE). MATLAB and Simulink require their own MathWorks licenses. The installer downloads the MathWorks MATLAB MCP Server separately under its [upstream license](https://github.com/matlab/matlab-mcp-server/blob/v0.16.2/LICENSE.md). Circuit Bridge is an independent community project.
