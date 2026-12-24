---
name: check-hiking-gear
description: 当需要检查徒步装备时，根据用户提供的条件审核装备清单，输出带重量信息的检查表、共用物品分工、缺失的必需装备，以及出发前检查事项，确保不降低安全要求。
license: MIT
allowed-tools: Read
metadata:
  revision: 2026-10-29-r1
---

## Agent scope and execution boundary

This prepared package is a natural-language planning and evidence-review workflow.
Use information, photographs, transcripts or records supplied in the conversation.
Return the requested guide, draft, table or notes in the conversation; save a new
file only in a user-authorized workspace when a file is requested. Mark missing
inputs, unperformed physical work and untested results explicitly. Physical
demonstrations, field capture, rehearsal and real-world decisions belong to people;
never mark them completed from a plan alone.

No skill-specific interpreter, shell, browser automation, CLI, SDK, MCP server,
OCR/transcription service, model API, account or credential is required. A host's
ordinary dialogue and attachment-reading capabilities remain subject to that
host's own terms; this package does not certify the host or relicense it.
References to tools a person owns are planning inputs, not instructions to invoke
their software. Use supplied evidence or report an evidence gap.

Installation, privileged execution, automatic scheduling, sending, uploading,
publishing, booking, charging and overwriting are outside this package's workflow.
Any later request for such an action requires separate, action-specific approval
and a fresh dependency/runtime audit. Optional sibling skill names below are
reading suggestions, not mandatory delegation or required package files.

## Safety and verification details

Weights are approximate planning targets, never reasons to delete safety
essentials. Water must cover the longest credible refill gap plus a reserve,
using duration, heat, exertion, source reliability and individual needs; 1.5 L
is not a universal sufficient allowance. Do not infer a source is usable from a
map symbol. Every member retains personal medication, essential layers and a
navigation/lighting plan; shared first aid and shelter must remain accessible if
the group separates. Replace unknown item weights with a pending-weigh flag.

Microspikes, crampons, avalanche equipment and ropes are not interchangeable.
Technical or winter terrain requires verified training, suitable equipment and a
qualified route-specific review; an equipment list alone does not qualify a
hiker. Do not prescribe medicines. Mark user-reported packing, fit checks and
route loading separately from checks actually evidenced. Include item, purpose,
weight, owner, shared/personal, packed status and missing-evidence columns.

# Check Hiking Gear

Generate and verify a hiking gear checklist optimized for the specific conditions of a planned hike.

## When to Use

- Preparing for a day hike or multi-day trekking tour
- Packing for a group and distributing shared gear
- Adapting a standard gear list to specific season or conditions
- Reviewing gear before departure to catch missing items
- Managing pack weight for long or technical routes

## Inputs

- **Required**: Hike duration (day hike, overnight, multi-day)
- **Required**: Season and expected temperature range
- **Required**: Trail difficulty (SAC T1-T6 or descriptive)
- **Optional**: Maximum elevation and expected conditions (snow, rain, heat)
- **Optional**: Group size (for distributing shared gear)
- **Optional**: Target pack weight or weight limit
- **Optional**: Special requirements (via ferrata gear, glacier equipment, photography)

## Procedure

### Step 1: Assess Conditions

Determine the environmental factors that drive gear selection.

```text
Condition Assessment Matrix:
┌──────────────────┬────────────────────────────────────────────┐
│ Factor           │ Impact on Gear                             │
├──────────────────┼────────────────────────────────────────────┤
│ Temperature      │ Layering depth, sleeping bag rating        │
│ Precipitation    │ Rain gear weight, pack cover, gaiters      │
│ Snow/ice         │ Microspikes, crampons, ice axe, gaiters    │
│ Sun exposure     │ Sunscreen, hat, sunglasses, lip balm       │
│ Altitude (>2500m)│ Extra warm layer, sun protection, hydration│
│ Duration         │ Food weight, water capacity, shelter type  │
│ Remoteness       │ First aid depth, emergency beacon, backup  │
│ Technical terrain│ Helmet, harness, rope, via ferrata set     │
│ Water sources    │ Carry capacity, purification method        │
│ Hut availability │ Sleeping bag vs. sheet, meal vs. cook gear │
└──────────────────┴────────────────────────────────────────────┘
```

