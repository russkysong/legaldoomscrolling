# Legaldoomscrolling Write RAG Plan

Date: 2026-07-02

## Goal

Replace ungrounded rule recall with source-grounded retrieval for legal-writing practice. The first target is better rule statements, issue spotting, and grading feedback with citations to approved outlines/rubrics.

## Current Assets

- `default_outlines/`: built-in synthetic rule outlines.
- `research/legal_writing_rubric.md`: grading rubric source.
- `evals/fixtures.json`: existing legal-writing eval fixtures.
- `irac_engine.py`: current prompt and generation path.
- `llm_client.py`, `Modelfile`, `requirements.txt`: current local-Ollama backend.

## Local LLM Decision

Decided 2026-07-03: keep the local Ollama engine (self-engine decision in the shared roadmap). IRAC generation and grading need an LLM, and it is already local, so there is no hosted migration and no privacy rewrite. The RAG work grounds the existing engine instead of replacing it:

1. Add retrieval around outlines and rubrics.
2. Inject retrieved rule chunks into the existing local generation path.
3. Keep `llm_client.py` as is; a provider adapter is only needed if the self-engine decision ever changes.

## RAG Shape

Corpus candidates:

- Public/synthetic outlines.
- User-provided private outlines, only if local-only mode is explicitly enabled.
- Legal-writing rubric.
- Model answer patterns from eval fixtures.
- Public legal sources later, after licensing/source policy is clear.

Chunk by:

- Subject.
- Doctrine.
- Rule statement.
- Elements.
- Exceptions.
- Exam triggers.
- Common mistakes.
- Rubric criterion.

## Safety Contract

- Do not represent generated law as authoritative without source citation.
- Do not upload private commercial outlines to hosted providers.
- Separate rule retrieval from answer generation.
- Require refusal when no relevant rule source is retrieved.

## First Implementation

1. Build a retrieval corpus from `default_outlines/`, `research/legal_writing_rubric.md`, and `docs/rag/fixtures/injected.md` (untrusted planted document so the injection eval is retrievable).
2. Add retrieval evals using `evals/fixtures.json` issues/rules.
3. Insert retrieved rule chunks into the local Ollama generation path only after retrieval passes.
4. Require refusal with an extractive rule quote when no relevant rule source is retrieved.
5. No privacy rewrite needed: everything stays on the local machine.
