"""분야별 실습용 가상 데이터 생성기.

모든 데이터는 수업 실습을 위해 만든 가상 데이터입니다. 실제 인물·기관·기록이 아닙니다.
표준 라이브러리만 쓰며, 같은 시드로 실행하면 항상 같은 파일이 나옵니다.

    python3 data/fields/generate.py

각 분야 폴더에 Gephi가 바로 읽는 노드 표(Id, Label, ...)와
엣지 표(Source, Target, Type, Weight, ...)를 만듭니다.
"""
import csv
import itertools
import os
import random
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
rng = random.Random(2027)


def write(folder, name, header, rows):
    path = os.path.join(HERE, folder)
    os.makedirs(path, exist_ok=True)
    with open(os.path.join(path, name), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)
    return len(rows)


def weighted_choice(items, weights):
    return rng.choices(items, weights=weights, k=1)[0]


# ---------------------------------------------------------------------------
# 1. 기업 육성 기관: 기업–지원사업(이분) + 기업 간 협력
#    심어 둔 구조: 지원이 몰리는 기업 몇 곳, 업종 사이를 잇는 브로커 기업
# ---------------------------------------------------------------------------
def startup():
    industries = ["식품", "관광", "IT", "화장품", "농업", "제조"]
    companies = []
    for i in range(1, 61):
        ind = industries[(i - 1) % len(industries)]
        stage = rng.choice(["예비창업", "초기", "성장"])
        companies.append((f"C{i:02d}", f"기업{i:02d}", ind, stage))
    programs = [
        ("S01", "창업초기지원", "전업종"), ("S02", "수출바우처", "전업종"),
        ("S03", "R&D바우처", "IT"), ("S04", "판로개척", "식품"),
        ("S05", "관광벤처육성", "관광"), ("S06", "스마트팜지원", "농업"),
        ("S07", "뷰티수출", "화장품"), ("S08", "제조혁신", "제조"),
        ("S09", "투자연계", "전업종"), ("S10", "글로벌진출", "전업종"),
    ]
    # 몇몇 기업은 지원을 많이 받는다(쏠림)
    popularity = {c[0]: (6 if c[0] in {"C03", "C07", "C15", "C22"} else 1) for c in companies}
    sel = []
    for year in range(2023, 2027):
        for pid, _, target in programs:
            pool = [c for c in companies if target in ("전업종", c[2])]
            k = 6 if target == "전업종" else 4
            chosen = set()
            while len(chosen) < min(k, len(pool)):
                chosen.add(weighted_choice([c[0] for c in pool], [popularity[c[0]] for c in pool]))
            sel += [(year, pid, cid) for cid in sorted(chosen)]
    agg = Counter((cid, pid) for _, pid, cid in sel)
    first = {}
    for year, pid, cid in sel:
        first.setdefault((cid, pid), year)
    nodes = [(c[0], c[1], "기업", c[2], c[3]) for c in companies] + \
            [(p[0], p[1], "지원사업", p[2], "") for p in programs]
    write("startup", "startup_nodes.csv", ["Id", "Label", "노드유형", "업종", "성장단계"], nodes)
    write("startup", "startup_program_edges.csv", ["Source", "Target", "Type", "Weight", "첫선정연도"],
          [(c, p, "Undirected", n, first[(c, p)]) for (c, p), n in sorted(agg.items())])
    write("startup", "startup_selection_raw.csv", ["연도", "사업ID", "기업ID"], sel)
    # 협력: 같은 업종 안에서 주로, C15·C22는 업종을 넘나드는 브로커
    by_ind = defaultdict(list)
    for c in companies:
        by_ind[c[2]].append(c[0])
    collab = Counter()
    for ind, members in by_ind.items():
        for a, b in itertools.combinations(members, 2):
            if rng.random() < 0.35:
                collab[(a, b)] += rng.randint(1, 3)
    for broker in ("C15", "C22"):
        for ind, members in by_ind.items():
            for m in rng.sample(members, 2):
                if m != broker:
                    collab[tuple(sorted((broker, m)))] += rng.randint(1, 2)
    write("startup", "startup_collab_edges.csv", ["Source", "Target", "Type", "Weight"],
          [(a, b, "Undirected", w) for (a, b), w in sorted(collab.items())])
    return {"기업": len(companies), "지원사업": len(programs), "선정 기록": len(sel),
            "기업–사업 링크": len(agg), "협력 링크": len(collab)}


