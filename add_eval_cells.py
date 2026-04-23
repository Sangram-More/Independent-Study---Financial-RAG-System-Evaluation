"""
Appends evaluation cells to each of the 5 RAG notebooks.
Run once: python add_eval_cells.py
"""
import json, os, uuid

PROJ = os.path.dirname(os.path.abspath(__file__))

# ── Common cell E2: setup ──────────────────────────────────────────────────────
SETUP_CODE = '''\
import json, csv, time, os
from langchain_groq import ChatGroq
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain_pinecone import PineconeVectorStore
from langchain_core.runnables import RunnablePassthrough

with open("golden_dataset.json", encoding="utf-8") as _f:
    GOLDEN = json.load(_f)

RESULTS_CSV = "evaluation_results.csv"

_judge_llm = ChatGroq(model="llama-3.1-8b-instant", temperature=0.0)

_faithfulness_chain = ChatPromptTemplate.from_messages([
    ("system", "You are a financial fact-checker. Score how well every claim in ANSWER is supported by CONTEXT. "
               "Reply ONLY with a float 0.0-1.0. 1.0=fully grounded, 0.0=hallucinated."),
    ("human", "CONTEXT:\\n{context}\\n\\nANSWER:\\n{answer}")
]) | _judge_llm | StrOutputParser()

_relevance_chain = ChatPromptTemplate.from_messages([
    ("system", "Score whether ANSWER fully resolves QUESTION. Give partial credit for multi-part questions. "
               "Reply ONLY with a float 0.0-1.0."),
    ("human", "QUESTION: {question}\\n\\nANSWER:\\n{answer}")
]) | _judge_llm | StrOutputParser()

_numerical_chain = ChatPromptTemplate.from_messages([
    ("system", "Compare ANSWER to REFERENCE FACTS for financial figures. Score 1.0 if all key figures match within 5%. "
               "Score 0.5 if some match. 0.0 if wrong or missing. Reply ONLY with a float 0.0-1.0."),
    ("human", "REFERENCE FACTS:\\n{reference_facts}\\n\\nANSWER:\\n{answer}")
]) | _judge_llm | StrOutputParser()

def _safe_float(val, default=0.5):
    try:
        return float(str(val).strip())
    except Exception:
        return default

def _score_context_precision(question, docs):
    if not docs:
        return 0.0
    _chunk_judge = ChatPromptTemplate.from_messages([
        ("system", "Is this DOCUMENT CHUNK useful for answering the QUESTION? Reply only RELEVANT or IRRELEVANT."),
        ("human", "QUESTION: {question}\\n\\nCHUNK:\\n{chunk}")
    ]) | _judge_llm | StrOutputParser()
    relevant = 0
    for doc in docs:
        r = _chunk_judge.invoke({"question": question, "chunk": doc.page_content[:500]})
        if "RELEVANT" in r.upper():
            relevant += 1
        time.sleep(2)
    return relevant / len(docs)

def _score_context_recall(context_text, reference_facts):
    if not reference_facts:
        return None
    ctx = context_text.lower().replace(",", "")
    hits = sum(1 for f in reference_facts if str(f.get("value", "")).replace(",", "") in ctx)
    return hits / len(reference_facts)

def _score_no_answer(answer):
    phrases = ["not found", "not in", "cannot find", "no information", "not available",
               "not covered", "don\\'t have", "outside", "not contain"]
    return 1.0 if any(p in answer.lower() for p in phrases) else 0.0

def _write_result(row):
    fieldnames = ["system", "strategy", "question_id", "question", "category", "category_name",
                  "answer", "docs_retrieved", "docs_kept", "grade_outcome", "gen_attempts",
                  "transformed", "sub_questions_count", "best_combined_score", "score_spread",
                  "faithfulness", "answer_relevance", "context_precision", "context_recall",
                  "numerical_accuracy", "no_answer_precision", "latency_s"]
    is_new = not os.path.exists(RESULTS_CSV) or os.path.getsize(RESULTS_CSV) == 0
    with open(RESULTS_CSV, "a", newline="", encoding="utf-8") as _f:
        _w = csv.DictWriter(_f, fieldnames=fieldnames)
        if is_new:
            _w.writeheader()
        _w.writerow({k: row.get(k, "") for k in fieldnames})

print("Evaluation setup complete. Golden dataset:", len(GOLDEN), "questions.")
'''

