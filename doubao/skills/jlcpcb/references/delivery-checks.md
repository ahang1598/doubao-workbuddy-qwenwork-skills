# Manufacturing delivery checks

- Apply the current official upload template. Preserve raw files and record
  changed fields/designators. Match value, package and actual part identity;
  per-board Quantity equals unique designator count, batch demand includes
  assembled boards/panels and separately documented attrition.
- Assembly scope is established before filtering. DNP, mechanical features and
  hand-solder parts are excluded from the uploaded assembly BOM/CPL and retained
  in separate lists. Check unsupported THT for a pure SMT order. Supported THT
  follows the selected service's actual placement/file requirements.
- Check BOM-minus-CPL and CPL-minus-BOM, duplicates and expected count. A
  `--bom` intersection only drops CPL orphans; it cannot detect missing placements.
  Explain every removal; unexpected lost components block upload.
- Check CPL units, origin, top/bottom convention and rotation modulo 360. Correct
  only evidence-supported placements using footprint axes, datasheet polarity/
  Pin 1 and platform preview. Preserve all unrelated positions and layers.
- Record current official source/date and selected process for manufacturing
  limits, parts stock/category, fees and delivery estimate. Verify combinations
  of trace, spacing, copper, via/drill and annular ring; minima are not universal.
- Split PCB, assembly/setup, platform components, batch-consumed consigned
  materials and other attributable costs. For one valuation basis:
  `opening inventory + landed purchases - closing inventory = batch consumption`.
  Allocate freight/tax and losses consistently; do not count full procurement
  and remaining inventory as batch expense. Show procurement and inventory
  separately. `cost per good board = batch cost / actual good-board count`;
  zero good boards is undefined.
- Report local file checks separately from actual importer/preview acceptance.
  Only claim upload, order or payment completion from the corresponding receipt.
