"""
Patch all 5 RAG notebooks:
  1. Fix _RetryChain regex to handle "Xm Ys" format (e.g. "1m51.1104s")
  2. Wrap ask() / speculative_rag() in E3 eval loops with outer retry logic
"""
import json

# ── Strings to find/replace ───────────────────────────────────────────────────

OLD_REGEX = (
    "                    _m = _re.search(r'try again in ([\\d.]+)(ms|s)', _msg.lower())\n"
    "                    if _m:\n"
    "                        _wait = float(_m.group(1)) / 1000 if _m.group(2) == 'ms' else float(_m.group(1))\n"
    "                        _wait = max(_wait + 2, 5)\n"
    "                    else:\n"
    "                        _wait = min(65 * (attempt + 1), 300)"
)

NEW_REGEX = (
    "                    _m = _re.search(r'try again in (?:(\\d+)m\\s*)?([\\d.]+)s', _msg.lower())\n"
    "                    _m2 = _re.search(r'try again in ([\\d.]+)ms', _msg.lower())\n"
    "                    if _m:\n"
    "                        _wait = float(_m.group(1) or 0) * 60 + float(_m.group(2) or 0) + 2\n"
    "                        _wait = max(_wait, 5)\n"
    "                    elif _m2:\n"
    "                        _wait = max(float(_m2.group(1)) / 1000 + 2, 5)\n"
    "                    else:\n"
    "                        _wait = min(65 * (attempt + 1), 300)"
)

# Retry wrapper for ask(_q) — Self_RAG and Self_RAG_QD
OLD_ASK = (
    "        _t0 = time.time()\n"
    "        _result = ask(_q)\n"
    "        _latency = round(time.time() - _t0, 2)"
)

NEW_ASK = (
    "        _t0 = time.time()\n"
    "        for _ask_att in range(8):\n"
    "            try:\n"
    "                _result = ask(_q)\n"
    "                break\n"
    "            except Exception as _ask_e:\n"
    "                import re as _re3\n"
    "                _emsg = str(_ask_e)\n"
    "                if 'rate_limit' in _emsg.lower() or '429' in _emsg:\n"
    "                    _m3 = _re3.search(r'try again in (?:(\\d+)m\\s*)?([\\d.]+)s', _emsg.lower())\n"
    "                    _m3b = _re3.search(r'try again in ([\\d.]+)ms', _emsg.lower())\n"
    "                    if _m3:\n"
    "                        _w3 = float(_m3.group(1) or 0)*60 + float(_m3.group(2) or 0) + 2\n"
    "                    elif _m3b:\n"
    "                        _w3 = max(float(_m3b.group(1))/1000 + 2, 5)\n"
    "                    else:\n"
    "                        _w3 = min(65*(_ask_att+1), 300)\n"
    "                    print('  [ask rate-limit] waiting ' + str(int(_w3)) + 's (retry ' + str(_ask_att+1) + '/8)...')\n"
    "                    time.sleep(_w3)\n"
    "                else:\n"
    "                    raise\n"
    "        _latency = round(time.time() - _t0, 2)"
)

# Retry wrapper for speculative_rag(_q) — Speculative_RAG
OLD_SPEC = (
    "        _t0 = time.time()\n"
    "        _result = speculative_rag(_q)\n"
    "        _latency = round(time.time() - _t0, 2)"
)

NEW_SPEC = (
    "        _t0 = time.time()\n"
    "        for _ask_att in range(8):\n"
    "            try:\n"
    "                _result = speculative_rag(_q)\n"
    "                break\n"
    "            except Exception as _ask_e:\n"
    "                import re as _re3\n"
    "                _emsg = str(_ask_e)\n"
    "                if 'rate_limit' in _emsg.lower() or '429' in _emsg:\n"
    "                    _m3 = _re3.search(r'try again in (?:(\\d+)m\\s*)?([\\d.]+)s', _emsg.lower())\n"
    "                    _m3b = _re3.search(r'try again in ([\\d.]+)ms', _emsg.lower())\n"
    "                    if _m3:\n"
    "                        _w3 = float(_m3.group(1) or 0)*60 + float(_m3.group(2) or 0) + 2\n"
    "                    elif _m3b:\n"
    "                        _w3 = max(float(_m3b.group(1))/1000 + 2, 5)\n"
    "                    else:\n"
    "                        _w3 = min(65*(_ask_att+1), 300)\n"
    "                    print('  [speculative rate-limit] waiting ' + str(int(_w3)) + 's (retry ' + str(_ask_att+1) + '/8)...')\n"
    "                    time.sleep(_w3)\n"
    "                else:\n"
    "                    raise\n"
    "        _latency = round(time.time() - _t0, 2)"
)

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

    changed = False
    for cell in d["cells"]:
        if cell["cell_type"] != "code":
            continue
        src = cell.get("source", "")
        if isinstance(src, list):
            src = "".join(src)

        # Fix 1: regex in E2 setup cell
        if "class _RetryChain" in src and OLD_REGEX in src:
            src = src.replace(OLD_REGEX, NEW_REGEX)
            cell["source"] = src
            changed = True
            print(f"  [regex fix] {nb_file}")

        # Fix 2a: wrap ask() in Self_RAG / Self_RAG_QD E3
        if OLD_ASK in src and ("_SYSTEM_NAME = \"self_rag\"" in src or "_SYSTEM_NAME = \"self_rag_qd\"" in src):
            src = src.replace(OLD_ASK, NEW_ASK)
            cell["source"] = src
            changed = True
            print(f"  [ask() wrap] {nb_file}")

        # Fix 2b: wrap speculative_rag() in Speculative E3
        if OLD_SPEC in src and "_SYSTEM_NAME = \"speculative\"" in src:
            src = src.replace(OLD_SPEC, NEW_SPEC)
            cell["source"] = src
            changed = True
            print(f"  [speculative_rag() wrap] {nb_file}")

    if changed:
        with open(nb_file, "w", encoding="utf-8") as f:
            json.dump(d, f, indent=1, ensure_ascii=False)
        print(f"Saved: {nb_file}")
    else:
        print(f"No changes needed: {nb_file}")

print("Done.")
