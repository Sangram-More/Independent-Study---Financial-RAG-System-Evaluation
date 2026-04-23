"""Fix remaining f-string and indentation issues in eval cells."""
import json

def load(nb):
    with open(nb, encoding="utf-8") as f:
        return json.load(f)

def save(nb, d):
    with open(nb, "w", encoding="utf-8") as f:
        json.dump(d, f, indent=1, ensure_ascii=False)

# ── Simple_RAG: fix backslash in CR expression ────────────────────────────────
d = load("Simple_RAG.ipynb")
for cell in d["cells"]:
    src = cell.get("source", "")
    if isinstance(src, list): src = "".join(src)
    if "_SYSTEM_NAME" not in src or "_STRATEGIES" not in src: continue

    old = (
        '        print(f"  {_qid}: F={_f:.2f} AR={_ar:.2f} CP={_cp:.2f} "\n'
        '              f"CR={str(round(_cr,2)) if _cr is not None else \\\\\\'N/A\\\\\\'} [{_latency}s]")'
    )
    new = (
        '        _cr_str = str(round(_cr, 2)) if _cr is not None else "N/A"\n'
        '        print(f"  {_qid}: F={_f:.2f} AR={_ar:.2f} CP={_cp:.2f} CR={_cr_str} [{_latency}s]")'
    )
    # Use a simple line-by-line replacement targeting the problematic pattern
    lines = src.split("\n")
    new_lines = []
    i = 0
    while i < len(lines):
        line = lines[i]
        # Find the two-line print with CR and backslash
        if (i + 1 < len(lines) and
            "print(f\"  {_qid}: F=" in line and "CP=" in line and
            "\\'N/A\\'" in lines[i+1]):
            indent = "        "
            new_lines.append(indent + '_cr_str = str(round(_cr, 2)) if _cr is not None else "N/A"')
            new_lines.append(indent + 'print(f"  {_qid}: F={_f:.2f} AR={_ar:.2f} CP={_cp:.2f} CR={_cr_str} [{_latency}s]")')
            i += 2
        else:
            new_lines.append(line)
            i += 1
    cell["source"] = "\n".join(new_lines)
    break

save("Simple_RAG.ipynb", d)
print("Fixed Simple_RAG.ipynb")

# ── Speculative_RAG: fix backslash in best_score expression ───────────────────
d = load("Speculative_RAG.ipynb")
for cell in d["cells"]:
    src = cell.get("source", "")
    if isinstance(src, list): src = "".join(src)
    if "_SYSTEM_NAME" not in src or "speculative" not in src: continue

    lines = src.split("\n")
    new_lines = []
    for line in lines:
        if "\\'N/A\\'" in line and "_best_score" in line and "print(f" in line:
            indent = "        "
            new_lines.append(indent + '_best_str = str(round(_best_score, 3)) if _best_score != "" else "N/A"')
            new_lines.append(indent + 'print(f"  {_qid}: F={_f:.2f} AR={_ar:.2f} best={_best_str} spread={_spread} [{_latency}s]")')
        else:
            new_lines.append(line)
    cell["source"] = "\n".join(new_lines)
    break

save("Speculative_RAG.ipynb", d)
print("Fixed Speculative_RAG.ipynb")

# ── Multimodal_RAG: fix misindented _SEP at top level ─────────────────────────
d = load("Multimodal_RAG.ipynb")
for cell in d["cells"]:
    src = cell.get("source", "")
    if isinstance(src, list): src = "".join(src)
    if "_SYSTEM_NAME" not in src or "multimodal" not in src: continue

    lines = src.split("\n")
    new_lines = []
    i = 0
    while i < len(lines):
        line = lines[i]
        # Fix: indented _SEP at top level (lines 3-4 with 4-space indent)
        if line == '    _SEP = "=" * 60' and (i == 0 or not lines[i-1].startswith("for ")):
            # Check if previous non-empty line is NOT inside a for/if block
            prev_non_empty = ""
            for j in range(i-1, -1, -1):
                if lines[j].strip():
                    prev_non_empty = lines[j]
                    break
            if not prev_non_empty.endswith(":"):
                new_lines.append('_SEP = "=" * 60')
                i += 1
                continue
        if i > 0 and lines[i-1] == '_SEP = "=" * 60' and line.startswith("    print") and "_SEP" in line:
            new_lines.append(line.lstrip())
            i += 1
            continue
        new_lines.append(line)
        i += 1
    cell["source"] = "\n".join(new_lines)
    break

save("Multimodal_RAG.ipynb", d)
print("Fixed Multimodal_RAG.ipynb")
