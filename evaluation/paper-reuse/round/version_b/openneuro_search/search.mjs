// Runs requests on the local copy: node openneuro_search/search.mjs FILE [N]   FILE: JSON list of DatasetSearchInput; prints a JSON list of id lists.
// The query is built by OpenNeuro's own file (upstream/build-search-query.mjs, compiled from the .ts next to it), with the site's order and its "All Public" filter.
import { readFileSync } from "node:fs"
import { buildElasticQuery } from "./upstream/build-search-query.mjs"
const out = []
for (const input of JSON.parse(readFileSync(process.argv[2]))) {
  const { query } = buildElasticQuery(input)
  query.bool.filter = [...(query.bool.filter || []), { term: { public: { value: true } } }]
  const r = await fetch("http://localhost:9209/datasets/_search", { method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ size: Number(process.argv[3] || 10), sort: [{ _score: "desc" }, { id: "desc" }], query, _source: false }) })
  const d = await r.json(); if (!r.ok) throw new Error(JSON.stringify(d).slice(0, 500))
  out.push({ ids: d.hits.hits.map((h) => h._id), scores: d.hits.hits.map((h) => h._score), count: d.hits.total.value })
}
console.log(JSON.stringify(out))
