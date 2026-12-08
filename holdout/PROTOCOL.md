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
- [ ] The prompts, written as described under [Prompts](#prompts) and reviewed by the holder
- [ ] Review of the choices marked **(to review)** below. They came from the builder, who works on BIDS-Eye.
- [ ] At least 7 days open for objections, as [MAINTAINERS.md](../MAINTAINERS.md) asks for changes that touch an engine the builder works on

## Why a hidden set

Both public sets were written by the BIDS-Eye team, and BIDS-Eye was tuned on
both. Their scores show how BIDS-Eye does on questions it has seen, not on
new ones. A fair comparison needs questions that no engine team, the
BIDS-Eye team included, has seen before its engine is scored.

This protocol has to rule out four things:

1. **Tuning on the test.** An engine's authors see the questions or the
   per-question results and adjust the engine to them.
2. **Labels that favour one engine.** Answers decided by looking at what an
   engine returned, or rules written with one engine in mind.
3. **Instructions that favour one engine.** Prompts that carry one team's idea
   of what a search request is, its categories or its vocabulary.
4. **Leaks.** Questions or answers reach the web, and from there search
   engines or language models.

It follows how shared test collections are usually built: questions fixed
before systems run (TREC, bioCADDIE 2016), answers judged from the whole
collection rather than from what systems return (Zobel 1998; Buckley et al.
2007), human checks of automatic labels (Soboroff 2024; Clarke and Dietz
2024), limited access to hidden scores (Blum and Hardt 2015; Dwork et al.
2015), and new rounds over time (TREC-COVID; LiveBench). References are at
the end.

## Roles

| Role | Who | Sees questions and labels? |
|---|---|---|
| **Builder**: writes this protocol and the workflow code | @paul188 (works on BIDS-Eye) | **No**, not during the round |
| **Holder**: holds the decryption key, reviews prompts, checks labels, runs scoring | proposed: @yarikoptic | Yes |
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
| 2 | Engines declare their coverage (see [Tracks](#tracks)) | `rounds/2026-12/coverage.yaml` |
| 3 | Prompts are written and reviewed (see [Prompts](#prompts)) | the prompts, the prompt writer's transcript |
| 4 | This protocol, with the prompts, is merged | merge commit on `main` |
| 5 | The random seed is fixed: the hash of the merge commit in step 4 | follows from step 4 |
| 6 | Catalogue snapshot is taken | `rounds/2026-12/catalogue.txt` and its attestation |
| 7 | Questions are collected | run log, proxy summary, attestation of the encrypted output |
| 8 | Labels are made | run log, attestation of the encrypted output |
| 9 | Holder and checker review; broken questions are dropped | counts only |
| 10 | Digest of the final set is published | `rounds/2026-12/digest.txt` |
| 11 | Engines are scored | totals per engine and track, with receipts |
| 12 | Round ends; set is decrypted and published | the set, checked against step 10 |

An engine is scored in this round only in a version frozen before step 7.

## Prompts

The instructions for the collecting and judging agents decide what counts as
a search request and what counts as a right answer. If they are written by
someone who builds an engine, that engine's view can enter the set even when
the agents are isolated. So:

1. **Written from published guidelines only.** The prompts are drafted by an
   agent in a fresh session with no network access and no access to any
   engine's code, data or existing question sets. Its only inputs are:
   - the TREC relevance assessment guidelines and the bioCADDIE 2016 judging
     criteria (Hersh et al. 2017), downloaded beforehand and recorded with
     their hashes;
   - the task statement below;
   - the file format of this repository (`question.yaml`, `answers.tsv`).
2. **Task statement,** the only text from us:
   > Write instructions for two tasks. (a) Read a research paper that reused
   > an open neuroscience dataset and write down, in the searcher's words,
   > what data the authors needed and why the dataset fit. (b) Decide for a
   > dataset description whether it meets such a need: relevant, partially
   > relevant, not relevant or unsure, with a reason. Follow the guidelines
   > you are given. Write the output in the file format you are given.
3. **Short and generic.** The task, the label definitions and the output
   format. No category lists, no examples from existing sets, nothing about
   how any search engine works.
4. **Reviewed by the holder** before merge, and open to objections from any
   engine team. The builder does not approve them alone.
5. **Published with this protocol** in step 4, together with the prompt
   writer's transcript.
6. **Sensitivity check.** A second judging prompt, written by a separate
   fresh session from the same inputs, labels a sample of 200 pairs. The
   agreement between the two prompts is published. Low agreement means the
   wording steers the labels, and the round says so.

The judging instructions of the public `openneuro-ephys-2026-12` set were
written by the BIDS-Eye team and are **not** reused.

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

## Question forms and types

Like a TREC topic, each question comes in several forms, and each engine
uses the form it can take:

| Form | Example |
|---|---|
| `keywords` | resting state EEG depression adults |
| `sentence` | I need resting-state EEG from adults with depression and from healthy controls. |
| `structured`, where the need fits it | `modality: EEG; task: rest; diagnosis: depression; age_min: 18; controls: yes` |
| `rule` (for judges, not for engines) | `relevant_if` and `partially_if` |

Each question also gets a **type**, so scores can be reported per type
**(to review)**:

- `known_study`: the data of one particular study
- `topic`: data on a subject
- `participants`: who was recorded (diagnosis, age, sex, group sizes)
- `recording`: how it was recorded (modality, task, channels, sampling rate, events)
- `combined`: two or more of the above

The collecting agent writes all forms from the paper, before any label
exists. The quote it bases them on is checked word for word against the
fetched full text by code, not by the agent.

## The catalogue

The catalogue is every public OpenNeuro dataset on the snapshot date, read by
the workflow from OpenNeuro's public API: name, description, README, BIDS
datatypes, file names, participants.tsv columns. The workflow builds one card
per dataset from that, with no code from any search engine.

The list of dataset ids is public; the cards can be rebuilt from it. Datasets
published after the snapshot count neither for nor against an engine.

## Tracks

Engines cover different archives and take different kinds of input. One
question pool is scored in tracks:

| Track | Questions in it |
|---|---|
| `openneuro` | all |
| `ephys` | questions about EEG, MEG or iEEG |
| `participants` | questions with a `structured` form about participants |

Before any question is collected (step 2), each engine team writes into
`coverage.yaml`:

- which archives and which datasets its index holds (for example "OpenNeuro
  EEG, MEG and iEEG only")
- which question form it takes (`keywords`, `sentence` or `structured`)
- which tracks it enters

An engine is scored on the questions of the tracks it entered. Right answers
outside its declared index count neither way. **Coverage is reported
separately**: how many of the right answers are in its index at all.

Later rounds can add a DANDI track and a cross-archive track, with their own
catalogues and papers.

## How the labels are made

Run on GitHub, with no network access except the model API, using the
reviewed prompts:

1. **First reader:** reads every catalogue card against every question and
   flags datasets that might answer it.
2. **Keyword net:** the collecting agent's keyword form adds every card that
   matches it, to catch the first reader's misses.
3. **Two judges, blind:** two different models label each flagged pair with a
   reason. Neither sees the other's label.
4. **Deciding pass:** a third call settles pairs where the judges disagree or
   both said unsure. It sees both labels as A and B, in an order fixed by a
   hash.
5. **Known-item check:** the paper's own dataset must come out relevant or
   partially relevant. If not, the question goes to the holder.

No step sees any search engine's results. Pairs nobody flagged count as not
relevant.

**Human check (step 9).** The holder reads every question with its forms and
rules, and drops a question whose rule can't be decided from a dataset's
metadata. The holder and the checker each label the same 100 pairs, drawn
across labels and questions, without seeing the model labels. Published:
agreement between the two people, agreement of each with the final labels
(Cohen's kappa), and the number of questions dropped, without saying which.

## Isolation of the agents

The agents that write prompts, collect and label run in a container on a
GitHub-hosted runner. Nothing from the builder's computer is in it.

- **Clean image.** The container holds this protocol, the prompts, the
  workflow scripts and the Claude Code binary. Its image digest is in the run
  log.
- **One way out.** The container is on an internal Docker network whose only
  exit is a logging proxy. The proxy lets through the domains in
  `allowlist.txt`, refuses everything else, and logs every request.
- **Allowlist per job:**

  | Job | Allowed |
  |---|---|
  | prompt writing | the model API only |
  | collecting | `www.ebi.ac.uk`, `europepmc.org` (papers), the model API |
  | catalogue | `openneuro.org` and its public S3 bucket |
  | labelling | the model API only |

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
| this protocol, the prompts, the workflows | questions in all forms, rules, quotes, PMCIDs |
| `allowlist.txt`, `excluded_papers.txt`, `coverage.yaml` | labels and judge reasons |
| catalogue ids, run logs, image digests | full transcripts and full proxy logs |
| proxy summary: requests per domain, refused requests | |
| attestations, the digest, totals per engine and track | |

Outputs are encrypted with `age` to the holder's public key inside the run,
before they are written to disk, and committed under `rounds/2026-12/`. Each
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
2. **Before the first score**, `tools/score.py digest` publishes the hash of
   the decrypted set (step 10). There is one digest per round.
3. **Every score** comes with a receipt that names the hash of the set and of
   the run file (`score.py score`). Run file hashes are published with the
   score; the run files themselves are kept by the holder.
4. **At the end of the round** the holder publishes the decrypted set and the
   run files. Anyone can check that the set matches the digest, that the
   encrypted file from step 1 decrypts to it, and that every published score
   comes out again (`score.py verify`).

So nobody, the holder included, can swap the set, change a label after seeing
scores, or score engines on different versions without it showing.

## Scoring

- An engine team sends a run file to the holder, or a way for the holder to
  run the engine: a container, or a frozen version and the command to run it.
- The holder scores it and publishes the totals per track (recall@100, P@10,
  nDCG@10, average precision), rounded to two decimals, with the receipt.
- No per-question results, ever, during the round.
- At most one scored version per engine per 30 days. Every scored version is
  listed, so the number of attempts is public.

## End of the round

After 6 months **(to review)**, or earlier if the set leaks, the holder
publishes the decrypted set under `sets/` as a public test set. Its digest
must match step 10. A new round starts with new papers.

## Known limits

- **Same model family.** The agents and judges are Claude models, and
  BIDS-Eye was developed with Claude. The human check and the sensitivity
  check measure how much the labels depend on the models and the wording.
- **The builder wrote this protocol and the code,** and works on BIDS-Eye.
  Both are public and open for review before the round, and the prompts come
  from published guidelines, but choices in this file can still carry the
  builder's view. They are marked **(to review)**.
- **Only open-access papers in Europe PMC,** only OpenNeuro, only needs that
  led to a dataset. Needs nobody could meet are not in the set.
- **The known dataset is one right answer, not all of them.** That is why
  every catalogue dataset is judged.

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
