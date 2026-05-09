"""
Scope: identify relevant codebase paths for a given requirement.

Two modes:
1. Graph-aware: if graphify-out/graph.json exists, search the graph for matching nodes
   and return their source directories + neighbors (fast, precise).
2. Filesystem fallback: grep for domain terms across the codebase (slower, noisier).

Usage:
    python scope.py "Add MS Teams notifications for metric alerts" [codebase_root]
    python scope.py --terms "AlertRule,MSTeams,notification,metric" [codebase_root]
"""

import json
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path
from typing import Optional


def load_graph(graph_path: Path) -> Optional[dict]:
    if graph_path.exists():
        with open(graph_path) as f:
            return json.load(f)
    return None


def extract_terms_from_requirement(requirement: str) -> list[str]:
    """Extract likely domain terms from a natural language requirement."""
    stop = {
        "the", "a", "an", "is", "are", "was", "were", "be", "been", "being",
        "have", "has", "had", "do", "does", "did", "will", "would", "could",
        "should", "may", "might", "shall", "can", "need", "dare", "ought",
        "used", "to", "of", "in", "for", "on", "with", "at", "by", "from",
        "as", "into", "through", "during", "before", "after", "above", "below",
        "between", "out", "off", "over", "under", "again", "further", "then",
        "once", "that", "this", "these", "those", "i", "me", "my", "we", "our",
        "you", "your", "it", "its", "add", "new", "make", "create", "build",
        "implement", "want", "like", "use", "using", "when", "how", "what",
        "which", "where", "who", "and", "or", "but", "not", "no", "all",
        "each", "every", "both", "few", "more", "most", "other", "some",
    }
    words = re.findall(r'[A-Za-z][a-z]*(?:[A-Z][a-z]*)*', requirement)
    terms = []
    for w in words:
        # Split CamelCase
        parts = re.findall(r'[A-Z][a-z]+|[a-z]+', w)
        for p in parts:
            if p.lower() not in stop and len(p) > 2:
                terms.append(p.lower())
    # Also grab multi-word phrases that look like identifiers
    identifiers = re.findall(r'[A-Z][a-zA-Z]+', requirement)
    for ident in identifiers:
        terms.append(ident.lower())
    # Deduplicate preserving order
    seen = set()
    unique = []
    for t in terms:
        if t not in seen:
            seen.add(t)
            unique.append(t)
    return unique


def scope_from_graph(graph: dict, terms: list[str]) -> dict:
    """Find relevant directories by matching terms against graph nodes."""
    nodes = graph.get("nodes", [])
    edges = graph.get("links", graph.get("edges", []))

    # Score nodes by term matches
    node_scores = {}
    for node in nodes:
        label = (node.get("label") or node.get("id") or "").lower()
        source = (node.get("source_file") or "").lower()
        score = 0
        for term in terms:
            if term in label:
                score += 3
            if term in source:
                score += 1
        if score > 0:
            node_scores[node.get("id")] = {
                "score": score,
                "source_file": node.get("source_file", ""),
                "label": node.get("label", node.get("id")),
            }

    # Get neighbor nodes (one hop)
    neighbors_of_matched = set()
    matched_ids = set(node_scores.keys())
    for e in edges:
        s, t = e.get("source"), e.get("target")
        if s in matched_ids:
            neighbors_of_matched.add(t)
        if t in matched_ids:
            neighbors_of_matched.add(s)

    # Extract directories from matched + neighbor nodes
    node_map = {n.get("id"): n for n in nodes}
    dir_scores = Counter()

    for nid, info in node_scores.items():
        sf = info["source_file"]
        if sf:
            d = str(Path(sf).parent)
            dir_scores[d] += info["score"]

    neighbor_dirs = Counter()
    for nid in neighbors_of_matched:
        if nid in node_map:
            sf = node_map[nid].get("source_file", "")
            if sf:
                d = str(Path(sf).parent)
                neighbor_dirs[d] += 1

    return {
        "primary": dir_scores.most_common(10),
        "touches": neighbor_dirs.most_common(10),
        "matched_nodes": len(node_scores),
        "neighbor_nodes": len(neighbors_of_matched),
    }


def scope_from_filesystem(root: Path, terms: list[str]) -> dict:
    """Fallback: grep for terms in the filesystem."""
    pattern = "\\|".join(terms[:8])  # Limit to avoid grep explosion
    try:
        result = subprocess.run(
            ["grep", "-rl", pattern, str(root),
             "--include=*.py", "--include=*.ts", "--include=*.tsx",
             "--include=*.go", "--include=*.rs", "--include=*.java"],
            capture_output=True, text=True, timeout=30
        )
        files = result.stdout.strip().split("\n") if result.stdout.strip() else []
    except (subprocess.TimeoutExpired, FileNotFoundError):
        files = []

    dir_scores = Counter()
    for f in files:
        d = str(Path(f).parent)
        dir_scores[d] += 1

    return {
        "primary": dir_scores.most_common(10),
        "touches": [],
        "matched_nodes": 0,
        "neighbor_nodes": 0,
    }


def count_files(directory: Path) -> int:
    """Count source files in a directory."""
    if not directory.exists():
        return 0
    count = 0
    for ext in ("*.py", "*.ts", "*.tsx", "*.go", "*.rs", "*.java"):
        count += len(list(directory.rglob(ext)))
    return count


def main():
    if len(sys.argv) < 2:
        print("Usage: python scope.py <requirement> [codebase_root]")
        print('       python scope.py --terms "term1,term2" [codebase_root]')
        sys.exit(1)

    if sys.argv[1] == "--terms":
        terms = sys.argv[2].split(",")
        root = Path(sys.argv[3]) if len(sys.argv) > 3 else Path(".")
    else:
        requirement = sys.argv[1]
        root = Path(sys.argv[2]) if len(sys.argv) > 2 else Path(".")
        terms = extract_terms_from_requirement(requirement)

    print(f"Domain terms: {', '.join(terms[:10])}")

    graph_path = Path("graphify-out/graph.json")
    graph = load_graph(graph_path)

    if graph:
        print(f"Using existing graph ({len(graph.get('nodes', []))} nodes)")
        scope = scope_from_graph(graph, terms)
    else:
        print(f"No graph found, scanning filesystem at {root}")
        scope = scope_from_filesystem(root, terms)

    print(f"\nMatched: {scope['matched_nodes']} nodes, {scope['neighbor_nodes']} neighbors")
    print("\nPrimary directories:")
    for d, score in scope["primary"][:7]:
        file_count = count_files(Path(d))
        print(f"  {d}  (score: {score}, ~{file_count} files)")

    if scope["touches"]:
        print("\nTouches (dependencies):")
        for d, score in scope["touches"][:5]:
            if d not in dict(scope["primary"]):
                file_count = count_files(Path(d))
                print(f"  {d}  (edges: {score}, ~{file_count} files)")

    # Output recommended scope as JSON for programmatic use
    recommended = [d for d, _ in scope["primary"][:5]]
    touched = [d for d, _ in scope["touches"][:3] if d not in set(recommended)]
    output = {
        "terms": terms[:10],
        "primary_dirs": recommended,
        "dependency_dirs": touched,
        "source": "graph" if graph else "filesystem",
    }
    Path("graphify-out").mkdir(exist_ok=True)
    Path("graphify-out/.scope.json").write_text(json.dumps(output, indent=2))
    print(f"\nScope written to graphify-out/.scope.json")


if __name__ == "__main__":
    main()
