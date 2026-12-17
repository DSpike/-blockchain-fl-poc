"""Convert booktabs tables in main.tex / supplement.tex to the full-grid style of Carpe Diem (TNSE 2026):
box + vertical rules, \hline under every row, merged first-column groups (\multirow + \cline), parameter-style
tables boxed with header rule only. Usage: python grid_tables.py <file.tex> [<file.tex> ...] (edits in place)."""
import re, io, sys

LIGHT = {"tab:params", "tab:env"}          # Carpe Diem Table II style: box, pair separators, header rule only
PAIR_SPEC = {"tab:params": "|lc|lc|lc|"}


def split_top(s, sep="&"):
    """split s on sep at brace depth 0"""
    out, d, cur = [], 0, ""
    i = 0
    while i < len(s):
        c = s[i]
        if c == "{": d += 1
        elif c == "}": d -= 1
        if d == 0 and s.startswith(sep, i):
            out.append(cur); cur = ""; i += len(sep); continue
        cur += c; i += 1
    out.append(cur)
    return out


RULE = re.compile(r"\\(toprule|midrule|bottomrule|hline)\b|\\cmidrule(\([a-z]*\))?\{(\d+)-(\d+)\}|\\cline\{(\d+)-(\d+)\}|\\addlinespace(\[[^\]]*\])?")


def parse_body(body):
    """-> list of (rules_before:list[str], row:str); rows split on \\\\ at depth 0"""
    chunks = split_top(body, "\\\\")
    items = []
    for ch in chunks:
        ch = re.sub(r"^\s*\[[^\]]*\]", "", ch)       # \\[2pt]
        rules = []
        def grab(m):
            if m.group(1): rules.append("\\hline")
            elif m.group(3): rules.append("\\cline{%s-%s}" % (m.group(3), m.group(4)))
            elif m.group(5): rules.append("\\cline{%s-%s}" % (m.group(5), m.group(6)))
            return ""
        row = RULE.sub(grab, ch).strip()
        items.append((rules, row))
    return items


def ncols(spec):
    return len(re.findall(r"[lcrp]", re.sub(r"\{[^}]*\}", "", spec)))


def first_cell(row):
    r = re.sub(r"^\\rowcolor\{[^}]*\}\s*", "", row.strip())
    return split_top(r, "&")[0].strip()


def is_banner(row, n):
    return bool(re.search(r"\\multicolumn\{%d\}" % n, row))


def fix_multicol(row):
    cells = split_top(row, "&")
    for j, c in enumerate(cells):
        def rep(m):
            al = m.group(2).replace("|", "")
            return "\\multicolumn{%s}{%s}" % (m.group(1), ("|%s|" % al) if j == 0 else ("%s|" % al))
        cells[j] = re.sub(r"\\multicolumn\{(\d+)\}\{([^}]*)\}", rep, c)
    return "&".join(cells)


def convert_tabular(spec, body, label):
    n = ncols(spec)
    newspec = PAIR_SPEC.get(label) or ("|" + "|".join(re.findall(r"[lcr]|p\{[^}]*\}", spec)) + "|")
    items = [(r, row) for r, row in parse_body(body)]
    trailing_rules = items[-1][0] if items and not items[-1][1] else []
    rows = [(r, row) for r, row in items if row]
    # rules that sat between rows in the original (index k = rules before row k)
    orig_between = [r for r, _ in rows]
    rows = [fix_multicol(row) for _, row in rows]
    # header rows: rows before the first \midrule-derived rule after the top rule
    hdr_end = 1
    for k in range(1, len(orig_between)):
        if "\\hline" in orig_between[k]:
            hdr_end = k; break
    # merged first-column groups in the body
    if label not in LIGHT:
        k = hdr_end
        while k < len(rows):
            fc = first_cell(rows[k])
            if fc and "\\multirow" not in fc and not is_banner(rows[k], n):
                j = k + 1
                while j < len(rows) and not first_cell(rows[j]) and not is_banner(rows[j], n) \
                        and "\\hline" not in orig_between[j]:
                    j += 1
                if j - k > 1:
                    pre = re.match(r"^(\s*\\rowcolor\{[^}]*\}\s*)?", rows[k]).group(0)
                    rest = rows[k][len(pre):]
                    cells = split_top(rest, "&")
                    cells[0] = " \\multirow{%d}{*}{%s} " % (j - k, cells[0].strip())
                    rows[k] = pre + "&".join(cells)
                k = j
            else:
                k += 1
    out = ["\\hline"]
    for k, row in enumerate(rows):
        out.append(row.strip() + " \\\\")
        last = k == len(rows) - 1
        if last:
            out.append("\\hline"); break
        nxt_rules = orig_between[k + 1]
        clines = [r for r in nxt_rules if r.startswith("\\cline")]
        if label in LIGHT:
            if k + 1 == hdr_end: out.append("\\hline")
            continue
        if k + 1 < hdr_end:                       # inside a multi-row header
            out.append(" ".join(clines) if clines else "\\hline")
        elif not first_cell(rows[k + 1]) and not is_banner(rows[k + 1], n) and "\\hline" not in nxt_rules:
            cells = split_top(re.sub(r"^\\rowcolor\{[^}]*\}\s*", "", rows[k + 1].strip()), "&")
            lead = 0
            while lead < len(cells) - 1 and not cells[lead].strip():
                lead += 1
            out.append("\\cline{%d-%d}" % (lead + 1, n))
        else:
            out.append("\\hline")
    return newspec, "\n".join(out) + "\n"


def convert_file(path):
    t = io.open(path, encoding="utf8").read()
    count = [0]
    def per_table(m):
        env = m.group(0)
        lab = re.search(r"\\label\{([^}]*)\}", env); lab = lab.group(1) if lab else ""
        def per_tab(mt):
            spec, body = mt.group(1), mt.group(2)
            if "|" in spec: return mt.group(0)
            ns, nb = convert_tabular(spec, body, lab)
            count[0] += 1
            return "\\begin{tabular}{%s}\n%s\\end{tabular}" % (ns, nb)
        env = re.sub(r"\\begin\{tabular\}\{((?:[^{}]|\{[^{}]*\})*)\}(.*?)\\end\{tabular\}", per_tab, env, flags=re.S)
        return env
    t = re.sub(r"\\begin\{(table\*?)\}.*?\\end\{\1\}", per_table, t, flags=re.S)
    io.open(path, "w", encoding="utf8").write(t)
    print(path, "tabulars converted:", count[0])


if __name__ == "__main__":
    for p in sys.argv[1:]: convert_file(p)
