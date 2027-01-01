"""4주차 Colab 실습 노트북(weeks/week04/lab.ipynb)을 만듭니다.

    python3 tools/notebooks/build_week04.py

nbformat이 필요합니다. 노트북 내용을 고칠 때는 이 파일을 고친 뒤 다시 실행합니다.
"""
import os

import nbformat as nbf

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT = os.path.join(ROOT, "weeks", "week04", "lab.ipynb")

md = nbf.v4.new_markdown_cell
code = nbf.v4.new_code_cell

cells = [
    md("""# 4주차 실습: 한 칸에 여러 이름이 든 표로 네트워크 만들기

네트워크 분석 · 제주대학교 경영대학원

이 노트북은 **코드를 처음부터 쓰지 않습니다.** 위에서부터 셀을 하나씩 실행하고(셀을 누르고 `Shift + Enter`), 설정 셀의 파일 이름과 열 이름만 바꿔 내 데이터에 씁니다.

| 순서 | 하는 일 |
|---|---|
| 0 | 준비: 도구 불러오기 |
| 1 | 예시 A: 행사별 참가 기관 → 기관 공동참가 네트워크 |
| 2 | 예시 B: 도서별 주제어 → 주제어 동시출현 네트워크 |
| 3 | 예시 C: 협력 기관 설문 → 방향 있는 네트워크 |
| 4 | 내 데이터로 바꾸기 |

예시 데이터는 모두 수업용 **가상 데이터**입니다."""),
    md("""## 0. 준비

아래 셀은 이 노트북에서 쓰는 도구를 불러옵니다. Colab에는 이미 설치되어 있습니다. 그림에 한글이 나오도록 한글 글꼴 도구도 설치합니다(처음 한 번, 몇 초 걸립니다)."""),
    code("""# 도구 불러오기
import itertools
from collections import Counter

import pandas as pd
import networkx as nx
import matplotlib.pyplot as plt

# 그림에 한글이 깨지지 않게 (Colab에서만 설치, 실패해도 실습은 계속됩니다)
try:
    import koreanize_matplotlib  # noqa: F401
except ImportError:
    try:
        import subprocess, sys
        subprocess.run([sys.executable, "-m", "pip", "install", "-q", "koreanize-matplotlib"], check=True)
        import koreanize_matplotlib  # noqa: F401
    except Exception:
        print("한글 글꼴을 설치하지 못했습니다. 그림의 한글이 네모로 보일 수 있지만 표와 파일은 정상입니다.")

# 예시 데이터 위치: 저장소에서 바로 읽습니다
DATA_URL = "https://raw.githubusercontent.com/jhahncs/Class-Network-Analysis/HEAD/data/sample/"

def read_csv(name):
    \"\"\"수업 저장소의 예시 파일을 읽습니다. 같은 폴더에 파일이 있으면 그것을 먼저 씁니다.\"\"\"
    import os
    for local in (name, os.path.join("data", "sample", name), os.path.join("..", "..", "data", "sample", name)):
        if os.path.exists(local):
            return pd.read_csv(local)
    return pd.read_csv(DATA_URL + name)

print("준비 완료")"""),
    md("""### 핵심 함수 세 개

아래 셀은 이번 실습의 핵심 단계를 함수로 묶어 둔 것입니다. 내용을 이해하지 않아도 실행만 하면 됩니다.

1. **펼치기 (`explode_cell`)**: 한 칸에 `,`나 `;`로 이어 적힌 이름을 한 줄에 하나씩 펼칩니다.
2. **쌍 만들기 (`cooccurrence_edges`)**: 같은 행(같은 행사, 같은 도서)에 함께 나온 이름끼리 쌍을 만들고, 몇 번 함께 나왔는지 세어 `Weight`로 둡니다.
3. **그래프 만들기 (`to_graph`)**: 엣지 리스트로 NetworkX 그래프를 만듭니다."""),
    code("""def explode_cell(df, id_col, item_col, sep=",", rename=None):
    \"\"\"한 칸에 여러 이름이 든 열을 한 줄에 하나씩 펼친다.
    rename: {"잘못된 표기": "올바른 표기"} 사전으로 표기를 통일한다.\"\"\"
    long = df[[id_col, item_col]].copy()
    long[item_col] = long[item_col].fillna("").astype(str).str.split(sep)
    long = long.explode(item_col)
    long[item_col] = long[item_col].str.strip()
    long = long[long[item_col] != ""]
    if rename:
        long[item_col] = long[item_col].replace(rename)
    return long.drop_duplicates()


def cooccurrence_edges(long, id_col, item_col, min_weight=1):
    \"\"\"같은 id에 함께 나온 이름끼리 쌍을 만들고 횟수를 Weight로 센다.\"\"\"
    counter = Counter()
    for _, group in long.groupby(id_col):
        items = sorted(set(group[item_col]))
        for a, b in itertools.combinations(items, 2):
            counter[(a, b)] += 1
    edges = pd.DataFrame([(a, b, w) for (a, b), w in counter.items()],
                         columns=["Source", "Target", "Weight"])
    edges["Type"] = "Undirected"
    edges = edges[edges["Weight"] >= min_weight]
    return edges.sort_values("Weight", ascending=False).reset_index(drop=True)[["Source", "Target", "Type", "Weight"]]


def to_graph(edges, directed=False):
    G = nx.DiGraph() if directed else nx.Graph()
    for _, r in edges.iterrows():
        G.add_edge(r["Source"], r["Target"], weight=float(r["Weight"]))
    return G


def summary(G):
    \"\"\"노드 수, 링크 수, 밀도와 연결 정도 상위 5개를 보여 준다.\"\"\"
    print(f"노드 {G.number_of_nodes()}개, 링크 {G.number_of_edges()}개, 밀도 {nx.density(G):.2f}")
    deg = dict(G.degree(weight="weight")) if not G.is_directed() else dict(G.in_degree(weight="weight"))
    top = sorted(deg.items(), key=lambda x: -x[1])[:5]
    label = "가중 연결 정도" if not G.is_directed() else "받은 링크 가중치 합"
    return pd.DataFrame(top, columns=["노드", label])


def draw(G, title, seed=7):
    plt.figure(figsize=(9, 7))
    pos = nx.spring_layout(G, seed=seed, k=0.9)
    deg = dict(G.degree(weight="weight"))
    sizes = [200 + 150 * deg[n] for n in G.nodes]
    widths = [0.5 + 1.5 * G[u][v]["weight"] for u, v in G.edges]
    nx.draw_networkx_edges(G, pos, width=widths, alpha=0.4, arrows=G.is_directed())
    nx.draw_networkx_nodes(G, pos, node_size=sizes, node_color="#0E7C7B", alpha=0.9)
    family = plt.rcParams["font.family"]
    family = family[0] if isinstance(family, list) else family
    nx.draw_networkx_labels(G, pos, font_size=9, font_family=family)
    plt.title(title)
    plt.axis("off")
    plt.show()

print("함수 준비 완료")"""),
    md("""## 1. 예시 A: 행사별 참가 기관 → 기관 공동참가 네트워크

**상황:** 기관이 1년 동안 연 행사 20회의 참가 기관 목록이 있습니다. 한 칸에 참가 기관이 쉼표로 이어 적혀 있습니다.
**질문:** 행사에 자주 함께 나오는 기관은 어디이고, 여러 기관을 잇는 중심 기관은 누구인가?"""),
    code("""events = read_csv("event_orgs_raw.csv")
events.head()"""),
    md("""### 1-1. 펼치기

한 칸에 든 기관 이름을 한 줄에 하나씩 펼칩니다. 행사 20회가 몇 줄로 늘어나는지 보세요."""),
    code("""ev_long = explode_cell(events, id_col="행사", item_col="참가기관", sep=",")
print(len(events), "행 →", len(ev_long), "행")
ev_long.head(8)"""),
    md("""### 1-2. 표기 확인하기

같은 기관이 다르게 적혀 있으면 두 노드로 갈라집니다. 기관 이름을 모두 모아 가나다순으로 보고, 이상한 표기를 찾습니다."""),
    code("""sorted(ev_long["참가기관"].unique())"""),
    md("""`창업센터 A`(띄어쓰기)와 `E투자`(줄임말)가 보입니다. 각각 `창업센터A`, `벤처투자E`와 같은 기관입니다. 사전으로 바로잡고 다시 펼칩니다."""),
    code("""RENAME = {"창업센터 A": "창업센터A", "E투자": "벤처투자E"}
ev_long = explode_cell(events, id_col="행사", item_col="참가기관", sep=",", rename=RENAME)
print("기관 수:", ev_long["참가기관"].nunique())"""),
    md("""### 1-3. 쌍 만들기

같은 행사에 함께 참가한 기관끼리 연결합니다. `Weight`는 함께 참가한 행사 수입니다."""),
    code("""ev_edges = cooccurrence_edges(ev_long, id_col="행사", item_col="참가기관")
print("링크 수:", len(ev_edges))
ev_edges.head(10)"""),
    md("""### 1-4. 그래프로 보기"""),
    code("""G_ev = to_graph(ev_edges)
display(summary(G_ev))
draw(G_ev, "행사 공동참가 기관 네트워크 (가상 데이터)")"""),
    md("""**생각해 보기**

- 가중 연결 정도가 가장 큰 기관은 어디인가요? 행사 운영에서 그 기관은 어떤 역할일까요?
- 함께 참가한 횟수(`Weight`)가 큰 쌍은 실제로 협력하는 사이일까요, 아니면 같은 행사를 자주 여는 사이일까요? **동시출현은 관계의 "기회"이지, 협력 그 자체는 아닙니다.**"""),
    md("""### 1-5. 필터: 우연한 동시출현 걸러내기

한 번 함께 나온 쌍은 우연일 수 있습니다. `min_weight=2`로 두 번 이상 함께 나온 쌍만 남기면 그림이 어떻게 달라지나요?"""),
    code("""ev_edges2 = cooccurrence_edges(ev_long, id_col="행사", item_col="참가기관", min_weight=2)
G_ev2 = to_graph(ev_edges2)
display(summary(G_ev2))
draw(G_ev2, "두 번 이상 함께 참가한 기관만 (가상 데이터)")"""),
    md("""## 2. 예시 B: 도서별 주제어 → 주제어 동시출현 네트워크

**상황:** 도서 32권의 주제어가 한 칸에 `;`로 이어 적혀 있습니다.
**질문:** 어떤 주제어들이 함께 쓰이고, 서로 다른 분야를 잇는 주제어는 무엇인가?"""),
    code("""books = read_csv("book_keywords_raw.csv")
books.head()"""),
    code("""bk_long = explode_cell(books, id_col="도서ID", item_col="주제어", sep=";")
bk_edges = cooccurrence_edges(bk_long, id_col="도서ID", item_col="주제어")
G_bk = to_graph(bk_edges)
display(summary(G_bk))
draw(G_bk, "주제어 동시출현 네트워크 (가상 데이터)", seed=3)"""),
    md("""**생각해 보기**

- 경영, 데이터, 관광, 농업 주제어가 각각 무리를 이루나요?
- 무리 사이를 잇는 주제어(예: `데이터`, `마케팅`)는 무엇인가요? 도서관이라면 이 주제어로 어떤 기획 전시나 추천 목록을 만들 수 있을까요?
- 무리 찾기는 9주차, 다리 찾기는 10주차에 숫자로 계산합니다."""),
    md("""## 3. 예시 C: 협력 기관 설문 → 방향 있는 네트워크

**상황:** 8개 기관에 "지난 3개월 업무상 가장 자주 협력한 기관을 3곳까지 적어 주세요"라고 물었습니다. 응답이 `협력기관1~3` 열에 들어 있습니다.
**바꾸는 법:** 응답 기관 → 적은 기관을 방향 있는 링크로 만듭니다. 몇 번째로 적었는지를 가중치로 쓸 수 있습니다(1순위 3점, 2순위 2점, 3순위 1점)."""),
    code("""survey = read_csv("collab_survey_raw.csv")
survey"""),
    code("""long = survey.melt(id_vars="응답기관", value_vars=["협력기관1", "협력기관2", "협력기관3"],
                   var_name="순위", value_name="협력기관")
long = long.dropna()
long = long[long["협력기관"].astype(str).str.strip() != ""]
long["Weight"] = long["순위"].map({"협력기관1": 3, "협력기관2": 2, "협력기관3": 1})
sv_edges = long.rename(columns={"응답기관": "Source", "협력기관": "Target"})[["Source", "Target", "Weight"]]
sv_edges["Type"] = "Directed"
sv_edges"""),
    code("""G_sv = to_graph(sv_edges, directed=True)
display(summary(G_sv))
draw(G_sv, "협력 기관 설문 네트워크 (가상 데이터)", seed=5)"""),
    md("""**생각해 보기**

- 많은 기관이 협력 상대로 꼽은 기관(받은 링크가 많은 기관)은 어디인가요?
- 설문에 응답하지 않은 기관은 "주는 링크"가 하나도 없습니다. 이것이 설문 네트워크의 한계입니다. 응답률을 함께 보고해야 합니다."""),
    md("""## 4. 내 데이터로 바꾸기

1. 왼쪽 **파일(폴더 아이콘)** 에 내 CSV 파일을 끌어다 놓거나, 아래 셀의 업로드를 씁니다.
2. 설정 셀에서 `MY_FILE`, `ID_COL`, `ITEM_COL`, `SEP`만 바꿉니다.
3. 나머지 셀은 그대로 실행합니다.

> 업로드 전에 3주차 체크리스트대로 이름을 코드로 바꿨는지 확인하세요. Colab에 올린 파일은 런타임이 끝나면 지워지지만, 원본 업무 데이터는 올리지 않는 것이 원칙입니다."""),
    code("""# (선택) Colab에서 파일 올리기
try:
    from google.colab import files
    uploaded = files.upload()
except ImportError:
    print("Colab이 아닌 곳에서는 파일을 같은 폴더에 두면 됩니다.")"""),
    code("""# ▼ 설정: 이 네 줄만 내 데이터에 맞게 바꿉니다
MY_FILE = "event_orgs_raw.csv"   # 내 파일 이름
ID_COL = "행사"                   # 한 묶음을 나타내는 열 (행사, 논문, 도서, 경기 등)
ITEM_COL = "참가기관"             # 한 칸에 여러 이름이 든 열
SEP = ","                         # 이름 사이 구분자 ("," 또는 ";")
MIN_WEIGHT = 1                    # 몇 번 이상 함께 나온 쌍만 남길지

my = read_csv(MY_FILE)
my_long = explode_cell(my, ID_COL, ITEM_COL, sep=SEP)
print("서로 다른 이름 수:", my_long[ITEM_COL].nunique())
sorted(my_long[ITEM_COL].unique())[:50]"""),
    code("""# 표기 통일이 필요하면 사전에 적고 다시 실행합니다
MY_RENAME = {}   # 예: {"창업센터 A": "창업센터A"}

my_long = explode_cell(my, ID_COL, ITEM_COL, sep=SEP, rename=MY_RENAME)
my_edges = cooccurrence_edges(my_long, ID_COL, ITEM_COL, min_weight=MIN_WEIGHT)
G_my = to_graph(my_edges)
display(summary(G_my))
draw(G_my, "내 네트워크")"""),
    md("""### Gephi로 가져갈 파일 저장하기

엣지 리스트(`my_edges.csv`), 노드 리스트(`my_nodes.csv`), Gephi 파일(`my_network.gexf`)을 저장합니다. Colab에서는 내려받기 창이 뜹니다."""),
    code("""my_edges.to_csv("my_edges.csv", index=False, encoding="utf-8-sig")
nodes = pd.DataFrame({"Id": list(G_my.nodes), "Label": list(G_my.nodes)})
nodes.to_csv("my_nodes.csv", index=False, encoding="utf-8-sig")
nx.write_gexf(G_my, "my_network.gexf")
print("저장 완료: my_edges.csv, my_nodes.csv, my_network.gexf")

try:
    from google.colab import files
    for f in ["my_edges.csv", "my_nodes.csv", "my_network.gexf"]:
        files.download(f)
except ImportError:
    pass"""),
    md("""## 정리

- 한 칸에 여러 이름이 든 표는 **펼치기 → 쌍 만들기 → 세기** 세 단계로 네트워크가 됩니다.
- 동시출현은 관계의 **기회**를 보여 줍니다. 협력이나 의존을 주장하려면 다른 근거가 필요합니다.
- 큰 묶음(참가 기관 100곳 행사)은 쌍이 폭발적으로 늘어납니다(100곳이면 4,950쌍). 필터나 상한을 정하세요.
- 설문 네트워크는 응답하지 않은 노드의 링크가 빠집니다. 응답률을 함께 보고하세요.

**다음 주(5주차):** 데이터 정제와 이분 네트워크 투영, Gephi용 파일 만들기."""),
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
