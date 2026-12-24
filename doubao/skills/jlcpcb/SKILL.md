---
name: jlcpcb
description: JLCPCB PCB fabrication and assembly — BOM/CPL generation, basic vs extended parts, assembly constraints, design rules, ordering workflow. Use with KiCad for JLCPCB manufacturing. Use this skill when the user mentions JLCPCB, wants to order PCBs or assembled boards, needs prototype bare PCBs and stencils, wants to know JLCPCB design rules and capabilities, or is asking about PCB manufacturing costs or turnaround times. For gerber/CPL export, stencil ordering, and BOM management, see the `bom` skill.
---

# JLCPCB — PCB Fabrication & Assembly

JLCPCB is a PCB fabrication and assembly service based in Shenzhen, China. It is a sister company to LCSC Electronics (common ownership) — they share the same parts library.

**Typical usage**: Order bare prototype PCBs + framed stencil from JLCPCB during prototyping (parts sourced separately from DigiKey/Mouser, hand-assembled in lab). For production runs (100s qty), order fully assembled boards from JLCPCB using LCSC parts. PCBWay is an alternative assembler. For component searching, see the `lcsc` skill. For BOM management, gerber/CPL export, and stencil ordering, see the `bom` skill.

## Related Skills

| Skill | Purpose |
|-------|---------|
| `kicad` | Read/analyze KiCad project files, DFM scoring against JLCPCB capabilities |
| `bom` | BOM management, gerber/CPL export, stencil ordering |
| `digikey` | Search DigiKey (prototype sourcing, primary — also preferred for datasheet downloads via API) |
| `mouser` | Search Mouser (prototype sourcing, secondary) |
| `lcsc` | Search LCSC (production sourcing — JLCPCB uses LCSC parts library) |
| `pcbway` | Alternative PCB fabrication & assembly |
| `emc` | EMC pre-compliance risk analysis — run before fab to catch EMC issues |
| `spice` | SPICE simulation — verify analog subcircuits before committing to fab |

## Assembly Parts Library

### Part Categories

| Category | Description | Assembly Fee |
|----------|-------------|--------------|
| **Basic** | Common parts (resistors, caps, diodes, common ICs) pre-loaded on pick-and-place machines | No extra fee |
| **Extended** | 300k+ less common parts loaded on demand | $3 per unique extended part |

> Categories and the $3 example are historical references, not current quotes or
> stock guarantees. Verify each part's current category, stock, setup/feeder fee,
> promotions and order mode; record official source, date and conditions.

### LCSC Part Numbers

Every assembly component is identified by an **LCSC Part Number** (`Cxxxxx`, e.g., `C14663`). This is the definitive identifier for BOM matching. See the `lcsc` skill for searching parts.

### Parts Search (JLCPCB-Specific)

- Parts library: `https://jlcpcb.com/parts/componentSearch?searchTxt=<query>`
- Basic parts only: `https://jlcpcb.com/parts/basic_parts`

## BOM Format for Assembly

JLCPCB accepts CSV, XLS, or XLSX BOMs with these columns:

| Column | Required | Description |
|--------|----------|-------------|
| `Comment` / `Value` | Yes | Component value (e.g., 100nF, 10k) |
| `Designator` | Yes | Reference designators, comma-separated (e.g., C1,C2,C5) |
| `Footprint` | Yes | Package/footprint name |
| `LCSC Part #` | Recommended | LCSC part number (Cxxxxx) — guarantees exact match |

Use the current upload template. **"LCSC Part #"** and **"LCSC Part Number"**
are common headers; verify actual importer requirements and part matching.

### KiCad BOM Export for JLCPCB

1. In KiCad schematic editor, add an `LCSC` field to each symbol with the LCSC part number
2. Export BOM as CSV with columns: Reference, Value, Footprint, LCSC
3. Rename columns to match JLCPCB's expected format:
   - `Reference` -> `Designator`
   - `Value` -> `Comment`
   - `Footprint` -> `Footprint`
   - `LCSC` -> `LCSC Part #`

For gerber export settings, CPL format, and stencil ordering, see the `bom` skill.

Keep raw BOM/CPL files. Normalize designators; report duplicates, missing fields
and mismatches. Merge only matching value/footprint/part identity, without joining
different LCSC or manufacturer part numbers. `Quantity` equals per-board unique
designators; batch demand uses assembled quantity plus explicit attrition.

