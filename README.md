# Graphify-inspired change impact confidence receipt

Community-built, independent prototype. Not affiliated with or endorsed by Graphify Labs, not a Graphify integration, and not evidence of any defect or missing feature in Graphify.

Graphify's official docs explain that its graph can expose extracted and inferred edges and that inferred relationships can be wrong. The tool already returns paths and confidence information. This standalone example explores how an application could summarize an imported graph for a change review without losing the distinction.

## Use

Python 3.9+ standard library only. No network, no source parsing, no third-party calls.

- `python main.py demo.json` (exit 1, intentionally HOLD)
- `python -m unittest -v` (12 tests)

Exit 0: READY_FOR_REVIEW (matching revision and no inferred-only candidates in the supplied graph), not authorization to merge or proof of correctness.
Exit 1: HOLD (revision mismatch or at least one reachable caller has only inferred-path evidence).
Exit 2: invalid input, including duplicate JSON object keys.

## Synthetic schema

`graph_revision` and `review_revision` are exact opaque revision labels; `changed` is a node ID; `nodes` is a nonempty list of unique string node IDs. Each directed edge in `edges` records `caller`, `callee`, a `confidence` tag (EXTRACTED or INFERRED), and an opaque evidence `source` string. The fixture is original and is **not** Graphify's export format. Edges are treated as caller-to-callee relationships; source labels are not independently verified.

The auditor walks the reverse graph twice, once using all edges, once using extracted-only edges. A fully extracted path wins over a shorter inferred path. Cycles terminate via the visited-node set, and input ordering doesn't change output because adjacency is sorted. It returns a reproducible evidence path per reachable node, classifies absent paths as NO_RECORDED_PATH rather than safe, and marks every classification STALE_GRAPH if the two supplied revisions differ. Snapshot counts remain explicitly historical when stale.

Demo: fictional bakery pricing helper changes at bakery-v7.
- Basket, checkout and report: EXTRACTED_PATH (3). Checkout's shorter inferred path is not selected because an extracted two-hop path exists.
- Invoice and admin: INFERRED_PATH (2). Admin's extracted link to invoice does not remove uncertainty downstream.
- Newsletter: NO_RECORDED_PATH (1), not proof of unaffected behavior.
- Overall HOLD because two inferred-only paths need human review or more evidence.

This audits reachability and supplied provenance labels, not dependency completeness, actual runtime behavior, semantic equivalence, revision authenticity, or merge safety. It cannot infer missing edges, classify real code, or guarantee the source pointer or tags are true. A READY_FOR_REVIEW receipt still requires normal review and tests.

## Context checked December 25, 2026

- https://graphify.com/what-is-graphify (updated Dec. 4; graph paths, confidence, snapshot limitations)
- https://github.com/Graphify-Labs/graphify (official open source repository and confidence tags)
- https://graphify.com/blog/100000-signups (Nov. 30; company reports a four-person team)
- https://www.ycombinator.com/companies/graphify-labs (YC S26)
- https://www.ycombinator.com/companies/graphify-labs/jobs (no open roles visible; no internship verified)
