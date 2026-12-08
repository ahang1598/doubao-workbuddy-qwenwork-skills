# Reverse Engineering Viral Content

Use this framework when the user asks for competitor research or a content playbook, not for every post. Analyze available posts for patterns worth testing. Observed engagement is not proof of causation or a guarantee for another account. If no dataset is available, describe a research plan rather than claiming the analysis was performed.

## The 6-Step Framework

### 1. NICHE ID — Find Top Creators

Choose a relevant set of creators with visible results. Start small when access or time is limited; expand the sample when broader comparison is needed:

**Selection criteria:**
- Posting consistently (3+ times/week)
- High engagement rate relative to follower count
- Audience overlap with your target market
- Mix of established and rising creators

**Where to find them:**
- LinkedIn: Search by industry keywords, check "People also viewed"
- Twitter/X: Check who your target audience follows and engages with
- Use tools like SparkToro, Followerwonk, or manual research
- Look at who gets featured in industry newsletters

### 2. SCRAPE — Collect Posts at Scale

Gather accessible posts with comparable metrics from the selected creators. State the time window, sample limits, and missing fields; do not impose a fixed minimum dataset on a small research request:

**Optional collection tools (verify availability and accessible fields for the task):**
- **Apify** — LinkedIn scraper, Twitter scraper actors
- **Phantom Buster** — Multi-platform automation
- **Export tools** — Platform-specific export features
- **Manual collection** — For smaller datasets, copy/paste into spreadsheet

**Data to collect:**
- Post text/content
- Engagement metrics (likes, comments, shares, saves)
- Post format (text-only, carousel, video, image)
- Posting time/day
- Hook/first line
- CTA used
- Topic/theme

### 3. ANALYZE — Identify Patterns to Test

Sort and analyze the data to find patterns:

**Quantitative analysis:**
- Rank posts by engagement rate
- Identify top 10% performers
- Look for format patterns (do carousels outperform?)
- Check timing patterns (best days/times)
- Compare topic performance

**Qualitative analysis:**
- What hooks do top posts use?
- How long are high-performing posts?
- What emotional triggers appear?
- What formats repeat?
- What topics consistently perform?

**Questions to answer:**
- What's the average length of top posts?
- Which hook types appear most in top 10%?
- Which CTAs are associated with more comments in this sample?
- What topics get saved/shared most?

### 4. PLAYBOOK — Codify Patterns

Document repeatable patterns you can use:

**Hook patterns to codify:**
```
Pattern: "I [unexpected action] and [surprising result]"
Example: "I changed [documented practice] and observed [source-backed result]"
Why it may draw attention: Curiosity gap + contrarian

Pattern: "[Specific number] [things] that [outcome]:"
Example: "[Supported count] onboarding mistakes I learned from:"
Why it may draw attention: Specificity + loss aversion

Pattern: "[Controversial take]"
Example: "For [specified audience], [documented approach] fell short."
Why it may draw attention: Pattern interrupt + invites debate
```

**Format patterns:**
- Carousel: Hook slide → Problem → Solution steps → CTA
- Thread: Hook → Promise → Deliver → Recap → CTA
- Story post: Hook → Setup → Conflict → Resolution → Lesson

**CTA patterns:**
- Question: "What would you add?"
- Agreement: "Agree or disagree?"
- Share: "Tag someone who needs this"
- Save: "Save this for later"

### 5. LAYER VOICE — Apply Direct Response Principles

Take observed patterns and make them yours with these voice principles:

**"Smart friend who figured something out"**
- Write like you're texting advice to a friend
- Share discoveries, not lectures
- Use "I found that..." not "You should..."
- Be helpful, not preachy

**Specific when supported**
- Preserve the source's metric, unit, period, denominator, and uncertainty.
- Use an exact number only when provided or transparently calculated from supplied facts. Do not add precision to make copy feel credible.
- If the source only says "several weeks," keep that level of detail. Useful specificity can also come from the actual task, contrast, or lesson.

**Short. Breathe. Land.**
- One idea per sentence
- Use line breaks liberally
- Let important points stand alone
- Create rhythm: short, short, longer explanation

```
❌ "I spent three years building my business the wrong way before I finally realized that the key to success was focusing on fewer things and doing them exceptionally well."

✅ "For 3 years, I built my business the wrong way.

Then I saw the key:
Focus on fewer things.
Do them exceptionally well."
```

**Write from authentic emotion**
- Use emotions or personal details provided by the speaker; do not invent vulnerability, physical reactions, or dialogue for a real story.
- Connect the observed experience to the lesson. Proposed questions or advice can be useful without being presented as events that happened.

### 6. CONVERT — Turn Attention into Action

Bridge from engagement to business results:

**Soft conversions:**
- Newsletter signups in bio/comments
- Free resource offers in follow-up comments
- DM triggers ("Comment X and I'll send you...")
- Profile visits → optimized profile with clear CTA

**Direct conversions:**
- Place a link where it best supports the requested action; compare placements using account data if needed
- Contextual product mentions within valuable content
- Case study posts that naturally showcase your work
- "If you want help with this, DM me" (sparingly)

---

## The Formula

```
1. Inspect available examples and their context
2. Extract the patterns (hooks, formats, CTAs)
3. Layer your authentic voice on top without changing the facts
4. Test and iterate based on your own data
```

## Research Planning Checklist (scale to the available dataset)

- [ ] Selected relevant creators and documented sampling limits
- [ ] Collected an accessible sample with comparable metrics
- [ ] Ranked by engagement rate
- [ ] Documented useful hook patterns supported by the sample
- [ ] Documented useful format patterns supported by the sample
- [ ] Documented useful CTA patterns supported by the sample
- [ ] Created voice guidelines (specificity, brevity, emotion)
- [ ] Built template library from patterns
- [ ] Set up tracking for your own content performance
