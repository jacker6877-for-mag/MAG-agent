# NOTICE

The MIT license in [LICENSE](LICENSE) covers what this project wrote: the scripts, agent definitions, skills, rules, contracts, documents and the dashboard.

The files below come from, or are made from, other people's material. The MIT license does not change their terms.

| Path | What it is | Terms |
|---|---|---|
| `shared/ds/` | Values and short excerpts taken from manufacturer datasheets, each with its page number | The datasheets belong to their publishers. The excerpts are here as references to the source |
| `shared/mech/parts/` | STEP and DXF part models and dimension files, made from manufacturer datasheets and models | Part names and drawings belong to the manufacturers. Manufacturer original files (`_vendor/`) are not in this repository |
| `shared/mech/reference/` | Reference photos and pictures for design rules | Their origin is still being confirmed. Do not reuse them outside this repository |
| `shared/kicad/hw.pretty/`, `shared/kicad/hw.kicad_sym`, `shared/kicad/hw_power.kicad_sym` | Footprints and symbols. Most are drawn from manufacturer land patterns. Some are copies or changes of KiCad library items | Items taken from the KiCad libraries stay under [CC-BY-SA 4.0 with the KiCad library exception](https://www.kicad.org/libraries/license/) |
| `shared/kicad/footprints.txt` | A list of footprint names from the KiCad libraries | Same as above |
| `shared/spice/` | SPICE models written from datasheet values. Manufacturer models are not in this repository, only where to get them (`source.yaml`) | Manufacturer models keep their own terms |

Programs this project runs but does not include, each under its own license: Claude Code, KiCad, Fusion 360, ngspice, Codex CLI, KiCAD-MCP-Server, kicad-mcp-pro, graphify. Python packages it imports: PyYAML, ezdxf, PyMuPDF, Pillow, matplotlib.

PyMuPDF is licensed under AGPL-3.0 (or a commercial license from Artifex). The scripts that read datasheet PDFs import it. This repository does not include it, but if you ship or host a product built on those scripts together with PyMuPDF, the AGPL terms apply to that product.
