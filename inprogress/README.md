# inprogress/

Texts being annotated with Annotald 2: parser output to correct, or texts
partly done. When a text is done, it moves to `finished/` (`git mv`, so its
history goes with it). This folder takes over from `parsing/` and
`parsing/currentparse/` for new work (27 November 2026).

Annotald 2 reads `annotald.toml` at the top of the repository for any
`.psd` file here. So the sanity checks in `checks/` run live while you
annotate, and the Lemmas checkbox is there. Nothing needs setting up per
file. Name files `.psd`: query mode and `treebankstudio check` look for
`*.psd`.

```bash
annotald2 inprogress/somefile.psd
treebankstudio check --checks checks -m checks/format.toml inprogress/*.psd
annotald2 --query checks/missing-subject-2.pacql inprogress
```

Tree IDs: a file whose IDs follow the reid scheme (`NAME,PAGE.N`) is
renumbered on every save, so splits and merges keep the IDs right; a file
with other IDs, or none, keeps them as they are.