Classify the hike into one of these profiles:

```text
Hike Profiles:
  SUMMER-DAY:     Warm, short, well-marked, huts available
  SUMMER-MULTI:   Warm, multi-day, hut-to-hut or camping
  SHOULDER:       Spring/autumn, variable weather, possible snow
  WINTER:         Cold, snow cover, short daylight
  ALPINE:         High altitude, exposed, technical sections
  TROPICAL:       Hot, humid, rain, insects
```

**Expected:** A clear hike profile with all condition factors assessed. This profile drives the checklist in Step 2.

**On failure:** If conditions are uncertain (e.g., shoulder season with unpredictable weather), plan for the worse case. It is always better to carry a rain jacket you don't use than to be soaked without one.

### Step 2: Generate Base Checklist by Category

Build the gear list organized by the Ten Essentials framework plus additional categories.

```text
THE TEN ESSENTIALS (always carry):
┌────┬──────────────────┬────────────────────────────────────────┐
│ #  │ Category         │ Items                                  │
├────┼──────────────────┼────────────────────────────────────────┤
│ 1  │ Navigation       │ Map (paper), compass, GPS/phone with   │
│    │                  │ offline maps, route description         │
├────┼──────────────────┼────────────────────────────────────────┤
│ 2  │ Sun protection   │ Sunscreen (SPF 50+), sunglasses        │
│    │                  │ (cat 3-4), lip balm with SPF, hat      │
├────┼──────────────────┼────────────────────────────────────────┤
│ 3  │ Insulation       │ Extra warm layer beyond what you       │
│    │                  │ expect to need (fleece or puffy)        │
├────┼──────────────────┼────────────────────────────────────────┤
│ 4  │ Illumination     │ Headlamp + spare batteries             │
├────┼──────────────────┼────────────────────────────────────────┤
│ 5  │ First aid        │ Blister kit, bandages, personal needs, │
│    │                  │ personal medications, emergency blanket │
├────┼──────────────────┼────────────────────────────────────────┤
│ 6  │ Fire             │ Lighter + waterproof matches            │
│    │                  │ (emergency warmth/signaling)            │
├────┼──────────────────┼────────────────────────────────────────┤
│ 7  │ Repair/tools     │ Knife or multi-tool, duct tape,        │
│    │                  │ cord (3m paracord)                      │
├────┼──────────────────┼────────────────────────────────────────┤
│ 8  │ Nutrition        │ Extra food beyond planned meals         │
│    │                  │ (energy bars, nuts, dried fruit)        │
├────┼──────────────────┼────────────────────────────────────────┤
│ 9  │ Hydration        │ Water containers sized for duration,   │
│    │                  │ refill gaps and reserve; treatment      │
├────┼──────────────────┼────────────────────────────────────────┤
│ 10 │ Shelter          │ Emergency bivvy or space blanket        │
│    │                  │ (day hike), tent/tarp (multi-day)      │
└────┴──────────────────┴────────────────────────────────────────┘

CLOTHING (layer system):
┌──────────────────┬────────────────────────────────────────────┐
│ Layer            │ Items                                      │
├──────────────────┼────────────────────────────────────────────┤
│ Base layer       │ Merino or synthetic shirt & underwear      │
│ Mid layer        │ Fleece jacket or lightweight puffy         │
│ Shell layer      │ Waterproof/breathable jacket               │
│ Legs             │ Hiking pants (zip-off for versatility)     │
│ Feet             │ Hiking boots/shoes, wool socks, liners     │
│ Hands            │ Lightweight gloves (even in summer above   │
│                  │ 2000 m)                                    │
│ Head             │ Sun hat + warm hat/buff                    │
└──────────────────┴────────────────────────────────────────────┘

ADDITIONAL BY PROFILE:
┌──────────────────┬────────────────────────────────────────────┐
│ Profile add-on   │ Additional items                           │
├──────────────────┼────────────────────────────────────────────┤
│ Multi-day        │ Sleeping bag/liner, toiletries, change of  │
│                  │ clothes, cooking system, extra food        │
├──────────────────┼────────────────────────────────────────────┤
│ Snow/ice         │ Microspikes or crampons, gaiters, ice axe │
│                  │ (if applicable), extra insulation          │
├──────────────────┼────────────────────────────────────────────┤
│ Alpine/technical │ Helmet, harness, via ferrata set, rope,    │
│                  │ carabiners, slings                         │
├──────────────────┼────────────────────────────────────────────┤
│ Remote           │ Emergency beacon (PLB/InReach), extensive  │
│                  │ first aid, water purification, extra food  │
├──────────────────┼────────────────────────────────────────────┤
│ Winter           │ Insulated jacket, ski poles, snowshoes,    │
│                  │ thermos, goggles, balaclava                │
└──────────────────┴────────────────────────────────────────────┘
```

