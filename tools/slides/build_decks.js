/*
 * 주차별 강의 슬라이드(PPTX) 생성기
 *
 *   cd tools/slides && npm install && node build_decks.js          # 모든 주차
 *   node build_decks.js 1 3                                         # 1주차, 3주차만
 *
 * 각 주차의 슬라이드 내용은 tools/slides/weeks/weekNN.js 에 있습니다.
 * 결과는 weeks/weekNN/lecture.pptx 로 저장됩니다.
 * 새 주차를 추가할 때는 weeks/weekNN.js 를 만들고 이 스크립트를 다시 실행합니다.
 */
const fs = require("fs");
const path = require("path");
const pptxgen = require("pptxgenjs");

const ROOT = path.resolve(__dirname, "..", "..");
const FIG = JSON.parse(fs.readFileSync(path.join(__dirname, "figures.json"), "utf-8"));

// ---------------------------------------------------------------- 디자인
const FONT = "맑은 고딕";
const COL = {
  ink: "1B1F23", deep: "0F3D3E", teal: "0E7C7B", mint: "DCEDEA", paper: "FFFFFF",
  mist: "F3F7F6", amber: "F2A541", coral: "E4572E", sage: "5B8E7D", slate: "3D5A80",
  muted: "5F6B6D", line: "B9CFCB",
};
const GROUP_COLORS = [COL.teal, COL.amber, COL.coral, COL.slate, COL.sage, "8E6C8A"];
const W = 13.333, H = 7.5, M = 0.6;

function defineLayouts(pres, footer) {
  pres.defineSlideMaster({
    title: "TITLE_DARK",
    background: { color: COL.deep },
    objects: [
      { placeholder: { options: { name: "title", type: "title", x: M, y: 2.2, w: 7.6, h: 1.9,
          fontFace: FONT, fontSize: 40, bold: true, color: COL.paper, valign: "top", align: "left" }, text: "" } },
      { placeholder: { options: { name: "body", type: "body", x: M, y: 4.3, w: 7.6, h: 1.4,
          fontFace: FONT, fontSize: 18, color: "BFE3DE", valign: "top" }, text: "" } },
    ],
  });
  pres.defineSlideMaster({
    title: "SECTION_DARK",
    background: { color: COL.teal },
    objects: [
      { placeholder: { options: { name: "title", type: "title", x: M, y: 1.7, w: 9.4, h: 2.0,
          fontFace: FONT, fontSize: 40, bold: true, color: COL.paper, valign: "bottom", align: "left" }, text: "" } },
      { placeholder: { options: { name: "body", type: "body", x: M, y: 3.95, w: 9.4, h: 1.0,
          fontFace: FONT, fontSize: 18, color: "E3F4F1", valign: "top" }, text: "" } },
    ],
  });
  pres.defineSlideMaster({
    title: "CONTENT",
    background: { color: COL.paper },
    objects: [
      { placeholder: { options: { name: "title", type: "title", x: M, y: 0.35, w: W - 2 * M, h: 0.95,
          fontFace: FONT, fontSize: 30, bold: true, color: COL.deep, valign: "middle", align: "left", margin: 0 }, text: "" } },
      { text: { text: footer, options: { x: M, y: H - 0.45, w: 8, h: 0.3, fontFace: FONT, fontSize: 10,
          color: COL.muted, margin: 0 } } },
    ],
    slideNumber: { x: W - M - 0.6, y: H - 0.45, w: 0.6, h: 0.3, fontFace: FONT, fontSize: 10,
      color: COL.muted, align: "right" },
  });
}

const tb = (o) => Object.assign({ isTextBox: true, fontFace: FONT, margin: 0, valign: "top" }, o);

// ---------------------------------------------------------------- 공통 조각
function numberBadge(s, n, x, y, d, fill) {
  s.addShape("ellipse", { x, y, w: d, h: d, fill: { color: fill }, line: { color: fill }, objectName: `badge-${n}` });
  s.addText(String(n), tb({ x, y, w: d, h: d, fontSize: d > 0.6 ? 20 : 14, bold: true, color: COL.paper,
    align: "center", valign: "middle" }));
}

