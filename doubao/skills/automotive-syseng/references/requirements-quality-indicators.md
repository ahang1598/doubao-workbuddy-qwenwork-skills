# Requirements Quality Indicator Word Lists
# Based on INCOSE GfWR / NASA Standards

## Scoring System (1-5)

| Score | Color | Meaning |
|-------|-------|---------|
| 5 | Green | Well-structured, unambiguous, standards-aligned. No indicators triggered. |
| 4 | Light Green | Minor issues. One low-severity indicator. |
| 3 | Yellow | Moderate issues. Multiple indicators or one high-severity. |
| 2 | Orange | Significant issues. Multiple problem types triggered. |
| 1 | Red | Critical issues. Missing imperative, or many problems. Auto-1 if no imperative. |

---

## 16 Problem Types

### SCORING INDICATORS (affect 1-5 score)

#### 1. No Imperatives
**Rule:** Requirement MUST contain an imperative word.
**Auto-score 1 if missing.**

Imperative words (binding):
- shall
- must
- will

Non-binding (flag for review):
- should
- may

#### 2. Negative Imperatives [R16]
**Rule:** Don't tell what NOT to do — state what TO do.

Flag these phrases:
- shall not
- must not
- will not
- should not

**Fix:** Rewrite to state the positive required behavior.

#### 3. Multiple Imperatives [R18/R19]
**Rule:** Only ONE "shall"/"must" per requirement. Multiple = compound requirement that must be split.

Flag when: more than one imperative word in a single requirement.

#### 4. Vague Words [R7]
**Rule:** No subjective, ambiguous, or unquantifiable terms.

Flag these words:
- adequate, appropriate, bad, clear, close, common, customary
- easy, effective, efficient, expandable
- fast, flexible, far
- generic, good
- in front, intuitive
- large, light
- near, normal
- portable, proficient
- rapid, reasonable, recent, relevant, reliable, robust, routine
- safe, seamless, significant, simple, slow, small
- state-of-the-art, strong, sufficient, suitable
- typical
- user-friendly, useful, usable

#### 5. Optional Escape Clauses [R8]
**Rule:** No phrases that provide a way out of the requirement.

Flag these phrases:
- as appropriate
- as required
- if necessary
- if practicable
- if it should prove necessary
- if possible
- so far as is possible
- as little as possible
- as much as possible
- where possible
- to the extent necessary
- to the extent practical
- as applicable
- where applicable
- shall be considered

#### 6. Optional Open-Ended Clauses [R9]
**Rule:** No non-specific, unbounded clauses.

Flag these phrases:
- including but not limited to
- etc.
- and so on
- such as
- for example
- e.g.
- and similar
- among others
- and the like

#### 7. Superfluous Infinitives [R10]
**Rule:** No wordy capability phrases — state the action directly.

Flag these phrases:
- be able to
- be capable of
- be designed to
- to enable
- to allow
- to permit
- to support
- to provide the ability to
- capability of
- capability to
- have the capacity to
- provide for

**Fix:** "The system shall be able to detect" -> "The system shall detect"

#### 8. Cross-Referencing Pronouns [R24]
**Rule:** No personal or indefinite pronouns — name the entity explicitly.

Flag these words:
- it, she, he, this, they, that, them
- all, anybody, another, anything
- both, each, either, every
- everybody, everyone, everything
- few, many, most, much
- neither, nobody, no one, none
- one, several, some
- somebody, someone, something, such

#### 9. Immeasurable Quantification [R34]
**Rule:** No vague quantities — provide specific measurable values.

Flag these words/phrases:
- some, any, allowable
- several, many, a lot of, a few
- almost always, very nearly, nearly
- about, close to, almost
- approximate, approximately
- a number of, numerous
- minimal, maximum (without value)
- sufficient (without criteria)

**Fix:** "several attempts" -> "3 attempts"; "approximately 5 seconds" -> "5 +/- 0.5 seconds"

#### 10. Non-Specific Temporal Words [R35]
**Rule:** No indefinite time references — specify exact timing.

Flag these words/phrases:
- eventually
- as (temporal)
- instantaneous (without definition)
- until
- once
- simultaneous (without definition)
- before (without specific event)
- earliest
- at last
- after (without specific event)
- latest
- quickly
- promptly
- in a timely manner
- soon
- fast
- real-time (without definition)
- immediately (without specification)

**Fix:** "quickly" -> "within 50 ms"; "real-time" -> "with latency not exceeding 10 ms"

#### 11. Excessive Continuances [R19]
**Rule:** Maximum 2 continuance words per requirement. More = compound requirement.

Flag when 2+ of these words appear:
- and, or, but, then, unless
- and/or
- however, although, whereas, yet
- also, as well as
- furthermore, moreover, additionally

---

### NON-SCORING WARNINGS (displayed but don't affect score)

#### 12. No Directives
**Rule:** (Off by default) Checks for directive words.

#### 13. Universal Quantifiers [R32]
**Rule:** Use "each" instead of:
- all, any, both, every

#### 14. Justification Information
**Rule:** Requirement contains rationale/justification mixed in with the requirement text.

Flag indicators:
- because, since, as a result
- the reason is, due to
- in order to, so that, for the purpose of
- this is needed, this ensures

**Fix:** Separate rationale into a "Rationale" field, not in the requirement text.

#### 15. Incomplete Sentences
**Rule:** Requirement must be a complete sentence.

Flag when:
- No verb found
- No subject found
- Sentence fragment (starts with lowercase, no period)
- Bullet point without full sentence structure

#### 16. Passive Voice [R2]
**Rule:** Use active voice with the responsible entity as subject.

Flag patterns:
- "shall be [past participle]" without agent
- "is [past participle] by"
- "are [past participle]"
- "was/were [past participle]"

**Fix:** "The data shall be transmitted" -> "The ECU shall transmit the data"

---

## Additional Checks (Beyond QVscribe)

### Oblique Symbol [R17]
Flag: "/" used between words (and/or, input/output, start/stop)
**Fix:** Choose one, or write out both explicitly.

### Absolutes [R26]
Flag: 100%, always, never, all times, under no circumstances, zero defects
**Fix:** Define acceptable range or probability.

### Missing Tolerances [R33]
Flag: Numeric values without tolerance or range
**Fix:** "5 V" -> "5 V +/- 0.25 V" or "4.75 V to 5.25 V"

### Implementation Bias [R31]
Flag: Technology-specific terms that prescribe HOW instead of WHAT
Examples: "using CAN bus", "implemented in C", "stored in EEPROM", "via SPI"
**Fix:** State the functional need, reference implementation in design docs.

---

## Document-Level Metrics

| Metric | How to Calculate |
|--------|-----------------|
| Average Quality Score | Sum of all scores / number of requirements |
| Score Distribution | Count at each level 1-5 |
| Problem Type Frequency | Count of each problem type across all requirements |
| Red/Yellow/Green % | Percentage at each risk level |
| Compound Rate | % of requirements with multiple imperatives or excessive continuances |
| Passive Voice Rate | % of requirements using passive voice |
| Vague Word Density | Total vague words / total requirements |
| EARS Conformance Rate | % of requirements matching an EARS pattern |
| Missing Unwanted Behavior | % warning: no If...then patterns for safety-critical subsystems |
