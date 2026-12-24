---
name: style-mutator
description: 当需要转换文风时，沿风格维度改写用户提供的小说或散文，同时保留源材料事实，输出实验性改写及注明来源的修改报告。
license: MIT
allowed-tools: Read
---

## Prepared scope and inputs

This is a normalized documentary derivative for creative-writing practice.
Read the [fourteen dimension definitions](references/dimension-definitions.md)
before analyzing. Inputs: supplied passage, target dimensions or supplied
Voice Card, and optional intensity. Modes: dimension/card/wild mutation.
An author name alone is not a substitute for a supplied target card.

Produce the rewrite, report and optional Voice Card only in the conversation.
allowed-tools: Read provides no file-writing capability. Do not create, save,
edit or overwrite files; install tools; use Shell; access accounts; browse
profile databases; send, upload, publish or transact. No skill-specific CLI,
interpreter, library, MCP, hosted API or credential is required. Related skill
names are scope comparisons, not mandatory delegation. Host licensing is unverified.

Dimensions are heuristics: estimates are not objective scores and axes can
interact. Clamp working 1-5 estimates to that range; intensity is an editorial
tendency, not a guaranteed numeric effect. Word-count examples illustrate
English and are not universal rules for Chinese. Every technique is subject
to preserving names, events, facts, causality, viewpoint access and epistemic
limits. Do not add sensations, narrator knowledge, motives or history that
imply new facts. When a shift conflicts with preservation, explain and give a
limited transformation. Do not claim an author wrote the result or that an
author's voice has been objectively reproduced; do not quote unsourced works.



# Style Mutator — The Warp Engine

Take existing prose and push it somewhere it hasn't been. The mutator is the experimental counterpart to the mixer — where the mixer designs voices deliberately, the mutator *discovers* them by warping what already exists.

## How to Run

### Input

The user provides:

1. **The passage** — existing prose to transform (their own draft, a prose-writer output, or a passage they want to experiment with)
2. **The mutation direction** — one of:
   - **Dimension push**: "More syncopated rhythm, less emotional explicitness" — shift specific dimensions
   - **Voice Card push**: use a Voice Card supplied in the conversation; ask for its contents or mark the target incomplete if missing
   - **Wild mutation**: "Surprise me" — the mutator chooses a mutation that it thinks would be interesting based on the passage's current position

### Steps

1. **Analyze the source**: Read the passage and estimate its current position on the 14-dimension scale. This doesn't need to be precise — a rough map of where it currently sits is enough to determine which dimensions to shift.

2. **Determine the delta**: Compare the source position to the mutation target. The interesting mutations are where the *gap is largest* — those are the dimensions where the transformation will be most audible.

   Use supplied targets/card and references/dimension-definitions.md. Do not
   invent an absent author profile. Cite phrases supporting the estimate.
