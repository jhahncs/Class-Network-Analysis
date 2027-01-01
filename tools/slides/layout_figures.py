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
    return _from_lists(read(nodes_file), read(edges_file), group_col, directed, seed, bipartite_group)


def _from_lists(nodes, edges, group_col, directed=False, seed=7, bipartite_group=None, layout_weight="weight", tries=40, fixed_pos=None):
    G = nx.DiGraph() if directed else nx.Graph()
    for n in nodes:
        G.add_node(n["Id"])
    for e in edges:
        G.add_edge(e["Source"], e["Target"], weight=float(e.get("Weight") or 1))
    if fixed_pos:
        pos = {k: tuple(v) for k, v in fixed_pos.items()}
    elif bipartite_group:
        top = [n["Id"] for n in nodes if n[group_col] == bipartite_group]
        pos = nx.bipartite_layout(G, top, align="vertical")
    else:
        # 노드가 서로 가장 덜 겹치는 배치를 고른다
        import itertools
        best = None
        for sd in range(tries):
            cand = nx.spring_layout(G.to_undirected(), seed=sd, k=1.6, iterations=500, weight=layout_weight)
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


def cooccurrence_figure(raw_file, id_col, item_col, sep, groups, min_weight=1, fixed_pos=None):
    """한 칸에 여러 이름이 든 원자료에서 동시출현 그림을 만든다 (4주차)."""
    import itertools
    from collections import Counter
    cnt = Counter()
    for r in read(raw_file):
        items = sorted({x.strip() for x in r[item_col].split(sep) if x.strip()})
        for a, b in itertools.combinations(items, 2):
            cnt[(a, b)] += 1
    names = sorted({n for pair in cnt for n in pair})
    return _from_lists([{"Id": n, "Label": n, "g": groups.get(n, "기타")} for n in names],
                       [{"Source": a, "Target": b, "Weight": w} for (a, b), w in cnt.items() if w >= min_weight], "g",
                       layout_weight=None, tries=400, fixed_pos=fixed_pos)


def survey_figure(raw_file, groups):
    """협력 설문 응답(응답기관 → 협력기관1~3)에서 방향 있는 그림을 만든다 (4주차)."""
    edges, names = [], set()
    for r in read(raw_file):
        for k, w in (("협력기관1", 3), ("협력기관2", 2), ("협력기관3", 1)):
            t = (r.get(k) or "").strip()
            if t:
                edges.append({"Source": r["응답기관"], "Target": t, "Weight": w})
                names |= {r["응답기관"], t}
    nodes = [{"Id": n, "Label": n, "g": "응답함" if n in groups else "응답 안 함"} for n in sorted(names)]
    return _from_lists(nodes, edges, "g", directed=True)


def selection_figures():
    """5주차: 지저분한 선정 기록을 정제해 이분 그림과 기업 투영 그림을 만든다."""
    import re
    from collections import Counter
    from networkx.algorithms import bipartite as bp
    clean = lambda x: re.sub(r"\s+", "", re.sub(r"\(주\)|㈜", "", x or ""))
    rows, ind = set(), {}
    for r in read("data/sample/selection_messy.csv"):
        c = clean(r["기업명"])
        if c and 2023 <= int(r["연도"]) <= 2026:
            rows.add((r["연도"], r["사업명"], c))
            ind[c] = r["업종"]
    bi = Counter((c, p) for _, p, c in rows)
    firms, progs = sorted({c for c, _ in bi}), sorted({p for _, p in bi})
    nodes = [{"Id": c, "Label": c, "g": "기업"} for c in firms] + [{"Id": p, "Label": p, "g": "지원사업"} for p in progs]
    edges = [{"Source": c, "Target": p, "Weight": w} for (c, p), w in bi.items()]
    fig_bi = _from_lists(nodes, edges, "g", bipartite_group="지원사업")
    B = nx.Graph(); B.add_edges_from(bi)
    P = bp.weighted_projected_graph(B, firms)
    # 빽빽한 투영은 업종 순으로 원 위에 둔다 (라벨이 겹치지 않게)
    import math
    order = sorted(firms, key=lambda c: (ind[c], c))
    circle = {c: (0.5 + 0.5 * math.cos(2 * math.pi * i / len(order)), 0.5 + 0.5 * math.sin(2 * math.pi * i / len(order)))
              for i, c in enumerate(order)}
    fig_p = _from_lists([{"Id": c, "Label": c, "g": ind[c]} for c in firms],
                        [{"Source": a, "Target": b, "Weight": d["weight"]} for a, b, d in P.edges(data=True)], "g",
                        fixed_pos=circle)
    return fig_bi, fig_p


if __name__ == "__main__":
    SEL = selection_figures()
    out = {
        "event": figure("data/sample/event_nodes.csv", "data/sample/event_edges.csv", "기관유형"),
        "pass": figure("data/sample/pass_nodes.csv", "data/sample/pass_edges.csv", "포지션", directed=True, seed=3),
        "program": figure("data/sample/program_nodes.csv", "data/sample/program_edges.csv", "노드유형", bipartite_group="지원사업"),
        "keywords": cooccurrence_figure("data/sample/book_keywords_raw.csv", "도서ID", "주제어", ";", {
            **{k: "경영" for k in ["재무", "조직", "전략", "마케팅"]},
            **{k: "데이터" for k in ["데이터", "데이터베이스", "시각화", "머신러닝", "통계"]},
            **{k: "관광" for k in ["관광", "서비스", "제주"]},
            **{k: "농업" for k in ["스마트팜", "작물", "유통"]}},
            # 분야별 무리가 겹치지 않게 손으로 둔 배치 (데이터가 가운데서 무리를 잇는다)
            fixed_pos={"서비스": (0.0, 0.97), "관광": (0.2, 1.0), "제주": (0.1, 0.72),
                       "데이터": (0.45, 0.68), "시각화": (0.66, 0.92), "머신러닝": (0.84, 0.75),
                       "통계": (1.0, 1.0), "데이터베이스": (0.98, 0.55),
                       "마케팅": (0.38, 0.36), "전략": (0.22, 0.12), "조직": (0.08, 0.38), "재무": (0.0, 0.05),
                       "스마트팜": (0.7, 0.36), "유통": (0.56, 0.08), "작물": (0.88, 0.1)}),
        "sel_bipartite": SEL[0],
        "sel_firms": SEL[1],
        "survey": survey_figure("data/sample/collab_survey_raw.csv",
                                {r["응답기관"] for r in read("data/sample/collab_survey_raw.csv")}),
    }
    # 이미 있는 그림의 좌표는 그대로 둔다 (networkx 버전에 따라 배치가 달라져 지난 주차 슬라이드가 바뀌지 않게)
    path = os.path.join(os.path.dirname(__file__), "figures.json")
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            old = json.load(f)
        out.update({k: v for k, v in old.items() if k in out})
    with open(path, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print({k: len(v["nodes"]) for k, v in out.items()})
