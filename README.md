# FinRAG — Financial RAG System Evaluation

A comparative evaluation of five Retrieval-Augmented Generation (RAG) architectures for question-answering over SEC 10-K filings. Built as part of an Independent Study at the University of Colorado Boulder (Spring 2026).

---

## Overview

Financial analysts routinely extract insights from dense 10-K filings — a task requiring high factual precision across multi-document corpora spanning multiple fiscal years and companies. This project builds and evaluates five RAG pipelines on a corpus of 14 SEC 10-K filings from Apple, Microsoft, Alphabet (Google), Meta, and NVIDIA (FY2023–2026).

**Key results:**
- Speculative RAG achieves the highest faithfulness (0.612 mean)
- Self-RAG + Query Decomposition achieves the best numerical accuracy (0.810 with semantic chunking)
- Chunking strategy choice rivals RAG architecture choice in overall impact

---

## Repository Structure

```
.
├── FinRAG_Ingestion_Pipeline.ipynb      # PDF ingestion & vector DB population
├── Simple_RAG.ipynb                     # Baseline similarity-search RAG
├── Self_RAG.ipynb                       # Self-reflective RAG with LangGraph
├── Self_RAG_Query_Decomposition.ipynb   # Self-RAG + multi-entity query decomposition
├── Speculative_RAG.ipynb                # Ensemble drafting with multi-stage scoring
├── Multimodal_RAG.ipynb                 # Text + visual (chart/graph) retrieval
├── result_evaluation.ipynb             # Loads evaluation CSV → produces analysis charts
├── golden_dataset.json                  # 30-question ground-truth evaluation dataset
├── Questions.md                         # Human-readable listing of all evaluation questions
├── Results/                             # Evaluation charts (PNG) + notebook screenshots (JPG)
├── requirements.txt                     # Python dependencies
└── .env.example                         # Template for required API keys
```

**Helper scripts** (used to patch notebooks programmatically, not part of core pipeline):
- `add_eval_cells.py`, `fix_ask_retry.py`, `fix_fstring.py`, `patch_retry.py`

---

## Architecture

### 1. Data Ingestion (`FinRAG_Ingestion_Pipeline.ipynb`)

```
PDF Files → pdfplumber (text + tables) → 4× Chunking Strategies → BGE Embeddings → Pinecone Vector DB
```

Text is extracted via `pdfplumber`; tables are converted to pipe-delimited format. Four chunking strategies are computed in parallel and stored in separate Pinecone indexes:

| Strategy | Method | ~Chunks | Pinecone Index |
|----------|--------|---------|----------------|
| Page | Full page as one chunk | 1,557 | `finrag-page-chunks` |
| Recursive | Hierarchical text separators | 11,910 | `finrag-recursive-chunks` |
| Semantic | Embedding similarity boundaries | 5,651 | `finrag-semantic-chunks` |
| Paragraph | Double-newline split | 2,149 | `finrag-paragraph-chunks` |

All chunks are embedded with `BAAI/bge-small-en-v1.5` (384 dimensions) and stored with rich metadata: `ticker`, `company_name`, `filing_year`, `page_number`, `chunking_strategy`, `source`.

---

### 2. Simple RAG (`Simple_RAG.ipynb`)

```
Query → BGE Embed → Pinecone top-k=5 → Context Assembly → Groq LLM → Answer
```

Baseline retrieve-then-generate pipeline with no post-retrieval verification. Configurable across all four chunking strategies. Fastest system (~0.6–13s depending on strategy) and primary ablation vehicle for measuring chunking impact.

---

### 3. Self-RAG (`Self_RAG.ipynb`)

```
Retrieve → ISREL Grader → [Rewrite Query] → Generate → ISSUP Grader → ISUSE Grader
```

Implements the Self-RAG paper (Asai et al., 2023) as a LangGraph state machine with three quality-control stages:

