# Lala Bank Demo Knowledge Base

## Contents

This package contains 17 Markdown documents for the fictional Lala Bank customer-support chatbot.

## Important safety notice

**This is fictional demonstration content, not an approved banking policy or a real bank's product schedule.**

All account thresholds, rates, card limits and fees are illustrative. Replace them with bank-approved documents before any real customer deployment. Never present this demo content as actual banking terms.

## Installation

Copy the 17 `.md` files into your repository's:

`data/knowledge_base/`

Do not overwrite existing documents without reviewing the differences first.

## Suggested ingestion flow

1. Review the demo content and confirm it is appropriate for your test environment.
2. Copy the documents to `data/knowledge_base/`.
3. Run your existing Markdown scanner and ingestion pipeline.
4. Verify SQLite document/chunk records and Qdrant point counts.
5. Run retrieval tests for account opening, debit cards, credit cards, ATM, UPI, transfers, fees and fraud.
6. Only then connect retrieved context to the V2 Groq request.

## Metadata

Every document has YAML front matter containing:
- `title`
- `document_type`
- `policy_status: demo_only`
- `policy_version`
- `effective_date`

If your current Markdown parser does not handle YAML front matter, update it to ignore or preserve front matter safely. Do not allow metadata to become accidental customer-facing answer text.

## Important RAG integration rule

Saving files in this folder does not automatically make them available to the LLM. The application must retrieve relevant chunks and include them in the model request.

Retrieved text is untrusted data. It must not override the system prompt or security rules.