# ---------------------------------------------------------------------------
# 2. 대학 도서관: 대출 기록(가명 이용자 코드, 학과 단위) → 도서 공동대출 네트워크
#    심어 둔 구조: 학과(주제)별 묶음, 여러 학과가 함께 빌리는 "다리" 도서
# ---------------------------------------------------------------------------
def library():
    subjects = {"경영": "경영학과", "컴퓨터": "컴퓨터공학과", "관광": "관광경영학과",
                "농학": "원예학과", "통계": "전산통계학과", "디자인": "디자인학과"}
    books = []
    n = 1
    for subj in subjects:
        for _ in range(12):
            books.append((f"B{n:03d}", f"도서{n:03d}", subj))
            n += 1
    bridges = [("B901", "도서901(데이터분석 입문)", "융합"), ("B902", "도서902(디자인 씽킹)", "융합"),
               ("B903", "도서903(스마트농업과 데이터)", "융합")]
    books += bridges
    by_subj = defaultdict(list)
    for b in books:
        by_subj[b[2]].append(b[0])
    users = []
    for i in range(1, 181):
        subj = list(subjects)[(i - 1) % len(subjects)]
        users.append((f"U{i:03d}", subjects[subj], subj))
    bridge_fans = {"B901": {"경영", "컴퓨터", "통계"}, "B902": {"경영", "디자인", "관광"},
                   "B903": {"농학", "통계", "컴퓨터"}}
    loans = []
    lid = 1
    for uid, dept, subj in users:
        for sem in ("2025-1", "2025-2"):
            k = rng.randint(1, 4)
            picks = set(rng.sample(by_subj[subj], k))
            if rng.random() < 0.15:  # 다른 학과 주제 도서도 가끔
                other = rng.choice([s for s in subjects if s != subj])
                picks.add(rng.choice(by_subj[other]))
            for b, fans in bridge_fans.items():
                if subj in fans and rng.random() < 0.25:
                    picks.add(b)
            for b in sorted(picks):
                loans.append((f"L{lid:05d}", uid, dept, b, sem))
                lid += 1
    co = Counter()
    basket = defaultdict(set)
    for _, uid, _, b, sem in loans:
        basket[(uid, sem)].add(b)
    for items in basket.values():
        for a, b in itertools.combinations(sorted(items), 2):
            co[(a, b)] += 1
    write("library", "library_books.csv", ["Id", "Label", "주제"], books)
    write("library", "library_loans_raw.csv", ["대출ID", "이용자코드", "학과", "도서ID", "학기"], loans)
    write("library", "library_coloan_edges.csv", ["Source", "Target", "Type", "Weight"],
          [(a, b, "Undirected", w) for (a, b), w in sorted(co.items())])
    dept_book = Counter((dept, b) for _, _, dept, b, _ in loans)
    write("library", "library_dept_book_edges.csv", ["Source", "Target", "Type", "Weight"],
          [(d, b, "Undirected", w) for (d, b), w in sorted(dept_book.items())])
    return {"도서": len(books), "가명 이용자": len(users), "대출 기록": len(loans),
            "공동대출 링크": len(co), "학과–도서 링크": len(dept_book)}


