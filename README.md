<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/brand/mag-logo-on-dark.svg">
  <img src="docs/brand/mag-logo-on-light.svg" alt="MAG" height="48">
</picture>

# MAG-agent

**Your idea + a team of Claude Code agents = a case, a schematic and a routed PCB.**<br>
Each agent attaches to one request board, and each number it uses must show a datasheet page.

[![License: MIT](https://img.shields.io/badge/License-MIT-555B65?labelColor=%231E2023)](LICENSE) ![Runs on Claude Code](https://img.shields.io/badge/runs%20on-Claude%20Code-555B65?labelColor=%231E2023) ![Platform: Windows](https://img.shields.io/badge/platform-Windows-555B65?labelColor=%231E2023)

<p>
<picture>
  <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="docs/images/route-phone-dark.png">
  <source media="(max-width: 600px)" srcset="docs/images/route-phone-light.png">
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/flow-dark.svg">
  <img src="docs/images/flow-light.svg" alt="You talk to the requirements interview, which writes spec.yaml. The main supervisor posts work to the Agent Bus, a request board made of files. The parts, guide, mech, sch, sch-verify, pcb and pcb-verify agents take requests from the bus. Approval cards come back to you, and a read-only dashboard shows the bus. BOM and firmware agents are not built yet. On a narrow screen the same route is drawn top to bottom, with the case, the schematic and the board of a test product next to the agent that made each." width="860">
</picture>
</p>

[Quick start](#quick-start) · [What it does](#what-it-does) · [Agents](#agents) · [Limits](#limits) · [한국어](README.ko.md)

You describe a product. A requirements agent interviews you and writes a spec. A supervisor splits the work, and specialist agents pick parts, design the case, draw the schematic and lay out the board. Separate verifier agents then check the schematic and the PCB against the datasheets, and a script refuses any result that has a value without a source.

<img src="docs/images/hero.png" alt="Exploded case, routed PCB and part of the power schematic of a test product" width="860">

<sub>A test product made with it: the case, the routed board and part of the power schematic.</sub>

## What it does

1. **Interview → spec.** `/requirements-interview` asks about the product and writes `spec.yaml`. A contract checker (`scripts/check_spec_contract.py`) rejects a spec with missing fields before any design starts.
2. **Spec → approved parts.** The `parts` agent searches for candidates, reads the datasheets and gives each part a verdict. Claude and Codex search separately and the results are compared. You approve key parts from a comparison page where each value links to its datasheet page.
3. **Datasheets → design guidelines.** The `guide` agent reads the manufacturer documents of each approved part section by section and writes the circuit, placement, routing and mechanical guidelines it finds, each with its page. Codex reads the same documents separately and the two lists are compared. The agents after it design from these guidelines, and the verifiers check against them.
4. **Parts + the designer's rules → case.** The `mech` agent builds the case in Fusion 360 or SolidCraft (chosen per project in the spec, `mechanical.cad_tool`). The rules cover wall thickness, screw bosses, USB opening and assembly order. The agent measures the case and checks it against the real PCB for interference.
5. **Parts + circuit blocks → schematic.** The `sch` agent places reusable, already-reviewed blocks (13 so far: charger, LDO rail, ESP32-S3, audio codec and others) into KiCad, then runs ERC, rule checks and ngspice.
6. **Schematic → routed PCB.** The `pcb` agent places parts, routes power and critical nets first, autoroutes the rest and adds ground vias and pours.
7. **KiCad files + datasheets → verdict.** `sch-verify` and `pcb-verify` can only read the KiCad files. They compare pins, ratings, land patterns and manufacturing limits with the datasheets and write a verdict file.
8. **Bus → dashboard.** A loop with no model in it (`scripts/watch.py`) computes progress and delay every 30 seconds. A read-only web dashboard shows agents, requests, results, the schematic and PCB side by side, and STEP files in 3D.

## How it works

**Agents talk through a board, not through the supervisor.** A request is a file that moves through `01-Open → 02-Claimed → 03-Waiting → 04-Closed`. Only `scripts/bus.py` changes its state. The runner starts the agent in charge with `claude -p --agent <name>` and resumes the same session when a sub-request finishes or when you answer a card. The supervisor plans, watches and reports. It does not relay messages.

**Two levels of rules.**

| Level | What it covers | If broken |
|---|---|---|
| L1 Hard | JLCPCB process limits, datasheet absolute maximum ratings, ERC and DRC | Must be fixed |
| L2 Soft | The designer's own rules in `rules/*.md`, more than 80 IDs such as `MECH-S04` and `PCB-S06` | Allowed, but the rule ID and the reason are recorded |

**Every number has a source.** Values, part numbers and pin data carry a datasheet URL, a page and the date they were read. Datasheet tables are extracted by a script (`scripts/ds_figure.py`) so that agents read tables, not whole PDFs.

**Approvals happen at task boundaries.** An agent that needs a decision ends with a card. You pick an option with `bus.py answer` and the same session continues.

**Cheap to run.** Each agent gets only the model, tools and MCP servers it needs (`shared/bus/agents.yaml`), plus an index of its input files. In our measurement this cut the cost of an agent's first turn by 91% with the same answers ([measurement](docs/evaluations/2026-11-30_baseline-tokens.md)).

## Agents

**On the bus now**

| Agent | Job | Status |
|---|---|---|
| requirements | Interview, then `spec.yaml` | Done |
| main | Checks the spec, plans stages, opens approval cards, diagnoses delays | Works alone. A full run with all sub-agents is not verified yet |
| parts | Finds and judges parts, builds the comparison page and per-part evidence | Done, measured over five runs |
| guide | Reads manufacturer documents, writes design guidelines per part | Done, run on the 16 parts of the test product |
| mech | Case design in Fusion 360 or SolidCraft, measurement, interference check | Done, used on a test product |
| sch | Schematic from circuit blocks, ERC, ngspice | Done, used on a test board |
| sch-verify | Checks the schematic against datasheets | Done |
| pcb | Placement and routing in KiCad | Used on a test board. Unattended routing through the bus is not verified yet |
| pcb-verify | Checks the board against process limits and datasheets | Done |

**Open slots:** BOM and firmware. These agents are not built yet.

The agents have been run on one test product so far: an ESP32-S3 board with a Li-Po charger and an audio codec, on a round PCB in a 3D-printed case.

## Why you can trust the result

- **Scripts check the agents.** `scripts/check_parts_verified.py` rejects a `pass` that has a value without a source, a value read off a graph, an absolute maximum violation, or an end-of-life part. The agent is sent back to try again.
- **The verifier is a different agent.** Verifier agents get no Edit tool and no KiCad MCP server, and their shell access is limited to checking scripts.
- **Two models, compared.** Part search and comparison tables are done by Claude and by Codex separately. Cells where they differ are marked, and unresolved differences stay marked as unresolved.
- **The bus has limits.** Three retries, depth three, loop detection, one writer per shared file, and a stop when an input file changes under a running request.
- **Tests run offline.** 30 test files use a fake agent and a fake Codex, so they need no network and cost nothing.

## Quick start

### What you need

| Need | For |
|---|---|
| Windows 10 or 11 | The only platform it has been run on |
| [Claude Code](https://claude.com/claude-code) CLI, signed in | Every agent runs as `claude -p` |
| Python 3.13 | All scripts. This is the version it is run on |
| Node.js | One hook and the KiCad MCP server |
| KiCad 10 | `sch`, `sch-verify`, `pcb`, `pcb-verify` |
| [KiCAD-MCP-Server](https://github.com/mixelpixx/KiCAD-MCP-Server) | `sch` only |
| Fusion 360 or SolidCraft | `mech` only, through `scripts/cad.py` |
| ngspice, Codex CLI | Optional: simulation and cross-checking |

You can try the bus, the watcher and the `parts` agent with only the first four.

### Install

```powershell
git clone https://github.com/jacker6877-for-mag/MAG-agent.git
cd MAG-agent
pip install pyyaml ezdxf pymupdf pillow matplotlib
```

Check that it works. These tests use fake agents, so they call no model:

```powershell
python scripts/test_bus.py
python scripts/test_watch.py
```

Two settings depend on your PC:

| File | What it expects |
|---|---|
| `.claude/settings.json` | Three hooks that call [graphify](https://github.com/Graphify-Labs/graphify). Delete them if you do not use it |
| `shared/bus/mcp/sch.json` | KiCAD-MCP-Server at `%USERPROFILE%\tools\KiCAD-MCP-Server`. Change the path if yours is elsewhere |

If ngspice is not at `~/tools/ngspice-47`, set the `NGSPICE` environment variable to `ngspice_con.exe`.

### Run your first project

Real runs call Claude with the Opus model and use your plan's limits.

1. Create the project folders.

   ```powershell
   python scripts/init_project.py my-product
   ```

2. Open Claude Code in the repository and run the interview. It writes `projects/my-product/00-Spec/spec.yaml`.

   ```
   /requirements-interview
   ```

3. Post the first request and start the runner.

   ```powershell
   python scripts/bus.py post --project my-product --topic main.start --from user --input spec=00-Spec/spec.yaml --goal "Design the product in the spec"
   python scripts/bus.py run --project my-product --agents main,parts,guide,mech,sch,sch-verify,pcb,pcb-verify
   ```

4. See what is waiting for you and answer it.

   ```powershell
   python scripts/bus.py status --project my-product
   python scripts/bus.py answer <req_id> <choice> --project my-product
   ```

To use one agent without the supervisor, post to its topic directly, for example `--topic parts.select` with `--agents parts`. Requests for agents that are not running become cards for you.

### Dashboard

```powershell
python dashboard/server.py --setup
python dashboard/server.py
python scripts/watch.py run
```

`--setup` asks for a user name and a password and makes a self-signed certificate. All three stay on your PC and are not tracked by git. Then open `https://localhost:8443`. Details are in [`dashboard/README.md`](dashboard/README.md).

## Limits

> **No board designed by these agents has been manufactured and measured yet.** Treat the output as a reviewed draft and check it yourself before you order anything. The agents never place orders.

- Windows only so far. Paths, file locks and the Fusion 360 runner assume it.
- The agent definitions, rules and most documents are written in Korean. The agents work in Korean.
- The L2 rules are one designer's preferences. Read `rules/` and change them to yours.
- Manufacturing limits are JLCPCB's.
- BOM and firmware agents do not exist yet. The supervisor holds their work.

## Documentation

| Document | Content |
|---|---|
| [`docs/reference.ko.md`](docs/reference.ko.md) | Detailed reference for the bus, watcher, token saving and the parts agent (Korean) |
| [`docs/architecture.md`](docs/architecture.md) | Architecture and the decisions behind it |
| [`shared/bus/bus.md`](shared/bus/bus.md) | How to operate the bus, the supervisor and the watcher |
| [`shared/contracts/`](shared/contracts/) | File contracts between agents |
| [`rules/`](rules/) | L2 design rules and part criteria |
| [`docs/evaluations/`](docs/evaluations/) | Measurements and run records |
| [`docs/HANDOFF.md`](docs/HANDOFF.md) | Current state and what comes next |

## Repository layout

| Path | Content |
|---|---|
| `.claude/agents/` | Agent definitions |
| `.claude/skills/` | `/requirements-interview`, `/mech-design-rules` |
| `scripts/` | Bus, watcher, checkers, KiCad, Fusion and SolidCraft tools, tests |
| `shared/` | Bus registry, contracts, circuit blocks, footprints, part models, datasheet evidence |
| `rules/` | L2 rules |
| `dashboard/` | Read-only web dashboard |
| `projects/` | Your hardware projects. Not tracked by git |

## Contributing

Issues and pull requests are welcome, in English or Korean. Good first contributions are reports from running it on another PC, new circuit blocks with their datasheet evidence, and process limits for other board houses. Please run the tests in `scripts/` before you open a pull request. Details are in [`CONTRIBUTING.md`](CONTRIBUTING.md). To report a vulnerability, see [`SECURITY.md`](SECURITY.md).

## License

[MIT](LICENSE). Datasheet excerpts, part models and KiCad-derived files keep their owners' terms. See [NOTICE.md](NOTICE.md).

If this project is useful to you, [a star](https://github.com/jacker6877-for-mag/MAG-agent) helps other hardware people find it.
