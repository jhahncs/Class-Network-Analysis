# 강의 슬라이드 생성기

주차별 강의 슬라이드(`weeks/weekNN/lecture.pptx`)를 만드는 스크립트입니다. 슬라이드 내용은 각 주차의 `lecture.md`를 바탕으로 `weeks/weekNN.js`에 적습니다.

## 만들기

```bash
cd tools/slides
npm install                 # 처음 한 번 (pptxgenjs)
python3 layout_figures.py   # 네트워크 그림 좌표 갱신 (networkx 필요, 예시 데이터가 바뀌었을 때만)
node build_decks.js         # 모든 주차
node build_decks.js 4       # 4주차만
```

## 새 주차 추가

1. `weeks/week03.js`를 복사해 `weeks/weekNN.js`를 만들고 내용을 채웁니다.
2. 슬라이드 종류: `title`, `section`, `agenda`, `cards`, `table`, `steps`, `network`, `compare`, `transform`, `callout`, `assignment`. 각 종류가 받는 항목은 `build_decks.js`의 같은 이름 함수에 있습니다.
3. `node build_decks.js NN`으로 만들고 PowerPoint에서 열어 확인합니다.

## 디자인

- 16:9 와이드, 글꼴은 맑은 고딕(Windows PowerPoint 기본 한글 글꼴).
- 표지·과제 슬라이드는 짙은 청록, 본문은 흰 바탕. 슬라이드 레이아웃(표지, 구분, 본문)을 써서 PowerPoint에서 고치기 쉽게 했습니다.
- 발표자 노트에 강의노트의 보충 설명을 넣었습니다.