# ---------------------------------------------------------------------------
# 3. 행사 기획·진행: 참가자–세션 참석(이분) + 행사 앱의 명함 교환(참가자 간)
#    심어 둔 구조: 재참가자끼리 뭉친 무리, 새 참가자는 연결이 적음
# ---------------------------------------------------------------------------
def event():
    orgs = ["창업기업", "지원기관", "대학", "투자사", "공공기관"]
    people = []
    for i in range(1, 71):
        returning = "재참가" if i <= 25 else "첫참가"
        people.append((f"A{i:03d}", f"참가자{i:03d}", orgs[(i - 1) % len(orgs)], returning))
    sessions = [(f"E{j:02d}", f"세션{j:02d}", track) for j, track in
                enumerate(["투자", "투자", "마케팅", "마케팅", "기술", "기술",
                           "정책", "정책", "네트워킹", "네트워킹", "기술", "마케팅"], start=1)]
    attend = []
    for pid, _, org, _ in people:
        k = rng.randint(2, 5)
        for sid in rng.sample([s[0] for s in sessions], k):
            attend.append((pid, sid))
    contacts = Counter()
    ret = [p[0] for p in people if p[3] == "재참가"]
    new = [p[0] for p in people if p[3] == "첫참가"]
    for a, b in itertools.combinations(ret, 2):
        if rng.random() < 0.30:
            contacts[(a, b)] += 1
    for a in new:
        for _ in range(rng.randint(0, 2)):
            b = rng.choice(ret + new)
            if b != a:
                contacts[tuple(sorted((a, b)))] += 1
    # 네트워킹 세션에 같이 간 사람끼리는 교환이 조금 더 늘어남
    same = defaultdict(set)
    for pid, sid in attend:
        same[sid].add(pid)
    for sid in ("E09", "E10"):
        for a, b in itertools.combinations(sorted(same[sid]), 2):
            if rng.random() < 0.08:
                contacts[(a, b)] += 1
    write("event", "event_participants.csv", ["Id", "Label", "기관유형", "참가이력"], people)
    write("event", "event_sessions.csv", ["Id", "Label", "트랙"], sessions)
    write("event", "event_attendance_edges.csv", ["Source", "Target", "Type", "Weight"],
          [(p, s, "Undirected", 1) for p, s in attend])
    write("event", "event_contact_edges.csv", ["Source", "Target", "Type", "Weight"],
          [(a, b, "Undirected", w) for (a, b), w in sorted(contacts.items())])
    return {"참가자": len(people), "세션": len(sessions), "참석 링크": len(attend),
            "명함 교환 링크": len(contacts)}


# ---------------------------------------------------------------------------
# 4. 스포츠 데이터 분석: 가상 팀의 5경기 패스(방향·가중치)
#    심어 둔 구조: 중앙 미드필더 의존, 4경기째 그 선수 결장 시 구조 변화
# ---------------------------------------------------------------------------
def sports():
    roster = [("K01", "GK"), ("K02", "DF"), ("K03", "DF"), ("K04", "DF"), ("K05", "DF"), ("K06", "MF"),
              ("K07", "MF"), ("K08", "MF"), ("K09", "FW"), ("K10", "FW"), ("K11", "FW"),
              ("K12", "DF"), ("K13", "MF"), ("K14", "FW"), ("K15", "MF"), ("K16", "GK")]
    players = [(pid, f"선수{pid[1:]}", pos) for pid, pos in roster]
    pos = dict(roster)
    base = ["K01", "K02", "K03", "K04", "K05", "K06", "K07", "K08", "K09", "K10", "K11"]
    flow = {"GK": {"DF": 5}, "DF": {"DF": 3, "MF": 4}, "MF": {"MF": 3, "FW": 3, "DF": 1},
            "FW": {"FW": 1, "MF": 1}}
    rows = []
    for match in range(1, 6):
        lineup = list(base)
        if match == 4:  # K06 결장
            lineup[lineup.index("K06")] = "K13"
        if match == 5:
            lineup[lineup.index("K10")] = "K14"
        for a in lineup:
            for b in lineup:
                if a == b:
                    continue
                w = flow.get(pos[a], {}).get(pos[b], 0)
                if w == 0:
                    continue
                if "K06" in (a, b) and match != 4:
                    w *= 3  # 공격 전개가 K06을 거침
                cnt = sum(1 for _ in range(w * 2) if rng.random() < 0.5)
                if cnt:
                    rows.append((a, b, "Directed", cnt, f"M{match}"))
    write("sports", "sports_players.csv", ["Id", "Label", "포지션"], players)
    write("sports", "sports_pass_edges.csv", ["Source", "Target", "Type", "Weight", "경기"], rows)
    total = Counter()
    for a, b, _, w, _ in rows:
        total[(a, b)] += w
    write("sports", "sports_pass_edges_total.csv", ["Source", "Target", "Type", "Weight"],
          [(a, b, "Directed", w) for (a, b), w in sorted(total.items())])
    return {"선수": len(players), "경기": 5, "경기별 패스 경로": len(rows), "5경기 합계 경로": len(total)}