function miniNetwork(s, x, y, w, h, dark) {
  // 표지용 장식 네트워크 (고정 좌표)
  const pts = [[0.1, 0.5], [0.3, 0.2], [0.35, 0.75], [0.55, 0.45], [0.75, 0.15], [0.8, 0.7], [0.95, 0.45], [0.55, 0.9]];
  const links = [[0, 1], [0, 2], [1, 3], [2, 3], [3, 4], [3, 5], [4, 6], [5, 6], [2, 7], [5, 7], [1, 4]];
  const P = pts.map(([a, b]) => [x + a * w, y + b * h]);
  links.forEach(([a, b]) => s.addShape("line", {
    x: Math.min(P[a][0], P[b][0]), y: Math.min(P[a][1], P[b][1]),
    w: Math.abs(P[a][0] - P[b][0]) || 0.01, h: Math.abs(P[a][1] - P[b][1]) || 0.01,
    flipV: (P[b][0] - P[a][0]) * (P[b][1] - P[a][1]) < 0,
    line: { color: dark ? "4F8C88" : COL.line, width: 2 },
  }));
  P.forEach(([px, py], i) => {
    const d = i === 3 ? 0.62 : 0.38;
    const c = [COL.amber, COL.paper, COL.coral, COL.amber, "BFE3DE", COL.paper, COL.coral, "BFE3DE"][i];
    s.addShape("ellipse", { x: px - d / 2, y: py - d / 2, w: d, h: d, fill: { color: c }, line: { color: c } });
  });
}

function drawNetwork(s, fig, box, opts = {}) {
  const { x, y, w, h } = box;
  const pad = fig.labelSide === "right" ? 0.25 : 0.4;
  const pos = {}, rad = {};
  const maxS = Math.max(...fig.nodes.map((n) => n.size)) || 1;
  const padX = fig.labelSide === "right" ? 1.9 : pad;
  fig.nodes.forEach((n) => {
    pos[n.id] = [x + padX + n.x * (w - 2 * padX), y + pad + (1 - n.y) * (h - 2 * pad)];
    rad[n.id] = (fig.labelSide === "right" ? 0.2 + 0.45 * (n.size / maxS) : 0.32 + 0.5 * (n.size / maxS)) / 2;
  });
  const groups = [...new Set(fig.nodes.map((n) => n.group))];
  const maxW = Math.max(...fig.edges.map((e) => e.w));
  fig.edges.forEach((e) => {
    let [x1, y1] = pos[e.s], [x2, y2] = pos[e.t];
    const len = Math.hypot(x2 - x1, y2 - y1) || 1;
    const ux = (x2 - x1) / len, uy = (y2 - y1) / len;
    const r1 = rad[e.s], r2 = rad[e.t] + (fig.directed ? 0.04 : 0);
    x1 += ux * r1; y1 += uy * r1; x2 -= ux * r2; y2 -= uy * r2;
    const atEnd = x2 >= x1;
    const ln = { color: COL.line, width: 0.75 + 3.5 * (e.w / maxW) };
    if (fig.directed) ln[atEnd ? "endArrowType" : "beginArrowType"] = "triangle";
    s.addShape("line", {
      x: Math.min(x1, x2), y: Math.min(y1, y2), w: Math.abs(x2 - x1) || 0.01, h: Math.abs(y2 - y1) || 0.01,
      flipV: (x2 - x1) * (y2 - y1) < 0, line: ln,
    });
  });
  fig.nodes.forEach((n) => {
    const d = rad[n.id] * 2;
    const c = GROUP_COLORS[groups.indexOf(n.group) % GROUP_COLORS.length];
    const [cx, cy] = pos[n.id];
    s.addShape("ellipse", { x: cx - d / 2, y: cy - d / 2, w: d, h: d, fill: { color: c },
      line: { color: COL.paper, width: 1.5 }, objectName: `node-${n.id}` });
  });
  // 라벨은 모든 노드를 그린 뒤 위에 얹는다
  fig.nodes.forEach((n) => {
    const d = rad[n.id] * 2;
    const [cx, cy] = pos[n.id];
    if (opts.labels !== false) {
      const lbl = opts.shortLabel ? n.id : n.label;
      if (fig.labelSide === "right") {
        const left = n.x < 0.5;
        s.addText(lbl, tb({ x: left ? cx - d / 2 - 1.65 : cx + d / 2 + 0.08, y: cy - 0.14, w: 1.55, h: 0.28,
          fontSize: 11, color: COL.ink, align: left ? "right" : "left", valign: "middle" }));
      } else {
        s.addText(lbl, tb({ x: cx - 0.7, y: cy + d / 2 + 0.02, w: 1.4, h: 0.25,
          fontSize: 10, color: COL.ink, align: "center" }));
      }
    }
  });
  groups.forEach((g, i) => {
    const ly = y + h + 0.1, lx = x + 0.2 + i * 1.45;
    s.addShape("ellipse", { x: lx, y: ly + 0.05, w: 0.18, h: 0.18,
      fill: { color: GROUP_COLORS[i % GROUP_COLORS.length] }, line: { color: GROUP_COLORS[i % GROUP_COLORS.length] } });
    s.addText(g, tb({ x: lx + 0.25, y: ly, w: 1.15, h: 0.28, fontSize: 11, color: COL.muted, valign: "middle" }));
  });
}