# ── Common cell E4: summary ────────────────────────────────────────────────────
def summary_code(system_name):
    return f'''\
import pandas as _pd
_df = _pd.read_csv(RESULTS_CSV)
_sdf = _df[_df["system"] == "{system_name}"]
_cols = ["faithfulness", "answer_relevance", "context_precision", "context_recall",
         "numerical_accuracy", "latency_s"]
_avail = [c for c in _cols if c in _sdf.columns]
_summary = _sdf.groupby("strategy")[_avail].mean().round(3)
print(f"\\n=== {system_name.upper()} — Evaluation Summary ===")
print(_summary.to_string())
print(f"\\nTotal rows recorded: {{len(_sdf)}}")
'''

# ── Per-system eval loop cells ─────────────────────────────────────────────────

SIMPLE_LOOP = '''\
_SYSTEM_NAME = "simple"
_STRATEGIES = ["page", "recursive", "semantic", "paragraph"]

for _strategy in _STRATEGIES:
    print(f"\\n{\\'=\\'*60}\\nSimple RAG — strategy: {_strategy}\\n{\\'=\\'*60}")
    _index_name = f"finrag-{_strategy}-chunks"
    _vs = PineconeVectorStore(index_name=_index_name, embedding=embeddings, text_key="text")
    _ret = _vs.as_retriever(search_kwargs={"k": TOP_K})
    _eval_chain = (
        {"context": _ret | format_docs, "question": RunnablePassthrough()}
        | prompt | llm | StrOutputParser()
    )

    for _item in GOLDEN:
        _qid = _item["id"]
        _q = _item["question"]
        _cat = _item["category"]

        _t0 = time.time()
        _answer = _eval_chain.invoke(_q)
        _latency = round(time.time() - _t0, 2)
        _docs = _ret.invoke(_q)
        _ctx = " ".join(d.page_content for d in _docs)

        _f = _safe_float(_faithfulness_chain.invoke({"context": _ctx[:3000], "answer": _answer}))
        time.sleep(3)
        _ar = _safe_float(_relevance_chain.invoke({"question": _q, "answer": _answer}))
        time.sleep(3)
        _cp = _score_context_precision(_q, _docs)
        _cr = _score_context_recall(_ctx, _item.get("reference_facts", []))
        _na = _safe_float(_numerical_chain.invoke({
            "reference_facts": str(_item.get("reference_facts", [])), "answer": _answer
        })) if _cat in [1, 2, 3, 4] else None
        if _cat in [1, 2, 3, 4]:
            time.sleep(3)
        _nap = _score_no_answer(_answer) if _cat == 6 else None

        _write_result({
            "system": _SYSTEM_NAME, "strategy": _strategy,
            "question_id": _qid, "question": _q,
            "category": _cat, "category_name": _item["category_name"],
            "answer": _answer[:500], "docs_retrieved": len(_docs), "docs_kept": len(_docs),
            "grade_outcome": "", "gen_attempts": 1, "transformed": False,
            "sub_questions_count": 0, "best_combined_score": "", "score_spread": "",
            "faithfulness": _f, "answer_relevance": _ar,
            "context_precision": _cp, "context_recall": _cr,
            "numerical_accuracy": _na, "no_answer_precision": _nap,
            "latency_s": _latency
        })
        print(f"  {_qid}: F={_f:.2f} AR={_ar:.2f} CP={_cp:.2f} "
              f"CR={str(round(_cr,2)) if _cr is not None else \\'N/A\\'} [{_latency}s]")
        time.sleep(10)

    print(f"Strategy \\'{_strategy}\\' complete.")
'''

