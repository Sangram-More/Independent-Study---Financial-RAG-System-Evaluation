"""Fix indentation issue introduced by fix_fstring.py."""
import json, re

notebooks = [
    "Simple_RAG.ipynb",
    "Self_RAG.ipynb",
    "Self_RAG_Query_Decomposition.ipynb",
    "Speculative_RAG.ipynb",
    "Multimodal_RAG.ipynb",
]

# Pattern: any line containing {\\'=\\'*60} or {_SEP} (from the first partial fix)
# We need to replace the whole block with properly indented code.

def fix_cell_source(src):
    """Fix all f-string backslash and indentation issues in an eval cell."""
    lines = src.split("\n")
    new_lines = []
    i = 0
    while i < len(lines):
        line = lines[i]
        stripped = line.lstrip()
        indent = line[: len(line) - len(stripped)]

        # Case 1: line has the bad BAD pattern {\\'=\\'*60}
        if "{\\'=\\'*60}" in line:
            # Replace in-place with _SEP approach, preserving indent
            new_line = line.replace("{\\'=\\'*60}", "{_SEP}")
            new_lines.append(indent + '_SEP = "=" * 60')
            new_lines.append(new_line)
            i += 1
            continue

        # Case 2: orphaned _SEP = "=" * 60 at wrong indent, followed by unindented print
        # Detect: this line IS `    _SEP = "=" * 60` and next line is `print(f"...{_SEP}...")` at wrong indent
        if stripped == '_SEP = "=" * 60' and i + 1 < len(lines):
            next_line = lines[i + 1]
            next_stripped = next_line.lstrip()
            next_indent = next_line[: len(next_line) - len(next_stripped)]
            if "{_SEP}" in next_line and next_indent != indent:
                # Fix: rewrite both lines with current indent
                new_lines.append(indent + '_SEP = "=" * 60')
                new_lines.append(indent + next_stripped)
                i += 2
                continue

        new_lines.append(line)
        i += 1

    return "\n".join(new_lines)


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

        if "_SYSTEM_NAME" not in src and "_STRATEGY" not in src:
            continue

        new_src = fix_cell_source(src)
        if new_src != src:
            cell["source"] = new_src
            changed = True

    if changed:
        with open(nb_file, "w", encoding="utf-8") as f:
            json.dump(d, f, indent=1, ensure_ascii=False)
        print(f"Fixed: {nb_file}")
    else:
        print(f"No change needed: {nb_file}")

print("Done.")
