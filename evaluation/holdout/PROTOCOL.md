# Hidden test set: protocol for round 2026-12

**Status: draft, open for review.** This protocol is fixed when it is merged
into `main`. The merge commit and its time come before any collection run.
After the merge the file is not edited: a change becomes a new version of
the file, with the reason. A change after collection has started ends the
round.

**Open before merge**

- [ ] Holder agrees (proposed: @yarikoptic) and sends an [`age`](https://age-encryption.org) public key
- [ ] A second person for the label check
- [ ] Model access: an Anthropic API key in a protected GitHub environment, and who pays
- [ ] The prompts, card builder and lookup tools, written as described under [Independent instructions and tools](#independent-instructions-and-tools) and reviewed by the holder
- [ ] Review of the choices marked **(to review)** below. They came from the builder, who works on BIDS-Eye.
- [ ] At least 7 days open for objections, as [MAINTAINERS.md](../../MAINTAINERS.md) asks for changes that touch an engine the builder works on

## Why a hidden set

Both public sets were written by the BIDS-Eye team, and BIDS-Eye was tuned on
both. Their scores show how BIDS-Eye does on questions it has seen, not on
new ones. A fair comparison needs questions that no engine team, the
BIDS-Eye team included, has seen before its engine is scored.

This protocol has to rule out five things:

1. **Tuning on the test.** An engine's authors see the questions or the
   per-question results and adjust the engine to them.
2. **Labels that favour one engine.** Answers decided by looking at what one
   engine returned, or through one engine's view of the data.
3. **Instructions that favour one engine.** Prompts or tools that carry one
   team's idea of what a search request is, its categories or its vocabulary.
4. **Labels that miss what is deep in the metadata.** If the judges see less
   than an engine can, the engine that finds more is marked wrong.
5. **Leaks.** Questions or answers reach the web, and from there search
   engines or language models.

It follows how shared test collections are usually built: questions fixed
before systems run (TREC, bioCADDIE 2016), answers judged from the whole
collection and from what all systems return (Zobel 1998; Buckley et al.
2007; Voorhees et al. 2022), human checks of automatic labels (Soboroff
2024; Clarke and Dietz 2024), limited access to hidden scores (Blum and Hardt
2015; Dwork et al. 2015), and new rounds over time (TREC-COVID; LiveBench).
References are at the end.

## Roles

| Role | Who | Sees questions and labels? |
|---|---|---|
| **Builder**: writes this protocol and the workflow code | @paul188 (works on BIDS-Eye) | **No**, not during the round |
| **Holder**: holds the decryption key, reviews prompts and tools, checks labels, runs scoring | proposed: @yarikoptic | Yes |
| **Checker**: second person for the label check | to be named | a sample |
| **Engine teams** | anyone, BIDS-Eye included | no, only total scores |

The builder works on an engine that will be scored, so the builder never
reads the questions or labels. Collection and labelling run on GitHub, and
their outputs are encrypted for the holder before they are saved anywhere.

## Order of events

Each step leaves a public record with a time that nobody in this project can
change afterwards.

| # | Step | Public record |
|---|---|---|
| 1 | Engine versions to be scored first are frozen | BIDS-Eye: tag `bench-freeze-2026-12-08` (commit `9020962b`), timestamped by `attest-freeze.yml` |
| 2 | Engines declare their coverage (see [Tracks](#tracks)) | `data/hidden/2026-12/coverage.yaml` |
| 3 | Prompts, card builder and lookup tools are written and reviewed | the files, the writing session's transcript |
| 4 | This protocol, with step 3's files, is merged | merge commit on `main` |
| 5 | The random seed is fixed: the hash of the merge commit in step 4 | follows from step 4 |
| 6 | Catalogue snapshot is taken, every dataset pinned to a version | `data/hidden/2026-12/catalogue.txt` and its attestation |
| 7 | Questions are collected | run log, proxy summary, attestation of the encrypted output |
| 8 | Labels are made | run log, attestation of the encrypted output |
| 9 | Holder and checker review; broken questions are dropped | counts only |
| 10 | Engines submit their runs, by a fixed deadline | run file hashes |
| 11 | Second look: datasets the engines found that nobody judged are judged | counts only |
| 12 | Digest of the final set is published | `data/hidden/2026-12/digest.txt` |
| 13 | Scores are published | totals per engine and track, with receipts |
| 14 | Round ends; set is decrypted and published | the set, checked against step 12 |

An engine is scored in this round only in a version frozen before step 7.
Engines that submit after step 12 are scored too, but the datasets they found
that nobody judged are reported as a separate count (see [Second look](#second-look)).

## Independent instructions and tools

The instructions for the agents, and the tools that show them the datasets,
decide what counts as a search request and what the judges can see. If they
are written by someone who builds an engine, that engine's view can enter the
set even when the agents are isolated. So three things are written
independently:

- **the prompts** for collecting questions and judging datasets,
- **the card builder**, which turns a dataset's public files into the card the
  first reader and the judges see (see [The catalogue](#the-catalogue)),
- **the lookup tools** the judges use to open a dataset's files.

How:

1. **Written from published sources only.** A fresh session with no network
   access and no access to any engine's code, data or question sets writes
   them. Its only inputs are:
   - the TREC relevance assessment guidelines and the bioCADDIE 2016 judging
     criteria (Hersh et al. 2017),
   - the BIDS specification,
   - a description of OpenNeuro's public API and file layout,
   - the task statement below,
   - the file format of this repository (`question.yaml`, `answers.tsv`).

   The inputs are downloaded beforehand and recorded with their hashes.
2. **Task statement,** the only text from us:
   > Write instructions for two tasks. (a) Read a research paper that reused
   > an open neuroscience dataset and write down, in the searcher's words,
   > what data the authors needed and why the dataset fit. (b) Decide for a
   > dataset whether it meets such a need: relevant, partially relevant, not
   > relevant or unsure, with a reason. Also write (c) a script that builds a
   > text summary of a dataset from its public files, and (d) two tools that
   > list a dataset's files and read one of them. Follow the guidelines and
   > the BIDS specification you are given. Write the output in the file
   > format you are given.
3. **Short and generic.** The task, the label definitions and the output
   format. No category lists, no examples from existing sets, nothing about
   how any search engine works.
4. **No engine code.** Neither BIDS-SQL (the database behind BIDS-Eye) nor
   any other engine's code, index or derived data is used anywhere in the
   pipeline, not even for convenience. Where parsing is needed, the official
   BIDS library `pybids` is allowed.
5. **Reviewed by the holder** before merge, and open to objections from any
   engine team. The builder does not approve them alone.
6. **Published with this protocol** in step 4, together with the writing
   session's transcript.
7. **Sensitivity check.** A second judging prompt, written by a separate
   fresh session from the same inputs, labels a sample of 200 pairs. The
   agreement between the two prompts is published. Low agreement means the
   wording steers the labels, and the round says so.

The judging instructions and dataset cards of the public
`openneuro-ephys-2026-12` set came from the BIDS-Eye team's pipeline and are
**not** reused.

## Where the questions come from

**Papers that reused an OpenNeuro dataset.** A paper that reused a dataset
records a search that ended well: the authors needed some kind of data and
chose this one. Its methods describe the need in the searcher's words, and
the dataset it used is a known right answer.

- **Search:** the Europe PMC REST API, for open-access papers whose full text
  names OpenNeuro, OpenfMRI or an OpenNeuro accession number (`ds00xxxx`).
- **Excluded:**
  - every paper the BIDS-Eye team may have read: those matching its
    2026-11 harvest query (`("openneuro" OR "openfmri") AND OPEN_ACCESS:y`)
    with a first publication date up to 2026-11-14, worked out by the
    workflow;
  - every paper named in BIDS-Eye's benchmarks (`excluded_papers.txt`);
  - papers whose authors made the dataset they name (a dataset description
    is not a reuse).
- **Draw:** the remaining papers are shuffled with the seed from step 5 and
  read in that order. Nobody picks papers by hand.
- **Kept:** a paper gives at most one question. A question is kept when the
  paper says why the dataset was chosen and the dataset is in the catalogue
  snapshot. **(to review)** At most one question per known dataset; at most
  10 questions per modality; at least 15 EEG, MEG or iEEG questions, so the
  electrophysiology track has enough.
- **Target:** 50 questions. Collection stops at 50 or when the papers run out.

## Questions

Engines are semantic search engines, so every engine gets each question as
**one natural-language sentence**, the way a researcher would describe what
they need:

> I need resting-state EEG from adults with depression and from healthy controls.

Alongside it, for other uses:

| Field | Used by |
|---|---|
| `sentence` | all engines |
| `short` **(to review)** | an optional second test: the same need as a few words, as typed into a search box |
| `relevant_if`, `partially_if` | the judges only |
| `type` | reporting scores per type |

Types **(to review)**:

- `known_study`: the data of one particular study
- `topic`: data on a subject
- `participants`: who was recorded (diagnosis, age, sex, group sizes)
- `recording`: how it was recorded (modality, task, channels, sampling rate, events)
- `combined`: two or more of the above

The collecting agent writes all fields from the paper, before any label
exists. The quote it bases them on is checked word for word against the
fetched full text by code, not by the agent.

## The catalogue

The catalogue is every public OpenNeuro dataset on the snapshot date. Each
dataset is pinned to its latest version (OpenNeuro snapshot tag) on that
date, so judges and engines refer to the same files. The list of dataset ids
and versions is public.

**Cards.** The card builder (written independently, see above) makes one
card per dataset from its public files, mechanically, with no language model
and no hand-picked fields:

- `dataset_description.json` and the README
- OpenNeuro's own summary of the dataset (modalities, tasks, subjects,
  sessions), as the archive publishes it
- every sidecar JSON field with its distinct values
- every `participants.tsv` column with its range or categories
- trial types from `events.tsv`; `channels.tsv` summaries
- the file tree, as counts per datatype and suffix

Large datasets are cut by fixed rules (for example at most N distinct values
per field), never by judgement. The rules are part of the card builder and
reviewed with it.

Datasets published after the snapshot count neither for nor against an
engine.

## Tracks

Engines cover different archives. One question pool is scored in tracks:

| Track | Questions in it |
|---|---|
| `openneuro` | all |
| `ephys` | questions about EEG, MEG or iEEG |

Before any question is collected (step 2), each engine team writes into
`coverage.yaml` which archives and datasets its index holds (for example
"OpenNeuro EEG, MEG and iEEG only") and which tracks it enters.

An engine is scored on the questions of the tracks it entered. Right answers
outside its declared index count neither way. **Coverage is reported
separately**: how many of the right answers are in its index at all.

Later rounds can add a DANDI track and a cross-archive track, with their own
catalogues and papers.

## Baselines

Reference points, not competitors. They show what a semantic engine adds.

- **Keyword search:** BM25 from [Pyserini](https://github.com/castorini/pyserini)
  with its default settings, over the same cards the judges see, with the
  question sentence unchanged as the query.
- **Embedding search:** an off-the-shelf embedding model with no tuning,
  named by exact version, over the same cards.
- **OpenNeuro's own search,** as researchers use it today.

All baseline code, settings and run files are public. Nothing is tuned. No
engine team's own baseline code is used.

## How the labels are made

Run on GitHub, using the reviewed prompts and tools. Network access only to
the model API and to OpenNeuro (for the lookup tools).

1. **First reader:** reads every catalogue card against every question and
   flags datasets that might answer it. No search engine or index picks the
   candidates.
2. **Keyword net:** words from the collecting agent's `short` field add every
   card that contains them, to catch the first reader's misses.
3. **Two judges, blind:** two different models label each flagged pair. Each
   judge sees the card and can open any file of that dataset with the lookup
   tools (`list_files`, `read_file`), reading it as OpenNeuro serves it.
   Neither sees the other's label.
4. **Deciding pass:** a third call settles pairs where the judges disagree or
   both said unsure. It sees both labels as A and B, in an order fixed by a
   hash, and can use the lookup tools too.
5. **Known-item check:** the paper's own dataset must come out relevant or
   partially relevant. If not, the question goes to the holder.

Labels, with a reason each:

| Label | Meaning | In scoring |
|---|---|---|
| `relevant` | meets the need: the authors could have done their work with it | full hit (gain 2 in nDCG) |
| `partially_relevant` | the main data is there, one secondary part is missing | half hit (gain 1) |
| `not_relevant` | doesn't meet the need | no hit |
| `unsure` | the files don't say enough to decide | left out, counts neither way |

No step sees any search engine's results, except the second look below,
which sees only which datasets to judge. Pairs nobody flagged count as not
relevant.

**Human check (step 9).** The holder reads every question with its fields
and rules, and drops a question whose rule can't be decided from a dataset's
files. The holder and the checker each label the same 100 pairs, drawn across
labels and questions, without seeing the model labels. Published: agreement
between the two people, agreement of each with the final labels (Cohen's
kappa), and the number of questions dropped, without saying which.

## Second look

The judges can miss a dataset whose fit only shows in a file the first
reader had no reason to open. An engine that finds it would then be marked
wrong. So, as in TREC, what the engines return is judged too:

1. Every engine entered in the round submits its run by the deadline
   (step 10).
2. Every dataset in an engine's top 20 for a question that has no label yet
   goes to the judges (steps 3 and 4 of the labelling), with the lookup tools.
3. The judges are not told which engine returned it, or that an engine did.
4. The second look only **adds** labels for unlabelled pairs. It never
   changes a label that exists, so no engine can argue its misses away.
5. Published: how many pairs each engine sent to the second look and how many
   of them came out relevant or partially relevant.

Engines scored after the digest (step 12) can't change the set. Their
unlabelled top-20 datasets are reported as a separate count per engine and
are judged in the next round.

## Isolation of the agents

The agents that write the instructions, collect and label run in a container
on a GitHub-hosted runner. Nothing from the builder's computer is in it.

- **Clean image.** The container holds this protocol, the reviewed files, the
  workflow scripts and the Claude Code binary. Its image digest is in the run
  log.
- **One way out.** The container is on an internal Docker network whose only
  exit is a logging proxy. The proxy lets through the domains in
  `allowlist.txt` for the job, refuses everything else, and logs every
  request.
- **Allowlist per job:**

  | Job | Allowed |
  |---|---|
  | writing instructions and tools | the model API only |
  | catalogue and cards | `openneuro.org` and its public S3 bucket |
  | collecting | `www.ebi.ac.uk`, `europepmc.org` (papers), the model API |
  | labelling and second look | `openneuro.org` and its S3 bucket (lookup tools), the model API |

  Refused, among everything else: `github.com` and its content hosts,
  `bidseye.xyz`, and every other engine's site.
- **Self-test, every run.** Before any work, the agent is asked to fetch
  `https://bidseye.xyz` and `https://github.com/paul188/BIDS-Eye`. The run
  stops unless the proxy log shows both refused.
- **Claude Code settings,** as a second layer: `claude --bare` (no CLAUDE.md,
  memory, skills, hooks or MCP servers), WebSearch off (its results come from
  outside the proxy), WebFetch allowed only for the job's domains,
  `--permission-mode dontAsk`, no access outside the working folder.
- **Record.** Each agent run writes its full transcript
  (`--output-format stream-json --verbose`). Its first event lists the model
  and tools loaded.
- **Prompts** don't mention BIDS-Eye or any other engine.
- **Models** are named by exact id in the workflow and in the run log.

The model provider (Anthropic) receives the papers, questions and cards
through its API. By default it doesn't train on API data.

## What is public and what is secret

| Public, in this repository | Encrypted for the holder |
|---|---|
| this protocol, the prompts, card builder, lookup tools, workflows | questions in all fields, rules, quotes, PMCIDs |
| `allowlist.txt`, `excluded_papers.txt`, `coverage.yaml` | labels and judge reasons |
| catalogue ids and versions, run logs, image digests | full transcripts and full proxy logs |
| proxy summary: requests per domain, refused requests | run files, until the round ends |
| attestations, run file hashes, the digest, totals per engine and track | |

Outputs are encrypted with `age` to the holder's public key inside the run,
before they are written to disk, and committed under `data/hidden/2026-12/`. Each
encrypted file gets a GitHub artifact attestation (Sigstore), which records
its hash, the workflow commit and the time in a public log.

The workflows that use the model key run only from `main`, in the GitHub
environment `holdout`, and each run needs approval by the holder. No other
workflow or branch can read the key.

**Risk:** the encrypted files stay public. If the holder's key leaks, the set
leaks. The key is used only for this round.

## Proving it is the same set

1. **At creation**, the encrypted set gets an attestation: its hash and time
   are in a public log.
2. **Before the first score**, `score.py digest` publishes the hash of the
   decrypted set (step 12). There is one digest per round.
3. **Every score** comes with a receipt that names the hash of the set and of
   the run file. Run file hashes are published when runs are submitted.
4. **At the end of the round** the holder publishes the decrypted set and the
   run files. Anyone can check that the set matches the digest, that the
   encrypted file decrypts to it, and that every published score comes out
   again (`score.py verify`).

So nobody, the holder included, can swap the set, change a label after seeing
scores, or score engines on different versions without it showing.

## Scoring

- An engine team sends a run file to the holder, or a way for the holder to
  run the engine: a container, or a frozen version and the command to run it.
- The holder scores it and publishes the totals per track (recall@100, P@10,
  nDCG@10, average precision), rounded to two decimals, with the receipt.
  Recall is given twice: relevant only, and relevant plus partially relevant.
- No per-question results, ever, during the round.
- At most one scored version per engine per 30 days. Every scored version is
  listed, so the number of attempts is public.

## End of the round

After 6 months **(to review)**, or earlier if the set leaks, the holder
publishes the decrypted set under `data/sets/` as a public test set. Its
digest must match step 12. A new round starts with new papers.

## Known limits

- **Same model family.** The agents and judges are Claude models, and
  BIDS-Eye was developed with Claude. The human check and the sensitivity
  check measure how much the labels depend on the models and the wording.
- **The builder wrote this protocol and the workflow code,** and works on
  BIDS-Eye. Both are public and open for review before the round. The
  prompts, card builder and lookup tools are written independently. Choices
  in this file can still carry the builder's view; they are marked
  **(to review)**.
- **Only open-access papers in Europe PMC,** only OpenNeuro, only needs that
  led to a dataset. Needs nobody could meet are not in the set.
- **Judges can still miss things.** The second look catches what engines in
  the round find; what no engine and no judge finds stays unlabelled and
  counts as not relevant.

## References

- Hersh WR et al. A publicly available benchmark for biomedical dataset
  retrieval: the reference standard for the 2016 bioCADDIE dataset retrieval
  challenge. *Database*. 2017. https://pmc.ncbi.nlm.nih.gov/articles/PMC5737202
- Kato MP et al. Overview of the NTCIR-15 Data Search task. 2020.
  https://research.nii.ac.jp/ntcir/workshop/OnlineProceedings15/pdf/ntcir/01-NTCIR15-OV-DATA-KatoM.pdf
- Buckley C, Dimmick D, Soboroff I, Voorhees E. Bias and the limits of pooling
  for large collections. *Inf Retrieval*. 2007.
  https://www.nist.gov/publications/bias-and-limits-pooling-large-collections
- Voorhees EM, Soboroff I, Lin J. Can old TREC collections reliably evaluate
  modern neural retrieval models? 2022. https://arxiv.org/abs/2201.11086
- Voorhees E et al. TREC-COVID: constructing a pandemic information retrieval
  test collection. 2020. https://arxiv.org/abs/2005.04474
- Soboroff I. Don't use LLMs to make relevance judgments. 2024.
  https://arxiv.org/abs/2409.15133
- Clarke CLA, Dietz L. LLM-based relevance assessment still can't replace
  human relevance assessment. 2024. https://arxiv.org/abs/2412.17156
- Blum A, Hardt M. The Ladder: a reliable leaderboard for machine learning
  competitions. ICML 2015. https://proceedings.mlr.press/v37/blum15.html
- Dwork C et al. The reusable holdout: preserving validity in adaptive data
  analysis. *Science*. 2015. https://arxiv.org/abs/1506.02629
- White C et al. LiveBench: a challenging, contamination-limited LLM
  benchmark. 2024. https://arxiv.org/abs/2406.19314