## JLCPCB Official API (Approval Required)

Apply at `https://api.jlcpcb.com`. Access is gated — requires review based on order history and business profile.

Available APIs (once approved):
- **Components API** — real-time pricing, inventory, component specs
- **PCB API** — upload gerbers, get quotes, place orders, track status
- **Stencil API** — stencil quoting and ordering
- **3D Printing API** — SLA/MJF/SLM/FDM ordering

## PCB Design Rules (JLCPCB Capabilities)

Check `https://jlcpcb.com/capabilities/pcb-capabilities` and the current order/
stackup page. Record layers, copper weight, material, finish, thickness, process,
official source and date. Minima from different processes are not one jointly
achievable rule set. Unverified limits remain pending, not invented values.

### Standard PCB (1-2 layers)

| Parameter | Verify for selected process |
|-----------|---------|
| Trace width / spacing | Layer, copper weight and manufacturing class |
| Via diameter / drill | Drill and annular-ring requirements together |
| Annular ring / min hole | Plated/non-plated holes and drill tolerances |
| Board thickness | Available material and stackup |
| Min / max board size | Board, panel, routing and assembly constraints |

### Multi-layer (4+ layers)

| Parameter | Verify for selected process |
|-----------|---------|
| Trace width / spacing | Outer/inner layers, copper weight and stackup |
| Via diameter / drill | Standard/advanced process and annular ring |
| Board thickness | Stackup and impedance requirements |

### Importing DRU into KiCad

If you have a JLCPCB `.kicad_dru` design rules file, import it in KiCad Board Editor > Board Setup > Design Rules > Import Settings.
Inspect its source/version and process first, then verify imported constraints
and run DRC. Use `kicad` for project/DFM checks and `bom` for exports.

## Assembly Constraints

### Economic vs Standard Assembly

| Feature | Economic | Standard |
|---------|----------|----------|
| Sides | Verify current support | Verify current support |
| Component types | Verify eligible SMT parts | Verify SMT/THT and individual process |
| Package / pitch | Check actual package and handling limits | Check actual package and handling limits |
| Turnaround / fees | Current stock, process and quote | Current stock, process and quote |

Choose Economic/Standard from the board's needs and current official capabilities
at `https://jlcpcb.com/capabilities/pcb-assembly-capabilities` and order page.
Historical names and thresholds are not proof of current service support.

### General Constraints

- Verify minimum order, fabricated vs assembled quantity, unique-part limits,
  setup/extended fees and panel constraints on the current order.
- Establish SMT, supported THT, DNP, hand-solder and non-component scope first.
  Remove DNP and out-of-scope parts from uploaded BOM/CPL, retaining separate
  lists. Pure SMT orders cannot include unsupported THT with only a hand-solder note.
- For required placements, final assembly BOM/CPL sets match with one placement
  per designator. Supported THT follows its service's actual file requirements.

## Rotation Offsets

Do not apply universal footprint-family offsets. Rotation depends on the exact
footprint, part, exporter, side and platform convention.

1. Preserve source CPL; inspect units, origin, side, footprint axes, datasheet
   Pin 1/polarity and platform preview for affected designators.
2. Correct only evidence-supported errors; normalize modulo 360 and preserve
   unrelated positions/layers.
3. Record old/new angles and evidence. No reported failure means unchanged,
   not verified correct; platform review is not proof of every orientation.
4. Reuse a proven correction only for the same footprint/part/export convention,
   and recheck the revised preview and any subsequent version change.

## Ordering Workflow

### Prototype Order (Bare PCB + Stencil)

1. **Export gerbers** from KiCad (see `bom` skill for export settings)
2. Upload gerbers to `https://cart.jlcpcb.com/quote` — configure layers, thickness, color, qty
3. Add a **framed stencil** if needed for the assembly method and available tooling;
   verify paste layers, sides, frame and panel configuration
4. Review quote, quantity, shipping and order-specific delivery estimate, then
   order within authorization; arrival in a week is not guaranteed

### Production Order (Assembled Boards)

1. **Export gerbers** from KiCad (see `bom` skill for export settings)
2. **Export BOM** as CSV with LCSC part numbers (format above)
3. **Export CPL** (placement file) as CSV (see `bom` skill for format)
4. Upload gerbers to `https://cart.jlcpcb.com/quote` — configure layers, thickness, color, qty
5. Enable "PCB Assembly", select verified Economic/Standard service and scope;
   confirm fabricated, assembled and panel quantities
