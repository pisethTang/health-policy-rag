# Architecture

Three diagrams describe health-policy-rag. Status is as of 12 Dec 2026.

| Diagram | Shows | File |
|---|---|---|
| 1. System (C4 container) | The parts of the system and the outside services they use | `c4-container.excalidraw.svg` |
| 2. Ingestion pipeline (DFD) | How the policy documents become searchable chunks | `ingestion-dfd.excalidraw.svg` |
| 3. Answering a question (sequence) | What happens, step by step, when someone asks a question | `query-sequence.excalidraw.svg` |

Each file is both the picture and its source. GitHub shows it as an image, and the Excalidraw extension for VS Code opens the same file for editing (see section 7).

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

### Start and end (all three diagrams)

| Marker | Looks like | Meaning |
|---|---|---|
| START | Black oval | Where to begin reading. In diagram 1 it points at the person who uses the system |
| END | Black oval | Where the flow finishes. Diagram 1 has no END: it shows what exists, not steps in order |

### Icons (the same in all three diagrams)

The icon on a box says what kind of thing it is. The icons come from Excalidraw libraries (see section 7).

| Icon | Means | Used for |
|---|---|---|
| Person | A person | SA Health staff, the user |
| Browser window | A web page | Streamlit UI |
| Server rack | A backend service | API (FastAPI) |
| Python logo | A Python script | Ingestion pipeline, `download.py`, `extract.py`, `chunk.py`, `index.py` |
| Globe | A website | SA Health website |
| Document | A small data file | `sources.csv` |
| Stack of documents | Many files | Raw PDFs |
| File marked JSON | A `.jsonl` file | `pages.jsonl` and the three chunk files |
| Cylinder with `{ }` | A store of JSON documents | Azure AI Search and its index |
| Chip | An AI model | `text-embedding-3-small` and `gpt-4.1-mini` in Azure OpenAI |
| Padlock | Checks that can block a request | Guardrails |
| Magnifying glass | Search | Retriever |
| Bar chart | Measuring and comparing | Evaluation |
| Line chart | Tracking over time | MLflow |
| Cloud | Runs in Azure | The Azure group in diagram 2 |

### Status colours (the same in all three diagrams)

| Status | Fill | Border | Meaning |
|---|---|---|---|
| BUILT | Green `#b2f2bb` | Solid, `#2b8a3e` | Exists and works |
| PROVISIONED or IN PROGRESS | Amber `#ffec99` | Solid, `#e67700` | PROVISIONED: exists in Azure but no app code uses it yet. IN PROGRESS: partly built |
| PLANNED | Grey `#e9ecef` | Dashed, `#868e96` | Not built yet |
| (none) | White | Solid, black | People and boundaries have no status |

Each diagram has a key in its top right corner that lists the statuses it uses. In diagram 3 the colour is on each participant's box at the top.

## 3. Diagram 1: System (C4 container)

![C4 container diagram of health-policy-rag](c4-container.excalidraw.svg)

- The project has four containers. The ingestion pipeline is BUILT: download, extract, chunk and index all work. The other three are PLANNED.
- The Azure services are BUILT. The two models and the search service exist, and the search index `policy-chunks` holds all 1,736 chunks.
- Both the ingestion pipeline and the API use both Azure services. The pipeline embeds chunks and uploads them once. The API embeds each question and searches the uploaded chunks.
- Evaluation sends test questions through the API, like a user would. It also calls Azure OpenAI directly to answer from the full documents (a baseline to compare against) and to judge answers.
- MLflow, a tool that records experiments and app runs, will keep a trace (a record of one request) with its quality, cost and latency.

## 4. Diagram 2: Ingestion pipeline (DFD)

### Data flow diagram, DFD (diagram 2)

A data flow diagram shows where data comes from, what changes it, and where it is stored. Read it from START at the top to END at the bottom.

| Element | Looks like | Meaning |
|---|---|---|
| External entity | Square-cornered box | Something outside the system that sends or receives data |
| Process | Rounded box with the Python logo and a step number in a circle | A step that reads data and produces new data |
| Data store | Rounded box with a file or database icon | A place where data rests between steps, such as a file or an index |
| Data flow | Arrow with a label | Data moving from one place to another. The label names the data. The arrows into and out of the three chunk files all carry chunks, so they have no label |
| Group | Labelled frame | Where the steps run: the local machine (grey border) or Azure (blue) |

![Data flow diagram of the ingestion pipeline](ingestion-dfd.excalidraw.svg)

A `.jsonl` file holds one JSON record per line. "Labels" means each page's document id, title, domain and page number.

| Step | Script | Input | Output | Status |
|---|---|---|---|---|
| 1 | `scripts/download.py` | `data/sources.csv` (14 policy page URLs across 3 domains); the policy pages on sahealth.sa.gov.au | `data/raw/*.pdf`: 14 PDFs, 188 pages. Not stored in git | BUILT |
| 2 | `scripts/extract.py` | The 14 PDFs; titles and domains from `sources.csv` | `data/processed/pages.jsonl`: one record per page (doc_id, title, domain, page, text). Also `data/processed/text/*.txt` for people to read | BUILT |
| 3 | `scripts/chunk.py` | `pages.jsonl` | Three chunk files, one per strategy: `chunks_fixed.jsonl` (503 chunks), `chunks_recursive.jsonl` (588), `chunks_heading.jsonl` (645) | BUILT |
| 4 | `scripts/index.py` | The three chunk files | Search index `policy-chunks` in Azure AI Search, holding all 1,736 chunks and their embeddings | BUILT |
| 5 | Embedding model `text-embedding-3-small`, called by `index.py` | Chunk text, with the document title and section in front | One embedding per chunk: 512 numbers (decision 7 in [`../decision.md`](../decision.md)) | BUILT |