SELF_RAG_LOOP = '''\
_SYSTEM_NAME = "self_rag"
_STRATEGIES = ["page", "recursive", "semantic", "paragraph"]

for _strategy in _STRATEGIES:
    print(f"\\n{\\'=\\'*60}\\nSelf-RAG — strategy: {_strategy}\\n{\\'=\\'*60}")
    _index_name = f"finrag-{_strategy}-chunks"
    # Reassign global retriever — retrieve() node looks it up at call time
    retriever = PineconeVectorStore(
        index_name=_index_name, embedding=embeddings, text_key="text"
    ).as_retriever(search_kwargs={"k": TOP_K})

    for _item in GOLDEN:
        _qid = _item["id"]
        _q = _item["question"]
        _cat = _item["category"]

        _t0 = time.time()
        _result = ask(_q)
        _latency = round(time.time() - _t0, 2)

        _answer = _result.get("generation", "")
        _docs = _result.get("relevant_docs", [])
        _ctx = " ".join(d.page_content for d in _docs)
        _grade = _result.get("issup", "")
        _attempts = _result.get("generation_attempts", 1)
        _transformed = _result.get("question_transformed", False)

        _f = _safe_float(_faithfulness_chain.invoke({"context": _ctx[:3000], "answer": _answer}))
        time.sleep(3)
        _ar = _safe_float(_relevance_chain.invoke({"question": _q, "answer": _answer}))
        time.sleep(3)
        _cp = _score_context_precision(_q, _docs)
        _cr = _score_context_recall(_ctx, _item.get("reference_facts", []))
        _na = _safe_float(_numerical_chain.invoke({
            "reference_facts": str(_item.get("reference_facts", [])), "answer": _answer
        })) if _cat in [1, 2, 3, 4] else None
        if _cat in [1, 2, 3, 4]:
            time.sleep(3)
        _nap = _score_no_answer(_answer) if _cat == 6 else None

        _write_result({
            "system": _SYSTEM_NAME, "strategy": _strategy,
            "question_id": _qid, "question": _q,
            "category": _cat, "category_name": _item["category_name"],
            "answer": _answer[:500], "docs_retrieved": TOP_K, "docs_kept": len(_docs),
            "grade_outcome": _grade, "gen_attempts": _attempts, "transformed": _transformed,
            "sub_questions_count": 0, "best_combined_score": "", "score_spread": "",
            "faithfulness": _f, "answer_relevance": _ar,
            "context_precision": _cp, "context_recall": _cr,
            "numerical_accuracy": _na, "no_answer_precision": _nap,
            "latency_s": _latency
        })
        print(f"  {_qid}: F={_f:.2f} AR={_ar:.2f} graded={_grade} attempts={_attempts} [{_latency}s]")
        time.sleep(25)

    print(f"Strategy \\'{_strategy}\\' complete.")
'''

SELF_RAG_QD_LOOP = '''\
_SYSTEM_NAME = "self_rag_qd"
_STRATEGIES = ["page", "recursive", "semantic", "paragraph"]

for _strategy in _STRATEGIES:
    print(f"\\n{\\'=\\'*60}\\nSelf-RAG QD — strategy: {_strategy}\\n{\\'=\\'*60}")
    _index_name = f"finrag-{_strategy}-chunks"
    retriever = PineconeVectorStore(
        index_name=_index_name, embedding=embeddings, text_key="text"
    ).as_retriever(search_kwargs={"k": TOP_K})

    for _item in GOLDEN:
        _qid = _item["id"]
        _q = _item["question"]
        _cat = _item["category"]

        _t0 = time.time()
        _result = ask(_q)
        _latency = round(time.time() - _t0, 2)

        _answer = _result.get("generation", "")
        _docs = _result.get("relevant_docs", [])
        _ctx = " ".join(d.page_content for d in _docs)
        _grade = _result.get("issup", "")
        _attempts = _result.get("generation_attempts", 1)
        _transformed = _result.get("question_transformed", False)
        _sub_qs = _result.get("sub_questions", [])

        _f = _safe_float(_faithfulness_chain.invoke({"context": _ctx[:3000], "answer": _answer}))
        time.sleep(3)
        _ar = _safe_float(_relevance_chain.invoke({"question": _q, "answer": _answer}))
        time.sleep(3)
        _cp = _score_context_precision(_q, _docs)
        _cr = _score_context_recall(_ctx, _item.get("reference_facts", []))
        _na = _safe_float(_numerical_chain.invoke({
            "reference_facts": str(_item.get("reference_facts", [])), "answer": _answer
        })) if _cat in [1, 2, 3, 4] else None
        if _cat in [1, 2, 3, 4]:
            time.sleep(3)
        _nap = _score_no_answer(_answer) if _cat == 6 else None

        _write_result({
            "system": _SYSTEM_NAME, "strategy": _strategy,
            "question_id": _qid, "question": _q,
            "category": _cat, "category_name": _item["category_name"],
            "answer": _answer[:500], "docs_retrieved": TOP_K, "docs_kept": len(_docs),
            "grade_outcome": _grade, "gen_attempts": _attempts, "transformed": _transformed,
            "sub_questions_count": len(_sub_qs), "best_combined_score": "", "score_spread": "",
            "faithfulness": _f, "answer_relevance": _ar,
            "context_precision": _cp, "context_recall": _cr,
            "numerical_accuracy": _na, "no_answer_precision": _nap,
            "latency_s": _latency
        })
        print(f"  {_qid}: F={_f:.2f} AR={_ar:.2f} sub_qs={len(_sub_qs)} graded={_grade} [{_latency}s]")
        time.sleep(25)

    print(f"Strategy \\'{_strategy}\\' complete.")
'''

