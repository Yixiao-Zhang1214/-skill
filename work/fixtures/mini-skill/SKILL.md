---
name: meeting-brief
description: Turn meeting notes into a short brief with decisions, open questions, and owners. Use when a user asks to summarize a meeting or prepare a follow-up.
---

# Meeting Brief

Read the supplied notes and write a concise follow-up brief.

## Workflow

1. Identify decisions, open questions, owners, and dates.
2. Read `references/brief-format.md`.
3. Run `scripts/normalize_dates.py` only when dates need normalization.
4. If calendar access is available, verify dates before delivery.
5. Save the result as Markdown.

Do not invent an owner when the notes do not name one.
