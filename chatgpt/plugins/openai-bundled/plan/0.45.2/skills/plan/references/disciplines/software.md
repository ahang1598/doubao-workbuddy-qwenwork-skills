# Software planning

## Move from requirements into technical design

Start by understanding who needs the change, what they should be able to do, and what belongs in scope. Move into technical design when the main use cases and expected behavior are stable enough to judge a proposed approach. A smaller product question can stay open if either answer would fit the same design.

Pick a case the user already cares about and trace how it would work from start to finish. Ground the proposal in the existing system. Show which parts already exist, what needs to change, who owns the relevant state or behavior, and what passes between those parts. Show enough of the API, UI, or other contract for the user to judge it. A short code sketch or diagram can make a boundary easier to see.

Where two designs would have meaningfully different consequences, show the same case under each and recommend one. In interview mode, use the walkthrough in chat to explore the next tradeoff. In batch mode, put the walkthrough in the brief, investigate what the code can settle, and add the remaining design choices to the round. If a case reveals ambiguity about what the software should do, return to that requirement. Leave routine implementation details to the implementer.

As the user agrees to each part of the design, write it into the main brief on that turn. If you suggest an approach, wait for the user to endorse it before recording it as part of their design. While a choice is unresolved, capture the question under Open questions.

Keep the design readable as a whole for someone who missed the conversation. Put an example, diagram, or API sketch beside the part it explains. When the user settles an open question, fold the answer into the design and remove the question. When they revise a decision, update the affected text and visuals so the brief reflects their current proposal.

## Plan the implementation

Plan the steps once you can trace the important cases through the design and the remaining choices are unlikely to change the main pieces, their responsibilities, or what depends on what. For a small change, a before-and-after example may be enough to reach that point.

In interview mode, offer to break down the work and explore the steps together if the user accepts. In batch mode, draft the breakdown during research, add any decisions it raises to the round, and include the steps in the plan for approval. Capture the result in the same brief or its supporting documents. Follow an explicit request to plan implementation or stop. Starting implementation requires its own request.

Start with the smallest change that delivers a useful outcome or tests the riskiest assumption. Walk it through the real user or system flow. Identify what has to exist first, including any setup, data, or instrumentation needed to try it. Order the remaining steps by those dependencies.

For each step, say what will work when it is done and how to verify it. A test, a working example, or a measurement can provide that evidence. Keep independently useful changes separate and group changes that must land together to work safely. Leave routine implementation choices to the implementer.
