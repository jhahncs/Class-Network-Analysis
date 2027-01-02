"""분야별 예시 데이터(data/fields/)를 Gephi에서 바로 여는 GEXF 파일로 만듭니다 (6주차 실습용).

    python3 data/gephi/make_gexf.py

networkx가 필요합니다. 만든 파일은 이 폴더에 저장됩니다.
"""
import csv
import os

import networkx as nx

HERE = os.path.dirname(os.path.abspath(__file__))
FIELDS = os.path.join(HERE, "..", "fields")


def read(rel):
    with open(os.path.join(FIELDS, rel), encoding="utf-8") as f:
        return list(csv.DictReader(f))


def build(nodes_files, edges_file, directed=False, node_filter=None):
    G = nx.DiGraph() if directed else nx.Graph()
    for nf in nodes_files:
        for n in read(nf):
            if node_filter and not node_filter(n):
                continue
            attrs = {k: v for k, v in n.items() if k not in ("Id", "Label")}
            G.add_node(n["Id"], label=n["Label"], **attrs)
    for e in read(edges_file):
        if e["Source"] in G and e["Target"] in G:
            G.add_edge(e["Source"], e["Target"], weight=float(e["Weight"]))
    return G


FILES = {
    "startup_collab.gexf": (["startup/startup_nodes.csv"], "startup/startup_collab_edges.csv", False,
                            lambda n: n["노드유형"] == "기업"),
    "library_coloan.gexf": (["library/library_books.csv"], "library/library_coloan_edges.csv", False, None),
    "event_contact.gexf": (["event/event_participants.csv"], "event/event_contact_edges.csv", False, None),
    "sports_pass.gexf": (["sports/sports_players.csv"], "sports/sports_pass_edges_total.csv", True, None),
    "agri_shipment.gexf": (["agri/agri_farms.csv", "agri/agri_buyers.csv"], "agri/agri_shipment_edges.csv", True, None),
}

if __name__ == "__main__":
    for name, (nf, ef, directed, flt) in FILES.items():
        G = build(nf, ef, directed, flt)
        nx.write_gexf(G, os.path.join(HERE, name))
        iso = sum(1 for n in G if G.degree(n) == 0)
        print(f"{name}: 노드 {G.number_of_nodes()}, 링크 {G.number_of_edges()}, 고립 {iso}")
