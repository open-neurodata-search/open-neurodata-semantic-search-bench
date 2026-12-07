## New data

<!-- New questions, a new question set, or answer labels for questions that have none. -->

**Set:** <!-- e.g. sets/openneuro-ephys-2026-12, or a new set: sets/<archive>-<topic>-<yyyy-mm> -->
**Archive:** <!-- OpenNeuro, DANDI, NEMAR, ... -->
**Questions added:** <!-- ids -->

## Every new question

Each question is a folder `sets/<set>/questions/<id>/` with `question.yaml` and `answers.tsv` (see CONTRIBUTING.md).

- [ ] **Real source.** The request is quoted word for word (typos kept), with a URL where anyone can read it. No invented or reworded requests.
- [ ] **No personal data.** No poster names, user handles or e-mail addresses. Quote and URL only.
- [ ] **Search question.** The need written as a search question, in the asker's own words.
- [ ] **Answer rule.** `relevant_if` says what makes a dataset a right answer, and `partially_if` a partial one if there is one. Ambiguous wording is resolved in `notes`, not left open.
- [ ] **Not a duplicate.** Checked against the existing questions by URL and wording.
- [ ] **Frozen before searching.** The questions were written down before any search engine was run on them, and aren't reworded afterwards.
- [ ] **Canary.** Every new file starts with the canary line (CONTRIBUTING.md).

## Answer labels

- [ ] **Catalogue.** `catalogue.txt` lists the datasets considered; `set.yaml` gives the archive, snapshot date and how the catalogue was chosen.
- [ ] **How each label was decided.** `decided_by` in every row, with its meaning listed in `set.yaml` (recorded facts, a person, which model).
- [ ] **Independent of search results.** No label was taken from what a search engine returned.
- [ ] **Unread pairs listed.** Datasets nobody checked for a question are rows with label `unread`, so the scorer leaves them out and doesn't count them as wrong.
- [ ] **Method written down.** How the catalogue was read and labelled, in enough detail to repeat it.

## Conflicts of interest

<!-- Do you build or work on a search engine that will be scored on this? Say which, or "none". -->