- **ISREL** (relevance): Filters irrelevant chunks; rewrites query once if none pass
- **ISSUP** (hallucination check): GROUNDED / NOT_GROUNDED — regenerates up to 2× if not grounded
- **ISUSE** (answer quality): USEFUL / NOT_USEFUL — rewrites query once if not useful

All graders use the Groq LLM at temperature=0 (deterministic critic). No fine-tuned model required.

---

### 4. Self-RAG + Query Decomposition (`Self_RAG_Query_Decomposition.ipynb`)

```
Decompose Query → Per-ticker Pinecone search → Merge & Deduplicate → Self-RAG Grading
```

Extends Self-RAG for multi-entity comparison questions (e.g., "Compare Apple and Google revenue FY2024"). An LLM decomposes the question into focused, ticker-specific sub-questions with fiscal-year-aware phrasing. Each sub-question is searched independently in Pinecone with a `ticker` metadata filter, ensuring company-specific retrieval. Results are merged and fed into the standard Self-RAG grading pipeline.

A 30% ISREL pass threshold prevents over-filtering: if fewer than 30% of chunks pass relevance, all chunks are retained. Uses OpenAI `gpt-4o-mini` for decomposition (requires `OPENAI_API_KEY`).

---

### 5. Speculative RAG (`Speculative_RAG.ipynb`)

```
Retrieve top-k=5 → K-Means Cluster (k=3) → Sample 1 doc/cluster → Draft ×3 (temp=0.7) → Score & Select argmax
```

Adapted from Sha et al. (2024). After retrieval, K-Means clustering (k=3) groups chunks into semantically distinct sets; one representative is sampled per cluster. Three independent drafts are generated at temperature=0.7, then scored by a deterministic verifier (temp=0.0) on three components:

| Score | Description |
|-------|-------------|
| **ρ_Draft** | Overall quality and completeness |
| **ρ_SC** | Self-consistency: draft logically follows from its rationale |
| **ρ_SR** | Self-reflection: draft accurately represents source reliability |

The draft with the highest combined score `ρ_Draft × ρ_SC × ρ_SR` is selected as the final answer.

---

### 6. Multimodal RAG (`Multimodal_RAG.ipynb`)

```
PDFs → PyMuPDF → Size Filter → Groq Vision LLM → Chart Descriptions → BGE Embed → finrag-multimodal-chunks
```

**Ingestion:** Each PDF page is rendered as an image; images passing a minimum size filter (150×150px, 30,000px²) are sent to `meta-llama/llama-4-scout-17b-16e-instruct` (Groq Vision) to generate natural-language chart descriptions. 50 descriptions are stored in `finrag-multimodal-chunks`.

**Query:**
- Always retrieves `TOP_K_TEXT=5` from `finrag-recursive-chunks`
- If the query contains trend/comparison keywords, additionally retrieves `TOP_K_VISUAL=3` from `finrag-multimodal-chunks`
- Merged context (visual entries tagged `[VISUAL DESCRIPTION]`) → LLM → Answer

---

## Evaluation

### Golden Dataset

30 questions across 7 categories in `golden_dataset.json`. See [`Questions.md`](Questions.md) for a full listing.

| Category | Count |
|----------|-------|
| Simple Factual | 6 |
| Segment / Tabular Data | 5 |
| Multi-Company Comparison | 4 |
| Year-over-Year Trend | 6 |
| Qualitative / Risk Factors | 3 |
| Out-of-Corpus Rejection | 4 |
| Multimodal — Trend with Visual | 2 |

### Metrics

| Metric | Method |
|--------|--------|
| Faithfulness | LLM judge — fraction of claims grounded in retrieved context |
| Answer Relevance | LLM judge — degree to which answer resolves the question |
| Context Precision | Per-doc LLM relevance check |
| Context Recall | String matching against reference facts |
| Numerical Accuracy | LLM judge — financial figures within ±5% of reference |
| No-Answer Precision | Keyword matching — correct rejection of out-of-corpus queries |

