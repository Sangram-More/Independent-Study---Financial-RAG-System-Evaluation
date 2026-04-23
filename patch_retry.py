"""
Patch the E2 setup cell in all 5 RAG notebooks to add rate-limit retry logic.
Uses string.format() and concat prints to avoid any backslash-in-fstring issues.
"""
import json

# The retry class and chain wrapping to insert before the final print sentinel
RETRY_BLOCK = (
    "\n"
    "class _RetryChain:\n"
    "    \"\"\"Wraps a LangChain chain, retrying .invoke() on Groq rate-limit errors.\"\"\"\n"
    "    def __init__(self, chain, max_retries=6):\n"
    "        self._chain = chain\n"
    "        self._max = max_retries\n"
    "\n"
    "    def invoke(self, inputs):\n"
    "        import re as _re\n"
    "        for attempt in range(self._max):\n"
    "            try:\n"
    "                return self._chain.invoke(inputs)\n"
    "            except Exception as _e:\n"
    "                _msg = str(_e)\n"
    "                if 'rate_limit' in _msg.lower() or '429' in _msg:\n"
    "                    _m = _re.search(r'try again in ([\\d.]+)(ms|s)', _msg.lower())\n"
    "                    if _m:\n"
    "                        _wait = float(_m.group(1)) / 1000 if _m.group(2) == 'ms' else float(_m.group(1))\n"
    "                        _wait = max(_wait + 2, 5)\n"
    "                    else:\n"
    "                        _wait = min(65 * (attempt + 1), 300)\n"
    "                    print('\\n    [Rate limit] waiting ' + str(int(_wait)) + 's (retry '\n"
    "                          + str(attempt + 1) + '/' + str(self._max) + ')...')\n"
    "                    time.sleep(_wait)\n"
    "                else:\n"
    "                    raise\n"
    "        return self._chain.invoke(inputs)\n"
    "\n"
    "_faithfulness_chain = _RetryChain(_faithfulness_chain)\n"
    "_relevance_chain    = _RetryChain(_relevance_chain)\n"
    "_numerical_chain    = _RetryChain(_numerical_chain)\n"
    "\n"
)

PRECISION_OLD = (
    "def _score_context_precision(question, docs):\n"
    "    if not docs:\n"
    "        return 0.0\n"
    "    _chunk_judge = ChatPromptTemplate.from_messages([\n"
    "        (\"system\", \"Is this DOCUMENT CHUNK useful for answering the QUESTION? Reply only RELEVANT or IRRELEVANT.\"),\n"
    "        (\"human\", \"QUESTION: {question}\\n\\nCHUNK:\\n{chunk}\")\n"
    "    ]) | _judge_llm | StrOutputParser()\n"
    "    relevant = 0\n"
    "    for doc in docs:\n"
    "        r = _chunk_judge.invoke({\"question\": question, \"chunk\": doc.page_content[:500]})\n"
    "        if \"RELEVANT\" in r.upper():\n"
    "            relevant += 1\n"
    "        time.sleep(2)\n"
    "    return relevant / len(docs)"
)

PRECISION_NEW = (
    "def _score_context_precision(question, docs):\n"
    "    if not docs:\n"
    "        return 0.0\n"
    "    _cj_base = ChatPromptTemplate.from_messages([\n"
    "        (\"system\", \"Is this DOCUMENT CHUNK useful for answering the QUESTION? Reply only RELEVANT or IRRELEVANT.\"),\n"
    "        (\"human\", \"QUESTION: {question}\\n\\nCHUNK:\\n{chunk}\")\n"
    "    ]) | _judge_llm | StrOutputParser()\n"
    "    _chunk_judge = _RetryChain(_cj_base)\n"
    "    relevant = 0\n"
    "    for doc in docs:\n"
    "        r = _chunk_judge.invoke({\"question\": question, \"chunk\": doc.page_content[:500]})\n"
    "        if \"RELEVANT\" in r.upper():\n"
    "            relevant += 1\n"
    "        time.sleep(2)\n"
    "    return relevant / len(docs)"
)

SENTINEL = 'print("Evaluation setup complete.'

notebooks = [
    "Simple_RAG.ipynb",
    "Self_RAG.ipynb",
    "Self_RAG_Query_Decomposition.ipynb",
    "Speculative_RAG.ipynb",
    "Multimodal_RAG.ipynb",
]

for nb_file in notebooks:
    with open(nb_file, encoding="utf-8") as f:
        d = json.load(f)

    patched = False
    for cell in d["cells"]:
        if cell["cell_type"] != "code":
            continue
        src = cell.get("source", "")
        if isinstance(src, list):
            src = "".join(src)
        if SENTINEL not in src:
            continue
        if "_RetryChain" in src:
            print("Already patched:", nb_file)
            patched = True
            break

        # 1. Swap precision function to wrap chunk_judge
        new_src = src.replace(PRECISION_OLD, PRECISION_NEW)

        # 2. Insert retry block before sentinel
        new_src = new_src.replace(SENTINEL, RETRY_BLOCK + SENTINEL)

        cell["source"] = new_src
        patched = True
        break

    if patched:
        with open(nb_file, "w", encoding="utf-8") as f:
            json.dump(d, f, indent=1, ensure_ascii=False)
        print("Patched:", nb_file)
    else:
        print("Sentinel not found:", nb_file)

print("Done.")