6. Upload scope-filtered BOM/CPL after local parity checks
7. Review part matching — fix any unmatched parts by searching LCSC numbers
8. Review orientation preview, shortages/substitutions, quote and delivery, then
   confirm and order within authorization. File preparation alone does not
   authorize upload/payment; reuse order authorization already provided

### Translating Altium / KiCad BOM and CPL files

For boards exported from Altium (or other tools) whose BOM/CPL formats
don't match JLCPCB's expected columns, the `bom` skill ships
`translate_bom_pnp.py` to convert them. Two subcommands:

Resolve the related `bom` skill's actual installed script path and inspect
`--help` first. This package does not contain that script. If missing, report
the dependency and use available tooling for equivalent field/units conversion;
do not invent an installed converter or claim importer acceptance.

```bash
# BOM: KiCad/Altium CSV → JLCPCB BOM CSV (Comment, Designator, Footprint,
#                                         LCSC Part #, MPN, Manufacturer,
#                                         Quantity, Notes)
python3 skills/bom/scripts/translate_bom_pnp.py bom input_bom.csv -o jlc_bom.csv

# CPL: input CPL → JLCPCB Pick-and-Place CSV (Designator, Mid X, Mid Y,
#                                              Layer, Rotation), with mil→mm
#                                              and TopLayer/BottomLayer
#                                              normalization
python3 skills/bom/scripts/translate_bom_pnp.py pnp input_cpl.csv -o jlc_cpl.csv
```

#### The 3-step PCBA upload workflow (avoids rejection)

JLCPCB's PCBA web upload rejects orders when the CPL contains designators
that aren't in the BOM (mechanical holes, fiducials, test points, etc.
that appear in the CPL output but aren't assembly components). The
translator's `--bom` filter mode solves this:

1. **Translate the final assembly-scope BOM first** — produces the JLCPCB-format BOM and
   establishes the authoritative designator set:
   ```bash
   python3 skills/bom/scripts/translate_bom_pnp.py bom input_bom.csv -o jlc_bom.csv
   ```

2. **Translate the CPL with `--bom` filter** — intersects CPL designators
   with BOM designators, dropping orphans:
   ```bash
   python3 skills/bom/scripts/translate_bom_pnp.py pnp input_cpl.csv -o jlc_cpl.csv --bom jlc_bom.csv
   ```
   The returned `filtered_orphans` count plus `filtered_orphan_samples`
   list lets the operator confirm which CPL rows were dropped — sanity-
   check this list before uploading. Common orphans (mounting holes,
   fiducials, test points) are expected; anything else may indicate a
   BOM/PCB mismatch worth investigating. Intersection does not find BOM-only
   missing placements or prove service support: check both set differences,
   duplicate placements and the DNP/THT/hand-solder lists before upload.

3. **Tabulate consigned-parts cost separately** — JLCPCB's quote does
   not auto-itemize consigned (user-supplied) part costs. Build a quote
   summary that shows: PCB fabrication, PCBA assembly fee, basic vs
   extended parts cost (per JLCPCB invoice), and a separate
   user-sourced parts subtotal **consumed by this batch**. Separate procurement
   cash outlay, consumed landed cost and remaining inventory. Include logistics,
   tax/setup and scrap consistently without double counting. Good-board unit
   cost is batch cost / actual good boards; zero good boards is undefined.
   Apply [references/delivery-checks.md](references/delivery-checks.md).

This workflow is documented because JLCPCB's web upload UX silently
rejects orphan-designator CPLs with an unhelpful error; the parity
check via `--bom` is the single highest-value step in shipping a
clean PCBA order.

## Tips

- **Prefer suitable Basic parts** — verify stock, price and compatibility;
  category does not guarantee stock or faster assembly
- **Check stock before ordering** — extended parts can go out of stock; use the `lcsc` skill to search
- **Panel by JLCPCB** — compare dimensions, assembly needs and actual quote
- **Lead-free requirements** — PCB finish (HASL/lead-free HASL/ENIG) and assembly
  solder alloy are separate choices; verify both without assuming defaults
- **Impedance control** — available for multi-layer boards, specify stackup in order notes
- **Castellated holes** — supported, enable in order options
- **V-cuts and mouse bites** — supported for panel separation
- **Silkscreen / edge clearance** — verify current limits, edge process and
  readability/assembly needs before applying project rules
