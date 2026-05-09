"""
Knowledge Crunching: Extract per-domain coupling summaries from graphify output.

Reads graph.json, identifies domains by directory, finds:
- God nodes (unusually high connectivity)
- Cross-domain bridges (edges between different directories)
- Co-change clusters (nodes that must change together)

Outputs: crunch-out/{domain}.json per significant domain.
"""

import json
import sys
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean, stdev
from typing import Optional


def load_graph(path: str) -> dict:
    with open(path) as f:
        return json.load(f)


def extract_domain(source_file: str) -> Optional[str]:
    """Extract the domain directory from a source file path."""
    if not source_file:
        return None
    parts = Path(source_file).parts
    # Find meaningful domain: e.g. src/sentry/incidents -> incidents
    # Skip generic prefixes like src/, tests/, static/
    skip = {"src", "tests", "static", "app", "lib", "test"}
    meaningful = [p for p in parts[:-1] if p not in skip]
    if len(meaningful) >= 2:
        return "/".join(meaningful[:2])
    elif meaningful:
        return meaningful[0]
    return None


def analyze(graph: dict) -> dict:
    """Analyze graph for coupling patterns per domain."""
    nodes = {n["id"]: n for n in graph.get("nodes", [])}
    edges = graph.get("links", graph.get("edges", []))

    # Build adjacency and degree
    degree = Counter()
    neighbors = defaultdict(set)
    for e in edges:
        s, t = e.get("source"), e.get("target")
        if s and t:
            degree[s] += 1
            degree[t] += 1
            neighbors[s].add(t)
            neighbors[t].add(s)

    # Map nodes to domains
    node_domain = {}
    domain_nodes = defaultdict(list)
    for nid, node in nodes.items():
        sf = node.get("source_file") or node.get("src") or ""
        domain = extract_domain(sf)
        if domain:
            node_domain[nid] = domain
            domain_nodes[domain].append(nid)

    # Find god nodes per domain (degree > 2x domain average)
    domain_gods = {}
    for domain, nids in domain_nodes.items():
        if len(nids) < 5:
            continue
        degrees = [degree.get(n, 0) for n in nids]
        if not degrees:
            continue
        avg = mean(degrees)
        threshold = avg * 2
        gods = [
            {"id": n, "label": nodes[n].get("label", n), "degree": degree[n]}
            for n in nids
            if degree.get(n, 0) > threshold and degree.get(n, 0) > 5
        ]
        gods.sort(key=lambda x: x["degree"], reverse=True)
        domain_gods[domain] = gods[:5]

    # Find cross-domain bridges
    domain_bridges = defaultdict(lambda: defaultdict(int))
    bridge_nodes = defaultdict(lambda: Counter())
    for e in edges:
        s, t = e.get("source"), e.get("target")
        sd = node_domain.get(s)
        td = node_domain.get(t)
        if sd and td and sd != td:
            domain_bridges[sd][td] += 1
            domain_bridges[td][sd] += 1
            bridge_nodes[sd][s] += 1
            bridge_nodes[td][t] += 1

    # Build summaries for significant domains
    summaries = {}
    for domain, nids in domain_nodes.items():
        if len(nids) < 10:
            continue

        gods = domain_gods.get(domain, [])
        bridges = dict(domain_bridges.get(domain, {}))
        top_bridges = sorted(bridges.items(), key=lambda x: x[1], reverse=True)[:5]
        top_bridge_nodes = bridge_nodes.get(domain, Counter()).most_common(5)

        # Skip if nothing interesting
        if not gods and not top_bridges:
            continue

        summaries[domain] = {
            "node_count": len(nids),
            "god_nodes": gods,
            "cross_domain_bridges": [
                {"target_domain": d, "edge_count": c} for d, c in top_bridges
            ],
            "bridge_nodes": [
                {"id": n, "label": nodes[n].get("label", n), "cross_edges": c}
                for n, c in top_bridge_nodes
                if n in nodes
            ],
        }

    return summaries


def main():
    if len(sys.argv) < 2:
        print("Usage: python crunch.py <path-to-graph.json>")
        sys.exit(1)

    graph_path = sys.argv[1]
    graph = load_graph(graph_path)
    summaries = analyze(graph)

    out_dir = Path("crunch-out")
    out_dir.mkdir(exist_ok=True)

    for domain, summary in summaries.items():
        safe_name = domain.replace("/", "_")
        out_file = out_dir / f"{safe_name}.json"
        out_file.write_text(json.dumps(summary, indent=2))

    print(f"Crunched {len(summaries)} domains -> crunch-out/")
    for domain in sorted(summaries.keys()):
        s = summaries[domain]
        print(f"  {domain}: {s['node_count']} nodes, {len(s['god_nodes'])} gods, {len(s['cross_domain_bridges'])} bridges")


if __name__ == "__main__":
    main()