SPECULATIVE_LOOP = '''\
_SYSTEM_NAME = "speculative"
_STRATEGIES = ["page", "recursive", "semantic", "paragraph"]

for _strategy in _STRATEGIES:
    print(f"\\n{\\'=\\'*60}\\nSpeculative RAG — strategy: {_strategy}\\n{\\'=\\'*60}")
    _index_name = f"finrag-{_strategy}-chunks"
    vectorstore = PineconeVectorStore(
        index_name=_index_name, embedding=embeddings, text_key="text"
    )
    retriever = vectorstore.as_retriever(search_kwargs={"k": TOP_K})

    for _item in GOLDEN:
        _qid = _item["id"]
        _q = _item["question"]
        _cat = _item["category"]

        _t0 = time.time()
        _result = speculative_rag(_q)
        _latency = round(time.time() - _t0, 2)

        _answer = _result.get("final_answer", "")
        _results_list = _result.get("results", [])
        _all_docs = []
        for _r in _results_list:
            _all_docs.extend(_r.get("docs", []))
        # deduplicate by page_content
        _seen, _docs = set(), []
        for _d in _all_docs:
            if _d.page_content not in _seen:
                _seen.add(_d.page_content)
                _docs.append(_d)

        _combined_scores = [_r.get("combined", 0.0) for _r in _results_list]
        _best_score = max(_combined_scores) if _combined_scores else ""
        _spread = round(max(_combined_scores) - min(_combined_scores), 4) if len(_combined_scores) > 1 else 0
        _ctx = " ".join(d.page_content for d in _docs)

        _f = _safe_float(_faithfulness_chain.invoke({"context": _ctx[:3000], "answer": _answer}))
        time.sleep(3)
        _ar = _safe_float(_relevance_chain.invoke({"question": _q, "answer": _answer}))
        time.sleep(3)
        _cp = _score_context_precision(_q, _docs[:5])  # top 5 for efficiency
        _cr = _score_context_recall(_ctx, _item.get("reference_facts", []))
        _na = _safe_float(_numerical_chain.invoke({
            "reference_facts": str(_item.get("reference_facts", [])), "answer": _answer
        })) if _cat in [1, 2, 3, 4] else None
        if _cat in [1, 2, 3, 4]:
            time.sleep(3)
        _nap = _score_no_answer(_answer) if _cat == 6 else None

        _write_result({
            "system": _SYSTEM_NAME, "strategy": _strategy,
            "question_id": _qid, "question": _q,
            "category": _cat, "category_name": _item["category_name"],
            "answer": _answer[:500], "docs_retrieved": TOP_K, "docs_kept": len(_docs),
            "grade_outcome": "", "gen_attempts": len(_results_list), "transformed": False,
            "sub_questions_count": 0,
            "best_combined_score": round(_best_score, 4) if _best_score != "" else "",
            "score_spread": _spread,
            "faithfulness": _f, "answer_relevance": _ar,
            "context_precision": _cp, "context_recall": _cr,
            "numerical_accuracy": _na, "no_answer_precision": _nap,
            "latency_s": _latency
        })
        print(f"  {_qid}: F={_f:.2f} AR={_ar:.2f} best={round(_best_score,3) if _best_score!=\\'\\'  else \\'N/A\\'} spread={_spread} [{_latency}s]")
        time.sleep(45)

    print(f"Strategy \\'{_strategy}\\' complete.")
'''