**Expected:** A complete checklist with all ten essentials, appropriate clothing layers, and profile-specific additions. Every item is relevant to the assessed conditions.

**On failure:** For a short easy hike, remove only add-ons shown to be
unnecessary for the actual conditions. Retain appropriate clothing layers,
personal medication, individual needs, water/reserve capacity and every
condition-specific item, in addition to the ten-essential systems. A short
duration or SUMMER-DAY label is not a reason to remove required protection.
If conditions are unknown, retain protective items and mark the evidence gap.
For technical terrain, obtain the qualified route-specific review described
above rather than treating a generic add-on list as sufficient.

### Step 3: Optimize Weight

Review the checklist to reduce pack weight without compromising safety.

```text
Weight Optimization Strategies:
┌──────────────────────┬────────────────────────────────────────┐
│ Strategy             │ Example                                │
├──────────────────────┼────────────────────────────────────────┤
│ Eliminate            │ Remove items not needed for conditions  │
│ Substitute           │ Trail runners instead of heavy boots   │
│                      │ (if terrain allows)                    │
│ Downsize             │ Only remove supplies unnecessary for  │
│                      │ assessed needs; retain personal needs │
│ Multi-use items      │ Buff for sun/neck warmth; not a rated  │
│                      │ protective respirator                  │
│ Share in group       │ Shared first aid only if accessible;   │
│                      │ retain personal essentials             │
│ Repackage            │ Decant sunscreen into small bottle,    │
│                      │ remove excess packaging                │
│ Lighter materials    │ Titanium cookware, cuben fiber shelter │
└──────────────────────┴────────────────────────────────────────┘

Weight Targets (pack weight without food/water):
  Day hike:       3-5 kg base weight
  Hut-to-hut:     5-8 kg base weight
  Camping:        8-12 kg base weight
  Winter/alpine:  10-15 kg base weight
```

For group hikes, distribute shared gear:

```text
Shared Gear Distribution:
  First aid kit (group)  → capable designated person; access and
                          separation plan checked, not strength alone
  Repair kit             → most experienced with repairs
  Cooking system         → split stove/fuel/pot across members
  Shelter (if shared)    → split tent body/fly/poles
  Emergency gear         → distribute PLB, rope among members
```

**Expected:** Each retained item has a condition or contingency it serves;
each removal has a reason it is unnecessary. Report measured or user-supplied
weight separately from estimates and unknowns. Weight targets are planning
guides, not pass/fail safety thresholds. Assign shared items by capability and
access needs, while retaining each person's essentials. If the necessary load
is unsuitable for the group, change the route, plan or suitable equipment.

