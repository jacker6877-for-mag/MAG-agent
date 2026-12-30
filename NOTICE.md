# NOTICE

The MIT license in [LICENSE](LICENSE) covers what this project wrote itself: the scripts, agent definitions, skills, rules, contracts, the dashboard and the project's own documents. It does not cover the material in the table below.

The files below come from, or are made from, other people's material. The MIT license does not change their terms.

| Path | What it is | Terms |
|---|---|---|
| `shared/ds/` | Values and short excerpts taken from manufacturer datasheets, each with its page number | The datasheets belong to their publishers. The excerpts are here as references to the source |
| `shared/mech/parts/` | STEP and DXF part models and dimension files, made from manufacturer datasheets and models | Part names and drawings belong to the manufacturers. Files downloaded from manufacturers are kept out of this repository |
| `shared/mech/reference/` | Reference photos and pictures for design rules | Their origin is still being confirmed. Do not reuse them outside this repository |
| `shared/kicad/hw.pretty/` | Footprints with pads drawn from manufacturer land patterns. Seven of them also take parts of a KiCad library footprint (courtyard, silkscreen, fab layer, 3D model link, or the whole footprint), as each file's description says: `AOS_SOT23_PO-00001`, `Maxim_TQFN-16-1EP_3x3mm_…`, `Texas_DGK0008A_…`, `Texas_DQA0010A_…`, `Texas_DRB0008A_ThermalVia_…`, `Texas_DRC0010J_…`, `Texas_DRV0006A_…` | The parts taken from the KiCad libraries (© KiCad Library contributors) stay under [CC-BY-SA 4.0 with the KiCad library exception](https://www.kicad.org/libraries/license/). The exception lets you use them in a design under any license. It does not turn the footprints themselves into MIT files |
| `shared/kicad/hw.kicad_sym`, `shared/kicad/hw_power.kicad_sym` | Symbols made for this project from datasheet pin tables. One symbol (the SOT563 dual MOSFET) takes its graphics from KiCad `Transistor_FET:PMDT290UCE` | MIT, except the graphics taken from KiCad, which stay under the KiCad library terms above |
| `shared/kicad/footprints.txt` | A list of footprint names found in a KiCad installation | Names only |
| `shared/spice/` | SPICE models written from datasheet values. Manufacturer models are not in this repository, only where to get them (`source.yaml`) | Manufacturer models keep their own terms |

Programs this project runs but does not include, each under its own license: Claude Code, KiCad, Fusion 360, ngspice, Codex CLI, KiCAD-MCP-Server, kicad-mcp-pro, graphify. Python packages it imports: PyYAML, ezdxf, PyMuPDF, Pillow, matplotlib, and KiCad's `pcbnew` module.

Two of these are copyleft. PyMuPDF is licensed under AGPL-3.0 (or a commercial license from Artifex) and is imported by the scripts that read datasheet PDFs. `pcbnew` is part of KiCad (GPL-3.0 or later) and is imported by the PCB scripts. This repository includes neither, and its own source stays MIT. If you ship or host a product that combines these scripts with those libraries, their terms apply to that product.