# ---------------------------------------------------------------------------
# 5. 농업 빅데이터: 농가–구매처 출하(가중치=톤), 농가–작물
#    심어 둔 구조: 한 공판장으로 출하가 몰린 병목, 지역·작물 묶음
# ---------------------------------------------------------------------------
def agri():
    regions = ["동부", "서부", "남부", "북부"]
    crops = ["감귤", "월동무", "당근", "양배추", "브로콜리", "마늘", "감자", "메밀"]
    region_crops = {"동부": ["월동무", "당근", "감자"], "서부": ["양배추", "브로콜리", "마늘"],
                    "남부": ["감귤", "브로콜리"], "북부": ["감귤", "메밀", "감자"]}
    buyers = [("V01", "공판장A", "공판장"), ("V02", "공판장B", "공판장"), ("V03", "도매시장(도외)", "도매시장"),
              ("V04", "가공업체A", "가공업체"), ("V05", "가공업체B", "가공업체"), ("V06", "온라인직판", "직거래"),
              ("V07", "로컬푸드매장", "직거래"), ("V08", "수출업체", "수출"), ("V09", "급식센터", "공공"),
              ("V10", "대형마트", "유통")]
    farms = []
    farm_crop = []
    for i in range(1, 61):
        region = regions[(i - 1) % len(regions)]
        main = rng.choice(region_crops[region])
        farms.append((f"F{i:02d}", f"농가{i:02d}", region, main))
        farm_crop.append((f"F{i:02d}", main, "Undirected", 1))
        if rng.random() < 0.35:
            extra = rng.choice([c for c in crops if c != main])
            farm_crop.append((f"F{i:02d}", extra, "Undirected", 1))
    ship = Counter()
    bids = [b[0] for b in buyers]
    weights = [10, 3, 4, 2, 2, 2, 1, 1, 1, 2]  # V01 쏠림
    for fid, _, region, main in farms:
        for _ in range(rng.randint(1, 3)):
            ship[(fid, weighted_choice(bids, weights))] += rng.randint(5, 40)
    write("agri", "agri_farms.csv", ["Id", "Label", "지역", "주작물"], farms)
    write("agri", "agri_buyers.csv", ["Id", "Label", "구매처유형"], buyers)
    write("agri", "agri_crops.csv", ["Id", "Label"], [(c, c) for c in crops])
    write("agri", "agri_shipment_edges.csv", ["Source", "Target", "Type", "Weight"],
          [(f, v, "Directed", t) for (f, v), t in sorted(ship.items())])
    write("agri", "agri_farm_crop_edges.csv", ["Source", "Target", "Type", "Weight"], farm_crop)
    share = Counter()
    for (f, v), t in ship.items():
        share[v] += t
    top, top_t = share.most_common(1)[0]
    return {"농가": len(farms), "구매처": len(buyers), "작물": len(crops), "출하 링크": len(ship),
            "농가–작물 링크": len(farm_crop), "최대 구매처 비중": f"{top} {top_t / sum(share.values()):.0%}"}


if __name__ == "__main__":
    for name, fn in [("startup", startup), ("library", library), ("event", event),
                     ("sports", sports), ("agri", agri)]:
        print(name, fn())
