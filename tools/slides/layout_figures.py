"""강의 슬라이드에 그릴 네트워크 그림의 노드 좌표를 계산해 figures.json으로 저장합니다.

    python3 tools/slides/layout_figures.py

networkx가 필요합니다. 좌표는 0~1 범위로 정규화합니다.
"""
import csv
import json
import os

import networkx as nx

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))


def read(path):
    with open(os.path.join(ROOT, path), encoding="utf-8") as f:
        return list(csv.DictReader(f))


def figure(nodes_file, edges_file, group_col, directed=False, seed=7, bipartite_group=None):
    nodes = read(nodes_file)
    edges = read(edges_file)
    G = nx.DiGraph() if directed else nx.Graph()
    for n in nodes:
        G.add_node(n["Id"])
    for e in edges:
        G.add_edge(e["Source"], e["Target"], weight=float(e.get("Weight") or 1))
    if bipartite_group:
        top = [n["Id"] for n in nodes if n[group_col] == bipartite_group]
        pos = nx.bipartite_layout(G, top, align="vertical")
    else:
        # 노드가 서로 가장 덜 겹치는 배치를 고른다
        import itertools
        best = None
        for sd in range(40):
            cand = nx.spring_layout(G.to_undirected(), seed=sd, k=1.6, iterations=500)
            xs_ = [p[0] for p in cand.values()]; ys_ = [p[1] for p in cand.values()]
            sx = (max(xs_) - min(xs_)) or 1; sy = (max(ys_) - min(ys_)) or 1
            score = min(((cand[a][0] - cand[b][0]) / sx * 1.6) ** 2 + ((cand[a][1] - cand[b][1]) / sy) ** 2
                        for a, b in itertools.combinations(cand, 2))
            if best is None or score > best[0]:
                best = (score, cand)
        pos = best[1]
    xs = [p[0] for p in pos.values()]
    ys = [p[1] for p in pos.values()]
    nx_ = lambda v, lo, hi: (v - lo) / (hi - lo) if hi > lo else 0.5
    deg = dict(G.degree(weight="weight")) if directed else dict(G.degree())
    if directed:
        deg = dict(G.in_degree(weight="weight"))
    return {
        "directed": directed,
        "labelSide": "right" if bipartite_group else "below",
        "nodes": [{"id": n["Id"], "label": n["Label"], "group": n[group_col],
                   "x": round(nx_(pos[n["Id"]][0], min(xs), max(xs)), 3),
                   "y": round(nx_(pos[n["Id"]][1], min(ys), max(ys)), 3),
                   "size": deg.get(n["Id"], 0)} for n in nodes],
        "edges": [{"s": e["Source"], "t": e["Target"], "w": float(e.get("Weight") or 1)} for e in edges],
    }


if __name__ == "__main__":
    out = {
        "event": figure("data/sample/event_nodes.csv", "data/sample/event_edges.csv", "기관유형"),
        "pass": figure("data/sample/pass_nodes.csv", "data/sample/pass_edges.csv", "포지션", directed=True, seed=3),
        "program": figure("data/sample/program_nodes.csv", "data/sample/program_edges.csv", "노드유형", bipartite_group="지원사업"),
    }
    with open(os.path.join(os.path.dirname(__file__), "figures.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print({k: len(v["nodes"]) for k, v in out.items()})
