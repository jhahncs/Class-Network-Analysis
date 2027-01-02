"""6주차 Colab 보조 노트북(weeks/week06/lab.ipynb)을 만듭니다.

    python3 tools/notebooks/build_week06.py

6주차 실습은 Gephi가 중심입니다. 이 노트북은 (1) 같은 데이터로 오해를 부르는 그림과 읽히는 그림을 나란히 비교하고,
(2) Gephi를 쓸 수 없을 때 보고용 그림을 만드는 보조 도구입니다.
"""
import os

import nbformat as nbf

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT = os.path.join(ROOT, "weeks", "week06", "lab.ipynb")

md = nbf.v4.new_markdown_cell
code = nbf.v4.new_code_cell

cells = [
    md("""# 6주차 보조 노트북: 같은 네트워크, 다른 그림

네트워크 분석 · 제주대학교 경영대학원

6주차 실습은 **Gephi**로 합니다. 이 노트북은 두 가지 용도입니다.

1. 같은 데이터로 **오해를 부르는 그림**과 **읽히는 그림**을 나란히 그려, 무엇이 차이를 만드는지 봅니다.
2. Gephi가 설치되지 않는 컴퓨터에서 M6용 그림을 만드는 **대안**입니다.

예시 데이터 `data/gephi/startup_collab.gexf`는 가상 기업 60곳의 협력 네트워크입니다(링크 119개, 협력 없는 기업 5곳)."""),
    code("""import random
import pandas as pd
import networkx as nx
import matplotlib.pyplot as plt

try:
    import koreanize_matplotlib  # noqa: F401
except ImportError:
    try:
        import subprocess, sys
        subprocess.run([sys.executable, "-m", "pip", "install", "-q", "koreanize-matplotlib"], check=True)
        import koreanize_matplotlib  # noqa: F401
    except Exception:
        print("한글 글꼴을 설치하지 못했습니다. 그림의 한글이 네모로 보일 수 있습니다.")

FAMILY = plt.rcParams["font.family"]
FAMILY = FAMILY[0] if isinstance(FAMILY, list) else FAMILY
DATA_URL = "https://raw.githubusercontent.com/jhahncs/Class-Network-Analysis/HEAD/data/"

def read_gexf(name):
    import os, urllib.request
    for local in (os.path.basename(name), os.path.join("data", name), os.path.join("..", "..", "data", name)):
        if os.path.exists(local):
            return nx.read_gexf(local)
    path, _ = urllib.request.urlretrieve(DATA_URL + name, os.path.basename(name))
    return nx.read_gexf(path)

PALETTE = ["#0E7C7B", "#F2A541", "#E4572E", "#3D5A80", "#5B8E7D", "#8E6C8A", "#B0B7B8"]
print("준비 완료")"""),
    code("""G = read_gexf("gephi/startup_collab.gexf")
print("노드", G.number_of_nodes(), "링크", G.number_of_edges(), "고립", sum(1 for n in G if G.degree(n) == 0))
pd.DataFrame([{"Id": n, **d} for n, d in G.nodes(data=True)]).head()"""),
    md("""## 1. 오해를 부르는 그림

- 배치: 무작위 (가까이 있어도 아무 뜻이 없음)
- 크기: 모두 같음 (누가 중요한지 안 보임)
- 색: 노드마다 제멋대로 (색이 뜻을 갖지 않음)
- 라벨: 60개 모두 (읽을 수 없음)"""),
    code("""random.seed(1)
pos_random = {n: (random.random(), random.random()) for n in G}
plt.figure(figsize=(9, 7))
nx.draw_networkx_edges(G, pos_random, alpha=0.3)
nx.draw_networkx_nodes(G, pos_random, node_size=300, node_color=[random.choice(PALETTE) for _ in G])
nx.draw_networkx_labels(G, pos_random, labels=nx.get_node_attributes(G, "label"), font_size=7, font_family=FAMILY)
plt.title("오해를 부르는 그림 (가상 데이터)")
plt.axis("off")
plt.show()"""),
    md("""## 2. 읽히는 그림

- 배치: 힘 기반 배치(Gephi의 ForceAtlas2와 같은 원리, 여기서는 NetworkX의 spring 배치)
- 크기: 연결 정도(협력 상대 수)
- 색: 업종
- 라벨: 연결 정도 상위 5개만
- 협력 없는 기업(고립 노드)은 그림에서 빼고 제목에 몇 곳인지 적기. 고립 노드가 있으면 배치가 흩어져 나머지가 한가운데 뭉칩니다
- 제목에 **무엇을, 언제, 어떤 기준으로** 그렸는지"""),
    code("""deg = dict(G.degree())
inds = sorted({d.get("업종", "") for _, d in G.nodes(data=True)})
color = {i: PALETTE[k % len(PALETTE)] for k, i in enumerate(inds)}
isolates = [n for n in G if deg[n] == 0]
G1 = G.subgraph([n for n in G if deg[n] > 0])   # 고립 노드는 그림 밖에 따로 적는다
pos = nx.spring_layout(G1, seed=7, k=0.5, iterations=300)
top = sorted(deg, key=deg.get, reverse=True)[:5]

plt.figure(figsize=(9, 7))
nx.draw_networkx_edges(G1, pos, alpha=0.25, width=[0.5 + G1[u][v]["weight"] for u, v in G1.edges])
nx.draw_networkx_nodes(G1, pos, node_size=[40 + 40 * deg[n] for n in G1],
                       node_color=[color[G1.nodes[n].get("업종", "")] for n in G1], edgecolors="white")
nx.draw_networkx_labels(G1, pos, labels={n: G.nodes[n]["label"] for n in top}, font_size=10, font_family=FAMILY)
for i in inds:
    plt.scatter([], [], color=color[i], label=i)
plt.legend(title="업종", loc="lower left", frameon=False)
plt.title(f"기업 협력 네트워크: 원 크기 = 협력 상대 수, 색 = 업종 (가상, 협력 없는 {len(isolates)}곳 제외)")
plt.axis("off")
plt.show()
print("연결 정도 상위 5:", [(G.nodes[n]["label"], deg[n]) for n in top])"""),
    md("""**생각해 보기**

- 두 그림은 **같은 데이터**입니다. 두 번째 그림에서만 보이는 것은 무엇인가요?
- 두 번째 그림에서 기업22와 기업15는 왜 가운데에 있을까요? 가운데 있다는 것이 곧 "중요하다"는 뜻일까요? (7주차에 숫자로 확인합니다)
- 협력 없는 기업 5곳을 그림에서 뺐습니다. 보고서에서는 이 5곳을 어떻게 다뤄야 할까요?"""),
    md("""## 3. 필터로 핵심만 남기기

보고용 그림에서는 고립 노드를 따로 적고 그림에서는 빼거나, 가중치가 작은 링크를 빼서 구조를 드러냅니다. 어떤 필터를 썼는지는 그림 아래에 반드시 적습니다."""),
    code("""H = G.subgraph([n for n in G if G.degree(n) > 0])
H2 = nx.Graph([(u, v, d) for u, v, d in H.edges(data=True) if d["weight"] >= 2])
print("고립 노드 뺀 뒤:", H.number_of_nodes(), "노드,", H.number_of_edges(), "링크")
print("공동사업 2건 이상만:", H2.number_of_nodes(), "노드,", H2.number_of_edges(), "링크")
for n in H2:
    H2.nodes[n].update(G.nodes[n])
pos2 = nx.spring_layout(H2, seed=3, k=0.6)
d2 = dict(H2.degree())
plt.figure(figsize=(9, 7))
nx.draw_networkx_edges(H2, pos2, alpha=0.4, width=[H2[u][v]["weight"] for u, v in H2.edges])
nx.draw_networkx_nodes(H2, pos2, node_size=[100 + 120 * d2[n] for n in H2],
                       node_color=[color[H2.nodes[n].get("업종", "")] for n in H2], edgecolors="white")
nx.draw_networkx_labels(H2, pos2, labels={n: H2.nodes[n]["label"] for n in H2 if d2[n] >= 3}, font_size=9, font_family=FAMILY)
plt.title("공동사업 2건 이상인 협력만 (가상 데이터)")
plt.axis("off")
plt.show()"""),
    md("""## 4. 내 네트워크로 그리고 저장하기

5주차에 만든 `network_v1.gexf`(또는 `my_network_v1.gexf`)를 왼쪽 파일 창에 올리고 설정을 바꿔 실행합니다. `COLOR_ATTR`는 노드 속성 이름(예: `업종`)이고, 없으면 `None`으로 둡니다."""),
    code("""# ▼ 설정
MY_FILE = "gephi/startup_collab.gexf"   # 올린 파일은 파일 이름만 (예: "network_v1.gexf")
COLOR_ATTR = "업종"
TOP_LABELS = 5
TITLE = "내 네트워크: 원 크기 = 연결 정도"

M = read_gexf(MY_FILE)
dm = dict(M.degree())
groups = sorted({str(M.nodes[n].get(COLOR_ATTR, "")) for n in M}) if COLOR_ATTR else [""]
cmap = {g: PALETTE[k % len(PALETTE)] for k, g in enumerate(groups)}
pm = nx.spring_layout(M, seed=7)
topm = sorted(dm, key=dm.get, reverse=True)[:TOP_LABELS]
fig = plt.figure(figsize=(9, 7))
nx.draw_networkx_edges(M, pm, alpha=0.3)
nx.draw_networkx_nodes(M, pm, node_size=[60 + 60 * dm[n] for n in M],
                       node_color=[cmap[str(M.nodes[n].get(COLOR_ATTR, ""))] if COLOR_ATTR else PALETTE[0] for n in M],
                       edgecolors="white")
nx.draw_networkx_labels(M, pm, labels={n: M.nodes[n].get("label", n) for n in topm}, font_size=10, font_family=FAMILY)
if COLOR_ATTR:
    for g in groups:
        plt.scatter([], [], color=cmap[g], label=g)
    plt.legend(loc="lower left", frameon=False)
plt.title(TITLE)
plt.axis("off")
fig.savefig("m6_figure.png", dpi=200, bbox_inches="tight")
plt.show()
print("저장: m6_figure.png")
try:
    from google.colab import files
    files.download("m6_figure.png")
except ImportError:
    pass"""),
]

nb = nbf.v4.new_notebook()
nb["cells"] = cells
nb["metadata"] = {
    "colab": {"provenance": [], "toc_visible": True},
    "kernelspec": {"display_name": "Python 3", "name": "python3"},
    "language_info": {"name": "python"},
}
os.makedirs(os.path.dirname(OUT), exist_ok=True)
nbf.write(nb, OUT)
print("wrote", os.path.relpath(OUT, ROOT))
