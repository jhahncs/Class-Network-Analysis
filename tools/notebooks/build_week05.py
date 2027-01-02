"""5주차 Colab 실습 노트북(weeks/week05/lab.ipynb)을 만듭니다.

    python3 tools/notebooks/build_week05.py

nbformat이 필요합니다. 노트북 내용을 고칠 때는 이 파일을 고친 뒤 다시 실행합니다.
"""
import os

import nbformat as nbf

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT = os.path.join(ROOT, "weeks", "week05", "lab.ipynb")

md = nbf.v4.new_markdown_cell
code = nbf.v4.new_code_cell

cells = [
    md("""# 5주차 실습: 데이터 정제, 이분 네트워크 투영, Gephi 파일 만들기

네트워크 분석 · 제주대학교 경영대학원

이번 주에는 지저분한 업무 표를 **분석할 수 있는 엣지 리스트**로 바꾸고, **첫 네트워크 v1 파일**(Gephi용 GEXF)을 만듭니다. 4주차처럼 셀을 위에서부터 차례로 실행하고, 설정 셀만 바꿔 내 데이터에 씁니다.

| 순서 | 하는 일 |
|---|---|
| 0 | 준비 |
| 1 | 정제: 표기 통일, 빈칸·중복 지우기, 기간 정하기 (정제 일지 남기기) |
| 2 | 이분 네트워크 만들기: 기업–지원사업 |
| 3 | 투영: 기업끼리, 지원사업끼리 네트워크로 바꾸기 |
| 4 | 협력 기록 정리: 방향 없는 쌍 합치기, 자기 연결 지우기 |
| 5 | 속성 붙여 Gephi 파일로 내보내기 |
| 6 | 큰 데이터로 해 보기, 내 데이터로 바꾸기 |

예시 데이터는 모두 수업용 **가상 데이터**입니다."""),
    md("## 0. 준비"),
    code("""import re
import pandas as pd
import networkx as nx
from networkx.algorithms import bipartite
import matplotlib.pyplot as plt

try:
    import koreanize_matplotlib  # noqa: F401
except ImportError:
    try:
        import subprocess, sys
        subprocess.run([sys.executable, "-m", "pip", "install", "-q", "koreanize-matplotlib"], check=True)
        import koreanize_matplotlib  # noqa: F401
    except Exception:
        print("한글 글꼴을 설치하지 못했습니다. 그림의 한글이 네모로 보일 수 있지만 표와 파일은 정상입니다.")

DATA_URL = "https://raw.githubusercontent.com/jhahncs/Class-Network-Analysis/HEAD/data/"

def read_csv(name):
    \"\"\"수업 저장소의 예시 파일을 읽습니다. 같은 폴더에 파일이 있으면 그것을 먼저 씁니다.\"\"\"
    import os
    for local in (os.path.basename(name), os.path.join("data", name), os.path.join("..", "..", "data", name)):
        if os.path.exists(local):
            return pd.read_csv(local, dtype=str)
    return pd.read_csv(DATA_URL + name, dtype=str)

LOG = []   # 정제 일지: 단계마다 몇 행이 남았는지 적어 둡니다
def log(step, df):
    LOG.append((step, len(df)))
    print(f"{step}: {len(df)}행")

print("준비 완료")"""),
    md("""### 핵심 함수

- `clean_name`: 이름 앞뒤 공백, 가운데 띄어쓰기, `(주)`·`㈜` 같은 법인 표기를 지웁니다.
- `bipartite_edges`: 행위자–대상 표를 같은 쌍끼리 합쳐 `Weight`(횟수)를 셉니다.
- `project`: 이분 네트워크를 한쪽 노드끼리의 네트워크로 바꿉니다(투영). 함께 참여한 대상 수가 `Weight`가 됩니다.
- `undirected_pairs`: 방향 없는 관계에서 A–B와 B–A를 한 쌍으로 합치고 자기 연결(A–A)을 지웁니다."""),
    code("""def clean_name(s):
    if pd.isna(s):
        return ""
    s = str(s)
    s = re.sub(r"\\(주\\)|㈜|주식회사", "", s)   # 법인 표기
    s = re.sub(r"\\s+", "", s)                  # 모든 공백
    return s


def bipartite_edges(df, actor, target):
    e = df.groupby([actor, target]).size().reset_index(name="Weight")
    e = e.rename(columns={actor: "Source", target: "Target"})
    e["Type"] = "Undirected"
    return e[["Source", "Target", "Type", "Weight"]]


def project(edges, side="Source", min_weight=1):
    \"\"\"이분 엣지 리스트를 한쪽(Source 또는 Target) 노드끼리 투영한다.\"\"\"
    B = nx.Graph()
    B.add_nodes_from(edges["Source"], bipartite=0)
    B.add_nodes_from(edges["Target"], bipartite=1)
    B.add_edges_from(zip(edges["Source"], edges["Target"]))
    keep = set(edges[side])
    P = bipartite.weighted_projected_graph(B, keep)
    out = pd.DataFrame([(a, b, d["weight"]) for a, b, d in P.edges(data=True)], columns=["Source", "Target", "Weight"])
    out[["Source", "Target"]] = pd.DataFrame(out[["Source", "Target"]].apply(sorted, axis=1).tolist(), index=out.index)
    out["Type"] = "Undirected"
    out = out[out["Weight"] >= min_weight]
    return out.sort_values(["Weight", "Source"], ascending=[False, True]).reset_index(drop=True)[["Source", "Target", "Type", "Weight"]], P


def undirected_pairs(df, a, b, w=None):
    d = df.copy()
    d[a], d[b] = d[a].map(clean_name), d[b].map(clean_name)
    loops = d[d[a] == d[b]]
    d = d[d[a] != d[b]]
    d[["Source", "Target"]] = pd.DataFrame(d[[a, b]].apply(sorted, axis=1).tolist(), index=d.index)
    d["Weight"] = d[w].astype(float) if w else 1.0
    out = d.groupby(["Source", "Target"], as_index=False)["Weight"].sum()
    out["Type"] = "Undirected"
    return out[["Source", "Target", "Type", "Weight"]], loops


def draw(G, title, color_attr=None, seed=7):
    plt.figure(figsize=(9, 7))
    pos = nx.spring_layout(G, seed=seed, k=0.8)
    deg = dict(G.degree(weight="weight"))
    groups = sorted({G.nodes[n].get(color_attr, "") for n in G}) if color_attr else [""]
    palette = ["#0E7C7B", "#F2A541", "#E4572E", "#3D5A80", "#5B8E7D", "#8E6C8A"]
    colors = [palette[groups.index(G.nodes[n].get(color_attr, "")) % len(palette)] if color_attr else palette[0] for n in G]
    widths = [0.5 + 1.2 * G[u][v].get("weight", 1) for u, v in G.edges]
    nx.draw_networkx_edges(G, pos, width=widths, alpha=0.4)
    nx.draw_networkx_nodes(G, pos, node_size=[200 + 120 * deg[n] for n in G], node_color=colors, alpha=0.9)
    family = plt.rcParams["font.family"]
    family = family[0] if isinstance(family, list) else family
    nx.draw_networkx_labels(G, pos, font_size=9, font_family=family)
    if color_attr:
        for g, c in zip(groups, palette):
            plt.scatter([], [], color=c, label=g)
        plt.legend(loc="lower left", frameon=False)
    plt.title(title)
    plt.axis("off")
    plt.show()

print("함수 준비 완료")"""),
    md("""## 1. 정제

**상황:** 지원사업 선정 기록을 여러 담당자가 몇 해에 걸쳐 입력했습니다. 같은 기업이 `(주)기업07`, `기업 10`, `기업14 `처럼 다르게 적혀 있고, 같은 줄이 두 번 들어간 곳, 기업명이 빈 줄, 분석 기간(2023~2026년) 밖의 줄이 섞여 있습니다.

정제 단계마다 몇 행이 남는지 **정제 일지**에 적습니다. 보고서의 "데이터" 절에 그대로 씁니다."""),
    code("""raw = read_csv("sample/selection_messy.csv")
log("원자료", raw)
raw.head(10)"""),
    md("### 1-1. 표기 확인하기: 고치기 전의 기업명 목록"),
    code("""sorted(raw["기업명"].dropna().unique())"""),
    md("### 1-2. 표기 통일"),
    code("""df = raw.copy()
df["기업명"] = df["기업명"].map(clean_name)
df["사업명"] = df["사업명"].map(clean_name)
print("서로 다른 기업명:", raw["기업명"].nunique(), "→", df.loc[df["기업명"] != "", "기업명"].nunique())
sorted(df["기업명"].unique())"""),
    md("""`clean_name`이 못 잡는 표기(줄임말, 오타)는 사전으로 바로잡습니다. 이 예시에는 없지만, 내 데이터에서는 가나다순 목록을 보고 채웁니다."""),
    code("""RENAME = {}   # 예: {"제주A기업": "기업01"}
df["기업명"] = df["기업명"].replace(RENAME)"""),
    md("### 1-3. 빈칸과 중복 지우기"),
    code("""df = df[df["기업명"] != ""]
log("빈 기업명 지운 뒤", df)
dups = df[df.duplicated(keep=False)]
display(dups)
df = df.drop_duplicates()
log("완전히 같은 줄 지운 뒤", df)"""),
    md("""**생각해 보기:** 같은 기업이 같은 해 같은 사업에 두 번 적힌 것은 입력 실수일까요, 두 번 선정된 것일까요? 업무 담당자에게 확인할 일입니다. 이 실습에서는 입력 실수로 보고 지웁니다."""),
    md("### 1-4. 분석 기간 정하기"),
    code("""START, END = 2023, 2026
df["연도"] = df["연도"].astype(int)
print("기간 밖:", df[(df["연도"] < START) | (df["연도"] > END)].shape[0], "행")
df = df[(df["연도"] >= START) & (df["연도"] <= END)]
log(f"{START}~{END}년만 남긴 뒤", df)
pd.DataFrame(LOG, columns=["단계", "남은 행"])"""),
    md("## 2. 이분 네트워크: 기업–지원사업"),
    code("""bi = bipartite_edges(df, "기업명", "사업명")
print("기업", bi["Source"].nunique(), "곳, 지원사업", bi["Target"].nunique(), "개, 링크", len(bi), "개")
bi.sort_values("Weight", ascending=False).head(8)"""),
    md("""`Weight`는 같은 기업이 같은 사업에 선정된 횟수(해 수)입니다. 2회 이상인 기업은 그 사업에 꾸준히 참여한 기업입니다."""),
    md("""## 3. 투영: 기업끼리, 지원사업끼리

**투영**은 이분 네트워크에서 한쪽 노드만 남기고, 같은 대상을 공유하는 노드끼리 잇는 것입니다.

- 기업 투영: 같은 지원사업에 선정된 적이 있는 기업끼리 연결. `Weight` = 함께 참여한 지원사업 수
- 사업 투영: 같은 기업이 선정된 지원사업끼리 연결. `Weight` = 두 사업에 모두 선정된 기업 수"""),
    code("""firm_edges, P_firm = project(bi, side="Source")
print("기업 투영: 노드", P_firm.number_of_nodes(), "개, 링크", len(firm_edges), "개, 밀도", round(nx.density(P_firm), 2))
firm_edges.head(8)"""),
    code("""prog_edges, P_prog = project(bi, side="Target")
print("사업 투영: 노드", P_prog.number_of_nodes(), "개, 링크", len(prog_edges), "개")
prog_edges"""),
    md("""**생각해 보기**

- 사업 투영에서 가장 굵은 연결은 어느 두 사업인가요? 같은 기업이 두 사업을 이어서 받는다면, 기관은 두 사업을 어떻게 연계할 수 있을까요?
- 기업 투영에서는 한 사업에 선정된 기업끼리 **모두** 연결됩니다. 선정 기업이 많은 사업 하나가 링크를 많이 만듭니다(4주차의 쌍 폭발과 같은 이유)."""),
    md("### 3-1. 필터: 두 번 이상 같은 사업을 함께 받은 기업만"),
    code("""firm2, P_firm2 = project(bi, side="Source", min_weight=2)
print("Weight 2 이상:", len(firm2), "개 링크")
firm2"""),
    md("""## 4. 협력 기록 정리: 방향 없는 쌍과 자기 연결

기업 간 공동사업 기록은 입력한 사람에 따라 `기업01, 기업09`로도, `기업09, 기업01`로도 적힙니다. 방향이 없는 관계이므로 한 쌍으로 합쳐야 합니다. 또 `기업04, 기업04`처럼 자기 자신과 연결된 줄(자기 연결)은 입력 실수일 가능성이 높습니다."""),
    code("""collab_raw = read_csv("sample/collab_messy.csv")
log("협력 원자료", collab_raw)
collab, loops = undirected_pairs(collab_raw, "기업A", "기업B", w="공동사업수")
print("자기 연결로 지운 줄:")
display(loops)
log("쌍 합친 협력 링크", collab)
collab.sort_values("Weight", ascending=False)"""),
    md("## 5. 속성 붙여 Gephi 파일로 내보내기"),
    code("""attrs = df.drop_duplicates("기업명").set_index("기업명")["업종"].to_dict()
G = nx.Graph()
for _, r in firm_edges.iterrows():
    G.add_edge(r["Source"], r["Target"], weight=float(r["Weight"]))
nx.set_node_attributes(G, {n: attrs.get(n, "") for n in G}, "업종")
nx.set_node_attributes(G, {n: n for n in G}, "label")
draw(G, "같은 지원사업을 받은 기업 네트워크 (가상 데이터)", color_attr="업종")"""),
    code("""nodes = pd.DataFrame({"Id": list(G.nodes), "Label": list(G.nodes), "업종": [G.nodes[n]["업종"] for n in G]})
nodes.to_csv("v1_nodes.csv", index=False, encoding="utf-8-sig")
firm_edges.to_csv("v1_edges.csv", index=False, encoding="utf-8-sig")
nx.write_gexf(G, "network_v1.gexf")
pd.DataFrame(LOG, columns=["단계", "남은 행"]).to_csv("cleaning_log.csv", index=False, encoding="utf-8-sig")
print("저장 완료: v1_nodes.csv, v1_edges.csv, network_v1.gexf, cleaning_log.csv")

try:
    from google.colab import files
    for f in ["v1_nodes.csv", "v1_edges.csv", "network_v1.gexf", "cleaning_log.csv"]:
        files.download(f)
except ImportError:
    pass"""),
    md("""## 6. 큰 데이터로 해 보기: 기업 60곳, 지원사업 10개

분야별 예시 데이터 `fields/startup/startup_selection_raw.csv`(2023~2026년 선정 기록 192행)로 같은 과정을 돌립니다. 이 파일은 이미 코드로 정리되어 있어 정제 단계가 짧습니다."""),
    code("""big = read_csv("fields/startup/startup_selection_raw.csv").drop_duplicates()
big_bi = bipartite_edges(big, "기업ID", "사업ID")
big_firm, P_big = project(big_bi, side="Source")
print("이분 링크", len(big_bi), "개 → 기업 투영 링크", len(big_firm), "개, 밀도", round(nx.density(P_big), 2))
for w in (2, 3):
    print(f"Weight {w} 이상:", (big_firm["Weight"] >= w).sum(), "개")"""),
    md("""기업 투영은 밀도가 높아 그림이 털뭉치처럼 보입니다. 필터를 걸거나, 6주차에 Gephi에서 크기·색·필터로 핵심만 남깁니다."""),
    md("""## 7. 내 데이터로 바꾸기

"참여" 모양의 표(한 줄에 행위자 하나, 대상 하나)라면 설정 셀만 바꿔 같은 과정을 돌립니다. 3주차 체크리스트대로 가명 처리한 파일만 올립니다."""),
    code("""# (선택) Colab에서 파일 올리기
try:
    from google.colab import files
    uploaded = files.upload()
except ImportError:
    print("Colab이 아닌 곳에서는 파일을 같은 폴더에 두면 됩니다.")"""),
    code("""# ▼ 설정: 내 데이터에 맞게 바꿉니다
MY_FILE = "sample/selection_messy.csv"   # 올린 파일은 파일 이름만 (예: "my_data.csv")
ACTOR = "기업명"       # 행위자 열 (기업, 이용자, 참가자, 농가)
TARGET = "사업명"      # 대상 열 (지원사업, 도서, 세션, 작물)
YEAR_COL = "연도"      # 기간을 거를 열이 없으면 None
START, END = 2023, 2026
SIDE = "Source"        # 투영할 쪽: 행위자끼리 "Source", 대상끼리 "Target"
MIN_WEIGHT = 1

my = read_csv(MY_FILE)
LOG = []
log("원자료", my)
my[ACTOR], my[TARGET] = my[ACTOR].map(clean_name), my[TARGET].map(clean_name)
my = my[(my[ACTOR] != "") & (my[TARGET] != "")].drop_duplicates()
log("빈칸·중복 지운 뒤", my)
if YEAR_COL:
    my = my[pd.to_numeric(my[YEAR_COL], errors="coerce").between(START, END)]
    log(f"{START}~{END}년", my)
my_bi = bipartite_edges(my, ACTOR, TARGET)
my_edges, P_my = project(my_bi, side=SIDE, min_weight=MIN_WEIGHT)
print("투영 네트워크: 노드", P_my.number_of_nodes(), "개, 링크", len(my_edges), "개")
nx.write_gexf(P_my, "my_network_v1.gexf")
my_edges.to_csv("my_v1_edges.csv", index=False, encoding="utf-8-sig")
pd.DataFrame(LOG, columns=["단계", "남은 행"])"""),
    md("""## 정리

- 정제는 **표기 통일 → 빈칸·중복 → 기간·경계** 순서로, 단계마다 남은 행 수를 정제 일지에 적습니다.
- 투영은 이분 네트워크를 한쪽 노드끼리 잇습니다. 정보가 줄어들고(누가 어떤 사업을 함께 받았는지는 사라짐), 큰 묶음이 링크를 많이 만듭니다.
- 방향 없는 관계는 쌍의 앞뒤를 정렬해 합치고, 자기 연결은 지웁니다.
- 결과를 GEXF로 저장하면 6주차 Gephi 시각화에 바로 씁니다. 이것이 **M5의 네트워크 v1 파일**입니다."""),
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
