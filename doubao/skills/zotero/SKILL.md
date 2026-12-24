---
name: zotero
description: Use when the user invokes $zotero, mentions Zotero, or asks for Zotero library, collection, item, attachment, note, and citation retrieval.
---

# Zotero

## Overview

Use the bound Zotero MCP for reference-library workflows. Treat returned metadata and notes as provider evidence.

## Core Rules

- Use the bound `zotero` MCP only when its live callable tools are available in the current runtime.
- Follow the live callable interface and its schema; this document does not invent operation names or arguments.
- Do not invent provider facts, identifiers, statuses, dates, prices, rankings, records, or metrics.
- Treat provider output as evidence and label any model interpretation separately.
- Do not recreate the connector with shell commands, HTTP requests, or hand-written protocol calls.

## Tools

- Use the narrowest live callable tool for the requested operation.
- Search or retrieve collections, items, attachments, notes, tags, and citation metadata when exposed.
- Create, update, move, or delete library items only after explicit confirmation.

## Workflow

1. Identify the entity, identifier, time range, filters, operation, and requested output.
2. Choose the live callable tool whose description most narrowly matches that request.
3. Validate returned status, errors, empty results, pagination, and provider caveats before answering.
4. Preserve returned identifiers and scope; do not imply completeness without provider confirmation.

## Failure Handling

- If no live callable tool is available, report that the connector is unavailable instead of substituting another source.
- Report authorization, quota, timeout, permission, validation, and provider errors as failures.
- Retry at most once only for a safe normalization such as narrowing scope or reducing page size.

## Result Contract

- Preserve item or collection key, title, authors, citation fields, attachment reference, tags, and confirmation.
- Separate provider facts from calculations, summaries, or recommendations.

