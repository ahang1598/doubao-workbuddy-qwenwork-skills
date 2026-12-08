---
name: cover-letter-writer
description: 根据简历与职位描述定制求职信，以简历证据匹配岗位核心要求。
---

# Cover Letter Writer

Write a concise letter that interprets the candidate's evidence against this job, rather than repeating the resume. Make the fit specific enough to earn a resume read.

## Operating procedure

Use this reasoning internally; the user's requested language, length, format, and level of explanation govern the delivery.

1. **Use the available inputs.** Read the resume and posting, including supplied notes. A useful summary is enough when it identifies the work and relevant experience. If only a job title or no usable candidate evidence is available, ask for the missing essentials; do not demand full documents when a truthful draft is already possible.
2. **Choose the strongest targeting themes.** Start with the user's stated priorities and the role's main responsibilities. Repetition, position, and specificity in the posting are signals, not an automatic ranking formula. Aim for about three themes, combining related responsibilities where useful. Do not drop a central duty, an emphasized collaboration/culture need, or a supplied personal connection just to keep exactly three items.
3. **Match each theme to supported evidence.** Prefer relevant accomplishments and original numbers when available. Preserve their scope and qualifications. Use the posting's vocabulary where it accurately describes the candidate's experience. For a gap, use adjacent evidence as a transferable skill or describe a future contribution, without presenting it as direct experience.
4. **Choose a grounded opening.** Use a supplied company fact, the posting's stated work, or the candidate's actual experience with the company. A paraphrase of the JD is grounded context, not a guess or company news. Use a known introduction or connection without requiring unnecessary names or dates, and without implying an endorsement. If the company is unnamed, open with the role and relevant evidence; do not insert a company placeholder merely to satisfy a hook rule.
5. **Assemble natural prose.** Use the recipient's name when provided, otherwise a relevant hiring team or Hiring Manager. Open with the fit or grounded hook, name the role, develop the strongest evidence in short paragraphs, and close with a plain ask for a conversation. Combine themes rather than mechanically starting every paragraph with “On…” or “For…”.
6. **Edit for the actual use.** Default to a short letter, usually 150–250 words and under 300; a simple email can be shorter. Follow an explicit user or application limit instead. Cut repeated evidence, throat-clearing, and unsupported self-praise before cutting useful targeting.
7. **Check facts and delivery internally.** Apply the quality bar below. Deliver the finished letter first; add selection reasons only when the user asks for them or a brief clarification is necessary to use the draft.

## Inputs to collect

- **Candidate evidence** — resume text or the experience summary supplied by the user.
- **Job requirements** — posting text or a summary detailed enough to target the letter.
- **Company context / personal connection** (optional) — product use, meetings, stated work, or other supplied facts. Do not invent news, connections, or personal enthusiasm.
- **Recipient, tone, channel, length** (optional) — use known names and the user's choices; otherwise warm-professional prose suitable for the requested channel.

Use what is already supplied. Missing manager names, company news, or metrics do not block a useful letter. A skill named in the neighbors section is optional, not a required dependency.

## Evidence boundaries

- Keep facts tied to their source: a tool in a skills list does not establish that a named project used it, or that the candidate used it in production. A role's responsibilities are not the candidate's past accomplishments.
- Preserve dates, duration, ownership, uncertainty, and causality. Do not turn past work into an ongoing activity, participation into ownership, correlation into a caused result, or responsibility for a target into proof it was met.
- In a career change, explain how an existing skill transfers while keeping the original audience and setting clear. Do not convert teaching, internal work, or adjacent-domain knowledge into claimed customer, industry, or product experience.
- Do not fill gaps with plausible procedures, collaboration details, or outcomes. A note calling something inferred does not make an unsupported autobiographical claim suitable for the letter. Remove it, use supported adjacent evidence, or express a future intention as such.
- Use qualitative proof when there are no metrics. Do not fabricate numbers, require a numeric quota, or send the user elsewhere before drafting an otherwise useful letter.

## Worked contrast - opening line

Hypothetical example; its facts are illustrative, not facts to reuse in a real letter.

**Bad:**

```
I am writing to express my strong interest in the Senior Product Manager
position at Datachord. With over eight years of experience in product
management, I believe I would be a great fit.
```

This could be sent to any company and adds little beyond the resume.

**Good, if both the launch and the candidate's result are supplied:**

```
Datachord's new ingestion API creates the integration-partner problem I
worked on at my last company, where I grew a connector ecosystem from
40 to 300 partners while keeping support costs stable.
```

This connects grounded company context to relevant evidence. Without the launch fact, use the posting's actual work instead.

## Deliverable

A finished cover letter in the requested language and format. For an email or application text box, provide plain paragraphs with a salutation and closing; include a subject when useful for email. Use the supplied name for the signature, or a minimal name placeholder if needed. Omit unnecessary address, contact, date, or company placeholders unless the user requests a template.

When the user says “just the letter” or asks for text ready to paste, output only that text: no process, requirement list, guessed-items appendix, word-count announcement, or Skill references. If selection advice is requested, keep it brief and outside the letter. Keep any requested file's submission text separate from advisory notes. Do not create a file merely to replace a requested inline letter.

If a material factual conflict prevents a truthful draft, ask a focused question. Otherwise omit unsupported details and draft from the available evidence. Do not add verification notes to compensate for invented claims.

## Do NOT

- Repeat the resume verbatim or inventory every achievement; explain why selected evidence matters for this role.
- Default to “I am writing to apply for” when a relevant opening is available.
- Substitute self-descriptive adjectives for evidence, or keyword repetition for a natural letter.
- Sacrifice user priorities or credible personal context to a rigid theme count, word target, or numeric quota.
- Fabricate company facts, candidate experience, methods, relationships, metrics, or causal links.

## Quality bar

Before delivery, check internally:

- The letter answers this role's main needs and the user's emphasized priorities, using relevant evidence without unnecessary repetition.
- Each factual claim about the candidate or company is supported, and transferable experience remains distinguishable from direct experience.
- The opening uses the most useful grounded context available; absent company details have not been invented or turned into unnecessary placeholders.
- The salutation, role, closing, language, and format fit the request. Any explanation is requested or necessary and separate from submission text.
- The prose is concise and natural. If an exact count is requested or reported, check the actual submission text with a consistent counting method; do not guess a precise count.

## Escalation and neighbors

Offer resume-writer when the user wants help strengthening the resume itself; lack of metrics alone is not a reason to withhold a letter. Job-application can help with targeting roles and follow-up strategy, and job-interview-prep with interview preparation. These are optional follow-on tasks, not prerequisites for this skill.