3. **Apply the mutation**: Rewrite the passage, shifting it along the identified dimensions. Preserve the *content* (what happens, what is said, what is described) while transforming the *voice* (how it's rendered).

   **Mutation intensity levels**:
   - **Nudge** (default): Shift 1-2 points on the target dimensions. The passage should still be recognizably itself but with a new coloring.
   - **Push**: Shift 2-3 points. The passage is audibly different. The original voice is still faintly visible.
   - **Shove**: Shift 3+ points. The passage is transformed. The original voice is gone; the new voice has taken over.
   - **Collision**: push toward a supplied dimension profile maximally different from the source; report losses and gains as an experiment.

4. **Present the result**: Show the mutated passage alongside a brief mutation report:
   - Which dimensions were shifted and by how much
   - What changed in the prose and why
   - What was lost and what was gained
   - Suggestions for further mutation or stabilization

### Output

The mutated passage plus a mutation report. Optionally, if the user likes the result, generate a Voice Card that captures the mutated voice for future use.

## Mutation Techniques by Dimension

When shifting a specific dimension, these are the concrete prose transformations to apply:

### Sentence Rhythm (toward syncopated)
- Vary sentence length dramatically — follow a 40-word sentence with a 4-word one
- Introduce fragments after extended builds
- Let the short sentence carry the weight

### Sentence Rhythm (toward metronomic)
- Normalize sentence lengths to 12-20 words
- Remove fragments
- Smooth the rhythm into a steady, workmanlike beat

### Psychic Distance (toward microscopic)
- Replace external description with internal sensation
- Use free indirect discourse — the character's vocabulary in the narrator's grammar
- Sensory detail becomes physical/proprioceptive, not just visual
- Remove all observations the character wouldn't make

### Psychic Distance (toward telescopic)
- Replace internal sensation with external observation
- Introduce narrator commentary or historical context
- Allow observations the character couldn't make (wider knowledge)
- Summarize emotional states rather than rendering them

### Information Density (toward dense)
- Layer meaning — each sentence should carry factual, metaphorical, and tonal content
- Add allusion, implication, and subtext
- Compress — say more in fewer words

### Information Density (toward sparse)
- One idea per sentence
- Let meaning live in the white space between statements
- Remove subtext — the surface is the only level

### Ornamentation (toward baroque)
- Introduce figurative language — metaphor, simile, extended imagery
- Let descriptions become elaborate
- Use unusual word combinations and synesthetic detail

### Ornamentation (toward austere)
- Strip figurative language to only the essential
- Replace metaphor with plain statement
- Trust concrete nouns and active verbs to do the work

### Narrative Velocity (toward dilated)
- Expand moments — more sensory detail, more internal reaction
- Let conversations play out in real time
- Add the beats between beats

### Narrative Velocity (toward compressed)
- Summarize what can be summarized
- Skip transitions — jump from significant moment to significant moment
- Cover more time in fewer words

### Lexical Register (toward elevated)
- Replace common words with precise, formal alternatives
- Introduce archaic or literary constructions
- Let the grammar become more elaborate

### Lexical Register (toward demotic)
- Replace formal vocabulary with plain alternatives
- Introduce contractions and conversational rhythms
- Let the prose sound like someone talking

### Authorial Presence (toward performative)
- Introduce narrator opinion, commentary, or asides
- Allow digressions
- Let the narrator address the reader or comment on their own storytelling

### Authorial Presence (toward invisible)
- Remove all narrator commentary
- Let events speak for themselves
- The narrator should be a clear window, not a personality

### Sensory Bandwidth (toward somatic)
- Add non-visual senses — smell, texture, proprioception, temperature
- Ground abstract ideas in physical sensation
- Let the body respond to events before the mind processes them

### Sensory Bandwidth (toward conceptual)
- Replace sensory detail with analytical observation
- Let characters think about events rather than feel them physically
- Prioritize ideas over textures

### Emotional Explicitness (toward surfaced)
- Name the emotions
- Let characters reflect on what they feel
- Give internal states full sentences

### Emotional Explicitness (toward submerged)
- Remove emotion words — replace "she felt grief" with the objective correlative
- Let the reader infer from action, image, and omission
- Trust the situation to carry the feeling

### World-to-Story Ratio (toward world-dominant)
- Emphasize setting details already present in the source
- Preserve events, causal relationships and viewpoint access
- Do not invent lore, history or facts to increase setting weight

### World-to-Story Ratio (toward story-dominant)
- Rebalance emphasis toward the same actions and decisions
- Condense repeated setting description without dropping necessary facts
- Flag any trade-off where compression would change a source claim

### Syntactic Complexity (toward hypotactic)
- Nest clauses — qualifications inside qualifications
- Use subordinating conjunctions (although, because, while, since, when)
- Let sentences build to delayed resolutions

### Syntactic Complexity (toward paratactic)
- Simple clauses joined by "and," "but," or juxtaposition
- No subordination — everything gets the same grammatical weight
- Short, declarative, chained

### Tonal Stability (toward polytonal)
- Introduce tonal shifts within paragraphs — humor next to dread, intimacy next to coldness
- Let register break deliberately
- Undercut gravity with lightness, or lightness with gravity

### Tonal Stability (toward monotonal)
- Hold one emotional register throughout
- Remove humor from serious passages (or seriousness from comic ones)
- Let the consistency become its own kind of intensity

### Dialogic Texture (toward idiolectal)
- Give each character distinct vocabulary, rhythm, and verbal tics
- Let class, region, and personality show in speech patterns
- Characters should be identifiable by dialogue alone

### Dialogic Texture (toward transparent)
- Normalize character speech patterns
- Let dialogue serve information exchange
- Remove verbal tics and distinctive speech patterns

### Epistemic Stance (toward uncertain)
- Introduce doubt — unreliable perception, contradictory details, things that don't add up
- Let the narrator be wrong or limited
- Foreground the limits of knowing

### Epistemic Stance (toward certain)
- Clarify ambiguities
- Let the narrator be authoritative
- Present reality as stable and knowable

## Wild Mutation Algorithm

When the user says "surprise me," the mutator:

1. Analyzes the source passage's current DNA position
2. Identifies its 3 most extreme dimensions (the signature of the current voice)
3. Selects a mutation that *inverts* 1-2 of those extremes while preserving the third
4. This produces maximum transformation while keeping one anchor of familiarity

Example: If the source is high rhythm variance + high ornamentation + low emotional explicitness (a source with these three features), the wild mutation might invert the ornamentation to austere and the rhythm to metronomic while keeping the submerged emotion — producing a sparse, steady voice that still leaves emotion implicit.

## Scope Boundaries

**This skill handles**: Transforming existing prose by shifting its position in the 14-dimension style space.

**This skill does NOT**:
- Write new prose from scratch (that's `prose-writer`)
- Design voice specifications without source prose (that's `style-mixer`)
- Perform structural or content revisions (that's `prose-editor`)
- The mutator changes *how* something is said, never *what* is said

## Output checks

- Cite passage evidence for selected dimensions and explain direction/intensity.
- Present the rewrite and report changed dimensions with source/rewrite examples.
- Report gains and losses; compare names, facts, events, causality, viewpoint
  access and uncertainty with the original. Flag conflicts and missing inputs.
- The optional Voice Card summarizes tendencies in the conversation; no file
  is saved, and no unperformed tests or physical results are claimed.
