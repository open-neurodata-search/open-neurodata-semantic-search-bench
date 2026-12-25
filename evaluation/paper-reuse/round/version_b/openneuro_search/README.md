# Local copy of OpenNeuro's search

Step 5 of the round: OpenNeuro's search runs here, so that no question of the round leaves this computer.

1. `python3 openneuro_search/fetch.py`: the fields OpenNeuro's indexer uses, for all public datasets, from the public API (`runs/docs.jsonl`)
2. `openneuro_search/start.sh`: Elasticsearch 8.18.2 in Docker, only reachable from this computer; loads the data (`load.py`)
3. `python3 openneuro_search/compare_live.py`: the 20 unrelated searches of `test_searches.json`, here and on openneuro.org
4. `node openneuro_search/search.mjs FILE N`: runs a list of requests here

`upstream/` holds OpenNeuro's own files at commit `e5884bc7d9d271a7481867dcba6ed23059bcf4d0` (release v5.14.1, 21 December 2026); `build-search-query.mjs` is compiled from the `.ts` with esbuild.

- 25 Dec 2026: 1,991 public datasets loaded. The 20 searches were fixed before the first comparison (`runs/FREEZE_searches.sha256`). The top 10 share 98.5% on average with the live site (pass mark 90%), first run, nothing adjusted.
  The order within the top 10 is not always the same. No query of the round has been run.
- 25 Dec 2026: every version is pinned in `pinned.json`. The live site reported 5.14.0 that day; the four files are the same in both releases. The API counted 1,998 datasets and returned 1,991, with 14 field errors. None of the 7 others is in the catalogue, apart from possibly the withdrawn ones.