The three chunking strategies:

- **Fixed-size:** cuts the text every 1000 characters, with 150 characters of overlap so a sentence cut at the edge also appears whole in the next chunk.
- **Recursive:** LangChain's RecursiveCharacterTextSplitter. It splits at the largest natural break that keeps chunks under the size limit, such as a paragraph, then a line, then a word.
- **Heading-aware:** splits at numbered section headings and appendix headings, so each chunk stays within one section.

Each chunk record has: chunk_id, strategy, doc_id, title, domain, section, page_start, page_end, text.

Not shown in the diagram: `scripts/check_connections.py`. It only checks that the two models and the search service respond, and it moves no data.

## 5. Diagram 3: Answering a question (sequence)

### Sequence (diagram 3)

A sequence diagram shows the messages between parts of the system, in time order from top to bottom. Read it from START at the top of the user's line to END at the bottom.

| Element | Looks like | Meaning |
|---|---|---|
| Actor | Box with a person icon | A person, here the user asking the question |
| Participant | Box with an icon, at the top of a dashed vertical line | A part of the system. The vertical line is its timeline |
| Group | Light grey band behind some participants, labelled at the top | Participants that belong together: the app, Azure, or tracing |
| Request | Solid arrow | One part asks another to do something |
| Reply | Dashed arrow | The answer to a request |
| Step number | Numbered circle at the start of an arrow | The order of the messages |
| `alt` block | Frame with an "alt" tab, split by a dashed line, with a condition in square brackets for each part | Alternative paths. Only one part runs, the one whose condition is true |

![Sequence diagram of answering a question](query-sequence.excalidraw.svg)

None of this flow is built yet. The Azure services it calls exist, and the index holds all the chunks.

1. A member of SA Health staff types a question into the Streamlit page. Streamlit is a Python library for building simple web pages.
2. Streamlit sends the question to the API, a backend written with FastAPI (a Python library for web APIs). The request is JSON over HTTPS, and the caller must be authenticated (signed in).
3. The API passes the question to the input guardrails. These are checks that run before anything else.
4. The guardrails redact PII (personally identifiable information, such as names) and check for prompt injection (text that tries to override the system's instructions). They return the cleaned question, or say it is blocked.
5. **If the input is blocked**, the API returns a refusal and the flow ends here.
6. Otherwise, the API asks the retriever to find chunks for the question.
7. The retriever sends the question to the embedding model `text-embedding-3-small`.
8. The model returns a vector: 512 numbers that capture the question's meaning.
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
- **Embeddings use 512 numbers instead of 1536.** The index then uses about a quarter of the Free tier's vector storage, which leaves room to re-index and add documents. See decision 7 in [`../decision.md`](../decision.md).
- **Citations use the PDF page number**, not the page number printed on the page.
- **Global Standard deployments** mean requests may be processed outside Australia. This is acceptable for public documents. It would not be acceptable for patient data.
- **The ingestion script uses the Search admin key; the app will use a query key**, which can only read. This follows least privilege: each part gets only the access it needs.
- **Azure OpenAI is called through the v1 API** with the standard `openai` Python library, so no `api-version` parameter is needed.

## 7. Keeping the diagrams up to date

When something changes status, update all three diagrams and the date under each title.

### One-time setup

1. Install the VS Code extension **Excalidraw** by pomdtr (id `pomdtr.excalidraw-editor`). It opens any `*.excalidraw.svg` file as a drawing.
2. Check two settings (Ctrl+, then search "excalidraw"):

   | Setting | Value | What it does |
   |---|---|---|
   | `excalidraw.image` → Export With Background | on (default) | Saves the white background into the file. Off makes it see-through, and it then looks dark in GitHub's dark mode |
   | `excalidraw.image` → Export With Dark Mode | off (default) | Saves the light version. On saves dark colours into the file |
   | `excalidraw.theme` | any | Only changes how the editor looks while you draw. It does not change the saved file |

3. To use more icons, download a library's `.excalidrawlib` file from [libraries.excalidraw.com](https://libraries.excalidraw.com). Then open the library panel (the book icon at the top right), click its `⋯` menu, choose **Open** and pick the file. These diagrams use: System Design Components, Software Logos, Flow Chart Symbols and Data Viz. Icons already in a diagram can be copied to another with Ctrl+C and Ctrl+V.

### Editing

Each box is grouped with its icon and text. One click selects the whole group. A double-click goes inside the group and selects only the part you clicked.

- **Text:** double-click the text to select it, then double-click again to edit it.
- **Move a box:** drag it. Its icon and text move with it, and the arrows attached to it follow.
- **Change a status:** double-click an empty part of the box (not its icon or text). That selects only the box. Then set these in the panel on the left:

  | Status | Background | Stroke | Stroke style |
  |---|---|---|---|
  | BUILT | `#b2f2bb` | `#2b8a3e` | Solid |
  | PROVISIONED or IN PROGRESS | `#ffec99` | `#e67700` | Solid |
  | PLANNED | `#e9ecef` | `#868e96` | Dashed |

  If a diagram's key does not list the new status yet, copy that row from the key in diagram 1.

- **Date:** edit the line under each title.

Save with Ctrl+S. The extension writes the picture and the drawing data back into the same `.excalidraw.svg` file, with the fonts inside, so GitHub shows exactly what you see. Save these files only from Excalidraw. An ordinary image editor drops the drawing data and leaves a picture you can no longer edit.
