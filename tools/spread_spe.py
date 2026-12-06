"""Spread -SPE down to every IP and CP inside direct speech.

    python3 tools/spread_spe.py finished/*.psd                 # report only
    python3 tools/spread_spe.py finished/*.psd --apply         # also write the files

The guideline (Anton, 6 December 2026): inside a node marked -SPE, every IP
and CP carries -SPE too, except an IP-MAT-PRN (and everything inside it),
the narrator's *sagði hann* in the middle of the speech. Nothing inside
such a PRN is speech: the IPs and CPs marked -SPE there (61 on 6 December
2026, under 25 PRNs) were all narration (*sagði hann brosandi*, *mælti
hún, er hún var komin inn*); they are listed, not spread.

**What the script does** inside speech:
- an IP-* or CP-* without SPE gets it, phrases and empty elements alike
  (``(CP-REL-SPE *ICH*-2)``, as the corpus has them);
- an IP-MAT-PRN whose last verb is a verb of saying (``SPEECH_VERBS``) is
  the narrator's: it and everything in it are left alone;
- an IP-MAT-PRN with another verb, or none, is **not changed but listed**
  for a check by hand: some are the speaker's own (*það veit guð*), which
  take -SPE, some the narrator's;
- an IP-MAT-PRN that already has -SPE but a verb of saying is listed too
  (the narrator's, marked as speech by mistake?).
- QTP is not treated as speech (the corpus is split on it); bare IP or CP
  labels are listed, not changed.

**Where -SPE goes in the label:** before PRN, SBJ or LFD if the label has
one (the order the sanity checks PRN-SPE-wrongly and LFD-SPE-wrongly
want), otherwise at the end; an index (``-1``, ``=2``) stays last:
``IP-SUB`` → ``IP-SUB-SPE``, ``CP-THT-PRN`` → ``CP-THT-SPE-PRN``,
``IP-INF-PRP-1`` → ``IP-INF-PRP-SPE-1``.

**The layout:** only labels change. Every line inside a renamed node moves
4 columns right (tabs of 8, then spaces), as Annotald does when a label
grows, so CorpusSearch's alignment stays. Before writing, each file is
checked: same words and tree structure, only the expected labels changed.

The report (``--report``, default ``spread_spe_report.tsv``) lists every
change and every case to check, with the tree ID and line.
"""
from __future__ import annotations

import argparse
import bisect
import collections
import re
import sys
from pathlib import Path

SPEECH_VERBS = {"segja", "mæla", "svara", "kveða", "spyrja", "ansa", "anza", "kalla", "hrópa", "æpa",
                "tauta", "hvísla", "ítreka", "andsvara"}
BEFORE = ("PRN", "SBJ", "LFD")  # SPE goes before these extensions
INDEX = re.compile(r"((?:[-=]\d+)+)$")
VERB = re.compile(r"(VB|BE|HV|DO|RD|MD)")
TOKEN = re.compile(r"\(|\)|[^\s()]+")


class Node:
    __slots__ = ("label", "lpos", "start", "end", "kids", "word")

    def __init__(self, label, lpos, start):
        self.label, self.lpos, self.start, self.end, self.kids, self.word = label, lpos, start, None, [], None

    def leaf(self):
        return self.word is not None


def parse(text: str) -> list[Node]:
    """Top-level trees, with each label's offset and each node's span in the text."""
    toks = [(m.group(), m.start()) for m in TOKEN.finditer(text)]
    out, stack, i = [], [], 0
    while i < len(toks):
        t, p = toks[i]
        if t == "(":
            if i + 1 < len(toks) and toks[i + 1][0] not in "()":
                n = Node(toks[i + 1][0], toks[i + 1][1], p)
                i += 1
            else:
                n = Node("", None, p)
            (stack[-1].kids if stack else out).append(n)
            stack.append(n)
        elif t == ")":
            stack.pop().end = p
        else:
            stack[-1].word = t
        i += 1
    if stack:
        raise ValueError("unbalanced brackets")
    return out


def parts(label: str) -> tuple[list[str], str]:
    m = INDEX.search(label)
    idx = m.group(1) if m else ""
    core = label[: len(label) - len(idx)]
    return core.split("-"), idx


def with_spe(label: str) -> str:
    ps, idx = parts(label)
    pos = next((i for i, p in enumerate(ps) if i >= 2 and p in BEFORE), len(ps))
    return "-".join(ps[:pos] + ["SPE"] + ps[pos:]) + idx


def is_spe(label):
    return "SPE" in parts(label)[0]


def is_ipcp(label):
    ps = parts(label)[0]
    return ps[0] in ("IP", "CP")


def is_mat_prn(label):
    ps = parts(label)[0]
    return ps[:2] == ["IP", "MAT"] and "PRN" in ps


def last_verb(n: Node) -> str:
    vs = [k for k in n.kids if k.leaf() and VERB.match(k.label) and not k.word.startswith("*")]
    return vs[-1].word.rsplit("-", 1)[-1].lower() if vs else ""


def words(n: Node) -> list[str]:
    if n.leaf():
        return [] if n.word.startswith("*") or n.word == "0" or n.label in ("ID", "CODE") else [n.word.rsplit("-", 1)[0]]
    return [w for k in n.kids for w in words(k)]


