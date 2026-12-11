# Paper-reuse bench: protocol for round 2026-12

**Status: draft, open for review.** This protocol is fixed when it is merged
into `main`. The merge commit and its time come before any agent run. After
the merge the file is not edited: a change becomes a new version of the
file, with the reason. A change after collection has started ends the round.

**Open before merge**

- [ ] Model access: an Anthropic API key in the GitHub environment `bench`, and who pays
- [ ] The task statement for the instruction-writing agent (below), reviewed
- [ ] Review of the choices marked **(to review)** below. They came from the builder, who works on BIDS-Eye.
- [ ] At least 7 days open for objections, as [MAINTAINERS.md](../../MAINTAINERS.md) asks for changes that touch an engine the builder works on

## One bench among several

This repository will hold several benches. Each takes its questions from a
different source, because each source shows a different kind of search:

| Bench | Source of the questions | Status |
|---|---|---|
| **paper reuse** (this file) | papers that reused an OpenNeuro dataset | round 2026-12 |
| forum requests | public posts asking for data, for example on NeuroStars | idea |
| search logs | anonymised queries shared by engine teams | idea |
| known item | a description of one dataset; the engine must find it | idea |

Each bench has its own protocol, its own folder under `data/sets/` and its
own scores. There is no combined score across benches.

## Why this bench

Both public sets were written by the BIDS-Eye team, and BIDS-Eye was tuned on
both. Their scores show how BIDS-Eye does on questions it has seen. This
bench makes new questions after BIDS-Eye was frozen, so that the frozen
version meets them for the first time.

There is no neutral party running this round. The builder (@paul188, works
on BIDS-Eye) runs it. So the protocol is built so that each step can be
checked by anyone afterwards, from public records, without trusting the
builder. It has to rule out five things:

1. **Tuning on the test.** An engine is changed after its authors have seen
   the questions.
2. **Labels that favour one engine.** Answers decided by looking at what one
   engine returned, or through one engine's view of the data.
3. **Instructions that favour one engine.** Prompts or tools that carry one
   team's idea of what a search request is, its categories or its words.
4. **Labels that miss what is deep in the metadata.** If the judges see less
   than an engine can, the engine that finds more is marked wrong.
5. **A set changed after the fact.** Questions or labels edited after scores
   are known.

It follows how shared test collections are usually built: questions fixed
before systems run (TREC, bioCADDIE 2016), answers judged from the whole
collection and from what all systems return (Zobel 1998; Buckley et al.
2007; Voorhees et al. 2022), human checks of automatic labels (Soboroff
2024; Clarke and Dietz 2024), and new rounds over time (TREC-COVID;
LiveBench). References are at the end.

## The main idea: freeze first, reveal once

1. Every engine to be scored is **frozen before the questions exist**, with a
   timestamp nobody in this project can change.
2. Agents on GitHub write the instructions, collect the questions and label
   them. Every run is public: its workflow file, inputs, model, transcript
   and a signed record of its output.
3. A **hash of the finished set** is published before any engine runs on it.
4. The frozen engines run. The full set, all run files and all scores are
   then published together, and anyone can check them against the hash.

Nobody needs to keep a secret for long. The questions stay encrypted only
for the few days between collection and the engine runs, so that they don't
reach the web, other teams or language-model crawlers early.

## Roles

| Role | Who |
|---|---|
| **Builder**: writes this protocol and the workflows, starts the runs, does the human check | @paul188 (works on BIDS-Eye) |
| **Reviewers**: comment on this protocol before merge, check the records after the reveal | anyone; engine teams especially welcome |
| **Engine teams**: freeze a version, declare coverage, send a run | anyone, BIDS-Eye included |

The builder can decrypt the set during the round. This is harmless for the
score of a version frozen before the set existed. It is why no version of
BIDS-Eye made after step 1 is scored in this round.

## Order of events

Each step leaves a public record with a time that nobody in this project can
change afterwards: a merge commit on `main`, a GitHub Actions run, or an
artifact attestation (Sigstore, in a public log).

