# Metadata table and cards

What the judges see of each dataset in the [paper-reuse bench](PROTOCOL.md).
It has three layers, from compact to complete:

1. **Card:** a text summary of one dataset, rendered from the table.
2. **Metadata table:** one SQLite table holding every key and value from
   every metadata file of every dataset.
3. **Raw files:** any file of the dataset at its pinned version.

All three are built by code, with no language model. They contain no
interpretation: no cleaning of values, no synonyms, no categories, no chosen
columns. The parsing of sidecars is done by
[pybids](https://github.com/bids-standard/pybids), the official BIDS library.
Neither BIDS-SQL (the database behind BIDS-Eye) nor any other engine's code
or data is used.

Code: [`metadata_table/`](metadata_table/). Install with
`pip install -r metadata_table/requirements.txt` (pybids 0.18.1).

## Steps

```sh
cd evaluation/paper-reuse/metadata_table
python snapshot.py catalogue.tsv                   # 1. pin every dataset
python fetch_meta.py catalogue.tsv mirror --all    # 2. download metadata files, check each
python build_table.py mirror meta.sqlite           # 3. build the table
python render_card.py meta.sqlite cards            # 4. one card per dataset
```

`fetch_meta.py` also takes `--sample 20 --seed 1` or a list of dataset ids.

## Where it runs

In public, in GitHub Actions ([`cards.yml`](../../.github/workflows/cards.yml)),
inside a sandbox ([`metadata_table/sandbox/`](metadata_table/sandbox/)):
downloads leave only through a logging proxy that lets through the hosts in
`allowlist.txt` (`openneuro.org`, `s3.amazonaws.com`) and refuses the rest;
building the table and the cards runs with no network. The workflow checks
both before it starts, publishes every output's sha256 in the job summary
and attests the outputs. The download runs in 16 shards (every 16th
dataset), each building its own table; `merge_tables.py` joins them.
pybids runs on each dataset in a child process limited to 8 GB, so one
dataset with a huge file tree falls back to reading the files directly
instead of stopping the build; its error and peak memory are in the stats.
A run can reuse the catalogue and the finished shards of an earlier run
(`REUSE_RUNS` in the workflow; `ONLY_SHARDS` limits a run to some shards); the summary and `logs.tar.gz` say which.
A shard that didn't finish there is downloaded again in three parts
(every 48th dataset), so no job runs into GitHub's 6-hour limit.

## 1. Catalogue: `catalogue.tsv`

One line per public OpenNeuro dataset, from OpenNeuro's GraphQL API
(`https://openneuro.org/crn/graphql`), latest snapshot on the snapshot date.

| Column | Meaning |
|---|---|
| `id` | accession number, e.g. `ds003523` |
| `tag` | snapshot version, e.g. `1.1.0` |
| `hexsha` | git commit hash of that snapshot; pins every file in it |
| `snapshot_created` | when the snapshot was made |
| `size_bytes` | total size of the snapshot |
| `modalities` | OpenNeuro's own summary, comma-separated |

Datasets whose snapshot the API can't serve are left out and listed with
the error in `catalogue.tsv.broken`.

## 2. Mirror of the metadata files

For each dataset, at its pinned tag:

- **Downloaded:** files ending in `.json`, `.tsv` or `.tsv.gz`, and files
  named `README`, `README.md`, `README.txt`, `README.rst`, `CHANGES` or
  `LICENSE`, whole. Recordings stored as tables (`_physio`, `_stim`,
  `_motion`, `_eyetrack`, `_timeseries`) are data, not descriptions, and
  become placeholders (counted as `recordings_skipped`). So do files named
  `_physio` plus letters, such as `_physioPULS.tsv`: scanner physiology logs
  under BIDS-like names, added on 2026-12-10 after ds006642's 2.9 GB of them
  ran the table build out of memory. Datasets in parts that had already
  finished keep such files in the table. A file over
  500,000,000 bytes is listed as `over_limit` instead (a safety stop; the
  1,000,000-byte limit of the dry run cut real metadata such as large
  participant tables, so it was replaced on 2026-12-09).
- **Spreadsheets:** files ending in `.csv`, `.csv.gz`, `.xlsx`, `.xls` or
  `.ods` under `sourcedata/` or `phenotype/` are downloaded up to
  10,000,000 bytes each. Files whose names differ only in `sub-`/`ses-`
  labels and digits form one group. A group of more than 50,000,000 bytes
  becomes placeholders and is listed as `sheet_groups_over_limit` with its
  file count and size: such groups are recordings, not descriptions. Added
  on 2026-12-14 after ds008192's 1,310 motion-capture files (8.3 GB) ran
  the table build out of memory. Datasets in parts that had already
  finished keep such files in the table.
- **Placeholders:** every other file (images, recordings) becomes an empty
  file of the same name, so pybids sees the full file tree.
- **Checked:** every download is compared with OpenNeuro's id for that file.
  A plain file's id is its git blob hash; check with `git hash-object`. A
  file stored in git-annex has a key like `MD5E-s1780--9ce436ff…e1.md`,
  which holds its size and MD5. A file that doesn't match is not saved and
  is listed under `failed`.

## 3. The table: `meta.sqlite`

### `meta`

| Column | Type | Meaning |
|---|---|---|
| `dataset` | text | accession number |
| `source` | text | where the row comes from (below) |
| `path` | text | file path in the dataset, with `sub-` and `ses-` labels replaced by `*` |
| `field` | text | the key or column name |
| `value` | text | one value; JSON-encoded if it is not a string |
| `n_files` | integer | how many files (after folding the path) have this value |

Index on `field`.

**Sources:**

| `source` | Rows |
|---|---|
| `pybids` | for every file in the tree, its BIDS entities (`subject`, `task`, `datatype`, `suffix`, …) and every metadata field pybids attaches to it, with BIDS inheritance applied (`BIDSLayout(root, validate=False)`, `get_entities(metadata="all")`). Column descriptions from `participants.json` arrive here as the metadata of `participants.tsv`. |
| `json` | the top-level keys of `dataset_description.json` (name, authors, licence, …), which pybids doesn't index; and, only when pybids fails on a dataset (an error, or over its memory limit), the top-level keys of every `.json` file, read directly |
| `tsv` | every column of every `.tsv` file with each of its distinct values |
| `text` | the full text of README, CHANGES and LICENSE files, one row per file |

**Rules,** all mechanical:

- **Folding paths.** `sub-01/ses-02/eeg/sub-01_ses-02_task-rest_eeg.json`
  becomes `sub-*/ses-*/eeg/sub-*_ses-*_task-rest_eeg.json`. Identical rows
  across subjects become one row, and `n_files` counts them.
- **Numeric columns.** A `.tsv` column whose values are all numbers (apart
  from `n/a` and empty) becomes one row with value
  `numeric <min> to <max>, <k> distinct`. `n/a` and empty values keep rows
  of their own. Text columns keep every distinct value.
- **At most 500 distinct values** per `(dataset, source, path, field)`, the
  most frequent first. Fields that hit the limit are listed in `truncated`.
  The cap is applied after a whole dataset has been read, so every distinct
  value is held in memory until then, and values with the same count are
  kept in an order that can differ between builds. From the next round on,
  it is applied per file while reading: the first 500 distinct values in
  file order, with the exact count recorded.
- **At most 2,000 characters per value** (not for `text` rows). Longer
  values are cut and end in `[cut, <n> characters]`. Listed in `cut_values`.

### `truncated`

`(dataset, path, field, distinct_values)`: fields that had more than 500
distinct values, and how many.

### `cut_values`

`(dataset, path, field, values_cut)`: fields with values over 2,000
characters, and how many were cut.

### Example rows

| dataset | source | path | field | value | n_files |
|---|---|---|---|---|---|
| ds003523 | pybids | participants.tsv | Group | `{"Description": "Group", "Levels": {"one": "Control", "zero": "mTBI"}}` | 1 |
| ds003523 | tsv | participants.tsv | Group | numeric 0 to 1, 2 distinct | 1 |
| ds003523 | tsv | participants.tsv | age | numeric 18 to 55, 29 distinct | 1 |
| ds003523 | pybids | sub-\*/ses-\*/eeg/sub-\*_ses-\*_task-VisualWorkingMemory_eeg.set | EEGChannelCount | 64 | 221 |
| ds007119 | pybids | sub-\*/ses-\*/ieeg/sub-\*_ses-\*_task-sleep_acq-A_run-01_ieeg.edf | SamplingFrequency | 1000 | 103 |

### Example queries

```sql
-- datasets recorded at 1000 Hz or more
select distinct dataset, value from meta
where field = 'SamplingFrequency' and cast(value as real) >= 1000;

-- participant columns of one dataset, with their descriptions
select field, value from meta
where dataset = 'ds003523' and path = 'participants.tsv';

-- datasets whose events mention a word
select distinct dataset from meta
where path like '%events.tsv' and value like '%mind wandering%';
```

## 4. Cards: `cards/<dataset>.md`

One Markdown file per dataset, rendered from the table:

```
# ds003523
## README
<full text>
## participants.tsv
Group: numeric 0 to 1, 2 distinct | {"Description": "Group", "Levels": {...}}
age: numeric 18 to 55, 29 distinct | {"Description": "age of the participant"}
## sub-*/ses-*/eeg/sub-*_ses-*_task-VisualWorkingMemory_channels.tsv
name: AF3 | AF4 | AF7 | ... | [46 more values in the table]
```

- README, CHANGES and LICENSE text first, then one block per folded path, one
  line per field.
- **At most 20 values per field,** the most frequent first, each cut to 300
  characters. If there are more, the line ends with
  `[<k> more values in the table]`.
- Nothing is reworded or left out except by these two limits.

## Lookup tools for the judges

| Tool | Does |
|---|---|
| `query_table(sql)` | runs one read-only `select` on `meta.sqlite`; returns at most 200 rows |
| `list_files(dataset)` | the dataset's file tree at its pinned tag |
| `read_file(dataset, path)` | one file at the pinned tag, up to 1,000,000 bytes, checked against its id |

## Dry run, 2026-12-09

On 20 datasets drawn with `--sample 20 --seed 1` from 1,966 pinned
datasets:

| | |
|---|---|
| catalogue | 1,966 of 1,973 datasets pinned in 24 s; 7 fail on OpenNeuro's side (404) |
| download | 11,203 metadata files checked, all matching; 432 over the size limit; 4.5 min |
| table | 107,000 rows, 28 MB, built in under 2 min; median 1,855 rows per dataset |
| pybids | failed on 1 of 20 (`ds004865`, a subject label in a file name conflicts with its folder); the `json` fallback covers it |
| cut / truncated | 14 fields with values over 2,000 characters (DICOM header dumps); 27 fields with more than 500 values |
| cards | median 9,500 tokens; the largest 279,000 (`ds003138`, hundreds of subjects with distinct sidecar values) |

Estimated for all datasets: about 8 hours of downloads on one machine (about
1 hour split over parallel jobs), a table of about 3 GB, published as an
attested release file rather than committed.

**Open:** cards over about 100,000 tokens need a rule (split, or a lower
value limit for that card), since the first reader can't read them in one
call.
