# Architecture

Three diagrams describe health-policy-rag. Status is as of 12 Dec 2026.

| Diagram | Shows | Source file |
|---|---|---|
| 1. System (C4 container) | The parts of the system and the outside services they use | `c4-container.excalidraw`, `c4-container.svg`, made by `build_c4.py` |
| 2. Ingestion pipeline (DFD) | How the policy documents become searchable chunks | `ingestion-dfd.mmd` |
| 3. Answering a question (sequence) | What happens, step by step, when someone asks a question | `query-sequence.mmd` |

## 1. Overview

health-policy-rag answers questions about 14 public SA Health policy documents and cites the page each answer comes from. It uses retrieval-augmented generation (RAG): it first finds the passages most likely to hold the answer, then gives only those passages to a large language model (LLM, an AI model that writes text) to write the answer. The system has two flows. The first prepares the documents once: download the PDFs, extract their text, split it into short passages called chunks, turn each chunk into an embedding (a list of numbers that captures its meaning), and store the chunks in a search index. The second runs for every question: search the index for the best chunks, send them with the question to the LLM, and return the answer with citations, or a refusal when the documents do not cover the question.

## 2. How to read these diagrams

### C4 (diagram 1)

C4 is a standard way to draw software at different levels of zoom (see [c4model.com](https://c4model.com)). Diagram 1 is level 2, the "container" level: it shows the main parts of one system.

| Element | Looks like | Meaning |
|---|---|---|
| Person | Box with a round head on top | Someone who uses the system |
| Container | Rounded box inside the dashed boundary | A part of this project that runs on its own: an app, a service or a set of scripts |
| External system | Square-cornered box outside the boundary | A service run by someone else that the project uses |
| System boundary | Dashed rectangle labelled "health-policy-rag [Software System]" | Everything this project owns |
| Arrow | Line labelled "what [how]" | One part calls another. The label says what it does and, in square brackets, how. Example: "Downloads PDFs [HTTPS]" |

### Data flow diagram, DFD (diagram 2)

A data flow diagram shows where data comes from, what changes it, and where it is stored.

| Element | Looks like | Meaning |
|---|---|---|
| External entity | Rectangle | Something outside the system that sends or receives data |
| Process | Rounded box with a step number | A step that reads data and produces new data |
| Data store | Cylinder | A place where data rests between steps, such as a file or an index |
| Data flow | Arrow with a label | Data moving from one place to another. The label names the data |
| Group | Labelled frame | Where the steps run: the local machine or Azure |

### Sequence (diagram 3)

A sequence diagram shows the messages between parts of the system, in time order from top to bottom.

| Element | Looks like | Meaning |
|---|---|---|
| Actor | Stick figure | A person, here the user asking the question |
| Participant | Box at the top and bottom of a vertical line | A part of the system. The vertical line is its timeline |
| Request | Solid arrow | One part asks another to do something |
| Reply | Dashed arrow | The answer to a request |
| Step number | Numbered circle at the start of an arrow | The order of the messages |
| `alt` block | Frame split by a dotted line, with a condition in square brackets for each part | Alternative paths. Only one part runs, the one whose condition is true |
| Note | Grey band across the participants | A comment about the diagram |

### Status colours (the same in all three diagrams)

| Status | Fill | Border | Meaning |
|---|---|---|---|
| BUILT | Green `#b2f2bb` | Solid, `#2b8a3e` | Exists and works |
| PROVISIONED or IN PROGRESS | Amber `#ffec99` | Solid, `#e67700` | PROVISIONED: exists in Azure but no app code uses it yet. IN PROGRESS: partly built |
| PLANNED | Grey `#e9ecef` | Dashed, `#868e96` | Not built yet |
| (none) | White | Solid, black | People and boundaries have no status |

In diagram 3 the colour is the background band behind a group of participants. Mermaid, the tool that draws diagrams 2 and 3, cannot draw these bands with dashed borders.

## 3. Diagram 1: System (C4 container)

![C4 container diagram of health-policy-rag](c4-container.svg)

- The project has four containers. Only the ingestion pipeline exists so far. It is IN PROGRESS because download, extract and chunk work, and the indexing step is next.
- The Azure services are BUILT: the two models and the search service exist, and `scripts/check_connections.py` has reached all three. The search index `policy-chunks` does not exist yet.
- Both the ingestion pipeline and the API use both Azure services. The pipeline embeds chunks and uploads them once. The API embeds each question and searches the uploaded chunks.
- Evaluation sends test questions through the API, like a user would. It also calls Azure OpenAI directly to answer from the full documents (a baseline to compare against) and to judge answers.
- MLflow, a tool that records experiments and app runs, will keep a trace (a record of one request) with its quality, cost and latency.

To edit the picture, open `c4-container.excalidraw` in Excalidraw, a whiteboard-style drawing tool. Changes made there are lost the next time `build_c4.py` runs, so put lasting changes in the script (see section 7).

## 4. Diagram 2: Ingestion pipeline (DFD)

```mermaid
%% Diagram 2: the ingestion pipeline as a data flow diagram (DFD).
%% Status as of 12 Dec 2026.
%% Rectangle = external entity, rounded box = process, cylinder = data store,
%% arrow = data flow (labelled with the data that moves).
flowchart LR
    sah["SA Health website<br/>sahealth.sa.gov.au"]

    subgraph local["Local machine (WSL Ubuntu)"]
        sources[("sources.csv<br/>14 policy page URLs")]
        p1("1. download.py<br/>finds PDF link, downloads it")
        raw[("raw PDFs<br/>14 files, 188 pages")]
        p2("2. extract.py<br/>text per page, removes headers")
        pages[("pages.jsonl<br/>one record per page")]
        p3("3. chunk.py<br/>splits pages 3 ways")
        cfixed[("chunks_fixed.jsonl<br/>503 chunks")]
        crec[("chunks_recursive.jsonl<br/>588 chunks")]
        chead[("chunks_heading.jsonl<br/>645 chunks")]
        p4("4. index.py<br/>builds index, uploads chunks")
    end

    subgraph azure["Azure (Australia East)"]
        p5("5. embed<br/>(text-embedding-3-small)<br/>turns text into 1536 numbers")
        idx[("search index policy-chunks<br/>all 3 strategies")]
    end

    sources -->|policy page URLs| p1
    sah -->|policy pages + PDF files| p1
    p1 -->|PDF files| raw
    raw -->|PDF files| p2
    sources -->|titles + domains| p2
    p2 -->|page text + labels| pages
    pages -->|page text + labels| p3
    p3 -->|chunks| cfixed
    p3 -->|chunks| crec
    p3 -->|chunks| chead
    cfixed -->|chunks| p4
    crec -->|chunks| p4
    chead -->|chunks| p4
    p4 -->|chunk text| p5
    p5 -->|embeddings| p4
    p4 -->|chunks + embeddings| idx

    classDef built fill:#b2f2bb,stroke:#2b8a3e,color:#1e1e1e
    classDef inprogress fill:#ffec99,stroke:#e67700,color:#1e1e1e
    classDef planned fill:#e9ecef,stroke:#868e96,stroke-dasharray: 5 5,color:#1e1e1e
    class sah,sources,p1,raw,p2,pages,p3,cfixed,crec,chead,p5 built
    class p4,idx planned
```

A `.jsonl` file holds one JSON record per line. "Labels" means each page's document id, title, domain and page number.

| Step | Script | Input | Output | Status |
|---|---|---|---|---|
| 1 | `scripts/download.py` | `data/sources.csv` (14 policy page URLs across 3 domains); the policy pages on sahealth.sa.gov.au | `data/raw/*.pdf`: 14 PDFs, 188 pages. Not stored in git | BUILT |
| 2 | `scripts/extract.py` | The 14 PDFs; titles and domains from `sources.csv` | `data/processed/pages.jsonl`: one record per page (doc_id, title, domain, page, text). Also `data/processed/text/*.txt` for people to read | BUILT |
| 3 | `scripts/chunk.py` | `pages.jsonl` | Three chunk files, one per strategy: `chunks_fixed.jsonl` (503 chunks), `chunks_recursive.jsonl` (588), `chunks_heading.jsonl` (645) | BUILT |
| 4 | `scripts/index.py` | The three chunk files | Search index `policy-chunks` in Azure AI Search, holding every chunk and its embedding | PLANNED (next step) |
| 5 | Embedding model `text-embedding-3-small`, called by `index.py` | Chunk text | One embedding per chunk: 1536 numbers | Model BUILT (connection checked). Embedding the chunks is PLANNED, with step 4 |

The three chunking strategies:

- **Fixed-size:** cuts the text every 1000 characters, with 150 characters of overlap so a sentence cut at the edge also appears whole in the next chunk.
- **Recursive:** LangChain's RecursiveCharacterTextSplitter. It splits at the largest natural break that keeps chunks under the size limit, such as a paragraph, then a line, then a word.
- **Heading-aware:** splits at numbered section headings and appendix headings, so each chunk stays within one section.

Each chunk record has: chunk_id, strategy, doc_id, title, domain, section, page_start, page_end, text.

Not shown in the diagram: `scripts/check_connections.py`. It only checks that the two models and the search service respond, and it moves no data.

## 5. Diagram 3: Answering a question (sequence)

```mermaid
---
config:
  theme: base
  themeVariables:
    actorBkg: "#ffffff"
    actorBorder: "#1e1e1e"
    actorTextColor: "#1e1e1e"
    actorLineColor: "#868e96"
    noteBkgColor: "#e9ecef"
    noteBorderColor: "#868e96"
    noteTextColor: "#1e1e1e"
---
%% Diagram 3: answering one question, as a sequence diagram.
%% Status as of 12 Dec 2026: the whole flow is PLANNED.
%% Solid arrow = request, dashed arrow = reply.
%% Background colour = status of the participants (grey PLANNED, green BUILT).
sequenceDiagram
    autonumber
    actor User
    box rgb(233,236,239) health-policy-rag app: PLANNED
        participant UI as Streamlit
        participant API as FastAPI
        participant G as Guardrails
        participant R as Retriever
    end
    box rgb(178,242,187) Azure services: BUILT
        participant E as Embedding (text-embedding-3-small)
        participant S as Azure AI Search
        participant L as LLM (gpt-4.1-mini)
    end
    box rgb(233,236,239) PLANNED
        participant M as MLflow
    end

    Note over User,M: PLANNED: none of this flow is built yet
    User->>UI: Asks a question
    UI->>API: Question [HTTPS/JSON, authenticated]
    API->>G: Check input
    G-->>API: Redacted question, or blocked
    alt guardrail blocks input
        API-->>UI: Refusal
    else input allowed
        API->>R: Find chunks for the question
        R->>E: Embed the question
        E-->>R: Question vector (1536 numbers)
        R->>S: Hybrid search + filters (optional semantic reranking)
        S-->>R: Top 5 chunks
        R-->>API: Top 5 chunks
        alt no relevant chunks
            API-->>UI: Refusal, not covered by these policies
        else relevant chunks found
            API->>L: System prompt + top 5 chunks + question
            L-->>API: Answer
            API-->>UI: Answer + citations (title, section, page)
        end
    end
    UI-->>User: Shows the answer or refusal
    API->>M: Trace (quality, cost, latency)
```

None of this flow is built yet. The Azure services it calls exist.

1. A member of SA Health staff types a question into the Streamlit page. Streamlit is a Python library for building simple web pages.
2. Streamlit sends the question to the API, a backend written with FastAPI (a Python library for web APIs). The request is JSON over HTTPS, and the caller must be authenticated (signed in).
3. The API passes the question to the input guardrails. These are checks that run before anything else.
4. The guardrails redact PII (personally identifiable information, such as names) and check for prompt injection (text that tries to override the system's instructions). They return the cleaned question, or say it is blocked.
5. **If the input is blocked**, the API returns a refusal and the flow ends here.
6. Otherwise, the API asks the retriever to find chunks for the question.
7. The retriever sends the question to the embedding model `text-embedding-3-small`.
8. The model returns a vector: 1536 numbers that capture the question's meaning.
9. The retriever runs a hybrid search on the `policy-chunks` index. Hybrid search combines keyword search (matching words) with vector search (matching meaning). Filters can limit the search to one strategy, domain or document. Semantic reranking, a second pass that reorders results by meaning, is optional.
10. Azure AI Search returns the top 5 chunks.
11. The retriever passes the 5 chunks to the API.
12. **If no chunk is relevant**, the API returns a refusal: the question is not covered by these policies.
13. Otherwise, the API sends a system prompt (fixed instructions for the model), the 5 chunks and the question to `gpt-4.1-mini`.
14. The model returns an answer.
15. The API returns the answer with citations: document title, section and page.
16. Streamlit shows the answer, or the refusal, to the user.
17. The API sends a trace of the request to MLflow, with its quality, cost and latency. Every request is traced, including refusals.

## 6. Key design decisions

- **One search index for all 3 chunking strategies**, told apart by a `strategy` field. This stays within the Free tier's limits, and every strategy is compared on the same index and settings.
- **Citations use the PDF page number**, not the page number printed on the page.
- **Global Standard deployments** mean requests may be processed outside Australia. This is acceptable for public documents. It would not be acceptable for patient data.
- **The ingestion script uses the Search admin key; the app will use a query key**, which can only read. This follows least privilege: each part gets only the access it needs.
- **Azure OpenAI is called through the v1 API** with the standard `openai` Python library, so no `api-version` parameter is needed.

## 7. Keeping the diagrams up to date

When something changes status, update all three diagrams and the date on each.

### Diagram 1: `build_c4.py`

Do not edit `c4-container.excalidraw` or `c4-container.svg` by hand. The script writes both, and the next run overwrites them.

1. Open `build_c4.py`. In `ELEMENTS`, the last value of each entry is its status: `"built"`, `"in_progress"` (used for both PROVISIONED and IN PROGRESS), `"planned"`, or `None` for no colour. For example, when `index.py` is done:

   ```python
   "ingestion": ("container", "Ingestion pipeline", "[Python scripts]",
                 "Download, extract, chunk, index", "built"),
   ```

2. Arrow labels are in `RELATIONSHIPS`, as `(from, to, what, [how])`.
3. Change the date in `SUBTITLE` near the top.
4. From the project root, run:

   ```bash
   uv run documentation/architecture/build_c4.py
   ```

   It rewrites both files and then checks them. If boxes overlap, arrows cross, text does not fit its box, or an arrow points at a missing box, it lists each problem and exits with an error. Fix the problem before you commit.

### Diagram 2: `ingestion-dfd.mmd`

The last lines set each node's status. Move a node's id from one `class` line to another. Amber has no line yet, so add one when you need it, for example `class p4 inprogress`. Update the date in the comment at the top.

### Diagram 3: `query-sequence.mmd`

Status is the background band of each `box` group: `rgb(233,236,239)` is grey (PLANNED), `rgb(178,242,187)` is green (BUILT) and `rgb(255,236,153)` is amber. Move a participant into the right group and update the group's label. When parts of the flow are built, change or remove the `Note over` line that says the flow is PLANNED. Update the date in the comment at the top.

### After editing a `.mmd` file

1. Copy the whole file into the matching `mermaid` block in this README. GitHub draws the diagram from this README, so the copy must match the file.
2. Check that it still draws. With Node.js installed, run:

   ```bash
   npx -y @mermaid-js/mermaid-cli -i documentation/architecture/ingestion-dfd.mmd -o /tmp/ingestion-dfd.svg
   ```

   A syntax error stops the command and prints the line at fault.
