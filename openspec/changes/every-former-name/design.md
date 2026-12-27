## Context

Pipeline: PDF -> positional parse -> `raw.tsv` -> cleanse -> `clean.tsv` -> similarity merge -> `merged.tsv` -> `projects.json` and the viewer payload. The link cache stands beside it, one folder for each `project_id`. That id is a slug of
the latest approval, so it moves, and `data/project_aliases.json` (old name -> new name) lets the program find the older folder. A person or `scripts/build_project_aliases.py` writes the file.

## Goals / Non-Goals

**Goals:** no line of the alias table is ignored without a word.

**Non-Goals:** a chain (old -> newer -> newest); the table holds none. Deleting the older folders.

## Decisions

**D1. The turned table holds a list of names, the last line of the file first.** The last line is the one that won until now, so every project reads the same folder as before. *Not chosen:* the first line first; it would change the folder of a project for no reason.

**D2. A project without a folder of its own reads the first former folder that exists.** The other former folders come in when the project has a folder of its own, by the merge. This is today's rule for one name.

**D3. The merge stays append-only.** Each former folder adds the cases that the current one does not have, in the order of D1, and the current content wins. When nothing is missing, no file is written, because the time of `result.json` means "when the cases were last read".

**D4. The offer step counts each former name for its project.** A match with one of them makes the owner ambiguous or is named in the report, as before. It never makes a folder the target.

## Risks / Trade-offs

- [A wrong line in the table now has an effect that it did not have] -> the lines are written by a person or by a script that refuses unclear pairs, and the ownership rules (`foreign_cases`, the gate) still judge every case that comes in.

## Measured (2026-12-27, offline, on a copy of the live cache)

18 lines, 17 projects, one with two names (萬隆623). A rebuild of today's payload is byte for byte the same, and no cache file changed.

## Migration Plan

Merge. No data step. Rollback: `git revert`.