510 evaluation rows total: 120 per text system × 4 strategies + 30 multimodal.

### Results Summary

| System | Faithfulness | Answer Relevance | Numerical Accuracy | Latency |
|--------|-------------|------------------|--------------------|---------|
| Simple RAG | 0.256 | 0.335 | 0.296 | ~7s |
| Self-RAG | 0.431 | 0.307 | 0.336 | ~300s* |
| Self-RAG + QD | 0.353 | 0.546 | 0.540 | ~345s* |
| Speculative RAG | 0.612 | 0.312 | 0.236 | ~520s* |
| Multimodal RAG | 0.377 | 0.161 | 0.133 | ~0.7s |

*\*Latency dominated by Groq free-tier rate-limit sleeps (25s/question), not inference time. All systems run under 5s on paid-tier or local deployment.*

**Best configurations by use case:**

| Use Case | System | Strategy |
|----------|--------|----------|
| Maximum faithfulness | Speculative RAG | page or recursive |
| Best numerical accuracy | Self-RAG + QD | semantic |
| Best answer relevance | Self-RAG + QD | paragraph or semantic |
| Lowest latency | Simple RAG | recursive |
| Out-of-corpus rejection | Self-RAG | any |
| Visual/trend queries | Multimodal RAG | recursive+visual |

---

## Key Configuration

| Component | Value |
|-----------|-------|
| Embedding Model | `BAAI/bge-small-en-v1.5` (384 dim) |
| Text LLM | Groq `llama-3.1-8b-instant` (temp=0.1) |
| Query Decomposition LLM | OpenAI `gpt-4o-mini` |
| Vision LLM | Groq `meta-llama/llama-4-scout-17b-16e-instruct` |
| Vector DB | Pinecone serverless (AWS, cosine metric) |

---

## Setup

### 1. Clone & install dependencies

```bash
git clone https://github.com/Sangram-More/Independent-Study---Financial-RAG-System-Evaluation.git
cd Independent-Study---Financial-RAG-System-Evaluation
pip install -r requirements.txt
```

### 2. Configure API keys

Create a `.env` file at the project root:

```
PINECONE_API_KEY=your_pinecone_key
GROQ_API_KEY=your_groq_key
OPENAI_API_KEY=your_openai_key   # required for Self_RAG_Query_Decomposition.ipynb only
```

### 3. Run notebooks in order

1. `FinRAG_Ingestion_Pipeline.ipynb` — populate Pinecone indexes (run once)
2. Any RAG notebook (`Simple_RAG.ipynb`, `Self_RAG.ipynb`, etc.)
3. `result_evaluation.ipynb` — generate analysis charts from `evaluation_results.csv`

> **Note:** The ingestion pipeline was designed for Google Colab (GPU). The RAG and evaluation notebooks run locally with CPU-only torch.

---

## Corpus

14 SEC 10-K filings (FY2023–2026):

| Ticker | Company | Filings |
|--------|---------|---------|
| AAPL | Apple | FY2023, FY2024, FY2025 |
| GOOGL | Alphabet | FY2024, FY2025, FY2026 |
| META | Meta | FY2024, FY2025 |
| MSFT | Microsoft | FY2023, FY2024, FY2025 |
| NVDA | NVIDIA | FY2023, FY2024, FY2025 |

PDF files are not included in the repository (large binaries). Download directly from the SEC EDGAR system.

---

## References

1. Lewis et al. (2020). *Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks.* NeurIPS.
2. Asai et al. (2023). *Self-RAG: Learning to Retrieve, Generate and Critique.* ICLR 2024.
3. Sha et al. (2024). *Speculative RAG: Enhancing Retrieval Augmented Generation through Drafting.* arXiv:2407.08223.
4. Es et al. (2023). *RAGAS: Automated Evaluation of Retrieval Augmented Generation.* arXiv:2309.15217.

---

## Author

**Sangram More** — Independent Study, University of Colorado Boulder, Spring 2026
