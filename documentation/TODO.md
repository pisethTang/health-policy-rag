# TODO

## 1. Ingestion

Compare 3 **chunking** strategies (ways of splitting documents into passages):

- [x] Fixed-size
- [x] Recursive
- [x] Heading-aware

<!-- ## 2. Retrieval

Azure AI Search with:

- [ ] **Hybrid search** (keyword and meaning-based search combined)
- [ ] **Reranking** (a second model re-orders results by relevance)
- [ ] Metadata filters (policy, date, category) -->

## 2. Retrieval
- [x] Provision Azure: Foundry project (embedding + chat deployments), AI Search (Free, Australia East)
- [ ] Embed chunks and build the index
- [ ] Hybrid search
- [ ] Reranking
- [ ] Metadata filters

## 3. Generation

Azure OpenAI with:

- [ ] Structured outputs
- [ ] Citations
- [ ] Refusal when the answer isn't grounded in the documents

## 4. Evaluation

- [ ] Write 50 to 100 hand-written question and answer pairs
- [ ] Measure retrieval with **recall@k** (how often the right passage is in the top k results)
- [ ] Measure answers with **LLM-as-judge** (a second LLM scores whether each answer is faithful to its sources)
- [ ] Produce a before/after table for every change

## 5. Statistics in R

- [ ] Test whether one chunking strategy is really better, using **bootstrap confidence intervals** (resampling the results to measure how uncertain a score is)
- [ ] Write it up as a Quarto report (Quarto is a publishing tool that runs R code inside a document)

## 6. Observability

MLflow tracing of each request:

- [ ] Quality
- [ ] Cost
- [ ] Latency

## 7. Guardrails

Checks on inputs and outputs:

- [ ] PII redaction (removing personal details)
- [ ] **Prompt injection** tests (inputs that try to override the system's instructions)
- [ ] Permission-aware retrieval (e.g. "staff-only" documents hidden from public users)

## 8. Agent

- [ ] Tool-calling agent, e.g. "which immunisation category applies to this role description?"
- [ ] Human approval step
- [ ] Small **MCP** server that exposes the search tool (MCP is a standard protocol for connecting AI agents to external tools and data)

## 9. Deployment

- [ ] FastAPI with authentication
- [ ] Streamlit interface
- [ ] Docker
- [ ] GitHub Actions across dev, test and prod environments
- [ ] Azure Key Vault for secrets