MULTIMODAL_LOOP = '''\
_SYSTEM_NAME = "multimodal"
_STRATEGY = "recursive+visual"

print(f"\\n{\\'=\\'*60}\\nMultimodal RAG — fixed strategy: recursive+visual\\n{\\'=\\'*60}")

for _item in GOLDEN:
    _qid = _item["id"]
    _q = _item["question"]
    _cat = _item["category"]
    _force_visual = _item.get("requires_visual", False)

    _t0 = time.time()
    # Use ask_multimodal which internally calls retrieve_dual + format_docs_multimodal
    _answer = ask_multimodal(_q, force_visual=_force_visual)
    _latency = round(time.time() - _t0, 2)

    # Re-retrieve to capture docs for scoring
    _text_docs, _visual_docs = retrieve_dual(_q, force_visual=_force_visual)
    _all_docs = _text_docs + _visual_docs
    _ctx = format_docs_multimodal(_text_docs, _visual_docs)

    _f = _safe_float(_faithfulness_chain.invoke({"context": _ctx[:3000], "answer": _answer}))
    time.sleep(3)
    _ar = _safe_float(_relevance_chain.invoke({"question": _q, "answer": _answer}))
    time.sleep(3)
    _cp = _score_context_precision(_q, _text_docs)  # score text docs only
    _cr = _score_context_recall(_ctx, _item.get("reference_facts", []))
    _na = _safe_float(_numerical_chain.invoke({
        "reference_facts": str(_item.get("reference_facts", [])), "answer": _answer
    })) if _cat in [1, 2, 3, 4] else None
    if _cat in [1, 2, 3, 4]:
        time.sleep(3)
    _nap = _score_no_answer(_answer) if _cat == 6 else None

    _write_result({
        "system": _SYSTEM_NAME, "strategy": _STRATEGY,
        "question_id": _qid, "question": _q,
        "category": _cat, "category_name": _item["category_name"],
        "answer": _answer[:500],
        "docs_retrieved": len(_text_docs) + len(_visual_docs),
        "docs_kept": len(_text_docs) + len(_visual_docs),
        "grade_outcome": "", "gen_attempts": 1, "transformed": False,
        "sub_questions_count": 0, "best_combined_score": "", "score_spread": "",
        "faithfulness": _f, "answer_relevance": _ar,
        "context_precision": _cp, "context_recall": _cr,
        "numerical_accuracy": _na, "no_answer_precision": _nap,
        "latency_s": _latency
    })
    print(f"  {_qid}: F={_f:.2f} AR={_ar:.2f} visual={_force_visual} [{_latency}s]")
    time.sleep(30)

print("Multimodal evaluation complete.")
'''

# ── Helper: make a notebook cell dict ─────────────────────────────────────────
def make_cell(cell_type, source, cell_id=None):
    c = {
        "cell_type": cell_type,
        "source": source,
        "metadata": {},
    }
    if cell_id:
        c["id"] = cell_id
    if cell_type == "code":
        c["outputs"] = []
        c["execution_count"] = None
    return c


# ── Per-notebook configuration ────────────────────────────────────────────────
configs = [
    {
        "file": "Simple_RAG.ipynb",
        "system": "simple",
        "loop": SIMPLE_LOOP,
    },
    {
        "file": "Self_RAG.ipynb",
        "system": "self_rag",
        "loop": SELF_RAG_LOOP,
    },
    {
        "file": "Self_RAG_Query_Decomposition.ipynb",
        "system": "self_rag_qd",
        "loop": SELF_RAG_QD_LOOP,
    },
    {
        "file": "Speculative_RAG.ipynb",
        "system": "speculative",
        "loop": SPECULATIVE_LOOP,
    },
    {
        "file": "Multimodal_RAG.ipynb",
        "system": "multimodal",
        "loop": MULTIMODAL_LOOP,
    },
]


def load_notebook(path):
    for enc in ("utf-8", "cp1252", "latin-1"):
        try:
            with open(path, encoding=enc) as f:
                return json.load(f)
        except (UnicodeDecodeError, json.JSONDecodeError):
            continue
    raise ValueError(f"Could not decode {path}")


def has_ids(cells):
    return any("id" in c for c in cells)


def next_id():
    return "eval-" + uuid.uuid4().hex[:8]


for cfg in configs:
    path = os.path.join(PROJ, cfg["file"])
    nb = load_notebook(path)

    cells = nb["cells"]
    use_ids = has_ids(cells)

    header_md = (
        f"## ── Evaluation Section ──────────────────────────────────────────\n"
        f"Evaluates **{cfg['system']}** across all 4 chunking strategies on the golden dataset.\n"
        f"Results are appended to `evaluation_results.csv`."
    )

    new_cells = [
        make_cell("markdown", header_md, cell_id=next_id() if use_ids else None),
        make_cell("code",     SETUP_CODE,              cell_id=next_id() if use_ids else None),
        make_cell("code",     cfg["loop"],              cell_id=next_id() if use_ids else None),
        make_cell("code",     summary_code(cfg["system"]), cell_id=next_id() if use_ids else None),
    ]

    nb["cells"].extend(new_cells)

    with open(path, "w", encoding="utf-8") as f:
        json.dump(nb, f, indent=1, ensure_ascii=False)

    print(f"OK {cfg['file']}: appended 4 eval cells ({len(cells)} -> {len(nb['cells'])} cells)")

print("\nAll notebooks updated.")
