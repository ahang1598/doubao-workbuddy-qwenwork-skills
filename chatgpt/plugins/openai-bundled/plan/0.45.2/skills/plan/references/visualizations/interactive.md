# Interactive visualizations

Use interaction when changing an input, walking a flow, or comparing states helps the reader understand a decision. Model the behavior under discussion with the smallest useful local state. Make the initial view informative, label controls clearly, and provide a way to return to the starting state when needed.

## Build for the destination

- For an inline conversational visualization, use the available visualization skill and its current output contract. Keep the editable source so the same work can later be preserved in the brief.
- The saved artifact may have different dependencies and host APIs. Prepare HTML with its required styles, scripts, and assets available in that destination. Replace conversation-only host APIs or unavailable globals before saving it.
- Keep demonstration interactions local. Label assumptions and simulated behavior, and avoid adding live service connections the planning question does not require. Keep explanatory controls separate from depicted product UI.
- Support keyboard interaction and readable labels. Put essential conclusions and caveats in visible text rather than requiring the reader to discover them through interaction.

## Save in the brief

Follow the brief format guide to save the HTML and editable source and place the visual beside its explanation.

Inspect the actual saved visual when supported and exercise the controls or transitions it advertises. Check that dependencies load, important content is visible, and the initial state communicates the proposal. A saved block alone does not prove rendering or interaction works. Preserve the source and report any verification or access limitation to the user.
