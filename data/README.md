# 실습용 데이터

이 폴더의 데이터는 모두 수업 실습을 위해 만든 **가상 데이터**입니다. 실제 인물·기관·기록이 아닙니다. 공개 데이터를 쓰는 경우에는 파일 옆에 출처를 적습니다.

## sample/ — 1~2주차 공통 연습용

| 파일 | 내용 |
|---|---|
| `event_nodes.csv` | 가상의 지역 창업 네트워킹 행사 참가자 15명. 열: `Id`, `Label`, `기관유형`, `참가형태` |
| `event_edges.csv` | 행사 중 대화를 나눈 참가자 쌍 25개. 열: `Source`, `Target`, `Type`, `Weight`(대화 횟수) |

| `pass_nodes.csv` | 가상 축구팀 선수 11명. 열: `Id`, `Label`, `포지션` |
| `pass_edges.csv` | 한 경기의 패스 경로 34개(방향 있음). `Weight` = 패스 횟수 |
| `program_raw.csv` | 가상 기관의 지원사업 선정 목록(2025~2026, 23행). 업무 엑셀 모양 그대로이며, 실습용으로 기업명 표기 오류 1곳을 일부러 넣음 |
| `program_nodes.csv` | 위 목록을 정리한 노드 16개(기업 12, 지원사업 4). 열: `Id`, `Label`, `노드유형`, `업종` |
| `pseudonym_practice.csv` | 3주차 가명 처리 연습용 가상 세션 출석 기록 25행(가상 이름 12명) |
| `program_edges.csv` | 기업–지원사업 링크 20개(이분 네트워크). `Weight` = 같은 사업에 선정된 횟수 |

열 이름 `Id`, `Label`, `Source`, `Target`, `Type`, `Weight`는 Gephi가 바로 알아보는 이름입니다. 내 데이터를 만들 때도 이 이름을 쓰면 불러오기가 쉽습니다.

## fields/ — 분야별 예시 데이터

기업 육성 기관(`startup/`), 대학 도서관(`library/`), 행사 기획·진행(`event/`), 스포츠 데이터 분석(`sports/`), 농업 빅데이터(`agri/`) 다섯 분야의 가상 데이터입니다. 파일 설명과 학기 중 찾아볼 질문은 [fields/README.md](fields/README.md)에 있습니다. `fields/generate.py`로 다시 만들 수 있습니다.