function bulletRuns(items, size = 16, color = COL.ink) {
  // 문자열 또는 { head, body } (머리말은 굵게)
  const runs = [];
  items.forEach((t, i) => {
    const last = i === items.length - 1;
    const base = { fontSize: size, color };
    if (typeof t === "string") {
      runs.push({ text: t, options: { ...base, bullet: { indent: 18 }, breakLine: !last, paraSpaceAfter: 8 } });
    } else {
      runs.push({ text: t.head + "  ", options: { ...base, bold: true, color: COL.deep, bullet: { indent: 18 } } });
      runs.push({ text: t.body, options: { ...base, breakLine: !last, paraSpaceAfter: 8 } });
    }
  });
  return runs;
}

// ---------------------------------------------------------------- 슬라이드 종류
const R = {
  title(pres, d, sec) {
    const s = pres.addSlide({ masterName: "TITLE_DARK", sectionTitle: sec });
    s.addText(d.kicker, tb({ x: M, y: 1.3, w: 7.6, h: 0.5, fontSize: 18, bold: true, color: COL.amber }));
    s.addText(d.title, { placeholder: "title" });
    s.addText(d.subtitle, { placeholder: "body" });
    miniNetwork(s, 8.7, 1.3, 4.0, 4.6, true);
    return s;
  },
  section(pres, d, sec) {
    const s = pres.addSlide({ masterName: "SECTION_DARK", sectionTitle: sec });
    s.addText(d.title, { placeholder: "title" });
    if (d.subtitle) s.addText(d.subtitle, { placeholder: "body" });
    numberBadge(s, d.badge || "·", 10.6, 2.4, 1.6, COL.deep);
    return s;
  },
  agenda(pres, d, sec) {
    const s = pres.addSlide({ masterName: "CONTENT", sectionTitle: sec });
    s.addText(d.title, { placeholder: "title" });
    const colW = (W - 2 * M - 0.4) / 2;
    d.blocks.forEach((b, i) => {
      const x = M + i * (colW + 0.4), y = 1.55;
      s.addShape("roundRect", { x, y, w: colW, h: 5.1, rectRadius: 0.12, fill: { color: i ? COL.mist : COL.mint },
        line: { color: i ? COL.mist : COL.mint }, objectName: `period-${i + 1}` });
      s.addText(b.head, tb({ x: x + 0.35, y: y + 0.3, w: colW - 0.7, h: 0.5, fontSize: 22, bold: true, color: COL.deep }));
      s.addText(b.time, tb({ x: x + 0.35, y: y + 0.85, w: colW - 0.7, h: 0.35, fontSize: 14, color: COL.teal, bold: true }));
      b.items.forEach((it, j) => {
        const iy = y + 1.45 + j * 0.78;
        numberBadge(s, j + 1, x + 0.35, iy, 0.42, i ? COL.slate : COL.teal);
        s.addText(it, tb({ x: x + 0.95, y: iy - 0.02, w: colW - 1.3, h: 0.7, fontSize: 17, color: COL.ink, valign: "middle" }));
      });
    });
    return s;
  },
  cards(pres, d, sec) {
    const s = pres.addSlide({ masterName: "CONTENT", sectionTitle: sec });
    s.addText(d.title, { placeholder: "title" });
    const n = d.cards.length;
    const cols = n === 4 ? 2 : n;
    const rows = Math.ceil(n / cols);
    const top = d.lead ? 2.2 : 1.6;
    if (d.lead) s.addText(d.lead, tb({ x: M, y: 1.35, w: W - 2 * M, h: 0.6, fontSize: 16, color: COL.muted }));
    const gap = 0.3;
    const cw = (W - 2 * M - gap * (cols - 1)) / cols;
    const ch = (H - top - 0.75 - gap * (rows - 1)) / rows;
    d.cards.forEach((c, i) => {
      const x = M + (i % cols) * (cw + gap), y = top + Math.floor(i / cols) * (ch + gap);
      s.addShape("roundRect", { x, y, w: cw, h: ch, rectRadius: 0.1, fill: { color: COL.mist },
        line: { color: COL.mist }, objectName: `card-${i + 1}` });
      numberBadge(s, c.badge || i + 1, x + 0.3, y + 0.3, 0.55, GROUP_COLORS[i % GROUP_COLORS.length]);
      s.addText(c.head, tb({ x: x + 1.0, y: y + 0.3, w: cw - 1.3, h: 0.55, fontSize: 18, bold: true,
        color: COL.deep, valign: "middle" }));
      s.addText(c.body, tb({ x: x + 0.3, y: y + 1.05, w: cw - 0.6, h: ch - 1.25, fontSize: 17, color: COL.ink }));
    });
    return s;
  },
  table(pres, d, sec) {
    const s = pres.addSlide({ masterName: "CONTENT", sectionTitle: sec });
    s.addText(d.title, { placeholder: "title" });
    let top = 1.5;
    if (d.lead) { s.addText(d.lead, tb({ x: M, y: 1.35, w: W - 2 * M, h: 0.55, fontSize: 16, color: COL.muted })); top = 2.05; }
    const fs_ = (d.fontSize || 14) + 2;
    const rows = [d.header.map((t) => ({ text: t, options: { bold: true, color: COL.paper, fill: { color: COL.deep } } }))]
      .concat(d.rows.map((r, i) => r.map((t, j) => ({ text: t, options: {
        bold: j === 0, color: j === 0 ? COL.deep : COL.ink, fill: { color: i % 2 ? COL.paper : COL.mist } } }))));
    s.addTable(rows, { x: M, y: top, w: W - 2 * M, colW: d.colW, fontFace: FONT, fontSize: fs_,
      border: { type: "solid", color: "FFFFFF", pt: 1 }, margin: [0.12, 0.14, 0.12, 0.14], valign: "middle" });
    if (d.note) s.addText(d.note, tb({ x: M, y: H - 1.15, w: W - 2 * M, h: 0.5, fontSize: 13, italic: true, color: COL.muted }));
    return s;
  },
  steps(pres, d, sec) {
    const s = pres.addSlide({ masterName: "CONTENT", sectionTitle: sec });
    s.addText(d.title, { placeholder: "title" });
    const n = d.steps.length, gap = 0.45;
    const bw = (W - 2 * M - gap * (n - 1)) / n, y = d.lead ? 2.35 : 1.8;
    if (d.lead) s.addText(d.lead, tb({ x: M, y: 1.35, w: W - 2 * M, h: 0.6, fontSize: 16, color: COL.muted }));
    d.steps.forEach((st, i) => {
      const x = M + i * (bw + gap);
      s.addShape("roundRect", { x, y, w: bw, h: 4.1, rectRadius: 0.1, fill: { color: i % 2 ? COL.mist : COL.mint },
        line: { color: i % 2 ? COL.mist : COL.mint }, objectName: `step-${i + 1}` });
      numberBadge(s, i + 1, x + 0.3, y + 0.3, 0.6, COL.teal);
      if (st.time) s.addText(st.time, tb({ x: x + bw - 1.3, y: y + 0.42, w: 1.0, h: 0.35, fontSize: 13, color: COL.teal, bold: true, align: "right" }));
      s.addText(st.head, tb({ x: x + 0.3, y: y + 1.1, w: bw - 0.6, h: 0.9, fontSize: 18, bold: true, color: COL.deep }));
      s.addText(st.body, tb({ x: x + 0.3, y: y + 2.05, w: bw - 0.6, h: 1.9, fontSize: 15, color: COL.ink }));
      if (i < n - 1) s.addShape("rightArrow", { x: x + bw + 0.07, y: y + 1.85, w: 0.31, h: 0.4,
        fill: { color: COL.amber }, line: { color: COL.amber } });
    });
    return s;
  },
  network(pres, d, sec) {
    const s = pres.addSlide({ masterName: "CONTENT", sectionTitle: sec });
    s.addText(d.title, { placeholder: "title" });
    s.addShape("roundRect", { x: M, y: 1.5, w: 7.2, h: 4.9, rectRadius: 0.1, fill: { color: COL.mist },
      line: { color: COL.mist }, objectName: "figure-frame" });
    drawNetwork(s, FIG[d.figure], { x: M + 0.1, y: 1.55, w: 7.0, h: 4.4 }, { shortLabel: d.shortLabel });
    s.addText(d.side_head, tb({ x: 8.3, y: 1.6, w: 4.4, h: 0.5, fontSize: 18, bold: true, color: COL.deep }));
    s.addText(bulletRuns(d.side, 17), tb({ x: 8.3, y: 2.25, w: 4.4, h: 3.8 }));
    if (d.caption) s.addText(d.caption, tb({ x: 8.3, y: 5.9, w: 4.4, h: 0.6, fontSize: 11, italic: true, color: COL.muted }));
    return s;
  },
  compare(pres, d, sec) {
    const s = pres.addSlide({ masterName: "CONTENT", sectionTitle: sec });
    s.addText(d.title, { placeholder: "title" });
    const cw = (W - 2 * M - 0.4) / 2;
    d.cols.forEach((c, i) => {
      const x = M + i * (cw + 0.4);
      s.addShape("roundRect", { x, y: 1.6, w: cw, h: 4.9, rectRadius: 0.1, fill: { color: i ? COL.mint : COL.mist },
        line: { color: i ? COL.mint : COL.mist }, objectName: `col-${i + 1}` });
      s.addText(c.head, tb({ x: x + 0.35, y: 1.85, w: cw - 0.7, h: 0.5, fontSize: 20, bold: true, color: i ? COL.teal : COL.slate }));
      s.addText(bulletRuns(c.items, 19), tb({ x: x + 0.35, y: 2.6, w: cw - 0.7, h: 3.7 }));
    });
    return s;
  },
  transform(pres, d, sec) {
    const s = pres.addSlide({ masterName: "CONTENT", sectionTitle: sec });
    s.addText(d.title, { placeholder: "title" });
    const mk = (hdr, rows, x, w, hi) => {
      const t = [hdr.map((h, j) => ({ text: h, options: { bold: true, color: COL.paper,
        fill: { color: hi && hi.includes(j) ? COL.teal : COL.slate } } }))]
        .concat(rows.map((r, i) => r.map((v) => ({ text: v, options: { color: COL.ink, fill: { color: i % 2 ? COL.paper : COL.mist } } }))));
      s.addTable(t, { x, y: 1.95, w, fontFace: FONT, fontSize: 14, border: { type: "solid", color: "FFFFFF", pt: 1 },
        margin: [0.06, 0.1, 0.06, 0.1] });
    };
    s.addText(d.left_head, tb({ x: M, y: 1.4, w: 5.3, h: 0.45, fontSize: 16, bold: true, color: COL.slate }));
    mk(d.left.header, d.left.rows, M, 5.3, d.left.highlight);
    s.addShape("rightArrow", { x: 6.15, y: 3.0, w: 0.9, h: 0.7, fill: { color: COL.amber }, line: { color: COL.amber } });
    s.addText(d.right_head, tb({ x: 7.3, y: 1.4, w: 5.4, h: 0.45, fontSize: 16, bold: true, color: COL.teal }));
    mk(d.right.header, d.right.rows, 7.3, 5.4);
    if (d.note) s.addText(bulletRuns(d.note, 14, COL.muted), tb({ x: M, y: 5.35, w: W - 2 * M, h: 1.2 }));
    return s;
  },
  callout(pres, d, sec) {
    const s = pres.addSlide({ masterName: "CONTENT", sectionTitle: sec });
    s.addText(d.title, { placeholder: "title" });
    s.addShape("roundRect", { x: M, y: 1.6, w: W - 2 * M, h: 2.0, rectRadius: 0.12, fill: { color: COL.deep },
      line: { color: COL.deep }, objectName: "key-message" });
    s.addText(d.message, tb({ x: M + 0.5, y: 1.8, w: W - 2 * M - 1.0, h: 1.6, fontSize: 24, bold: true,
      color: COL.paper, valign: "middle" }));
    if (d.items) {
      const cw = (W - 2 * M - 0.3 * (d.items.length - 1)) / d.items.length;
      d.items.forEach((it, i) => {
        const x = M + i * (cw + 0.3);
        s.addText(it.head, tb({ x, y: 4.0, w: cw, h: 0.45, fontSize: 18, bold: true, color: COL.teal }));
        s.addText(it.body, tb({ x, y: 4.5, w: cw, h: 1.9, fontSize: 15, color: COL.ink }));
      });
    }
    return s;
  },
  bullets(pres, d, sec) {
    const s = pres.addSlide({ masterName: "CONTENT", sectionTitle: sec });
    s.addText(d.title, { placeholder: "title" });
    let top = 1.55;
    if (d.lead) { s.addText(d.lead, tb({ x: M, y: 1.35, w: W - 2 * M, h: 0.6, fontSize: 16, color: COL.muted })); top = 2.1; }
    const bw = d.tip ? 8.1 : W - 2 * M;
    const n = d.items.length;
    const rowH = Math.min(1.25, (H - top - 0.8) / n);
    d.items.forEach((it, i) => {
      const y = top + i * rowH;
      const it2 = typeof it === "string" ? { head: it } : it;
      s.addShape("ellipse", { x: M, y: y + 0.08, w: 0.32, h: 0.32, fill: { color: GROUP_COLORS[i % GROUP_COLORS.length] },
        line: { color: GROUP_COLORS[i % GROUP_COLORS.length] } });
      const runs = [{ text: it2.head, options: { bold: true, color: COL.deep, fontSize: 18, breakLine: !!it2.body } }];
      if (it2.body) runs.push({ text: it2.body, options: { color: COL.ink, fontSize: 16 } });
      s.addText(runs, tb({ x: M + 0.5, y, w: bw - 0.5, h: rowH - 0.08 }));
    });
    if (d.tip) {
      const tx = M + bw + 0.3, tw = W - M - tx;
      s.addShape("roundRect", { x: tx, y: top, w: tw, h: H - top - 0.85, rectRadius: 0.1, fill: { color: COL.mint },
        line: { color: COL.mint }, objectName: "tip-panel" });
      s.addText(d.tip.head || "실무 팁", tb({ x: tx + 0.3, y: top + 0.3, w: tw - 0.6, h: 0.45, fontSize: 17, bold: true, color: COL.teal }));
      s.addText(d.tip.body, tb({ x: tx + 0.3, y: top + 0.85, w: tw - 0.6, h: H - top - 2.0, fontSize: 15, color: COL.ink }));
    }
    return s;
  },
  case(pres, d, sec) {
    const s = pres.addSlide({ masterName: "CONTENT", sectionTitle: sec });
    s.addText(d.title, { placeholder: "title" });
    if (d.field) {
      s.addShape("roundRect", { x: M, y: 1.4, w: 3.2, h: 0.45, rectRadius: 0.2, fill: { color: COL.amber }, line: { color: COL.amber } });
      s.addText(d.field, tb({ x: M, y: 1.4, w: 3.2, h: 0.45, fontSize: 14, bold: true, color: COL.ink, align: "center", valign: "middle" }));
    }
    const heads = d.heads || ["상황", "네트워크로 보면", "알 수 있는 것과 결정"];
    const gap = 0.5, cw = (W - 2 * M - 2 * gap) / 3, y = 2.15, h = 4.35;
    d.cols.forEach((c, i) => {
      const x = M + i * (cw + gap);
      s.addShape("roundRect", { x, y, w: cw, h, rectRadius: 0.1, fill: { color: i === 1 ? COL.mint : COL.mist },
        line: { color: i === 1 ? COL.mint : COL.mist }, objectName: `case-${i + 1}` });
      s.addText(heads[i], tb({ x: x + 0.3, y: y + 0.25, w: cw - 0.6, h: 0.45, fontSize: 18, bold: true, color: i === 2 ? COL.coral : COL.teal }));
      const body = Array.isArray(c) ? bulletRuns(c, 17) : c;
      s.addText(body, tb({ x: x + 0.3, y: y + 0.85, w: cw - 0.6, h: h - 1.05, fontSize: 17, color: COL.ink }));
      if (i < 2) s.addShape("rightArrow", { x: x + cw + 0.1, y: y + h / 2 - 0.2, w: 0.3, h: 0.4,
        fill: { color: COL.amber }, line: { color: COL.amber } });
    });
    return s;
  },
  menu(pres, d, sec) {
    const s = pres.addSlide({ masterName: "CONTENT", sectionTitle: sec });
    s.addText(d.title, { placeholder: "title" });
    let top = 1.55;
    if (d.lead) { s.addText(d.lead, tb({ x: M, y: 1.35, w: W - 2 * M, h: 0.55, fontSize: 16, color: COL.muted })); top = 2.05; }
    const rowH = Math.min(1.0, (H - top - (d.note ? 1.25 : 0.8)) / d.rows.length);
    d.rows.forEach((r, i) => {
      const y = top + i * rowH;
      numberBadge(s, i + 1, M, y + 0.08, 0.45, COL.teal);
      let x = M + 0.65;
      r.path.forEach((p, j) => {
        const units = [...p].reduce((acc, ch) => acc + (/[\u3131-\uD79D]/.test(ch) ? 0.19 : 0.11), 0);
        const w = Math.max(0.9, units + 0.45);
        s.addShape("roundRect", { x, y: y + 0.05, w, h: 0.5, rectRadius: 0.08, fill: { color: COL.deep }, line: { color: COL.deep } });
        s.addText(p, tb({ x, y: y + 0.05, w, h: 0.5, fontSize: 12, bold: true, color: COL.paper, align: "center", valign: "middle" }));
        x += w;
        if (j < r.path.length - 1) {
          s.addText("›", tb({ x, y: y + 0.05, w: 0.3, h: 0.5, fontSize: 20, bold: true, color: COL.amber, align: "center", valign: "middle" }));
          x += 0.3;
        }
      });
      if (x > 8.4) {
        s.addText(r.text, tb({ x: M + 0.65, y: y + 0.58, w: W - 2 * M - 0.65, h: 0.4, fontSize: 14, color: COL.ink, valign: "middle" }));
      } else {
        const tx = Math.max(x + 0.3, 6.6);
        s.addText(r.text, tb({ x: tx, y: y + 0.02, w: W - M - tx, h: Math.min(rowH - 0.05, 0.6), fontSize: 14, color: COL.ink, valign: "middle" }));
      }
    });
    if (d.note) s.addText(d.note, tb({ x: M, y: H - 1.05, w: W - 2 * M, h: 0.5, fontSize: 13, italic: true, color: COL.muted }));
    return s;
  },
  quiz(pres, d, sec) {
    const s = pres.addSlide({ masterName: "CONTENT", sectionTitle: sec });
    s.addText(d.title || "확인 문제", { placeholder: "title" });
    const n = d.qs.length, cols = 2, rows = Math.ceil(n / cols), gap = 0.3;
    const cw = (W - 2 * M - gap) / cols, ch = (H - 1.6 - 0.8 - gap * (rows - 1)) / rows;
    d.qs.forEach((q, i) => {
      const x = M + (i % cols) * (cw + gap), y = 1.6 + Math.floor(i / cols) * (ch + gap);
      s.addShape("roundRect", { x, y, w: cw, h: ch, rectRadius: 0.1, fill: { color: COL.mist }, line: { color: COL.line, width: 1 },
        objectName: `quiz-${i + 1}` });
      s.addText(`Q${i + 1}`, tb({ x: x + 0.3, y: y + 0.25, w: 1, h: 0.45, fontSize: 20, bold: true, color: COL.coral }));
      s.addText(q, tb({ x: x + 0.3, y: y + 0.8, w: cw - 0.6, h: ch - 1.0, fontSize: 16, color: COL.ink }));
    });
    return s;
  },
  discuss(pres, d, sec) {
    const s = pres.addSlide({ masterName: "TITLE_DARK", sectionTitle: sec });
    s.addText(d.kicker || "함께 생각해 보기", tb({ x: M, y: 0.8, w: 8, h: 0.5, fontSize: 18, bold: true, color: COL.amber }));
    s.addText(d.question, tb({ x: M, y: 1.4, w: W - 2 * M, h: 1.6, fontSize: 32, bold: true, color: COL.paper }));
    if (d.prompts) d.prompts.forEach((p, i) => {
      const y = 3.3 + i * 0.85;
      numberBadge(s, i + 1, M, y, 0.5, COL.teal);
      s.addText(p, tb({ x: M + 0.75, y: y - 0.02, w: W - 2 * M - 0.8, h: 0.6, fontSize: 18, color: "E3F4F1", valign: "middle" }));
    });
    if (d.time) s.addText(d.time, tb({ x: W - M - 3, y: 0.8, w: 3, h: 0.5, fontSize: 16, color: "BFE3DE", align: "right" }));
    return s;
  },
  images(pres, d, sec) {
    // 그림 1~2장과 그림마다 머리말·설명 (그림은 tools/slides/img/ 아래, 가로:세로 약 1.24:1)
    const s = pres.addSlide({ masterName: "CONTENT", sectionTitle: sec });
    s.addText(d.title, { placeholder: "title" });
    const n = d.images.length, gap = 0.5;
    const cw = (W - 2 * M - gap * (n - 1)) / n;
    const ih = Math.min(4.3, cw / (d.ratio || 1.236)), iw = ih * (d.ratio || 1.236);
    d.images.forEach((im, i) => {
      const x = M + i * (cw + gap);
      s.addText(im.head, tb({ x, y: 1.4, w: cw, h: 0.45, fontSize: 17, bold: true, color: i === 0 && n > 1 ? COL.coral : COL.teal }));
      s.addImage({ path: path.join(__dirname, "img", im.file), x: x + (cw - iw) / 2, y: 1.9, w: iw, h: ih,
        altText: im.alt || im.head });
      if (im.caption) s.addText(im.caption, tb({ x, y: 1.95 + ih, w: cw, h: 0.75, fontSize: 13, color: COL.muted }));
    });
    return s;
  },
  stats(pres, d, sec) {
    const s = pres.addSlide({ masterName: "CONTENT", sectionTitle: sec });
    s.addText(d.title, { placeholder: "title" });
    const n = d.stats.length, gap = 0.3, cw = (W - 2 * M - gap * (n - 1)) / n;
    d.stats.forEach((st, i) => {
      const x = M + i * (cw + gap);
      s.addShape("roundRect", { x, y: 1.7, w: cw, h: 2.7, rectRadius: 0.1, fill: { color: i % 2 ? COL.mist : COL.mint },
        line: { color: i % 2 ? COL.mist : COL.mint }, objectName: `stat-${i + 1}` });
      s.addText(st.num, tb({ x, y: 1.95, w: cw, h: 1.2, fontSize: 54, bold: true, color: GROUP_COLORS[i % GROUP_COLORS.length], align: "center", valign: "middle" }));
      s.addText(st.label, tb({ x: x + 0.2, y: 3.2, w: cw - 0.4, h: 1.0, fontSize: 16, bold: true, color: COL.deep, align: "center" }));
    });
    if (d.items) s.addText(bulletRuns(d.items, 16), tb({ x: M, y: 4.75, w: W - 2 * M, h: 1.8 }));
    return s;
  },
  assignment(pres, d, sec) {
    const s = pres.addSlide({ masterName: "TITLE_DARK", sectionTitle: sec });
    s.addText(d.kicker, tb({ x: M, y: 0.8, w: 8, h: 0.5, fontSize: 18, bold: true, color: COL.amber }));
    s.addText(d.title, tb({ x: M, y: 1.35, w: W - 2 * M, h: 1.0, fontSize: 36, bold: true, color: COL.paper }));
    const cw = (W - 2 * M - 0.6) / 3;
    d.facts.forEach((f, i) => {
      const x = M + i * (cw + 0.3);
      s.addShape("roundRect", { x, y: 2.7, w: cw, h: 2.6, rectRadius: 0.1, fill: { color: "175354" },
        line: { color: "175354" }, objectName: `fact-${i + 1}` });
      s.addText(f.head, tb({ x: x + 0.3, y: 2.95, w: cw - 0.6, h: 0.4, fontSize: 15, bold: true, color: COL.amber }));
      s.addText(f.body, tb({ x: x + 0.3, y: 3.45, w: cw - 0.6, h: 1.7, fontSize: 16, color: COL.paper }));
    });
    if (d.footer) s.addText(d.footer, tb({ x: M, y: 5.7, w: W - 2 * M, h: 0.9, fontSize: 15, color: "BFE3DE" }));
    return s;
  },
};

