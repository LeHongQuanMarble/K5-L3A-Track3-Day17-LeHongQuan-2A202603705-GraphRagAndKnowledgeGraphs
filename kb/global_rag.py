"""Bonus — Global summaries (GraphRAG "global search", Edge et al. 2024, arXiv:2404.16130).

Pages are clustered into communities with Louvain over the page graph (RELATED + LINKS_TO edges of
out/graph.json). Each community gets one LLM summary built from its pages' notes (out/page_notes.json).
At question time the generator reads ALL community summaries (map-reduce collapsed into one prompt),
which suits corpus-wide questions (the `aggregation` type) rather than point lookups.

    python -m kb.global_rag --build
    python -m kb.global_rag "Which centrality measures take link direction into account?"
"""
from __future__ import annotations

import argparse
import json
from functools import lru_cache

import networkx as nx

from . import config, llm
from .flat_rag import generate
from .graph_build import load

SUMMARY_FILE = config.OUT / "community_summaries.json"
SUMMARY_SYSTEM = """You summarise one cluster of related pages from the Graph Nexus SDK documentation.
Write 5-8 bullet points covering the main features, exact API/option names, defaults, limitations and
dependencies stated in the pages. Cite the page slug in square brackets after each bullet, e.g.
[graph-nexus-features-pdf-export]. Use only the notes given. Keep contradictions between pages visible."""


def communities(g=None, seed: int = 0, resolution: float = 3.0) -> list[list[str]]:
    g = g or load()
    pg = nx.Graph()
    pg.add_nodes_from(n[5:] for n, d in g.nodes(data=True) if d.get("type") == "Page")
    for u, v, d in g.edges(data=True):
        if d.get("relation") in ("RELATED", "LINKS_TO") and u.startswith("page:") and v.startswith("page:"):
            a, b = u[5:], v[5:]
            w = d.get("weight", 1)
            pg.add_edge(a, b, weight=pg[a][b]["weight"] + w if pg.has_edge(a, b) else w)
    comms = nx.community.louvain_communities(pg, weight="weight", seed=seed, resolution=resolution)
    return [sorted(c) for c in sorted(comms, key=lambda c: (-len(c), sorted(c)[0]))]


def build() -> dict:
    notes = json.loads((config.OUT / "page_notes.json").read_text())
    comms = communities()
    llm.reset_usage()

    def summarise(slugs: list[str]) -> str:
        body = "\n\n".join(f"[{s}] {notes[s]['summary']}\n" + "\n".join(f"- {f}" for f in notes[s]["facts"])
                            for s in slugs if s in notes)
        return llm.chat(f"Pages in this cluster: {len(slugs)}\n\n{body[:24000]}\n\nSummary:",
                        system=SUMMARY_SYSTEM, tier="strong", max_tokens=900).strip()

    summaries = llm.pmap(summarise, comms)
    out = [{"id": i, "pages": c, "summary": s} for i, (c, s) in enumerate(zip(comms, summaries))]
    SUMMARY_FILE.write_text(json.dumps(out, indent=1, ensure_ascii=False))
    u = llm.reset_usage()
    stats = {"communities": len(out), "calls": u.calls, "input_tokens": u.input_tokens,
             "output_tokens": u.output_tokens, "llm_seconds": round(u.seconds, 1), "cost_usd": round(u.cost_usd(), 4)}
    from .compile_wiki import _save_index_cost
    _save_index_cost("global", stats)
    return stats


@lru_cache(maxsize=1)
def _summaries() -> list[dict]:
    if not SUMMARY_FILE.exists():
        raise SystemExit("run `python -m kb.global_rag --build` first")
    return json.loads(SUMMARY_FILE.read_text())


def answer(question: str) -> dict:
    comms = _summaries()
    context = "\n\n".join(f"Community {c['id']} ({len(c['pages'])} pages):\n{c['summary']}" for c in comms)
    cited = [s for c in comms for s in c["pages"] if f"[{s}]" in c["summary"]]
    return {"answer": generate(question, context, max_tokens=700), "pages": list(dict.fromkeys(cited)),
            "context_tokens": llm.approx_tokens(context)}


MAP_SYSTEM = """You read ONE community summary of the Graph Nexus SDK docs. Copy out every statement that helps
answer the question, keeping exact names, values and [slug] citations. If nothing is relevant, reply exactly: NONE."""


def answer_mr(question: str) -> dict:
    """Map-reduce global search as in the paper: each community answers partially, partials are merged."""
    comms = _summaries()

    def mapper(c: dict) -> str:
        return llm.chat(f"Question: {question}\n\nCommunity summary:\n{c['summary']}\n\nRelevant statements:",
                        system=MAP_SYSTEM, tier="fast", max_tokens=400).strip()

    partials = llm.pmap(mapper, comms)
    kept = [p for p in partials if p and not p.upper().startswith("NONE")]
    context = "\n\n".join(kept)
    cited = [s for c in comms for s in c["pages"] if f"[{s}]" in context]
    return {"answer": generate(question, context or "(nothing relevant found)", max_tokens=700),
            "pages": list(dict.fromkeys(cited)), "context_tokens": llm.approx_tokens(context)}


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("question", nargs="*")
    ap.add_argument("--build", action="store_true")
    args = ap.parse_args()
    if args.build:
        print(json.dumps(build(), indent=2))
    else:
        out = answer(" ".join(args.question) or "Which centrality measures take link direction into account?")
        print(out["answer"])
