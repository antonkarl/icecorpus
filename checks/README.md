# IcePaHC sanity checks for Annotald 2 (PaCQL)

The sanity checks of `parsing/sanity_checks/` (CorpusSearch, run by
`parsing/sanity.sh`), written as PaCQL queries for Treebank Studio. Annotald
2 runs them live while you annotate (`annotald.toml` at the top of the
repository points here). They can also be run from the command line, or
used as queries to work through one problem across many files. Made 27
November 2026.

## What is here

- `*.pacql`: one check each. The file name is the check's name, and the
  first `#` line is the description shown in Annotald (the one `sanity.sh`
  echoes). `@` marks the node that gets the red frame.
- `inactive/`: checks `sanity.sh` does not run (commented out or never
  called): `bad-ob1-1`, `bad-subject`, `finite-inf`, `missing-antecedent`,
  `v-idoms-ur`. Annotald does not load them; move one up a folder to use
  it.
- `icepahc.def`: the label definitions from `parsing/def/ICE.def`
  (`finiteVerb`, `nongap_ip`, `nonspe_ip`, `noun`, …), for checks that start
  with `define: icepahc.def`. ICE.def's lemma lists (`linkingVerb` and
  others) cannot be PaCQL definitions, which stand for labels. The one a
  check uses is written into that check.
- `format.toml`: how Treebank Studio reads the files for the checks:
  punctuation labels, CODE, the ID label, words written word-lemma.

These files are now the checks: edit them here. They were made once by
`annotald2/tools/icepahc_checks.py` from the CorpusSearch queries, which
stay in `parsing/sanity_checks/` unchanged until they are retired.

## Using them

- **In Annotald 2**, on any `.psd` file in this repository: flagged nodes get
  a red frame and the check's name, the side panel lists them, and **Next
  problem** (`n`) goes through them.
- **From the command line**, one line per problem:

  ```bash
  treebankstudio check --checks checks -m checks/format.toml finished/*.psd
  ```

- **As a query**, to open only the trees with that problem, from all files,
  and correct them one after another (saving writes each tree back to its
  file):

  ```bash
  annotald2 --query checks/missing-subject-2.pacql finished
  ```

## Not carried over

- **Revisions:** `add-c`, `add-c2`, `add-c3`, `add-p` and `add-spe` change
  trees (add a C, a P or -SPE) instead of flagging them. They wait for
  revision queries in Treebank Studio.
- **Not translated:** `bad-conj`, `bad-conj-2`, `bad-conj-3`. `sanity.sh`
  does not run them, and they use CorpusSearch's `ISROOT`.

## How words and lemmas are matched

IcePaHC writes words as word-lemma (`kom-koma`). A CorpusSearch pattern is
matched against that whole text, so `*-koma` means the lemma *koma* and
`hver*` a word starting with *hver*. Here these are `idomslemma koma` and
`idomsleaf hver.*`. Two exact patterns in the CorpusSearch queries could
never match, because the lemma is part of the text: `of` in `bad-pp-case`,
and `gerast`/`gerist` in `bad-bare-adjp-1`. The checks here do what was
meant.

## Compared with CorpusSearch

Every check was run on the 61 files of `finished/` (73,051 trees), as
PaCQL in Treebank Studio and as the original query in CorpusSearch
2.003.04. A tree counts as flagged by CorpusSearch when its query added a
ZZZ code to it. Measured 27 November 2026 with `annotald2/tools/
compare_checks_with_cs.py` (`CORPUS=icepahc`).

**55 of the 65 checks flag exactly the same trees.** The numbers are the
trees each flags in `finished/`:
2finite 1, 2sbj 3, LFD-SPE-wrongly 0, PRN-SPE-wrongly 47, bad-adv 0,
bad-advp 15, bad-argument 4, bad-bare-adjp-1 153, bad-bare-qp 93,
bad-cp-frl-1 9, bad-cp-rel 6, bad-cp-tht-prn 1, bad-double-nom 24,
bad-double-obj1 1, bad-double-obj2 0, bad-finite-ip2 11, bad-hver 15,
bad-hver2 0, bad-ich-trace 2, bad-inf1 4, bad-inf2 1, bad-ip-daughter 9,
bad-ip-inf-t-trace 2, bad-ipmat 2, bad-np-prd 10, bad-np-tmp 5, bad-np-voc 0,
bad-npprn 12, bad-pp-case 21, bad-pp-case2 92, bad-pp-complement-1 29,
bad-vb 3, bad-wpro 44, branching-conj 1, case-agreement-error 282,
missing-c 95, missing-c-cpque 30, missing-genitive-under-np-pos 19,
missing-index-4 7, missing-ip 4, missing-np-pos 285, missing-np-prn 14,
missing-p 2, missing-wxp 6, new-passive 10, nonbranching-np 52,
nonbranching-pp 0, rsp-no-lfd 17, smc-with-to 0, smc-with-verb 32,
superfluous-adjp 1. Inactive: bad-ob1-1 38, bad-subject 9, finite-inf 182,
missing-antecedent 146.

**The other 10**, each with a note at the top of its file:

| check | same | only CS | only here | why |
|---|---|---|---|---|
| missing-subject-2 | 39 | 0 | 443 | CS never looks at a tree's top node: 405 of the 443 are top-level clauses, most others right under a top-level CP-QUE |
| bad-finite-ip | 114 | 0 | 297 | the same: 273 are top-level clauses |
| missing-cp | 18 | 2 | 35 | the same: all 35 are top nodes; the 2 are CS errors (its CONJP does not match CONJP-2) |
| missing-spe | 206 | 0 | 26 | ICE.def lists CP-ADV, CP-CAR ... only without an index: CS missed indexed clauses without -SPE in direct speech |
| missing-index-3 | 0 | 0 | 4 | CS's query never worked (it marks a trace's text); these are real traces without an index |
| bad-t-trace | – | – | 9 | CS cannot run the query (sanity.sh calls it, but it never worked); the hits looked at are real |
| bad-passive | 20 | 0 | 2 | gapped clauses: nongap_ip names some indexed IPs and not others, which PaCQL cannot follow |
| bad-passive2 | 108 | 0 | 1 | an empty *pro* subject |
| bad-cp-adv | 17 | 0 | 1 | a tree with (CODE *XXX*) beside its QTP at the top |
| v-idoms-ur (inactive) | 191 | 9 | 3 | lemma patterns over word-lemma text; not looked into |

The decision taken for Joel's checks applies here too: where CorpusSearch
has a blind spot, the extra flags are kept (top-level clauses, indexed
clauses). They are real problems in the finished files, to correct or to
leave, case by case. Query mode lists them:

```bash
annotald2 --query checks/missing-subject-2.pacql finished
```

What was changed to make the others identical, for whoever edits these
checks:
- An exact CorpusSearch label (`QP`, `NP`, `VB`, `CP-QUE`) does not match
  an indexed label (`QP-2`), and a PaCQL label pattern ignores the index.
  So these checks say `!hasindex`.
- `X iDomsMod Y !Z` in CorpusSearch means that X does *not* dominate Z
  through Y.
- A query with `node: IP*` looks only inside an IP: `IP.* doms ...`.
- In PaCQL, a node's name is a number (`[7]`, not `[v]`). A `none:` block
  cannot name a node of the main section again; use `!haslabel` on the
  node instead.