| # | Step | Public record |
|---|---|---|
| 1 | Engines to be scored are frozen | BIDS-Eye: tag `bench-freeze-2026-12-08` (commit `9020962b`), attested by `attest-freeze.yml`. Other engines: a version id, attested the same way |
| 2 | Engines declare their coverage (see [Tracks](#tracks)) and the papers they were tuned on | `coverage.yaml`, `seen_papers.txt` |
| 3 | This protocol and the task statement are merged | merge commit on `main` |
| 4 | The instruction-writing agent runs twice (A and B) | run logs, transcripts, attested outputs |
| 5 | A's output is merged unchanged | merge commit; its hash is the **random seed** |
| 6 | Catalogue snapshot: every dataset pinned to a version | `catalogue.txt`, attested |
| 7 | Every paper is blanked and checked; questions are written and their conditions checked for the whole pool; the seed orders the pool | run log, proxy summary, attested encrypted output, including the blanked texts and the check's lists |
| 8 | Labels are made for the sample, down the order | run log, attested encrypted output |
| 9 | Human check; broken questions dropped; blanking recall check | counts only, until step 13 |
| 9b | Categories are made from the questions (see [Categories](#categories)) | category run log, attested |
| 10 | **Digest 1**: hash of the set | `digest-1.txt` |
| 11 | Engines and baselines run | run file hashes |
| 12 | Second look: unlabelled engine finds are judged; **digest 2** | `digest-2.txt`, counts |
| 13 | Reveal: set, run files, scores | everything, checked against both digests |

An engine is scored in this round only in a version frozen before step 7.
Engines that send a run after step 13 are scored too, marked "run after the
set was public".

## Independent instructions and tools

The instructions for the agents decide what counts as a search request and
how a dataset is judged. If the builder wrote them, BIDS-Eye's view could
enter the set. So an agent writes them, on GitHub, from published sources
only.

**What it writes:**

- the prompt for collecting questions from papers,
- the prompt for judging a dataset against a question,
- the prompt for the first reader, which flags possible matches,
- the prompt for the blanking check (see [Blanking](#blanking)),
- the prompt for the condition check (see [Questions](#questions)).

What the agents *see* of the datasets (cards, the metadata table, the raw
files and the lookup tools) is not written by an agent. It is fixed code that
copies what is in the files without interpreting it, specified in
[METADATA_TABLE.md](METADATA_TABLE.md) and reviewed with this protocol. See
[The catalogue](#the-catalogue).

**Its inputs,** downloaded by a separate job and recorded with their hashes:

- the TREC relevance assessment guidelines and the bioCADDIE 2016 judging
  criteria (Hersh et al. 2017),
- the BIDS specification,
- OpenNeuro's public API description and file layout,
- this repository's file format (`question.yaml`, `answers.tsv`),
- [METADATA_TABLE.md](METADATA_TABLE.md), which describes the cards, the
  table and the lookup tools,
- the task statement below.

**Task statement,** the only text from the builder, fixed in step 3:

> Write instructions for five tasks. (a) Read a research paper that reused
> an open neuroscience dataset and write down, in the searcher's words, what
> data the authors needed. In the paper, the names and identifiers of each
> dataset it names are replaced by its own placeholder, [DATASET-1],
> [DATASET-2] and so on, the names of their authors by [AUTHORS] and the
> institutions that recorded them by [INSTITUTION]. For each need, say which
> placeholders stand for data the authors actually analysed for it, and
> quote two passages: one that names the placeholder and one that shows
> the analysis (one passage may do both). A dataset the paper only mentions,
> cites or compares with does not count, nor one the authors made
> themselves. Write the need as the authors
> would have put it before they found the dataset, as a short search
> sentence and a list of conditions a dataset must meet. Each condition
> passes one of two tests, shown by a quote: stated (the paper gives it as
> a reason or criterion for choosing the data, not as a description of
> the data it got) or necessary (name the analysis step the paper reports
> that could not have been run without it). A condition that passes
> neither stays out, however plausible. Name the kind of thing a step
> needs, not the instance the dataset had (a severity score, not one
> named scale), unless the step needs that instance. Traits of the sample
> (age group, health, sex, medication), recording settings and file
> states go in only under a test. A number, range or threshold goes in
> only if the paper says the data was chosen to meet it; cut-offs and
> power calculations for data already chosen stay out, as does a
> number when that is unclear; where the paper only says
> "large" or "many", the condition says so too. Each condition must make
> sense without the paper: nothing relative to the authors' other data
> ("from a different lab"). Being openly available is not a condition.
> Mark each condition core (the main analysis for this need cannot run
> without it) or secondary (only one part of the analysis needs it). The
> first need is the data behind the result the abstract reports first;
> another need gets its own question only if a different dataset was
> used for a different reported step; a secondary analysis on the same
> data adds secondary conditions, not a question. If the conditions
> left name only a modality and at most one broad trait, write no
> question and say why. A dataset is the authors' own if the paper
> describes recruiting or recording its participants. If the paper gives no
> reason and its analysis implies none, or no dataset was analysed, write
> no question and say why. If nearly any dataset of that kind would have
> served, for example as demonstration data for a tool, also write no
> question and say why. If the authors needed one particular dataset, for
> example to reproduce a published result on the same data, write no
> question and say why. Write one question for each distinct need the paper shows, at most three. (b) Decide for a dataset
> whether it meets such a need: relevant, partially relevant, not relevant
> or unsure, with a reason. Also write (c) instructions for a first pass
> that reads a dataset's summary and marks which of many such needs it might
> meet. The judge and the first pass see a dataset as described in the file
> on dataset summaries and lookup tools you are given. Also write (d)
> instructions for attacking a paper after that replacement: try to work
> out which dataset it reused, and quote exactly every passage that gives
> it away, such as another name for it, a link, a citation, its authors or
> the institution that recorded it, each with the placeholder it gives
> away, if one; a reused dataset that has no placeholder gets a new label
> of its own. Passages that only describe the data the authors needed,
> and the name of the archive, are not listed. Also write (e)
> instructions for checking a question written under (a), by a call that
> did not write it: for each condition, keep, delete (the quote does not
> show the test, or the step could run without it, or the rules in (a)
> exclude it) or too specific (it names an instance where the step needs
> a kind), each with a reason, without rewriting anything; and for the
> question, whether it is the paper's main need, whether a core
> condition that passes a test is missing, whether it is too broad (only
> a modality and at most one broad trait left) and whether the dataset
> is the authors' own. Follow the guidelines
> and the BIDS specification you are given. Write the output in the file
> format you are given.

**Rules:**

1. **Short and generic.** The task, the label definitions and the output
   format. No category lists, no examples from existing sets, nothing about
   how any search engine works.
2. **No engine code.** Neither BIDS-SQL (the database behind BIDS-Eye) nor
   any other engine's code, index or derived data is used anywhere, not even
   for convenience. Where parsing is needed, the official BIDS library
   `pybids` is allowed.
3. **No hand edits.** The builder may not change the agent's output. If it
   doesn't work (a prompt is missing a part or breaks the output format), the
   builder may only reject the whole run, write down why in the pull
   request, and run the agent again. Every run, rejected or not, stays
   listed.
4. **Two runs, A and B.** Run A's output is used. Run B's judging prompt is
   used for the sensitivity check below. Both are published, so anyone can
   see how much the output depends on the run.

The judging prompts and cards of the public `openneuro-ephys-2026-12` set
came from the BIDS-Eye team's pipeline and are **not** reused.

## Where the questions come from

**Papers that reused an OpenNeuro dataset.** Such a paper records a search
that ended well: the authors needed some kind of data and chose this one.
Its methods describe the need, and the dataset it analysed is a known right
answer. A dataset the paper only mentions or cites is not: the writer says
for each question which datasets were analysed, with a quote, and only
those are known right answers (`used`, below).

- **Search:** every paper that meets the criteria is taken; there is no
  sampling of papers, so nothing is chosen. The Europe PMC REST API lists
  open-access papers whose full text names OpenNeuro, OpenfMRI or an
  OpenNeuro DOI, or holds a token starting with `ds0`
  ([`blanking/search_papers.py`](blanking/search_papers.py)). The second
  part is needed because Europe PMC doesn't search inside link targets:
  in a sample of 30 papers matching only `ds0*`, 18 reused an OpenNeuro
  dataset and named it only in a link. The wide query also catches other
  "DS0…" strings; code drops those papers, since a paper without a
  catalogue dataset stops after blanking. The list of PMCIDs, with the
  query, the hit count and the date, is attested before the draw.
- **Full text:** the JATS XML of each paper, latest version, from the PMC
  open-access bucket that NCBI publishes on Amazon S3 (`pmc-oa-opendata`);
  from Europe PMC only for a paper that isn't in the bucket
  ([`blanking/fetch_papers.py`](blanking/fetch_papers.py)). The source and
  the hash of every file are recorded. In the dry run, Europe PMC took up
  to a minute per paper and refused connections now and then, which a
  GitHub run limited to 6 hours can't absorb; the bucket answered in about
  a second. Both give the same article text: on three papers compared,
  blanking replaced the same names, and Europe PMC only added headings and
  a repeat of the data availability statement.
- **Excluded:** papers whose authors made the dataset they name. A paper
  describing its own new dataset has no search need behind it. The writer
  says so when it sees it, and such a dataset is never in `used`.
- **Excluded:** papers outside `seen_papers.txt` that were read in a dry
  run (`dry_run_papers.txt`, marked `pool`; 26 papers). The builder has
  seen their questions. They were drawn at random, so leaving them out
  does not shift what the pool asks for.
- **Not excluded, tagged:** papers that an engine was already tuned on. For
  BIDS-Eye these are the papers named in its benchmarks at the frozen tag
  (`seen_papers.txt`, 572 papers). A question from such a paper gets
  `seen_by: [BIDS-Eye]`. Other engine teams add their own lists in step 2.
  Papers that were only fetched, never turned into questions, count as
  unseen.
- **Blanking:** see [Blanking](#blanking). Every paper in the list is
  blanked by code. A paper in which the code finds no OpenNeuro dataset
  (no accession number, dataset link or dataset DOI) can't give a dataset
  for `used`, so it stops here: it is counted and listed, and no agent
  reads it. In the dry run that was 445 of 1,773 papers, about a quarter
  of the agents' cost. Every other paper is checked, and the agent writing
  a question reads only the blanked text.
- **Kept:** a question is kept when the paper says why the dataset was
  chosen, or its analysis shows what data it needed, and at least one
  dataset in `used` is in the catalogue snapshot. Papers that give neither
  are counted and published with the agent's reason.

### Pool and sample

Writing a question costs a model call; labelling it costs a full pass of
the first readers over the catalogue and two judges per flagged pair. So
questions are written for the whole pool, and only a random sample of
them is labelled. The sample is meant to be **representative of the
pool**: a kind of need that papers show often appears often in the
sample, and a dataset that many papers reused appears as often as it was
reused.

- **Pool:** every question the writer gives, for every paper in the list:
  one per distinct need the paper shows, at most three **(to review)**.
- **Order:** code shuffles the whole pool once, with the seed from step 5.
  Every question has the same chance to come early. Nobody picks
  questions, and seen papers are neither preferred nor avoided.
- **Sample:** labelling goes down this order, as far as the budget for
  labels allows, and at least as far as the number that topic set size
  design gives (see [Scoring](#scoring)). If more budget
  comes later, labelling continues down the same order, so the sample
  stays a random one.
- **No caps.** There is no limit per dataset, per modality or per kind of
  task: each would make the sample less like the pool. What the sample
  contains is reported, not steered: published are the shares of each
  modality, each category (step 9b), the seen papers and the most reused
  datasets, in the pool and in the sample, side by side.
- **Tracks:** a track's score uses the sample's questions of that track.
  If a track has too few for a useful score, its labelling may continue
  further down the same order for that track only; the overall score
  still uses the sample alone.
- **The rest of the pool** is encrypted with the set and published at the
  reveal, marked `development`. Anyone may tune on it, BIDS-Eye included.
- **Never test data later.** The builder can read the pool during the
  round, so no part of it can be a fair test in a later round. Later rounds
  use papers published after their own freeze, and every paper in this
  pool counts as seen.
- **Stability check:** for 20 sampled questions **(to review)** whose paper
  gave another question, that other question is labelled too, the same
  way. Published: how much their relevant datasets overlap, and, after the
  engines run, whether engines rank the same on both. A large difference
  means scores depend on which of a paper's needs was drawn.

The pool is representative of what open-access papers reused from
OpenNeuro, not of every search people run; see [Known limits](#known-limits).

## Questions

Engines are semantic search engines, so every engine gets each question as
**one natural-language sentence**, the way a researcher would describe what
they need:

> I need resting-state EEG from adults with depression and from healthy controls.

The sentence is short, as a searcher would type it. The details a judge
needs to decide a dataset (trial-level files, required scans, sample
limits the paper states) go into a list of `conditions`, not into the
sentence. These conditions hold only what the need requires, not how the
dataset the authors found happens to be. Each condition has a text, a
level (`core` or `secondary`), a test (`stated` or `necessary`), a quote,
and for `necessary` the analysis step that needs it. Code writes
`relevant_if` (every condition met) and `partially_if` (every core
condition met, a secondary one missing) from the list, so the judges'
texts hold nothing the list does not. The rules are in the task
statement, part (a); `condition_rules.md` explains them with examples
from the dry runs, which the agents do not see.

**Condition check.** A separate call, with the prompt from part (e), gives
every condition a verdict (keep, delete, too specific) with a reason, and
says whether the question is the main need, whether a core condition
is missing, whether it is too broad and whether the dataset is the
authors' own. Code applies the verdicts; nobody edits a question. A question
with any verdict other than keep, or with "not the main need" or "core
condition missing", goes back to the writer once with the reasons, as
after a failed quote check, and is checked again. Conditions still marked
delete or too specific after that are removed by code; a question left
with no core condition is dropped. Every verdict is kept in the run's
record. A question found too broad, or about the authors' own data,
is dropped, with the reason kept.

Other fields:

| Field | Used by |
|---|---|
| `sentence` | all engines |
| `conditions` | the condition check; code writes `relevant_if` and `partially_if` from it |
| `relevant_if`, `partially_if` | the judges only |
| `categories` | reporting scores per category, added in step 9b |
| `used` | the accession numbers of the datasets the authors analysed for this need: the writer names placeholders with a quote, and code turns them into accession numbers. Known right answers for the known-item check |
| `seen_by` | engines that were tuned on this question's paper; set by code from the lists, not by an agent |

The collecting agent writes all fields from the paper, before any label
exists. It gets the paper's blanked text and nothing about the dataset: no
card, no files, no lookup tools. The quotes it bases them on are checked word
for word against the blanked text by code, not by the agent
(`blanking/check_quotes.py`). Before comparing, code applies Unicode NFKC,
unifies quote marks and dashes, and collapses whitespace, so a thin space or a
curly quote does not fail a true quote. A placeholder stays in `used` only if a
quote that was found names it; a question with a quote that is not found, or
with no placeholder left, goes back to the writer once with the reason, and
is dropped if it fails again. In a dry run this lost a good question from
one paper in 45, whose quotes showed the analysis but not the placeholder.

## Blanking

A paper names the dataset it reused and often paraphrases its description.
If the question writer copies these, the question points at one dataset
and favours engines that match its words. So before any agent reads a
paper, the datasets it reused are blanked out, first by code, then checked
by an agent.

1. **Code** ([`blanking/blank.py`](blanking/blank.py)) renders the paper as
   plain text: title, abstract, body and back matter. It leaves out the
   byline and affiliations, which say who reused the data, not which data,
   and the reference list, which names data papers and lab authors and
   isn't needed to write a need. Then, for every OpenNeuro dataset the
   paper names, it replaces with that dataset's own placeholder,
   `[DATASET-1]`, `[DATASET-2]` and so on, numbered in the order the paper
   first names them. Code keeps which number is which dataset; the writer
   uses the numbers to say which datasets were analysed (`used`). It
   replaces:
   - accession numbers (`ds` and six digits), with or without a version,
   - OpenNeuro and OpenfMRI dataset links,
   - the dataset's DOIs (`10.18112/openneuro.ds…`) and the DOIs in its
     `dataset_description.json` (`DatasetDOI`, `ReferencesAndLinks`,
     `HowToAcknowledge`),
   - in-text citations of a reference that carries one of those ids,
     links or DOIs,
   - its `Name`, also without a leading "The" or a trailing "dataset" or
     "study", and the acronym the name gives in parentheses, wherever the
     paper uses them as a name: every word of four or more letters
     capitalised, or a digit, an inner capital or an underscore in the
     match. **(to review)** So "Forrest Gump" and "MyConnectome" are
     blanked, but "visual object recognition" in running text is not, since
     that would remove the need itself. **(to review)** A name that is also
     the stimulus, such as a film title, is blanked too: the paper's
     description of the stimulus ("a full-length feature film") is left and
     carries the need,
   - an acronym the paper puts in parentheses right after a blanked
     dataset ("[DATASET-1] (LEMON)"), everywhere in the paper,

   and replaces
   - with `[AUTHORS]`: the names in its `Authors` field, as full names
     ("Jane Smith", "J. Smith", "Smith J") or in citation form ("Smith et
     al.", "Smith and Jones"). A bare surname is left, since it can belong
     to someone else,
   - with `[INSTITUTION]`: every `InstitutionName` value in its sidecars,
     matched as a whole phrase, case ignored.

   The names, DOIs and institutions come from the metadata table at the
   catalogue snapshot.

   A paper reusing a public dataset names its authors and institution
   because it cites the dataset, not because the authors searched for data
   from that lab. So these names identify the dataset without being part of
   the need. A need that really is for one lab's data is a known-item
   search, and belongs to the known-item bench.
2. **Two checking agents** (prompt (d) from run A), on two different
   models and independently of each other, read the blanked text as
   attackers: each tries to work out which dataset the paper reused. Each
   is given the accession numbers, names, authors and institutions that were
   blanked, and nothing else about the datasets. It lists, word for word,
   passages that still name or point to a reused dataset: another name, a
   cohort or study name, a link the code missed, a citation of the paper
   that described the dataset, an author or institution in another
   spelling. With each passage it gives the placeholder the passage points
   to, if it can tell. A reused dataset the code did not number, because
   the paper gives no accession number for it, gets a label of its own
   (`NEW-1`, `NEW-2`). The archive's name ("OpenNeuro", "OpenfMRI") is not
   listed: every paper in the pool names it.
3. **Code** ([`blanking/apply_check.py`](blanking/apply_check.py)) takes
   the union of both lists, checks that each passage occurs in the blanked
   text and replaces it with its placeholder, `[DATASET-n]`, or with
   `[DATASET]` where no placeholder was given or the two lists disagree, so
   the text stays readable. Each dataset labelled `NEW` gets the next free
   number; labels of the two agents that share a passage count as one
   dataset. The writer can then name it in `used`; with no accession number
   it takes no part in the known-item check. A passage that doesn't occur is ignored and
   counted. The agent never edits the text itself.

4. **Recall check.** For 10 papers **(to review)**, drawn by the seed, the
   builder marks by hand, in the unblanked text and without seeing the
   code's or the agent's output, every passage that identifies a reused
   dataset other than by describing the data. Published: the share of
   marked passages that the code alone blanked, the share code and each
   checking agent blanked, the share code and both together blanked, and the blanked spans nobody marked (over-blanking).
   The marks are published at the reveal, so anyone can redo them. This
   measures the blanking, as the LLM-Anonymizer study measured its
   anonymiser against annotated letters (Wiest et al. 2024); it changes no
   text.

   A separate agent that guesses the dataset from the blanked text is not
   used: the need alone often identifies a dataset, which is intended, so
   its hit rate would mix leaks with the need.

Paraphrases of the dataset's description stay in. They can't be removed
without removing the need, and the [wording check](#how-the-labels-are-made)
measures how much of the source's wording reaches the questions.

Published at the reveal: the blanking code, each paper's original and
blanked text with their hashes, the checking agent's lists and which
passages were applied.

**Dry run** on 18 papers from `seen_papers.txt` (2026-12-10). The code left
no accession number, dataset link or OpenNeuro DOI. It blanked names used
as names ("Forrest Gump", "Midnight Scan Club", "MSC"), acronyms
("LEMON") and dataset authors in citations. What it left, as expected, is
for the checking agent: study names written differently from `Name`
("Leipzig study for mind–body–emotion interactions"), cohort names
("Udall cohort"), handles ("PID 21.11101/…") and institutions that are not
in the sidecars. Many `InstitutionName` values are scanner strings ("CBIC")
that never appear in a paper.

A rehearsal of the recall check on 10 of these papers, with AI agents
standing in for the hand marks and for prompt (d), found 96 identifying
passages: the code alone blanked 46 (48%), code and one checking agent 90
(94%). What both missed was mostly borderline (a funder, a recruitment
region, an ethics number); clear misses were a data paper on the dataset's
annotations and the bare acronym "PIOP". Markers and checker were the same
model family, so the 94% is likely optimistic; this is why the round uses
two checking models and human marks.

**Dry run of the whole chain** on 10 other papers from `seen_papers.txt`,
drawn at random (seed 20261210, 2026-12-10): code, two checking agents
(Claude Opus and Claude Sonnet, prompt (d) as task text), then the
question writer (Claude Opus, task (a) as task text) and the quote check.
The two checkers listed 47 distinct passages and agreed on 15; in 8 of the
10 papers one listed passages the other missed (a study acronym, recording
sites, a grant number, a study name), so both are needed. Every paper gave
one question; all 28 quotes were found and `used` matched the dataset the
authors analysed in all 10. Two questions broke rules that were then added
to the task statement: one asked for "the original" study's data, which the
authors needed to reproduce a result, and one put a sample size from a
power analysis into its conditions. One checker filed its lists under the
wrong papers when given five at once; the quote check caught it, and in
the round each agent call gets one paper.

The two papers were run again through the whole chain with the added rules,
one paper per agent call: the first now gives no question (the authors
needed that one dataset to reproduce a result), the second the same
question without the sample size. In the first, the dataset's name is also
the name of the method the paper is about, so blanking it removed every
mention of the method too; such names are handled like stimulus names
**(to review)**.

**Two checks of question writing on 45 papers each** (2026-12-10; seeds
20261211 and 20261213; each 32 papers from `seen_papers.txt` and 13 drawn
from the papers found only by link or accession number, in proportion to
the pool; no paper in both). Each paper went through the whole chain, the
writer ran twice independently, and a reviewer agent (Claude Opus, told
to be strict) judged every question against the paper without being told
the datasets. The second check added the rule that the conditions hold
only what the need requires. With 95% intervals:

| | first check | second check |
|---|---|---|
| questions written, kept by the quote check | 83/85 | 89/94 |
| need real / partly / not shown by the paper | 91% / 9% / 0 | 93% / 7% / 0 |
| sentence short | 98% | 99% |
| `used` right | 98% | 100% |
| invented detail in sentence or conditions | 67% (57–76%) | 52% (42–62%) |
| detail that points to one dataset | 28% (20–39%) | 14% (8–22%) |
| no flag at all | 20% (13–30%) | 38% (29–48%) |
| both runs gave the same need | 44/45 | 44/45 |

Most remaining flags are in the conditions and are mild ("adults" where
the paper never chose by age, a T1 scan used only for preprocessing). The
reviewer agreed with the writer on which papers give no question in 87 of
90 cases. Papers found only by link or accession number more often give
no question (5 of 13 in each check, against 3 of 32), mostly because the
dataset they link is the authors' own.
Two failures led to the retry after the quote check and to `NEW` labels
for datasets without an accession number; both were rerun on the papers
where they failed and then passed. A human rating of 15 questions drawn
by seed, to calibrate the reviewer, is open **(to do)**.

## Categories

The categories are not fixed in advance. They come from the questions
themselves, so that they show what researchers actually ask for, not what
the builder expected. To keep them from being drawn around the scores, they
are made **before any engine runs** and are part of digest 1.

1. **An agent reads only the questions** of the whole pool, so the
   categories describe what papers need, not only the sample: the
   sentences and rules. It sees no
   labels, no papers and no engine results. Its prompt is written in step 4
   with the others.
2. **It builds facets, not one type per question.** A facet is one aspect a
   question can constrain, for example who was recorded, how, during what
   task, or how specific the need is. Each facet has a short list of values
   with a definition each. A question can have several facets.
3. **It tags every question** with its facet values, with a reason.
4. **Run twice.** A second run tags the same questions with the first run's
   facets. Agreement is published; facet values with low agreement are
   merged or dropped by a fixed rule (below 0.6 kappa **(to review)**).
5. **One measured facet, no agent:** the word distance between a question
   and the cards of its relevant datasets (share of the question's content
   words that appear in those cards). It shows where a question needs more
   than matching words, which is where semantic search should help.

Scores per facet value are reported with 95% bootstrap confidence intervals,
and facet values with fewer than 10 questions are reported as counts only.

Anything found after the scores are known, for example a new way of
grouping the questions, may be published, but marked as exploratory.

## The catalogue

The catalogue is every public OpenNeuro dataset on the snapshot date. Each
dataset is pinned to its latest version on that date: the snapshot tag and
the snapshot's git commit hash (`hexsha`), both from OpenNeuro's public API.
So judges and engines refer to the same files.

**What the judges see** has three layers, all built by fixed code from the
pinned files, with no language model and no interpretation (exact structure
and rules: [METADATA_TABLE.md](METADATA_TABLE.md)):

1. **Card:** a text summary of one dataset, rendered from the table: README
   and changes text, then every file path (folded across subjects) with
   every field and up to 20 of its values.
2. **Metadata table:** one SQLite table, `meta(dataset, source, path, field,
   value, n_files)`, with every key and value of every metadata file: BIDS
   entities and sidecar fields as `pybids` indexes them, every `.tsv` column
   with its distinct values, and README text. Numeric columns become ranges;
   values are capped at 500 per field and 2,000 characters each, and every
   cap is logged.
3. **Raw files:** any file of the dataset at its pinned version.

The judges reach layers 2 and 3 with three lookup tools: `query_table`
(read-only SQL), `list_files` and `read_file`.

**Pinning.** Every file OpenNeuro serves has an id: the git hash of its
content, or for files in git-annex a key that holds its MD5. Every download
is checked against it, so anyone can rebuild the table and cards and check
that they come from exactly the pinned files.

Datasets whose snapshot OpenNeuro can't serve on the snapshot date are left
out and listed by id, with the error. Recordings saved as tables
(`_physio`, `_stim`, `_motion`, `_eyetrack`, `_timeseries`) are not read into
the table but stay readable with `read_file`; every other metadata file is
read whole. Both are listed per dataset.

The catalogue, table and cards are built in public, in GitHub Actions
([`cards.yml`](../../.github/workflows/cards.yml)), in a sandbox whose only
way out is a logging proxy to OpenNeuro, and published as a release with
the sha256 of every file
([METADATA_TABLE.md](METADATA_TABLE.md#where-it-runs)).

The dry run on 2026-12-09 (20 datasets) is described in
[METADATA_TABLE.md](METADATA_TABLE.md#dry-run-2026-12-09).

Datasets published after the snapshot count neither for nor against an
engine.

## Tracks

Engines cover different archives. One question pool is scored in tracks:

| Track | Questions in it |
|---|---|
| `openneuro` | all |
| `ephys` | questions about EEG, MEG or iEEG |

Before any question exists (step 2), each engine team writes into
`coverage.yaml` which archives and datasets its index holds and which tracks
it enters. An engine is scored on the questions of its tracks. Right answers
outside its declared index count neither way. **Coverage is reported
separately**: how many of the right answers are in its index at all.

## Baselines

Reference points, not competitors. They show what a semantic engine adds.

- **Keyword search:** BM25 from [Pyserini](https://github.com/castorini/pyserini)
  with its default settings, over the cards, with the sentence unchanged as
  the query.
- **Embedding search:** an off-the-shelf embedding model with no tuning,
  named by exact version, over the cards.

Keyword search engines, such as OpenNeuro's own search, are not scored: a
question in plain language has no fair keyword form, and any way of making
one could be argued with. Engines that mix keyword and semantic search (for
example NEMAR) are scored.

Nothing is tuned. No engine team's own baseline code is used.

## How the labels are made

Run on GitHub, with run A's prompts and tools.

1. **First reader:** reads every card, one dataset at a time against all
   questions, and flags datasets that might answer a question. No search
   engine or index picks the candidates. Two different models do this
   independently, and a pair flagged by either goes on.
2. **Two judges, blind:** two different models label each flagged pair. Each
   sees the card and can query the metadata table and open any file of the
   dataset with the lookup tools. Neither sees the other's label.
3. **Deciding pass:** a third call settles pairs where the judges disagree or
   both said unsure. It sees both labels as A and B, in an order fixed by a
   hash, and can use the lookup tools.
4. **Known-item check:** every dataset in `used` must come out relevant or
   partially relevant. If not, the question goes to the human check.
5. **Audit of unflagged pairs:** a random sample of 500 pairs **(to review)**
   that no first reader flagged is judged in full. The share that comes out
   relevant estimates how many right answers the first pass missed, and is
   published with its confidence interval next to the scores.
6. **Sensitivity check:** run B's judging prompt labels a sample of 200
   pairs. The agreement between A and B is published. Low agreement means
   the wording steers the labels, and the round says so.
7. **Wording check:** papers often paraphrase their dataset's description,
   so its words can reach the question through the paper. For each
   question with more than one relevant dataset, BM25 (as in the baseline)
   ranks the relevant datasets by their cards, with the sentence as the
   query. Published: how often a dataset in `used` comes first, next to
   what chance would give (the number in `used` over the number of
   relevant datasets). A share far above chance means the questions carry their
   source's wording, and favour engines that match words. Nothing is
   dropped because of this check.

Labels, each with a reason:

| Label | Meaning | In scoring |
|---|---|---|
| `relevant` | meets the need: the authors could have done their work with it | full hit (gain 2 in nDCG) |
| `partially_relevant` | every core condition is met, at least one secondary condition is not | half hit (gain 1) |
| `not_relevant` | doesn't meet the need | no hit |
| `unsure` | the files don't say enough to decide | left out |

No step sees any engine's results, except the second look. Pairs nobody
flagged count as not relevant.

**Human check (step 9),** before any engine runs. The builder reads every
question and drops a question whose rule can't be decided from a dataset's
files, writing down why. The builder labels 100 pairs, drawn by the seed
across labels and questions, without seeing the model labels. Published at
the reveal: the dropped questions with reasons, the 100 human labels, and
the agreement with the model labels (Cohen's kappa). After the reveal,
anyone can label the same 100 pairs and compare.

## Second look

The judges can miss a dataset whose fit only shows in a file the first
reader had no reason to open. An engine that finds it would then be marked
wrong. So, as in TREC, what the engines return is judged too:

1. Every dataset in an engine's top 100 that has no label yet goes to the
   judges, with the lookup tools.
2. The judges are not told which engine returned it, or that an engine did.
3. The second look only **adds** labels. It never changes a label from
   digest 1, so no engine can argue its misses away. Anyone can check this
   by comparing the set at digest 1 and digest 2.
4. Published: how many pairs each engine sent to the second look and how
   many of them came out relevant or partially relevant.

## Running the engines

- **BIDS-Eye** runs in GitHub Actions, built from the frozen tag, with the
  commit hash and its settings in the run file. Its live features that the
  tag doesn't fix (for example the translation cache) are written down
  before the run.
- **Other engines** send a run file before the reveal, or a container or
  command that the workflow runs.
- **Baselines** run in GitHub Actions.

Each question goes to each engine version **once**, as the sentence
unchanged. The full response is stored with the time it was sent; a send
that failed is sent again, nothing else is. The run file keeps the engine's
top 100 in its own order (fewer if the engine returns fewer); everything
below 100 is ignored.

Each run file's hash is published when it is made. Scores are computed only
after all runs are in, by `score.py`, in a public run.

## Isolation of the agents

The agents run in a container on a GitHub-hosted runner. Nothing from the
builder's computer is in it.

- **Clean image.** The container holds this protocol, the merged files, the
  workflow scripts and the Claude Code binary. Its image digest is in the
  run log.
- **One way out.** The container is on an internal Docker network whose only
  exit is a logging proxy. The proxy lets through the domains in
  `allowlist.txt` for the job, refuses everything else, and logs every
  request.
- **Allowlist per job:**

  | Job | Allowed |
  |---|---|
  | writing instructions and tools | the model API only (inputs are downloaded beforehand by another job) |
  | catalogue, table and cards | `openneuro.org` and its public S3 bucket |
  | collecting | `www.ebi.ac.uk`, `europepmc.org` (paper search, fallback full text), `pmc-oa-opendata.s3.amazonaws.com` (full text), the model API |
  | labelling and second look | `openneuro.org` and its S3 bucket, the model API |

  Refused, among everything else: `github.com` and its content hosts,
  `bidseye.xyz`, and every other engine's site.
- **Self-test, every run.** Before any work, the agent is asked to fetch
  `https://bidseye.xyz` and `https://github.com/paul188/BIDS-Eye`. The run
  stops unless the proxy log shows both refused.
- **Claude Code settings,** as a second layer: `claude --bare` (no CLAUDE.md,
  memory, skills, hooks or MCP servers), WebSearch off, WebFetch allowed only
  for the job's domains, `--permission-mode dontAsk`, no access outside the
  working folder.
- **Record.** Each agent run writes its full transcript
  (`--output-format stream-json --verbose`). Its first event lists the model
  and tools loaded.
- **Models** are named by exact id in the workflow and in the run log.

The workflows that use the model key run only from `main`, in the GitHub
environment `bench`.

## What is public when

| Public at once | Encrypted until the reveal |
|---|---|
| this protocol, the task statement, workflows | questions (the whole pool), rules, quotes, PMCIDs |
| instruction runs A and B: inputs, transcripts, outputs | labels and judge reasons |
| `allowlist.txt`, `seen_papers.txt`, `coverage.yaml` | collecting and labelling transcripts, full proxy logs |
| the blanking code | blanked texts and the checking agent's lists |
| catalogue ids, versions and file hashes; the metadata table and cards (as attested release files) | run files |
| run logs, image digests, proxy summaries | |
| attestations, run file hashes, both digests | |

The builder makes one [`age`](https://age-encryption.org) key pair for this
round only; its public key is committed with this protocol. Outputs are
encrypted to it inside the run, before they are written to disk, and committed under
`data/sets/openneuro-paper-reuse-2026-12/`. Each encrypted file gets an
artifact attestation, which records its hash, the workflow commit and the
time in a public log. At the reveal the key is published, so anyone can
check that the encrypted files decrypt to the published set.

## Proving it is the same set

1. **At creation**, each encrypted output gets an attestation: its hash and
   time are in a public log.
2. **Before any engine runs**, `score.py digest` publishes the hash of the
   set (digest 1). After the second look, digest 2.
3. **Every score** comes with a receipt that names the hash of the set and
   of the run file.
4. **At the reveal**, everything is published. Anyone can check that the
   encrypted files decrypt to the set, that the set matches the digests,
   that digest 2 only adds labels to digest 1, and that every score comes
   out again (`score.py verify`).

So the set can't be swapped, and no label can be changed after the scores
are known, without it showing.

## Scoring

**Seen and unseen.** An engine's headline score uses only the questions it
has not seen (no entry for it in `seen_by`), so it is compared with the
other engines on equal terms. Its score on the questions it has seen is
reported next to it. The gap between the two shows how much tuning on a
benchmark raises a score.

**Metrics** ([`score.py`](../score.py)), per track. They come in pairs that
answer different questions, as precision and recall do, so that no single
number hides what an engine is bad at:

| Question it answers | Metric | Role |
|---|---|---|
| Are the first results right? | nDCG@10 on the condensed list (nDCG′): graded, relevant 2, partially relevant 1 | headline |
| Does it find the right answers? | recall@100, capped as in BEIR (relevant found in the top 100, divided by the number relevant or 100, whichever is smaller); given for relevant only and for relevant plus partial | headline |
| Both together, over the whole list | Q-measure (Sakai), graded, on the condensed list: like average precision but graded, weighing early hits and how many are found, as F1 weighs precision and recall | secondary |
| How sure are these scores? | rank-biased precision (persistence 0.8) with its residual (Moffat and Zobel 2008): what the score could still gain if every returned dataset without a label were relevant | reported as a range, base to base plus residual, next to the headline |
| Does the dataset the authors used come up? | `used`@10: a `used` dataset in the first 10 results as returned | cross-check that needs no label; it favours engines that match the paper's words (see the wording check) |

Condensed lists (Sakai 2007) leave out datasets nobody judged instead of
counting them wrong; nDCG′ and Q′ stay the most discriminative metrics when
judgments are incomplete, which they are here beyond what the judges and the
second look covered. P@10 and average precision are not used: P@10 adds
little next to nDCG@10 and cannot exceed 0.1 on a question with one right
answer, and average precision depends most on the number of right answers,
which is the least certain part of the labels.

On the BIDS-Eye development run (69 questions, demand set), nDCG′@10 and
recall@100 ranked the questions with a Spearman correlation of 0.53, so they
measure different things; Q′ correlated 0.75 and 0.72 with them, as a
combination of both should; RBP followed nDCG′@10 (0.72), which is why it is
used for its residual, not as a further quality score.

**Intervals and comparisons.** Every mean comes with a 95% interval from a
bootstrap over questions (10,000 resamples, fixed seed). Two engines are
compared on the questions both are scored on: the mean difference, a paired
bootstrap interval and the p-value of a paired randomisation test, per
metric (`score.py compare`). A difference whose interval includes 0 is
reported as no difference.

**How many questions.** The sample size is set by topic set size design
(Sakai 2016) rather than fixed: from the per-question variance of the
nDCG′@10 difference between engines, measured in the judge dry run and a
pilot with the baselines, the number of questions that detects a difference
of 0.05 with α = 0.05 and power 0.8 **(to review)**. The number replaces the
150 under [Pool and sample](#pool-and-sample) and is published with its
inputs before the draw.

**Judges and engines that use language models.** Language-model judges have
been found to favour engines that rank with language models (Balog et al.
2025; Clarke and Dietz 2024). The human check therefore reports its
agreement with the model labels separately for datasets that engines using a
language model returned and for the others.

Scores per facet value are given too (see [Categories](#categories)).

After the reveal the set becomes a public `test` set. The next version of
BIDS-Eye, or of any engine, needs a new round with new papers.

## Known limits

- **No neutral party.** The builder works on BIDS-Eye and runs the round.
  The protocol relies on public records instead: frozen versions, agent-made
  instructions, public runs, digests and a full reveal. The choices in this
  file can still carry the builder's view; they are marked **(to review)**.
- **The builder wrote the code for the table, cards and lookup tools.** It
  copies what is in the files and has no interpretation in it, and it is
  public and reviewed before the round. Its caps (file size, values per field,
  characters per value) can still hide something; every cap is logged per
  dataset, and the judges can always open the raw file.
- **The builder does the human check.** It happens before any engine runs,
  and its labels are published, so others can redo it.
- **Same model family.** The agents and judges are Claude models, and
  BIDS-Eye was developed with Claude. The human check and the sensitivity
  check measure how much the labels depend on the model and the wording.
- **Only open-access papers in Europe PMC with a PMCID.** Papers that are
  not open access (about a fifth of those naming OpenNeuro) and preprints
  without a PMCID are missed. Only OpenNeuro, only needs that
  led to a dataset. Needs nobody could meet are not in the set.
- **No searches by author or lab.** Blanking removes them on purpose. Real
  searchers do ask for "datasets from lab X"; other benches (search logs,
  forum requests, known item) cover that.
- **Judges can still miss things.** What no engine and no judge finds stays
  unlabelled and counts as not relevant.

## References

- Hersh WR et al. A publicly available benchmark for biomedical dataset
  retrieval: the reference standard for the 2016 bioCADDIE dataset retrieval
  challenge. *Database*. 2017. https://pmc.ncbi.nlm.nih.gov/articles/PMC5737202
- Wiest IC, Leßmann M-E et al. Anonymizing medical documents with local,
  privacy preserving large language models: the LLM-Anonymizer. *medRxiv*
  (preprint). 2024. https://doi.org/10.1101/2024.06.11.24308355
- Zobel J. How reliable are the results of large-scale information retrieval
  experiments? SIGIR 1998. https://doi.org/10.1145/290941.291014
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
- Moffat A, Zobel J. Rank-biased precision for measurement of retrieval
  effectiveness. *ACM Trans Inf Syst*. 2008;27(1). https://doi.org/10.1145/1416950.1416952
- Sakai T. Alternatives to bpref. SIGIR 2007. https://doi.org/10.1145/1277741.1277756
- Sakai T. On the reliability of information retrieval metrics based on
  graded relevance. *Inf Process Manag*. 2007;43(2):531–548.
  https://doi.org/10.1016/j.ipm.2006.07.020
- Sakai T. Topic set size design. *Inf Retrieval J*. 2016;19:256–283.
  https://doi.org/10.1007/s10791-015-9273-z
- Balog K, Metzler D, Qin Z. Rankers, judges, and assistants: towards
  understanding the interplay of LLMs in information retrieval evaluation.
  2025. https://arxiv.org/abs/2503.19092
- White C et al. LiveBench: a challenging, contamination-limited LLM
  benchmark. 2024. https://arxiv.org/abs/2406.19314
