# Paper-reuse bench: protocol for round 2026-12

**This round has ended (24 December 2026), before digest 2 and before any score.** The way its questions were written has weaknesses. The
reasons and the round that replaces it: [`PROTOCOL-2026-12b.md`](PROTOCOL-2026-12b.md). The text below is unchanged.

**Status: fixed** by the merge into `main`. The merge commit and its time come before any agent run. After
the merge the file is not edited: a change becomes a new version of the
file, with the reason. A change after collection has started ends the round.

**Version 2 (2026-12-17, after the seed, before any paper was collected).** Two changes:

- The catalogue is the build of 14 December 2026 (run 49334689544, release
  `cards-2026-12-14`), made three days before the seed, not after it as
  version 1 said. Reason: a new build takes hours, and the code that builds it has not
  changed since. The catalogue holds every public dataset OpenNeuro could
  serve, so its date selects nothing by hand. Datasets published after it are
  missing.
- The Claude token is a secret of the repository, not of the environment
  `bench`. Reason: version 1 named the wrong place. The workflows of the
  round still run only from `main`, in `bench`.

**Settled before the merge**

- [x] Model access: the token of the builder's Claude subscription is a secret of the GitHub repository (2026-12-17). If its usage limits are too low, an Anthropic API key replaces it, with the same models, prompts and settings
- [x] The task statement for the instruction-writing agent (below): read and kept as written by the builder (2026-12-17). No outside reviewer has read it yet.
- [x] Choices that were marked "to review" in earlier drafts: kept as written by the builder, who works on BIDS-Eye (2026-12-17). No outside reviewer has commented on them yet; objections are welcome as issues and count for the next version.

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
both. Their scores show how BIDS-Eye does on questions it was developed with. This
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
3. A **hash of the questions** and their known answers is published before
   any engine runs on them.
4. The frozen engines run. What they return in their top 10 is judged
   blind, and a hash of these labels is published before any score is
   computed.
