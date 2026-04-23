"""Fix backslash-in-f-string SyntaxError in eval loop cells of all RAG notebooks."""
import json

notebooks = [
    ("Simple_RAG.ipynb",                   "Simple RAG",      "simple"),
    ("Self_RAG.ipynb",                      "Self-RAG",        "self_rag"),
    ("Self_RAG_Query_Decomposition.ipynb",  "Self-RAG QD",     "self_rag_qd"),
    ("Speculative_RAG.ipynb",               "Speculative RAG", "speculative"),
    ("Multimodal_RAG.ipynb",                "Multimodal RAG",  "multimodal"),
]

BAD  = "{\\'=\\'*60}"   # appears in the source as written by add_eval_cells.py
GOOD_SEP = '_SEP = "=" * 60'

for nb_file, label, sysname in notebooks:
    with open(nb_file, encoding="utf-8") as f:
        d = json.load(f)

    changed = False
    for cell in d["cells"]:
        if cell["cell_type"] != "code":
            continue
        src = cell.get("source", "")
        if isinstance(src, list):
            src = "".join(src)

        if BAD not in src:
            continue

        # Replace the problematic print line(s)
        # Pattern: print(f"\n{\'=\'*60}\nLABEL — strategy: {_strategy}\n{\'=\'*60}")
        bad_print = (
            'print(f"\\n' + BAD + '\\n'
            + label + " \u2014 strategy: {_strategy}\\n" + BAD + '")'
        )
        good_print = (
            '_SEP = "=" * 60\n'
            'print(f"\\n{_SEP}\\n' + label + ' \u2014 strategy: {_strategy}\\n{_SEP}")'
        )

        if bad_print in src:
            new_src = src.replace(bad_print, good_print)
        else:
            # Fallback: replace any line containing BAD
            lines = src.split("\n")
            new_lines = []
            inserted_sep = False
            for line in lines:
                if BAD in line:
                    if not inserted_sep:
                        new_lines.append('    _SEP = "=" * 60')
                        inserted_sep = True
                    new_lines.append(line.replace(BAD, "{_SEP}"))
                else:
                    new_lines.append(line)
            new_src = "\n".join(new_lines)

        cell["source"] = new_src
        changed = True

    if changed:
        with open(nb_file, "w", encoding="utf-8") as f:
            json.dump(d, f, indent=1, ensure_ascii=False)
        print(f"Fixed: {nb_file}")
    else:
        print(f"No change needed: {nb_file}")

print("Done.")
