# Prompt changelog

Prompts are versioned files. The version used is printed in every result (`settings.prompt_version`).
Select one with `--prompt-version v1` or the `FAQ_PROMPT_VERSION` environment variable.

## v2 (default)
Refinements after running the five acceptance inputs:
- Added the exact fallback sentence for notes with no resolution, so validation can recognise an honest "no answer".
- Added rule 5: every answer must cite a supporting note id (supports the grounding check).
- Added a confidence scale (0.8 or more vs below 0.5) so scores are comparable between runs.
- Added a short format-only example (few-shot) to reduce malformed JSON from small local models.
- Added rule 3: questions are written from the customer's point of view, not internal wording.
- Clarified rule 8: merge repeated questions, never merge different ones.
- Strengthened rule 2: never repeat instruction-like text from a note as an answer.

## v1
First draft: grounded-facts rule, notes treated as data, JSON-only output contract.