5. The full set, all run files and all scores are then published together,
   and anyone can check them against both hashes.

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
| 1 | Engines to be scored are frozen, at any time before step 5 | BIDS-Eye: `round/bidseye_freeze.txt` (its commit and the hash of its index) and `round/bidseye.env` (its feature switches), by a merge commit on `main`. Other engines: a version id, recorded the same way |
| 2 | Engines declare their coverage (see [Tracks](#tracks)) and the papers in their own benchmarks | `coverage.yaml`, `seen_papers.txt` |
| 3 | This protocol and the task statement are merged | merge commit on `main` |
| 4 | The instruction-writing agent runs twice (A and B) | run logs, transcripts, attested outputs |
| 5 | A's output is merged unchanged | merge commit; its hash is the **random seed** |
| 6 | Catalogue snapshot: every dataset pinned to a version. In this round it was built on 2026-12-14, before step 5 (see version 2 above) | `catalogue.tsv`, attested |
| 7 | Every paper is blanked by code; the seed orders the papers; they are checked and questions are written down this order, until there are enough | run log, proxy summary, attested encrypted output, with the check's lists and the hash of every text |
| 8 | Known-item check for the sample, down the order | run log, attested encrypted output |
| 9 | Human check of the questions; broken questions dropped; blanking recall check | counts only, until step 13 |
| 10 | **Digest 1**: hash of the questions and the known-item labels | `digest-1.txt` |
| 11 | Engines and baselines run | `runs.sha256`, attested |
| 12 | Pooled judging: every engine's and baseline's top 10 is judged blind; human check of 100 labels; **digest 2** | `digest-2.txt`, counts |
| 13 | Reveal: set, run files, scores | everything, checked against both digests |

An engine is scored in this round only in a version frozen before step 5. The
seed of step 5 decides which papers are read first, so a later version could
have been tuned on them. Until then BIDS-Eye can change: its newest version is
frozen shortly before step 5. The workflows of steps 7 and 11 stop if the
freeze or `seen_papers.txt` is missing in the seed's commit or changed later.
(Earlier drafts named the tag `bench-freeze-2026-12-08`.)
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
- the prompt for the blanking check (see [Blanking](#blanking)).

What the agents *see* of the datasets (cards, the metadata table, the raw
files and the lookup tools) is not written by an agent. It is fixed code that
copies what is in the files without interpreting it, specified in
[METADATA_TABLE.md](METADATA_TABLE.md) and reviewed with this protocol. See
[The catalogue](#the-catalogue).

**Its inputs,** downloaded by a separate job and recorded with their hashes:

- the TREC relevance assessment guidelines and the bioCADDIE 2016 judging
  guidelines (Cohen et al. 2017),
- the BIDS specification,
- OpenNeuro's public API description and file layout,
- the file format the agents write ([FORMATS.md](round/FORMATS.md)),
- [METADATA_TABLE.md](METADATA_TABLE.md), which describes the cards, the
  table and the lookup tools,
- the task statement below.

**Task statement,** the only text from the builder, fixed in step 3:

> Write instructions for three tasks. (a) Read a research paper that reused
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
> would have put it before they found the dataset: from what the paper says
> about its choice, or from what its analysis could not have been done
> without. It may include what they needed before the search, such as a
> minimum number of participants or a standard protocol, but not details
> that only describe the dataset they ended up with. The same holds for
> the conditions a dataset must meet: they hold only what the need
> requires; how the chosen dataset happens to be (instruments, settings,
> ranges, exact ages, lists taken from the results) stays out. A number or threshold
> goes in only if the paper states it as a criterion for choosing the
> data, not one worked out for data already chosen; where the paper
> only says "large" or "many", the need says so too, as a condition that
> is never core, because without a number nobody can decide it. Each
> condition states one fact. It asks for something "for each participant"
> only if the analysis needs it complete for everyone; otherwise it says
> that the dataset has it. Every condition names
> something a dataset's descriptive files can show: its README and
> description, its tables, the fields of its sidecar files and the names of
> its files. The images and signals themselves are not read when a dataset
> is judged, so a property only they hold (how much of the brain is
> covered, signal quality) stays out, and a relation that would have to be
> worked out or taken on trust (matched groups, the same scanner for
> patients and controls) becomes the recorded variable it rests on, or
> stays out. If the paper gives no
> reason and its analysis implies none, or no dataset was analysed, write
> no question and say why. If nearly any dataset of that kind would have
> served, for example as demonstration data for a tool, also write no
> question and say why. That is also so when the core conditions together
> fit a large share of all datasets of that kind, for example any task
> recorded in healthy adults; a particular diagnosis, paradigm or
> combination of measures makes a need specific enough. If the authors needed one particular dataset, for
> example to reproduce a published result on the same data, write no
> question and say why. Write one question for each distinct need the paper shows, at most three. (b) Decide for a dataset
> whether it meets such a need: relevant, partially relevant, not relevant
> or unsure, with a reason. A dataset meets a condition only when its files
> show it: where the files are silent, the condition is not met, and
> information the dataset says is kept elsewhere does not count. Unsure is
> only for files that speak to the point without settling it, or for a
> listed file that would hold the answer but was not fetched. The judge sees
> a dataset as described in the file
> on dataset summaries and lookup tools you are given. Also write (c)
> instructions for attacking a paper after that replacement: try to work
> out which dataset it reused, and quote exactly every passage that gives
> it away, such as another name for it, a link, a citation, its authors or
> the institution that recorded it, each with the placeholder it gives
> away, if one; a reused dataset that has no placeholder gets a new label
> of its own. Passages that only describe the data the authors needed,
> and the name of the archive, are not listed. Follow the guidelines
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
- **Not excluded, tagged:** papers that are in an engine team's own
  benchmarks. Testing an engine on needs from papers is good practice, so
  such papers stay in, in one of two groups per engine:
  - **development papers**, which the team could use to improve the engine
    (`development_for: [BIDS-Eye]`)
  - **held-out papers**, which the team had set aside with a written rule
    not to tune on them (`held_out_for: [BIDS-Eye]`)

  Every other paper is a **new paper** for that engine, also one that was
  only fetched and never turned into a question. For BIDS-Eye,
  `seen_papers.txt` lists the papers named in its benchmarks, brought up to
  date at the freeze; on 2026-12-08 these were 572, 412 development and 160
  held-out papers. Other engine teams
  add their own lists in step 2.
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

Reading a paper costs about a dollar, and labelling a question about $3 to
$6 (see [How the labels are made](#how-the-labels-are-made)). So not every
paper is read: code puts all papers in a random order, and they are read
down this order until there are enough questions. The questions are meant
to be **representative of the pool**, all papers that may be read: a kind of
need that papers show often appears often among them, and a dataset that
many papers reused appears as often as it was reused.

- **Pool:** every paper in the list in which the code finds an OpenNeuro
  dataset, without the papers read in dry runs.
- **Order:** code shuffles the pool once: it sorts the papers by the sha256
  of the seed from step 5 and the PMCID. Every paper has the same chance to
  come early. Nobody picks papers, and no group of papers is preferred or
  avoided.
- **Sample:** papers are read in ranges down this order, about 300 first.
  Every question a paper gives is taken, one per distinct need, at most
  three. The sample is at least the first 180 questions in this order that
  pass the checks in steps 8 and 9, the number set under
  [Scoring](#scoring). If a range gives too few, the next one is read. The
  decision to read on or to stop depends only on the number of questions
  and the budget, never on a score. No paper is skipped: the code refuses
  to build the sample while a paper in between is unfinished. If more
  budget comes later, reading and labelling continue down the same order,
  so the sample stays a random one. A paper that gives two or three
  questions brings them all in; how many do is published.
- **No caps.** There is no limit per dataset, per modality or per kind of
  task: each would make the sample less like the pool. What the sample
  contains is reported, not steered: published are the shares of each
  modality, the development, held-out and new
  papers of each engine, and the most reused datasets. For the pool, what code can tell without reading a paper is published next to it: the same paper groups and the most named datasets.
- **Tracks:** a track's score uses the sample's questions of that track.
  If a track has too few for a useful score, reading and labelling may
  continue further down the same order for that track only; the overall score
  still uses the sample alone.
- **Questions beyond the sample:** a range can give more questions than are
  labelled. They are encrypted with the set and published at the reveal,
  marked `development`. Anyone may tune on them, BIDS-Eye included.
- **Never test data later.** The builder can read the questions and the
  order of the papers during the round, so no paper of this pool can be a
  fair test in a later round. Later rounds use papers published after their
  own freeze, and every paper in this pool counts as a development paper.
- **Stability check:** for the papers in the sample that gave more than one
  question, published: how much the relevant datasets of their questions
  overlap, and, after the engines run, whether engines rank the same on the
  first question and on the others. A large difference means scores depend
  on which of a paper's needs is asked.

The pool is representative of what open-access papers reused from
OpenNeuro, not of every search people run; see [Known limits](#known-limits).

## Questions

Engines are semantic search engines, so every engine gets each question as
**one natural-language sentence**, the way a researcher would describe what
they need:

> I need resting-state EEG from adults with depression and from healthy controls.

The sentence is short, as a searcher would type it. The details a judge
needs to decide a dataset (trial-level files, required scans, sample
limits the paper states) go into `relevant_if` and `partially_if`, not
into the sentence. These conditions hold only what the need requires, not
how the dataset the authors found happens to be.

Other fields:

| Field | Used by |
|---|---|
| `sentence` | all engines |
| `relevant_if`, `partially_if` | the judges only |
| `used` | the accession numbers of the datasets the authors analysed for this need: the writer names placeholders with a quote, and code turns them into accession numbers. Known right answers for the known-item check |
| `development_for`, `held_out_for` | engines whose team had this question's paper in its own benchmarks, open for tuning or held out; set by code from the lists, not by an agent |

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
     match. So "Forrest Gump" and "MyConnectome" are
     blanked, but "visual object recognition" in running text is not, since
     that would remove the need itself. A name that is also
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
2. **Two checking agents** (prompt (c) from run A), on two different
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

4. **Recall check.** For 10 papers, drawn by the seed, the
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

Published at the reveal: the blanking code, the id of each paper, the hashes
of its original, blanked and checked text, the checking agents' lists and
which passages were applied. The texts themselves are not published, because
some papers' licences don't allow passing them on. Anyone can fetch a paper
by its id, compare the hash and run the blanking code again. A text whose
source has changed since can't be compared, and the agents' check can only
be followed through its lists.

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
standing in for the hand marks and for prompt (c), found 96 identifying
passages: the code alone blanked 46 (48%), code and one checking agent 90
(94%). What both missed was mostly borderline (a funder, a recruitment
region, an ethics number); clear misses were a data paper on the dataset's
annotations and the bare acronym "PIOP". Markers and checker were the same
model family, so the 94% is likely optimistic; this is why the round uses
two checking models and human marks.

**Dry run of the whole chain** on 10 other papers from `seen_papers.txt`,
drawn at random (seed 20261210, 2026-12-10): code, two checking agents
(Claude Opus and Claude Sonnet, prompt (c) as task text), then the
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
mention of the method too; such names are handled like stimulus names.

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
3. **Fetched files:** the metadata files whole, and the spreadsheets and
   tables under `sourcedata/` and `phenotype/` (`.csv`, `.xlsx`, `.xls`,
   `.ods`, up to 10 MB), where clinical and behavioural details often sit.
   Their columns also go into the table and the card.

Recordings are not fetched. Every file of the dataset is listed, and a
file whose content was not fetched is marked so: where such a file would
hold the answer, a judge knows the information may exist and answers
"can't tell" rather than "not met". Plain silence is different: if no file
states what a condition needs and no listed file would hold it, the answer
is "not met".

The judges reach layers 2 and 3 with three lookup tools: `query_table`
(read-only SQL), `list_files` and `read_file`.

**Pinning.** Every file OpenNeuro serves has an id: the git hash of its
content, or for files in git-annex a key that holds its MD5. Every download
is checked against it, so anyone can rebuild the table and cards and check
that they come from exactly the pinned files.

Datasets whose snapshot OpenNeuro can't serve on the snapshot date are left
out and listed by id, with the error. Recordings saved as tables
(`_physio`, `_stim`, `_motion`, `_eyetrack`, `_timeseries`) are not
fetched; every other metadata file is read whole. Both are listed per
dataset.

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
| `ephys` | questions whose `used` datasets hold EEG, MEG or iEEG, by the modalities OpenNeuro lists for them; set by code |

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

Run on GitHub, with run A's prompts and tools. Labels come in two stages:
the known answers before any engine runs, and everything else from what the
engines return (pooling, as in TREC).

**Why pooling.** Judging every dataset in the catalogue against every
question would need a first pass over all cards and judges on every pair it
flags. On the development set this came to $14 to $30 per question, against
about $1 to write it. Judging only what the engines and baselines return in
their top 10 costs about $3 to $6 per question, so for the same budget the
set has several times more questions, and narrower intervals. The price is
that the number of right answers per question is not known; see
[Scoring](#scoring) and [Known limits](#known-limits).

**Before the engines run (step 8):**

1. **Known-item check:** the judges below check each question's `used`
   datasets. The authors ran their analysis on these, so each must meet
   every condition. A condition a used dataset does not meet is either
   wrong or not visible in the catalogue; the question goes to the human
   check with that condition, the judges' answers and the fields they
   cited. The question is kept only once that is settled. These labels are
   part of digest 1.

**After the engines run (step 12):**

2. **Pool:** for each question, every dataset in the top 10
   of any engine scored in this round or any baseline that has no label yet.
   Code builds the pool from the run files; nobody chooses pairs.
   In the pilot on 20 development questions with three engines (BIDS-Eye,
   BM25, an embedding baseline; 2026-12-17), the top 10 gave 424 pairs and
   held 31 of the 50 relevant and 38 of the 87 partially relevant datasets
   known from deeper judging. Deeper ranks were judged mostly for BM25, so
   the real shares are lower. With only these labels the engines kept their
   order, but nDCG′@10 came out higher: 0.73, 0.52 and 0.25 instead of
   0.65, 0.48 and 0.23. Scores from pools of different depth are therefore
   not compared, and the depth check in point 6 measures what is missed.
3. **Two judges, blind, per condition:** a first model checks each pair in
   the pool. If its answers make the dataset not relevant, that is the
   label. Every other pair also goes to a second, different model, which is
   not told that there was a first one. So each relevant and partially
   relevant label has been checked by both. The reason is cost: most pairs
   are not relevant, and having both models judge all of them would nearly
   double it. In the pilot, the second model judged 100 pairs again that
   the first had rejected from the card alone, and agreed on 99. The round
   checks this anew: 100 of the first model's rejections, drawn by the seed,
   are judged by the second model too, and the agreement is published. In
   the known-item check (step 8) both models judge every pair.
   Each sees the question's sentence and its numbered conditions, core ones
   first, and the card, and can query the metadata table and open any
   fetched file with the lookup tools. Neither sees the
   paper, the quotes, which dataset the authors used, which engine returned
   the dataset or that an engine did, nor the other's answers. For each
   condition a judge answers `met`, `not_met` or `cant_tell`, with the file
   and field that decide it. `met` means the files show it. Silence is
   `not_met`: what the condition needs is absent where it would be
   recorded, and no file states it; information the dataset says is kept
   elsewhere (a paper, a code repository, on request) does not count.
   `cant_tell` is only for files that speak to the point without settling
   it (two readings, a contradiction) or a listed file that would hold the
   answer but was not fetched. At the first core condition that is not met,
   it stops: the pair is not relevant whatever the rest says.
4. **Deciding pass:** where the judges' answers would give different
   labels, a third call answers only the conditions they disagree on, and
   those both answered `cant_tell`. It sees both answers as A and B, in an
   order fixed by a hash, and can use the lookup tools.
5. **Label, by code,** from the answers and the conditions' levels: any
   core `not_met`: not relevant; else any core `cant_tell`: unsure; else
   every secondary `met`: relevant; else (a secondary `not_met` or
   `cant_tell`): partially relevant. A full hit needs every condition shown
   in the files. The number of partial labels that rest only on
   `cant_tell` is published.
6. **Pool depth check:** for 20 questions, drawn by the
   seed, every run's results 11 to 30 that have no label are judged the same
   way. Published: how many relevant or partially relevant datasets turn up
   there that no top 10 held. This shows how incomplete the labels are
   below the pool depth.
7. **Sensitivity check:** run B's judging prompt labels a sample of 200
   pairs. The agreement between A and B is published. Low agreement means
   the wording steers the labels, and the round says so.
8. **Wording check:** papers often paraphrase their dataset's description,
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
| `partially_relevant` | the main data is there, one secondary part is missing | half hit (gain 1) |
| `not_relevant` | doesn't meet the need | no hit |
| `unsure` | the files speak to a core condition without settling it, or a listed file that would hold the answer was not fetched | left out |

Steps 1 to 5 see no engine results except through the pool, and the
judges are never told where a dataset came from. Datasets no pooled run
returned stay unlabelled; scores leave them out (condensed lists).

**Human check.** Step 9, before any engine runs: the builder reads every
question and drops a question whose rule can't be decided from a dataset's
files, writing down why. Step 12, after pooled judging and before any score
is computed: the builder labels 100 pooled pairs, drawn by the seed across
labels and questions, without seeing the model labels. The four labels are
drawn in turn, so rare ones are over-represented and the agreement is not
that of the whole pool. Published at the
reveal: the dropped questions with reasons, the 100 human labels, and the
agreement with the model labels (Cohen's kappa). After the reveal, anyone
can label the same 100 pairs and compare.

## Engines that run later

An engine that sends a run after digest 2 is scored the same way: code
pools its top 10 datasets that have no label yet, the judges label them
blind as in steps 3 to 5, and the new labels are added, never changed. Its
scores are marked "run after the set was public" if they come after the
reveal. Published: how many pairs each engine added to the pool and how many
of them came out relevant or partially relevant.

## Running the engines

- **BIDS-Eye** runs in GitHub Actions, built from the frozen commit, with its
  index restored from a dump whose hash is part of the freeze. The commit
  hash is in the run's manifest, its feature switches are in
  `round/bidseye.env`. Stored translations are off, and the index holds none.
  It gets the sentences under neutral ids, and sends them to the model
  provider it uses.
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
  | labelling | `openneuro.org` and its S3 bucket, the model API |

  Refused, among everything else: `github.com` and its content hosts,
  `bidseye.xyz`, and every other engine's site.
- **Self-test, every run.** Before any work, the agent is asked to fetch
  `https://bidseye.xyz` and `https://github.com/paul188/BIDS-Eye`. The run
  stops unless the proxy log shows both refused.
- **Claude Code settings,** as a second layer: no settings files,
  CLAUDE.md, memory, skills, hooks or plugins, `--permission-mode dontAsk`, and
  no tools except the judges' three lookup tools. A run stops if Claude Code
  starts with any other tool or model. `--bare` is not used, because it
  doesn't accept a subscription login.
- **Record.** Each agent run writes its full transcript
  (`--output-format stream-json --verbose`). Its first event lists the model
  and tools loaded.
- **Models** are named by exact id in the workflow and in the run log.

The workflows that use the model key run only from `main`, in the GitHub
environment `bench`.

## What is public when

| Public at once | Encrypted until the reveal |
|---|---|
| this protocol, the task statement, workflows | all questions written, rules, quotes, PMCIDs, the order of the papers |
| instruction runs A and B: inputs, transcripts, outputs | labels and judge reasons |
| `allowlist.txt`, `seen_papers.txt`, `coverage.yaml` | collecting and labelling transcripts, full proxy logs |
| the blanking code | the checking agents' lists, hashes of the papers' texts |
| catalogue ids, versions and file hashes; the metadata table and cards (as attested release files) | run files |
| run logs, image digests, proxy summaries | |
| attestations, run file hashes, both digests | |

Never published: the papers' full texts, original, blanked or checked.

The builder makes two [`age`](https://age-encryption.org) key pairs for this
round only; both public keys are committed with this protocol. The paper key
seals the files that hold full texts of papers, and its private part stays
with the builder. The round's key seals everything else. Outputs are
encrypted before they leave the runner, and kept as artifacts of the
public run (90 days). Each encrypted file gets an artifact attestation, which
records its hash, the workflow commit and the time in a public log. At the
reveal the files sealed with the round's key go into a release together with
that key, so anyone can check that they decrypt to the published set. The set
goes into `data/sets/openneuro-paper-reuse-2026-12/`.

## Proving it is the same set

1. **At creation**, each encrypted output gets an attestation: its hash and
   time are in a public log.
2. **Before any engine runs**, `round/digest.py` publishes the hash of the
   questions and the known-item labels (digest 1); the engine jobs start only
   with the set it names. After pooled judging and before any score is
   computed, the hash of all labels and of the run files (digest 2). Labels
   from the depth, rejection and sensitivity checks are hashed there too, but
   do not enter the set: some questions would be judged deeper than others.
3. **Every score** comes with a receipt that names the hash of the set and
   of the run file.
4. **At the reveal**, everything but the papers' texts is published. Anyone can check that the
   encrypted files decrypt to the set, that the set matches the digests,
   that digest 2 only adds labels to digest 1, and that every score comes
   out again (`round/digest.py check`, `score.py verify`). `round/reveal.py`
   does the same and scores nothing if one of these checks fails.

So the set can't be swapped, and no label can be changed after the scores
are known, without it showing.

## Scoring

**New, held-out and development papers.** An engine's headline score uses
only questions from papers that are new to it, so it shows how the engine
does on needs nobody worked on before. Its scores on held-out and on
development papers are reported next to it. A high score on development
papers is no fault: it shows that the development worked. The gap to the
new papers shows how well that carries over.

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
judgments are incomplete, which they are here beyond the pooled top 10 and
the pool depth check. P@10 and average precision are not used: P@10 adds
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

**How many questions.** At least 180, so that about 135 come from papers new
to BIDS-Eye, the ones its headline score uses. The number comes from topic
set size design (Sakai 2016): how many questions a paired comparison of two
engines needs to detect a difference of 0.10 in nDCG′@10 with α = 0.05 and
power 0.8. The input is a pilot on 20 development questions (2026-12-17),
where the difference between BIDS-Eye and BM25 had a standard deviation of
0.41 over questions (95% bootstrap interval 0.26 to 0.51). That gives 132
questions (53 to 202). In the dry run about a quarter of the papers were not
new to BIDS-Eye, so 132 new ones take about 176 in all. If the standard
deviation is nearer the upper end, 135 questions detect only about 0.12. A
difference of 0.05 would take about 530 new questions (210 to 810), four
times as many.

**Judges and engines that use language models.** Language-model judges have
been found to favour engines that rank with language models (Balog et al.
2025; Clarke and Dietz 2024). The human check therefore reports its
agreement with the model labels separately for datasets that engines using a
language model returned and for the others.

**No categories.** Scores are not split by type of question in this round:
with about 180 questions most groups would be too small to say anything.
The splits are the tracks and the paper groups above. One more number per
question is computed by code and published: the share of the question's
content words that appear in the cards of its relevant datasets. It shows
where a question needs more than matching words. Any other grouping made
after the scores are known may be published, but marked as exploratory.

After the reveal the set becomes a public `test` set. The next version of
BIDS-Eye, or of any engine, needs a new round with new papers.

## Known limits

- **No neutral party.** The builder works on BIDS-Eye and runs the round.
  The protocol relies on public records instead: frozen versions, agent-made
  instructions, public runs, digests and a full reveal. The choices in this
  file can still carry the builder's view. Earlier drafts
  marked these choices "to review"; the builder kept them, and no outside
  reviewer has confirmed them. There was no fixed time for objections before
  the merge.
- **The papers' texts are not published.** Whether a question follows from
  its paper can be checked with the quotes and the paper itself. What exactly
  the agents read can be checked only by the hashes.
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
- **Judges can still miss things.** What no pooled run returns stays
  unlabelled and is left out of the scores. A dataset the first model
  rejects is seen by no second one, so its misses show only in the sample
  of 100 rejections.
- **A dataset counts only for what its files show.** A dataset that fits a
  need but does not document the property in its README, tables, sidecar
  fields or file names is labelled not relevant, and an engine that returns
  it gets no credit. This is on purpose: the engines search the same
  metadata, and a searcher could not tell either without downloading the
  data. It also means conditions on what only the images or signals hold
  (brain coverage, signal quality) cannot be asked. In the December 2026
  dry run, 8 of 20 questions had a condition their own dataset did not
  show, most often brain coverage; the rule above for conditions and the
  known-item check are there to remove such conditions before labelling.
  The share of `unsure` labels is published.

## References

- Cohen T et al. A publicly available benchmark for biomedical dataset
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