// ---------------------------------------------------------------- 실행
async function buildWeek(num) {
  const nn = String(num).padStart(2, "0");
  const spec = require(path.join(__dirname, "weeks", `week${nn}.js`));
  const pres = new pptxgen();
  pres.layout = "LAYOUT_WIDE";
  pres.theme = { headFontFace: FONT, bodyFontFace: FONT };
  pres.title = `${num}주차 ${spec.topic}`;
  pres.subject = "네트워크 분석 (제주대학교 경영대학원)";
  pres.author = "네트워크 분석 강의";
  defineLayouts(pres, `네트워크 분석 · ${num}주차 ${spec.topic}`);
  for (const sec of spec.sections) {
    pres.addSection({ title: sec.title });
    for (const sl of sec.slides) {
      const slide = R[sl.type](pres, sl, sec.title);
      if (sl.notes) slide.addNotes(sl.notes);
    }
  }
  const out = path.join(ROOT, "weeks", `week${nn}`, "lecture.pptx");
  await pres.writeFile({ fileName: out });
  // 폴더 항목을 빼고 다시 압축 (일부 클라우드 저장소에서 열리지 않는 문제 예방)
  const JSZip = require("jszip");
  const src = await JSZip.loadAsync(fs.readFileSync(out));
  const dst = new JSZip();
  for (const name of Object.keys(src.files)) {
    if (!src.files[name].dir) dst.file(name, await src.files[name].async("nodebuffer"), { createFolders: false });
  }
  fs.writeFileSync(out, await dst.generateAsync({ type: "nodebuffer", compression: "DEFLATE" }));
  console.log("wrote", path.relative(ROOT, out));
}

(async () => {
  const args = process.argv.slice(2).map(Number);
  const all = fs.readdirSync(path.join(__dirname, "weeks")).filter((f) => /^week\d+\.js$/.test(f))
    .map((f) => Number(f.match(/\d+/)[0])).sort((a, b) => a - b);
  for (const n of (args.length ? args : all)) await buildWeek(n);
})();
