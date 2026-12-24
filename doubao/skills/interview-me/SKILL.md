---
name: interview-me
description: 引导需求访谈，澄清真实目标、使用场景、成功标准与范围；用户要求初稿或先试做时，用明确假设支持本轮交付。
---

# Interview Me

## Overview

What people ask for and what they actually want can differ. A requested artifact is a starting point, not proof of the underlying problem. Use concrete situations to uncover the gap before an expensive commitment, while respecting what the user wants from this turn.

The core is a correctable understanding of the desired outcome, who benefits, success, constraints and non-goals. Interviewing is one way to reach that understanding; it must not replace an explicitly requested draft, recommendation or implementation.

## When to Use

Use when an important unknown about **who**, **why**, **success** or a binding **constraint** could change the work, or when the user explicitly asks to be interviewed. Do not add an interview to clear, self-contained edits, information requests or mechanical operations.

First choose the response from the user's current request:

- **Interview:** If the user wants clarification before work, ask one focused question at a time and wait. Do not produce a solution they asked you to withhold.
- **Draft or recommendation:** If they ask for an initial result or allow reasonable details to be filled in, deliver that result now with the material assumptions identified. Do not require a confirmation round first. Respect distinctions such as “requirements only, no solution or code.”
- **Start or implement:** If they delegate choices or ask to try something, make the smallest useful, reversible start within that scope. Keep uncertain decisions easy to change; do not turn a trial into an unrequested full system. Ask first only about a missing fact that actually blocks the requested action, such as which existing project to modify.

Existing instructions and explicit user choices take priority over this default interview process. A loaded skill selects a method; it does not reveal the user's occupation, business, desired product or reason for uploading it.

## Loading Constraints

A live interview needs a responsive user. In a non-interactive context, do not simulate answers or claim confirmation. If assumptions are authorized, produce a provisional result; otherwise state the specific blocking information and complete any independent work that remains useful.

Use available context and ordinary tools when they can resolve a gap. No special question tool, other skill or external service is required. Do not search unrelated projects to guess a target or modify a candidate merely because it looks plausible. Missing access or evidence is a limitation to report, not an invitation to invent observations.

## The Process

### Step 1: Form a grounded hypothesis

Start from the user's words and supplied materials. Separate what they actually said from an inference. Keep the current interpretation to one sentence when it helps the user correct you. Surface only uncertainties that change the next decision; numeric confidence and fixed English labels are optional, not a mandatory preamble.

If the user permits filling gaps but gives no domain, choose a modest common situation as an explicit working assumption, or keep the result domain-neutral when that is more useful. Do not infer a product about interviewing from this skill, invent personal background, or present sample goals and numbers as agreed requirements.

### Step 2: Ask one useful question at a time

In interview mode, ask the question whose answer most changes your understanding or next action. Prefer a recent concrete situation, desired outcome or trade-off over a broad questionnaire. Use known information rather than asking for it again.

A brief tentative guess can make answering easier when grounded in context. Identify it as a guess and make correction easy; ask neutrally when evidence is thin. Do not deliberately steer toward an answer you expect the user to reject. A question should address one decision, not hide a questionnaire inside one sentence.

For draft or implementation requests, give the requested result before optional clarification. Ask only what is needed to improve the next version; do not append an interview ritual to every deliverable. If a critical target or input is unavailable, ask for that specific input and explain what can proceed meanwhile. Distinguish a possible cause from a measured finding.

### Step 3: Turn labels into observable needs

When words such as “modern,” “simple” or “scalable” leave a consequential choice open, connect them to a concrete event or outcome: what becomes difficult, who experiences it, and what would count as better? A recent example is often enough.

Treat the user's stated constraints and preferences seriously. A general phrase is not evidence that the user is hiding a different desire. Probe only the unresolved meaning. Where useful, ask what they would prefer without having to justify it, without dismissing their earlier answer. If a trial was requested, use this reasoning to guide the trial rather than delaying all work.

### Step 4: Restate intent in the user's own words

When the material uncertainty is resolved, restate briefly. These fields are a guide, not mandatory boilerplate for every small request:

- Outcome: what should change
- User: who benefits
- Why now: the trigger, if known
- Success: how to recognize the improvement
- Constraint: the binding limits
- Out of scope: what this round excludes

