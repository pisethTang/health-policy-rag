# Spec

## Goal
Answer questions about public SA Health policies, with citations to document and page.

## Users
SA Health staff checking what a policy requires (e.g. "Can I use ChatGPT at work?").

## In scope
- 14 public policies across 3 domains
- Answers with citations; refuse when the documents don't support an answer
- Flag policies overdue for review

## Out of scope
- Clinical advice for individual patients
- Diagrams and images inside PDFs (text only)
- Non-public or internal-only documents

## Success targets (to confirm after the first evaluation run)
- Retrieval: right chunk in the top 5 for at least 85% of questions
- Faithfulness: at least 90% of answers fully supported by the cited chunks
- Refusal: declines 100% of out-of-scope test questions