def tree_id(root: Node) -> str:
    return next((k.word for k in root.kids if k.label == "ID" and k.leaf()), "?")


def scan(root: Node):
    """Yield (action, node, note): 'add' for a node to get SPE, or a reason to check by hand."""
    def walk(n: Node, speech: bool, narrator: bool = False):
        if narrator:
            # inside the narrator's PRN: no SPE belongs here (every case found on
            # 6 December was narration, e.g. "sagði hann brosandi"); list, don't spread
            if n.label and is_ipcp(n.label) and is_spe(n.label):
                yield "check: -SPE inside the narrator's IP-MAT-PRN", n, ""
            for k in n.kids:
                yield from walk(k, False, True)
            return
        if speech and n.label and is_ipcp(n.label) and not is_spe(n.label):
            if is_mat_prn(n.label):
                v = last_verb(n)
                if v in SPEECH_VERBS:
                    yield "narrator", n, v
                    for k in n.kids:
                        yield from walk(k, False, True)
                else:
                    yield "check: IP-MAT-PRN without a verb of saying", n, v or "(no verb)"
                    for k in n.kids:  # not spread; a speech node inside is speech again
                        yield from walk(k, False)
                return
            if len(parts(n.label)[0]) < 2:
                yield "check: bare IP/CP label", n, ""
            else:
                yield "add", n, ""
        if speech and n.label and is_mat_prn(n.label) and is_spe(n.label) and last_verb(n) in SPEECH_VERBS:
            yield "check: IP-MAT-PRN with -SPE and a verb of saying", n, last_verb(n)
        for k in n.kids:
            yield from walk(k, speech or (bool(n.label) and is_spe(n.label)))

    yield from walk(root, False)


def rewrite(text: str, nodes: list[Node]) -> str:
    """Rename the nodes and move every later line inside each one 4 columns right."""
    nodes = sorted(nodes, key=lambda n: n.lpos)
    # new labels, from the end so offsets stay valid
    out = text
    for n in reversed(nodes):
        out = out[: n.lpos] + with_spe(n.label) + out[n.lpos + len(n.label):]
    # line shifts, in the original's offsets: lines starting inside a renamed node, after its label
    lines = text.split("\n")
    starts, s = [], 0
    for line in lines:
        starts.append(s)
        s += len(line) + 1
    shift = [0] * len(lines)
    for n in nodes:
        a = bisect.bisect_right(starts, n.lpos)            # first line after the label's line
        b = bisect.bisect_right(starts, n.end)             # lines starting before the node's ')'
        for i in range(a, b):
            shift[i] += 4
    new_lines = out.split("\n")
    assert len(new_lines) == len(lines)
    res = []
    for line, k in zip(new_lines, shift):
        if k:
            body = line.lstrip(" \t")
            col = len(line[: len(line) - len(body)].expandtabs(8)) + k
            line = "\t" * (col // 8) + " " * (col % 8) + body
        res.append(line)
    return "\n".join(res)


def shape(n: Node):
    return (n.word,) if n.leaf() else tuple(shape(k) for k in n.kids)


def labels(n: Node):
    yield n.label
    for k in n.kids:
        yield from labels(k)


def verify(old: str, new: str, changed: int):
    a, b = parse(old), parse(new)
    assert [shape(t) for t in a] == [shape(t) for t in b], "words or structure changed"
    la = [l for t in a for l in labels(t)]
    lb = [l for t in b for l in labels(t)]
    diff = [(x, y) for x, y in zip(la, lb) if x != y]
    assert len(diff) == changed and all(y == with_spe(x) for x, y in diff), "unexpected label changes"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("files", nargs="+", type=Path)
    ap.add_argument("--apply", action="store_true", help="write the changes into the files")
    ap.add_argument("--report", type=Path, default=Path("spread_spe_report.tsv"))
    a = ap.parse_args()
    counts = collections.Counter()
    by_label = collections.Counter()
    with open(a.report, "w", encoding="utf-8") as rep:
        rep.write("file\tline\ttree\taction\tlabel\tnew_label\tnote\twords\n")
        for f in a.files:
            if f.suffix != ".psd":
                continue
            text = f.read_text(encoding="utf-8")
            adds = []
            for root in parse(text):
                tid = tree_id(root)
                for action, n, note in scan(root):
                    counts[action] += 1
                    line = text.count("\n", 0, n.lpos) + 1
                    new = with_spe(n.label) if action == "add" else ""
                    if action == "add":
                        adds.append(n)
                        by_label[f"{INDEX.sub('', n.label)} -> {INDEX.sub('', new)}"] += 1
                    if action != "narrator":
                        rep.write("\t".join([f.name, str(line), tid, action, n.label, new, note,
                                             " ".join(words(n))[:120]]) + "\n")
            if adds:
                new_text = rewrite(text, adds)
                verify(text, new_text, len(adds))
                counts["files changed"] += 1
                if a.apply:
                    f.write_text(new_text, encoding="utf-8")
    for k, v in sorted(counts.items()):
        print(f"{v:7}  {k}")
    print("\ncommonest changes:")
    for k, v in by_label.most_common(20):
        if v:
            print(f"{v:7}  {k}")
    print(f"\nreport: {a.report}" + ("" if a.apply else "  (nothing written: run with --apply)"))


if __name__ == "__main__":
    main()