**On failure:** If the necessary load exceeds a member's demonstrated
capacity or the planned target, review feasibility and comfort at the loaded
weight. Remove only nonessential load, redistribute without losing access to
shared safety equipment, or choose an easier/shorter route. Do not use a fixed
percentage or the short-trip label to justify deleting required protection.

### Step 4: Verify Completeness Against Conditions

Final cross-check of the gear list against the assessed conditions.

```text
Verification Checklist:
┌────────────────────────────────────────┬──────────┬──────────┐
│ Check                                  │ Pass     │ Notes    │
├────────────────────────────────────────┼──────────┼──────────┤
│ All ten essentials present             │ [ ]      │          │
│ Clothing layers match temperature range│ [ ]      │          │
│ Rain protection appropriate to exposure │ [ ]      │          │
│ Snow gear if above/near snow line      │ [ ]      │          │
│ Water capacity sufficient between      │ [ ]      │          │
│ resupply points                        │          │          │
│ Food sufficient for duration + reserve │ [ ]      │          │
│ Navigation tools loaded with route     │ [ ]      │          │
│ Phone charged + portable charger       │ [ ]      │          │
│ First aid includes personal meds       │ [ ]      │          │
│ Emergency contact info carried         │ [ ]      │          │
│ Boots/shoes broken in (no new gear)    │ [ ]      │          │
│ Pack fits comfortably at loaded weight │ [ ]      │          │
└────────────────────────────────────────┴──────────┴──────────┘
```

**Expected:** All checks pass. The hiker can confidently state what every item in the pack is for and would notice if any item were missing.

**On failure:** If any essential check fails, resolve it before departure. The most dangerous failures are: no navigation backup (phone dies), insufficient water capacity, and missing insulation layer (hypothermia risk even in summer above treeline).

## Validation

- [ ] All ten essentials are included in the checklist
- [ ] Clothing system matches the expected temperature range
- [ ] Profile-specific additions are included (snow gear, alpine gear, etc.)
- [ ] Clothing, individual needs and condition-specific additions remain
      present after optimization, including on short trips
- [ ] Every omitted optional item has a condition-based reason, not a duration-
      only justification
- [ ] Weight is measured, reported or clearly estimated; unknown weights stay
      pending and necessary protection is never cut to meet a target
- [ ] The necessary loaded pack is feasible for each member; otherwise adjust
      the route or distribution and recheck shared-item access
- [ ] Shared gear is assigned to specific group members (group hikes)
- [ ] Water capacity covers the longest gap between resupply points
- [ ] Emergency kit includes personal medications
- [ ] No new/untested gear on the hike (broken-in boots, tested stove)

## Common Pitfalls

- **Cotton kills**: Cotton clothing retains moisture and loses insulation when wet. Use merino wool or synthetic fabrics for all layers.
- **New boots on hike day**: Untested footwear causes blisters. Break in new boots with at least 3-4 shorter walks before a long hike.
- **One water source assumption**: If the only planned water source is dry (seasonal streams), dehydration follows quickly. Always carry capacity for the worst case.
- **Overpacking "just in case"**: Every unnecessary gram compounds over hours. If you cannot name when you would use an item on this specific hike, leave it behind.
- **Forgetting sun protection**: At altitude, UV exposure increases roughly 10% per 1000 m. Sunburn and snow blindness are real hazards above 2000 m, even in cool weather.
- **Ignoring group gear overlap**: Coordinate genuinely shareable items, but
  retain personal medication and individual essentials; a shared kit must stay
  accessible if the group separates.

## Related Skills

- `plan-hiking-tour` — the hiking plan that determines what gear is needed
- `assess-trail-conditions` — current conditions affect gear requirements (e.g., unexpected snow)
- `make-fire` — emergency fire-starting is one of the ten essentials
- `purify-water` — water purification methods for when natural sources are the only option
