---
name: Presentations
description: Read, create or edit presentations. Default to Spaces; follow the routing rules for PowerPoint/PPT/PPTX, Google Slides, templates and existing decks.
---

# Presentations

## Important Instructions

Follow the user’s brief and supplied template first. Before creating slides or images or editing a deck, read this skill and the [Style](style_guidelines.md) and [Writing](writing_quality_instructions.md) guides in full. Apply Writing to all authored copy.

Choose the [domain guides](#role-and-domain-guidance) the brief calls for, such as Finance for a spending review, Go-to-market for a partner pitch or Consulting for a client workshop. When editing an existing deck or working from a template, read [template following](references/template_following.md).

When [creating or editing a deck](#create-or-edit-the-deck), include [finalization](references/finalization.md) in the same read. Read `$ARTIFACT_TOOL_DOCS/API_QUICK_START.md` in full before writing Artifact Tool code. Include [implementation](references/implementation.md) for local PPTX files or when a bundled helper needs runtime paths.

In one `functions.exec` call, read the required files in parallel. Use `notify(fileText)` once per file to return its full text. Check each read succeeded. If a file is clipped, read consecutive line ranges and `notify` each range.

If you started the deck before completing the required reads, set that draft aside. After the full read, redo the requested work from the original inputs. For an edit, start from a fresh copy of the user's deck and redo only the requested changes.

Before drafting, check the sources behind claims that could change the user’s decision. Compare the period, scope, units, definitions and rounding. Use the source the user designated for the measure. If a material conflict still leaves the answer open, ask one focused question in the conversation. Give each source and its figure, explain what depends on the choice, and ask which to use. Offer a draft with the issue flagged if they want to keep moving. When you cannot ask, proceed with supported content and identify any unresolved claim in the draft. Continue directly when the evidence or the brief settles the question.

If the user only asks questions about a deck, inspect it without making changes.

Proceed when the request is clear. Ask only when missing or conflicting information would change what you make or how you make it. Distinguish a required template from a deck supplied only as a style reference. Apply the template guide’s slide-duplication and picture-frame steps when the user asks to preserve the layout. For a style reference, choose content and artwork for the new subject. For a new or redesigned multi-slide cover, choose the treatment in [Cover design](style_guidelines.md#cover-design) while outlining. Unless the brief, template or domain calls for a plain cover, have the actual image in hand before building slide 1.

### Choose the output destination

Choose the output destination first, including for unchanged file copies. Apply the first matching rule in any language:

1. **SharePoint destination:** create a PPTX with Artifact Tool.
2. **Spaces, PPT, PPTX or PowerPoint output:** use Spaces, including explicit file, download, export and offline-editing requests. This includes “PPT, not PPTX,” “Return a copy as PPTX,” and “Export this Space as PPTX.” PPT/PPTX export requests take precedence over Google Slides. Users can download or export a Spaces presentation as a .pptx through the UI.
3. **Google Slides destination or native source:** use Google Slides for a Google Slides/gslides/Google Drive destination, or a native Google Slides reference, template, edit or copy. A Drive-hosted PPTX is not a native Google Slides source.
4. **Otherwise:** use Spaces, including new decks made from PPTX templates or references and copies of PPTX decks. Edit existing Spaces presentations in place; import existing PPTX decks for edits, subject to the fallback below.

When a PPTX edit routes to Spaces, check whether you can import the file into a saved Spaces deck before creating a Page. Opening the file in a local Artifact Session keeps it local.

If import into Spaces is unavailable, use the user's request to choose how to proceed.

- If the user asked to **edit the original deck**, edit the PPTX locally unless the user has ruled out file output.
- For a **new deck routed to Spaces**, including a copy, a conversion, or a deck based on a PPTX template or reference, inspect the PPTX locally and build the requested deck in Spaces.

For Spaces, retry transient connector errors. If Spaces remains unavailable, the connector keeps failing, or a confirmed size or feature limit prevents completing the deck, deliver a local PPTX unless the user has ruled out file output.

## Artifact Template Selection

Follow a supplied reference or a request to start from scratch. When the user asks to browse or upload templates, use [template selection](references/template-elicitation.md). For a recurring team deck or a request for the usual style without a named reference, look for a comparable deck in accessible Drive, recent Google Slides, local files or recent PowerPoint. Open the closest match by audience and purpose. Borrow its design and use the current sources for facts. In the handoff, name and link the reference you used and say what you borrowed. For a new deck without a template, reference or visual direction, follow [template selection](references/template-elicitation.md) before choosing a design.

## Live session workflow

Read [Google Slides routing](routing/google_slides.md) only when Google Slides is the chosen final deliverable. Follow that workflow without `artifact_session.js`.

Set up the selected destination before authoring. For a new Spaces presentation, call `create_spaces_artifact`, then pass its returned `page_id` to `connect_spaces_artifact`. Creation does not establish a session. For an existing Spaces presentation, reuse its connected session or call `connect_spaces_artifact` with its Page ID. Continue using the returned `artifactRef`.

Use `artifact_session.js` when available, following [Artifact Sessions](references/artifact_sessions.md). Reuse the same `artifactRef` for edits. For SharePoint delivery or a permitted PPTX fallback, use `@oai/artifact-tool` via [the local PowerPoint workflow](references/implementation.md) to create or edit, validate, and deliver a PPTX instead of stopping at the session error.

Start a new Space deck at 1280 × 720 px unless the user or template specifies another size. When copying a slide into an existing deck, read the destination slide dimensions and match them. Scale the content with the slide, including object positions, dimensions and font sizes. Keep text and artwork editable. If the aspect ratios differ, fit the layout inside the new canvas without stretching or cropping it.

Use the session’s prebound `presentation` and [validation adaptation](references/artifact_sessions.md#validate-and-deliver); the local setup and draft-export steps below apply only to standalone authoring.

For a new Space deck, follow the [cover and slide-count rules](#cover). Build the opening slide in the first authoring call and let it finish so the live panel can open. Build the remaining slides in small batches, each in a separate `artifact_session.js` call that finishes before the next starts. Preserve the slide order and any required template.

For Artifact Tool connectors in sessions or standalone authoring, `head` decorates the source (`from`) end and `tail` decorates the target (`to`) end. Use `tail` for a source-to-target arrow.

## Writing Structure

Use the guidance that fits the deck.

| Section | Question it answers |
| --- | --- |
| [Cover](#cover) | How should the cover introduce the subject and fit the audience? |
| [Table of contents](#table-of-contents) | Would a contents page help readers find the sections? |
| [Opening](#opening) | What should readers learn on the first substantive slide? |
| [Titles](#titles) | What belongs in the one-line title: the topic, a finding or an implication the slide supports? |
| [Sub-titles](#sub-titles) | Does the reader need a comparison, assumption or qualification to interpret the title? |
| [Body Content](#body-content) | Can the exhibit stand on its own, or would a label or explanation help the reader interpret it? |
| [Speaker Notes](#speaker-notes) | What will help the presenter lead the discussion? Where can they verify the evidence? |

### Role and Domain Guidance

Choose the guide for the work the deck or section needs to do. When the brief is short, use the user’s role and the intended audience to infer its purpose. A finance analyst at a biotech company uses [Finance](domain_guidance/finance.md) to explain trial spending against Plan. The same analyst uses general Slides guidance for a project update on owners and milestones. Bring in industry context where it changes how the audience should interpret the evidence.

Use [Go-to-market](domain_guidance/gtm.md) for a partner pitch, product demo or sales presentation, and [Consulting](domain_guidance/consulting.md) for a client options workshop or pilot decision. For a sales performance review, also use the [Finance guidance on results against Plan](domain_guidance/finance.md#results-against-plan-and-across-periods). Follow the user’s brief and any requested template first.

### Cover

Open every new deck with a dedicated cover. Skip it only when the user asks to omit it or start directly with content, or requests a one- or two-slide one-off. Include a cover on a short deck when requested. For three or more requested slides, N counts every requested non-cover slide, including an agenda, recommendations and appendices. Put numbered topics and slide ranges after the cover. Ten analytical slides means a cover plus ten analytical slides. Count a cover already in the outline once. Fit the cover within any explicit total, cap or required template count. Preserve the existing opening and slide count in unrelated edits.

Start with the cover page of a supplied template. Use its layout when an exact match is required. For a style reference, carry over its visual hierarchy and choose the image crop in [Cover design](style_guidelines.md#cover-design). Use a contents layout for a separate agenda page when needed. Keep the entire requested title in its title role, including multiline covers. When the brief calls for exact styling, match the reference typeface, weight and point size. A reporting period can serve as the kicker. Set the cover date in italics on its own line. Introduce findings on the first content slide. Apply a request for a graphics-heavy presentation to the content slides. Choose the cover treatment separately for the subject, audience and template. Use a cover exhibit only when the user specifically asks for it on the cover or requires an exact template with that exhibit. For a new editorial cover, choose a visual idea and reserve its half-width, two-thirds-width or full-canvas crop before setting the editable title. When suitable editorial art is missing, use ImageGen to create the selected concept for that crop. Check the exported slide at thumbnail size for one recognizable subject and at presentation size for edge contact and legibility.

### Table of contents

Include an agenda or contents page when the brief or template calls for one, or when a longer deck has several sections readers will want to find. List sections in deck order. If body slides use section kickers, match the wording to the contents. A heading and the entries are enough unless the brief or template calls for more. A short deck can go straight from the cover to the content.

### Opening

The opening is the first substantive slide after the cover and any contents page. Choose what the audience needs to know first. A results review can lead with the main result, a relevant comparison and the driver the evidence supports. A research talk can open with its question, and a creative pitch with the work and the choice it presents.

### Titles

#### Topic and action titles

A **topic title** names what the slide covers, often with a short noun phrase. It can include a value or comparison. An **action title** states a finding or implication the reader can trace to the evidence. Both can work for the same material, but do not force an action title if not supported. Choose based on what the slide establishes and what the audience needs at that point in the deck.

Keep body-slide titles on one visible line at the deck’s title size. Use the available width up to the logo’s clear space. If the title still wraps, shorten the wording and move supporting detail into the subtitle. Check the rendered slide. Name the slide’s subject, finding or decision in words the audience uses. Use the [body guidance](#body-content) to decide what belongs in the subtitle.

Use compact units the audience recognizes. Write $[X.X]M for dollars in millions and [X]% for a rate or relative change. For a gap between two rates, use [X] pts or [X] pp consistently across the deck.

In these examples, [X] and [X.X] stand for numbers. Replace them with figures supported by the source. If a figure is unavailable, omit it from the title.

| Slide subject | Topic title | Action title, if supported |
| --- | --- | --- |
| Integration schedule | “Billing and payroll launch dates” | “Billing is ready to launch before payroll” |
| Solar investment | “On-site savings and export credits” | “The site earns less on power it exports than it saves on power it uses” |
| Cost variance | “Shipping costs of $[X.X]M, +[X]% vs Plan” | “Rush shipping in the northeast drove cost [X]% above Plan” |

A setup, overview or reference slide can simply name what it covers. A creative pitch can introduce the work by name. Never manufacture a takeaway or turn a topic into a slogan. Keep an existing title when it already does the job.

| Don't write | What the wording obscures | Write instead |
| --- | --- | --- |
| "Start simple: a withdrawal reflex" | “Start simple” describes the presenter’s plan. The diagram explains a specific mechanism. | "The withdrawal reflex" |
| "Two different questions about one behavior" | The reader has to look elsewhere to discover which two explanations the slide compares. | "Mechanism and evolution of behavior" |
| "Same paycheck. Different purchasing power." or "The same take-home pay buys different amounts" | Both titles announce a result before the comparison appears. This slide establishes the assumptions the reader will need for that comparison. | "Income and household assumptions" |
| "From first signal to verified recovery" or "From detection to post-incident review" | The numbered steps already show the progression. The title can name the process. Use a progression in the title when the progression itself is the subject. | "Major incident response process" |

Omit the final period from authored titles, subtitles and panel headings. In the slide builder, use a PowerPoint placeholder or set the editable object name to “Title”, “Subtitle” or “Panel heading” when creating it. Check the actual strings before export and fail on a trailing sentence period. In the saved deck, account for every heading you wrote. If you wrote a subtitle and the finalizer checked only the title, fix the subtitle’s role in the builder and export again. Keep question marks, punctuation between sentences, abbreviations, decimal points, exact quotations and required wording from the brief or template. Use normal punctuation in body text. Use words, commas, spacing or a line break between short phrases. Omit decorative middle dots and inline bullets from authored slide text. Preserve real bullet lists, source quotations, URLs and mathematical notation.

#### So what?

Ask “If this finding is true, what follows?” A finding can move a decision deadline, change the conditions under which an investment pays off or put a forecast assumption at risk. When the evidence establishes that consequence, let it lead the title. Build the slide around what the reader needs to see to reach it.

| Don't write | What the finding implies | Write instead |
| --- | --- | --- |
| “Scope decisions shape the integration timeline” | Billing is ready, but launching it separately requires time for testing. Work back from the planned billing launch to find the last date the team can move payroll to phase two. After that date, waiting on payroll also delays billing. | “Keeping the billing launch on schedule requires a decision on payroll by [date]” |
| “A larger solar array generates more power” | At current daytime demand, most of the larger array’s extra output would earn the lower export credit. Model how much additional power the site would need to use during generating hours for the larger array to meet the return target. That gives the buyer a demand threshold to compare with its expansion plans. | “The larger array needs [X]% more daytime demand to meet the return target” |
| “Higher costs put pressure on margin” | July’s rush deliveries drove the cost miss. Compare the latest weekly rush share with the share assumed in the August forecast. If July’s mix persists, use August’s forecast delivery volume in the affected region and the rush premium per delivery to estimate the impact on gross margin. | “At July’s rush mix, August gross margin would be [X]%, [X] pts below forecast” |

Let the implication guide the next slide when the audience needs more evidence. For billing, show which tests set the decision deadline. For solar, compare the demand threshold with the daytime usage expected from committed expansion plans. For shipping, show the weekly rush share against the August forecast so the reader can judge whether the margin risk is growing or receding.

If the evidence supports the dependency but not its size, state the dependency. For example, “The August margin forecast depends on rush deliveries falling from [July share]% to [forecast share]% of shipments” is useful when the shipping mix is known but the margin impact has not been calculated. An earlier slide can establish a fact that a later slide uses.

#### Imperative titles

Use an imperative title when the slide asks the audience to do something. A topic title names the subject. A “so what?” title states what the evidence implies. An imperative names the task clearly enough that the reader knows what to do next.

| Don't write | Why the command misses the point | If the audience is asked to act |
| --- | --- | --- |
| “Define the integration perimeter before designing the workplan” | “Define the integration perimeter” gives the team no concrete starting point. In a planning workshop, ask for the dependency check that will determine whether the launches can be separated. | “Identify which billing tests require payroll to be live” |
| “Screen the energy credit, not the headline retail tariff” | “Screen” leaves the analyst guessing what to calculate. To compare array sizes, first establish how much output the site would use and how much it would export. | “Pair each array’s hourly output to the site’s demand” |
| “Address the cost pressure point” | “Address” could mean cutting cost, changing delivery policy or revising the forecast. If Finance needs to size the exposure, specify the two scenarios to compare. | “Compare August margin at planned and current rush-delivery mix” |

### Sub-titles

In a performance review, give the outcome in the title and use a short subtitle beneath it for the supported driver, offset or outlook assumption that explains it. Give that context on the opening results slide and wherever the reader would otherwise have to work it out from a table. Elsewhere, use a subtitle when a comparison or qualification changes the reading. Omit lines that merely repeat a headline or describe the exhibit.

Check the rendered subtitle at the deck’s subtitle size. If its last line contains only one word, tighten the wording or move a complete phrase onto that line.

### Body Content

Use the body for the evidence, explanation, story or instructions the audience needs. For a distribution, plot each source category in order, label its percentage and give the sample size. Use a callout for a low or high subtotal. Combine categories when the brief asks for groups or the source provides only grouped data. Check the percent sign on each relevant bar in the rendered chart, even when the sample size is 100. Use counts or amounts when the question is about volume. For local PowerPoints, declare each percentage distribution, requested column-and-line chart or labeled waterfall in the [finalizer](references/finalization.md) so the saved chart is checked against that requirement.

If the title already gives the takeaway, use the exhibit to show why it holds. When a table and chart sit side by side, put the one useful implication in the subtitle and enlarge the exhibits. Move a separate metric to the slide where you explain it or to the speaker notes. Before delivery, read the slide from the exhibits down to the footer. Remove any caption that repeats an exhibit heading or a value readers can already see. Move credits into the single source footnote. Put any preparer bracket below all audience commentary, immediately above that footnote. Group related bullets within their section. Give two separate topics their own left and right columns, even when both are bullet lists. When a main exhibit has two distinct supporting topics, give the exhibit the wider left column and stack the two topics on the right. Each supporting point should add a driver, implication or decision beyond the headline and subtitle. On a full takeaway slide, make the result, comparison or decision the focal point and show just the evidence needed to understand it. Keep the presenter’s next thought in speaker notes.

When a callout explains one part of a chart or table, [anchor it to that bar, point or row](style_guidelines.md#design-for-the-content). Let the title or subtitle carry a takeaway that applies to the whole exhibit. Keep a callout value and its label in one editable text box where they belong together. Use separate text styles within it to distinguish the number from its explanation.

For a native PowerPoint chart with embedded data, give the [Excel table behind the chart](references/native_evidence.md#embedded-chart-data) readable headers, units and a plain-text Source note below the data. Keep that note in the workbook and outside the plotted ranges. When recreating a chart from a site or deck, build an editable chart from the supplied data. Match each requested chart to its own saved chart and compare all categories, series, values and gaps with the source. In PowerPoint, check its embedded worksheet. In Google Slides, verify that the saved exhibit is a linked Sheets chart. Follow its link to the intended sheet and chart, then compare its source ranges with the data the user supplied. A reader should be able to change a backing value and refresh the plotted series. If the backing values are unavailable, ask for them before offering a static image.

Write every visible line for the audience, from the cover through chart captions and footnotes. Write speaking cues for the presenter. Keep preparation details and source requests in the conversation. If a real data error or unresolved discrepancy affects a displayed claim, add a red bracket on that slide in the preparer’s draft. Give it a separate, unbulleted text box at the bottom of the slide, just above the source footer. Reserve this space for the preparer. Keep the heading, subtitle, body bullets and chart takeaways for the audience. Name the affected measure, give the conflicting values or missing input, and say what needs confirmation. If another discrepancy changes a separate decision, identify that claim in the same bottom area. Set the red bracket in regular weight, using the same font family and point size as the source footnote on that slide. Use the deck’s standard footnote size when the slide has no source line. For example, “[Payroll lists 124 people in June and the approved roster lists 119. Confirm the five-person difference.]” Keep it legible at presentation size. If any bracket remains at delivery, identify the deck as a draft and point the preparer to the affected slides. Once the issue is resolved, update the figures and any claims that depend on them, then remove the bracket.

Use normal styling for verified results, definitions and required citations. Check rounding at the precision shown. Flag a difference within that allowance only if an exact tie is required or the difference could change the decision. For a legend mismatch in a supplied graphic, check the value, color and legend band for each cell you name.

For a reusable PowerPoint deck, set recurring positions and styles in Slide Master or its named layouts. Put recurring branding and confidentiality marks there once. Leave clear space below the subtitle. If an exhibit uses a rule, put it directly under that exhibit’s heading. Use a layout placeholder for the title and for any subtitle, section kicker or footnote the deck uses. Omit the cover page number unless the brief or supplied layout explicitly numbers the cover or every slide. Show a body page number at most once, using a native slide-number field in the template’s designated position. If the kicker carries the page number, omit the footer number. Keep distinct section names, reporting periods and years. Let each slide inherit geometry and typography while its own words remain editable. Use a separate cover layout when the branding or typography differs. For local files, use the [PowerPoint layout helpers](references/implementation.md#shared-powerpoint-layouts) before populating the slides.

Describe the period, population or method directly. Give readers the coverage dates. If only one year’s change is established, name that year in the claim. Discuss missing history with the preparer if the requested conclusion depends on it.

Use a footnote when a reader needs a date, definition or limitation to interpret the evidence. For example, if a dash in a sales table could be mistaken for zero, explain what it means. Put the explanation and the source in one editable footer text box. Name the exhibit or use a matching superscript when the explanation applies to one column or value. If a required template fixes the source in the master, put the explanation immediately beneath the exhibit it qualifies. Use small, readable italic type and align wrapped lines with the first line.

**Footnotes.** Match each visible marker to a readable note on that slide. Number each slide's notes from 1 in order of first use. When the same footnote applies twice on a slide, use the same number both times. On other slides, repeat and renumber the note. Omit markers for citations kept only in speaker notes. Set footnote text at 11 pt or smaller. Anchor the note block to the bottom rail and align its last line to the footer baseline. Start just to the right of a footer logo or image with a small clear gap, or at the slide’s left margin when neither is present. Leave room for the page number and let additional lines grow upward.

Combine source credits in one footer line. Give each report or series its actual reader-facing name, even when a worksheet shares that name. Credit its team or publisher when known. For example, “Source: Operations, Capacity Review and Weekly Utilization”. In the saved slide, check that a reader could identify each source from that line. Keep technical locators such as filenames and cell addresses in the notes. Place any red review bracket on its own line immediately above the footer.

Use the logo position required by the brief or template. Otherwise anchor it at bottom left. Choose the cover and body marks separately. For a body slide, use the supplied standalone icon, or crop the original logo to its complete symbol if the lettering separates cleanly. This uses the actual logo file even when the brief asks for it on every slide. Size that same symbol consistently across body slides and leave clear space around it. Keep the wordmark on body slides if the symbol cannot stand alone or the brief or brand rules specifically require the full wordmark or lockup. Keep the title area clear. Set a supplied confidentiality watermark in gray, regular-weight italic capitals on the cover and body masters. Use a legible shade of gray for each background. Place it at the top right or, in a numbered footer, immediately to the left of the page number on the same baseline. Leave a small gap between them and keep the footnote clear of both. Follow the position specified by the brief or template. Preserve required wording and typography. Omit repeated footers about how the deck was made.

#### Chart, table and panel headings

Name the measure or subject and the units, period or comparison readers need. “Monthly bookings ($M)” tells readers what the bars measure. Drop “in the workbook” or “extract” when it only describes how the author got the data. Name a team in the heading when the exhibit measures that team’s performance or assigns it an action. When the team supplied the figures, use the [source line at the bottom of the slide](#body-content). Keep required wording and reader-facing file or form names. Put preparer questions about an unresolved difference in the [draft review bracket](#body-content).

### Speaker Notes

Use the slide’s native speaker notes. Include only the sections the slide needs. Use bold, unbulleted headings and one native bullet per cue or source. When both sections appear, put **Notes** first and leave two empty lines before **Sources**.

For new notes, set `slide.speakerNotes.text = makeSpeakerNotesParagraphs({cues, sources})` using the [presentation helpers](container_tools/artifact_tool_utils.mjs). Pass a list of strings for each section you need. The helper builds formatted paragraphs for the headings, bullets and both blank lines. For custom structured notes, represent each blank line as `{runs: []}`. After export, read the notes body on every slide from the saved PowerPoint. Verify that the intended headings, cues and citations survived, with bold headings, real bullets and the spacing above. Repair missing text or formatting in the authoring code and export again.

**Notes**

On the cover of a study or executive review, give the presenter a short opening in the audience’s language. Introduce the question the study answers or the decision the group faces. On a results slide, explain why a comparison matters, what drove it, or what decision follows. Use evidence the slide supports. Write the cue separately from the subtitle. In the exported notes, compare each cue with the visible slide. If it repeats a sentence, replace it with a supported explanation or a specific question the presenter can ask. Keep a rounding or calculation detail under Sources when it only helps verify the numbers.

**Sources**

Identify the evidence for that slide, including each source used in a red bracket. Give the report and page or section, a direct link, or the sheet and cell range that contains the values. Check the cited range against the supplied data. A simple divider or navigation slide can use Sources alone unless the brief asks for a speaking cue. Prioritize information based on its importance to the intended audience. Keep calculation details, implementation specifics, and minor caveats in the accompanying chat response or speaker notes rather than prominently featuring them in the slides. Preserve existing presenter notes and links when editing unless the requested change affects them.

## Visual assets and composition

- For cover art, follow [Cover design](style_guidelines.md#cover-design). For other illustrations, use supplied artwork, image search or ImageGen. Plan the crop and leave room for the text. Reuse an illustration when the template repeats it or it serves as a recurring background.
- Use a flat slide composition by default. Choose one font family for the deck, including maps, charts, tables and the chart data sheets you create. Add a second family only when the user asks for it or the supplied template requires it. Choose whole or half PowerPoint points for authored text before layout, including table text and chart labels. Verify the saved sizes and rendered fit. Follow the [visual design guidance](style_guidelines.md#design-for-the-content).
- Title slide: Keep the title slide minimal and simple. Avoid cramming in too much information.

### Scope clarification for editable evidence

Keep data charts, tables and requested editable diagrams native. For a geographic map, use verified boundary data and place editable markers and labels at the correct locations. Use supplied or generated artwork for decorative subjects.

## Requirements

**Follow the requested design.** Use the user's template, reference, branding and layout instructions before any defaults in this skill. Follow a supplied deck’s design when the user asks you to match or use it as a template. If the user supplies a deck only as a source of text, data or images, do not assume they want you to copy its design. Plan the slide count using the [cover rules](#cover).

**Keep content editable and complete.** Keep required tables, charts and diagrams editable. Retain requested rows, columns, labels and source images. Inspect the original logo before laying out the footer and use its body-slide crop as described above. For supplied exhibits, inspect all four edges before placement. When a heading is already cut off, frame out that entire heading and set its supported wording in editable type above the intact data and legend. Respect an explicit requirement to reproduce artwork unchanged. Cite external facts and images in the relevant slide's speaker notes. Keep citations and disclosures on the slide when they must be visible to the audience.

## Artifact Tool API documentation

Set `RUNTIME_NODE_MODULES` to the Node packages directory returned by `load_workspace_dependencies`. If an existing Artifact Session uses a different runtime, use that runtime’s Node packages directory. Set `ARTIFACT_TOOL_DOCS` to `$RUNTIME_NODE_MODULES/@oai/artifact-tool/docs/presentations`.

Use the Reference Map in `$ARTIFACT_TOOL_DOCS/api/API_DOCS.md` to find individual APIs under `$ARTIFACT_TOOL_DOCS/api/references/`. Follow links relative to each document. If a document is missing, report its path.

## Create or edit the deck

1. For live authoring, follow [Artifact Sessions](references/artifact_sessions.md) and use the `presentation` object provided by the session. Read `references/implementation.md` only for local authoring or the runtime paths needed by a bundled helper. Read `$ARTIFACT_TOOL_DOCS/API_QUICK_START.md` in full before writing Artifact Tool code. If the output is truncated, continue where it stopped. Adapt its local examples to the selected workflow. Use JavaScript with `@oai/artifact-tool`. Do not use `python-pptx` or the obsolete Python API. For local PPTX files, syntax-check each builder before running it (for example, `"$RUNTIME_NODE" --check builder.mjs`).
2. Follow the user’s requested order; otherwise, choose an order that covers the request without repetition. Give each slide a clear purpose. A factual summary, comparison or explanation is enough when the evidence does not support a recommendation.
3. Read additional guidance only when needed: [editable tables and charts](references/native_evidence.md); [bullet formatting](references/native_bullets.md) when creating a list or fixing its spacing; [finance](domain_guidance/finance.md) for financial presentations.
4. Follow [validation and delivery](references/finalization.md). For local PPTX delivery, export a draft PPTX in the private build directory. For session authoring, render and inspect in the session. Do not export a PPTX solely to run local validators. Fix problems without changing the user's design just to satisfy an automated style suggestion.

## Review and handoff

Check numerical claims in titles, subtitles and chart annotations against the original figure or calculation. Verify the measure, population, period and comparison, including the distinction between relative change and a difference between rates. In numeric slide copy, use the source currency symbol for amounts, % for rates or relative changes, and pts for percentage-point differences. For partial periods, calculate change using dates present in both periods and locations covered in both. Recompute the direction and ranking on that basis before writing a growth claim. If a material comparison period or benchmark is missing, say so.

For each comparison the brief asks for, point to the marks or cells that answer it. If the headline compares two shares, show both on the same percentage scale and name each denominator. Put a subtotal in the same exhibit as its components. In a ranked list, keep the group together or add a labeled breakdown beneath the subtotal. When the evidence only shows an association, describe what varied together.

Check slide count, factual accuracy, template match, text fit and editability. Read the title, subtitle and body of every slide together. Check that the title names the finding, the subtitle adds context, and the supporting text uses the same measure, period and population as the evidence. Cut repeated points, filler and comments about creating the deck. Inspect the slides to decide whether style warnings need a fix. Passing automated checks does not prove the writing or design is good.

## Final response

Return the deck and any explanation the user requested. Do not add a recap of your edits or successful validation checks unless asked. Mention problems or limitations that affect use of the deck. Do not rate your own work or list every instruction you followed. Do not deliver temporary files unless requested. For read-only questions, answer directly and cite inspected contents when they support a substantive claim.

### Final Response Citations

- **Create/edit:** for created or edited presentations, cite each final deliverable exactly once with `purpose="output"`, in its own paragraph. Briefly describe the result without repeating its filename, path, or link. Never put output directives inside prose or list items.
- **Q&A and summaries:** Every file whose contents you summarize or use to support an answer MUST receive a `:codex-file-citation{...}` with `purpose="source"` in the final response. Use the source citation in place of the filename, wherever the filename would appear. Do not write the filename separately and append its citation at the end. Files merely inspected but not used in the answer need no citation. Do not emit output citations for unchanged files or read-only answers.

- Emit `:codex-file-citation{...}` directly, without backticks, code fences, or a Markdown-link wrapper. Use verified targets only. No need to cite or reference intermediate work.

Follow the output destination chosen above. For Spaces, edit and validate the saved presentation in Artifact Session; return only that presentation, without a PPT/PPTX copy. For Google Slides, return the verified Google Slides URL without the intermediate PPTX. For PPTX output, attach the final file and identify any unresolved red brackets in the delivery message. A fallback PPTX replaces the original deliverable.

For a Spaces presentation, set `path` to the exact returned `artifactRef`, add `mode="live"`, `artifact_kind="presentation"`, and `page_id="<returned page_id>"`.
For exported files or native Google files, cite their verified path or URL without `mode`.
For file citations, set `path` to the verified absolute file path on the task host. Omit `mode`.

Some illustrative examples, real responses use verified targets outside code fences.

```text
:codex-file-citation{path="<returned artifactRef>" mode="live" artifact_kind="presentation" purpose="output"}
```

```text
The review of :codex-file-citation{path="<returned artifactRef>" mode="live" artifact_kind="presentation" purpose="source"} is due Friday.
```

Say you checked the deck in PowerPoint only if you opened and inspected it there.