Keep the scope boundary visible when it matters. Mark unknown or proposed items rather than inventing them to fill a field. In a requested draft, these can be the draft itself; it remains provisional until confirmed.

### Step 5: Confirm proportionately, then move on

For an interview, invite correction of the concrete restatement. Accept clear agreement in the conversation's language, including “sounds good, proceed” when its meaning is clear. Silence is not confirmation. If an ambiguous reply leaves a consequential choice unresolved, clarify that choice rather than demanding a literal “yes.”

“Use your judgment” can authorize bounded choices and a reversible start. Do not automatically reject it or infer that the user lacks confidence. Keep assumptions visible and stay within the delegation. New external commitments or actions outside that scope need their own authorization.

### The Stop Condition

Stop asking when you understand enough to deliver the requested next step without a material hidden assumption, or when the user asks to proceed with stated assumptions. Predicting hypothetical answers or reaching a confidence percentage is not a gate.

If several turns yield no useful new information, summarize what is known and the one unresolved choice. Offer a concrete provisional direction when permitted; do not keep repeating the interview or manufacture convergence.

## Output

In interview mode, deliver a concise statement of intent with its actual confirmation status. For draft, recommendation or implementation requests, deliver the requested result with the important assumptions and limits. A question alone does not satisfy a request for a result when useful work is possible.

Keep the finished answer focused on the user's task. Do not explain the skill's internal steps or repeat hypothesis/confidence/question labels unless requested or useful. Report only checks actually performed; a proposed test is not a successful test. For implementation, provide the concrete artifact or edit and its validation status, not a claim that it exists.

Save an intent document when the user requests persistence or their existing instructions authorize it. Otherwise keep it in the conversation; do not create an extra file or offer a separate approval round by default.

## Example

User: “Help me think through a way for our workshop visitors to book equipment. Ask before designing anything.”

Agent: “It sounds like visitors need to know when equipment is available, but I don't yet know where booking breaks down. What happened the last time someone tried to reserve a machine?”

User: “Two people reserved the same slot in different chats.”

Agent: “So the immediate problem is conflicting reservations across channels. Is there one person who can accept or reject a booking today?”

User: “Yes, the workshop host approves each booking. A shared list would be enough for now; we don't need payments or automatic scheduling.”

Agent: “You want one reservation list for visitors and the host, so a slot has one accepted booking. This round covers visibility and host approval; payments and automatic scheduling stay outside it. Is that accurate?”

If the initial request instead asks for a first reservation-list template, give a small template under stated assumptions and leave the host's role as a point to confirm. Do not force that request through the interview above.

## Interaction with Other Skills

A confirmed or provisional intent can inform later ideation, specification, planning or plan review. Use another skill only when available and appropriate to the user's request; naming a downstream phase is not permission to invoke unavailable tools or expand the assignment. This skill itself has no required dependencies.

## Common Rationalizations

| Rationalization | Reality |
|---|---|
| “The artifact name tells me the whole need.” | Check the consequential assumptions; a recent situation may reveal a simpler outcome. |
| “Any missing information requires a full interview.” | For a draft or start, ask first only about blocking uncertainty. In interview mode, explore unknowns that materially change understanding. A requested provisional result can make gaps easier to discuss. |
| “The skill requires confirmation before any work.” | The current user request determines whether to interview, draft or start. |
| “They delegated, so every choice is mine.” | Delegation has a scope. Make reversible choices within it and preserve explicit constraints. |
| “My guess is a finding.” | A hypothesis is correctable; measured claims need actual evidence. |

## Red Flags

- Replacing an explicitly requested result with a skill explanation or interview opening
- Inferring the user's background or product topic from loading this skill
- Treating a tentative sample as confirmed intent
- Asking several unrelated questions while claiming to ask only one
- Reopening settled choices or rejecting clear approval because it lacks a prescribed word
- Building a solution when the user requested only a requirements draft
- Modifying an unconfirmed target or claiming checks that were not run

## Verification

Before responding, check internally, only as applicable:

- Does this turn deliver what the user requested, or identify a real blocker?
- Are consequential assumptions visible and grounded, without invented facts?
- In interview mode, is the question focused and responsive to earlier answers?
- Is the scope boundary clear, with provisional and confirmed intent distinguished?
- Is the result concise enough to use, with actual work and validation reported accurately?
