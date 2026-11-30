// Анімація конвеєра на <canvas data-lanes="base,buf1">: траєкторії з рушія spn (conveyor-trace.js).
(() => {
  const T = window.CONVEYOR_TRACE;
  if (!T) return;

  const C = {
    ink: '#14181f', soft: '#46505f', mute: '#8a94a3', rule: '#c9d0d9', paper: '#fbfbfa',
    accent: '#1d4ed8', accentSoft: '#dbe4fb', ret: '#d97706', retLine: '#f3d9b5',
  };
  const W = 1120, LANE_H = 250, FOOT = 44;
  const BELT_Y = 96, X0 = 150, STEP = 205, BELT_END = 1050, ENTRY_X = 40;
  const RET_Y = 222, RET_LEFT = 90, BOX = 52, DOT = 8;
  const SPEED = 1; // хвилин моделювання за секунду
  const devX = i => X0 + i * STEP;
  const font = (w, s) => `${w} ${s}px Inter, -apple-system, sans-serif`;
  const fmt = (x, d = 1) => x.toFixed(d).replace('.', ',');

  const legs = [
    [devX(4), BELT_Y, BELT_END, BELT_Y], [BELT_END, BELT_Y, BELT_END, RET_Y],
    [BELT_END, RET_Y, RET_LEFT, RET_Y], [RET_LEFT, RET_Y, RET_LEFT, BELT_Y], [RET_LEFT, BELT_Y, X0, BELT_Y],
  ];
  const lens = legs.map(([a, b, c, d]) => Math.abs(c - a) + Math.abs(d - b));
  const total = lens.reduce((a, b) => a + b, 0);
  const retPoint = f => {
    let pos = Math.min(Math.max(f, 0), 1) * total;
    for (let k = 0; k < legs.length; k++) {
      if (pos <= lens[k]) { const [a, b, c, d] = legs[k], q = pos / lens[k]; return [a + (c - a) * q, b + (d - b) * q]; }
      pos -= lens[k];
    }
    return [X0, BELT_Y];
  };
  const last = (arr, t) => { // останній запис із arr[k][0] <= t
    let lo = 0, hi = arr.length - 1, r = -1;
    while (lo <= hi) { const m = (lo + hi) >> 1; if (arr[m][0] <= t) { r = m; lo = m + 1; } else hi = m - 1; }
    return r;
  };

  function drawLane(g, L, top, t) {
    const dot = (x, y, fill, r = DOT) => { g.beginPath(); g.arc(x, top + y, r, 0, 7); g.fillStyle = fill; g.fill(); };
    const text = (s, x, y, { w = 400, size = 16, fill = C.ink, align = 'left' } = {}) => {
      g.font = font(w, size); g.fillStyle = fill; g.textAlign = align; g.fillText(s, x, top + y);
    };

    const wi = last(L.w, t);
    const mean = wi >= 0 ? L.w[wi][1] : (L.w[0] ? L.w[0][1] : 0);
    const returns = L.backs.filter(b => b[1] > T.t0 && b[1] <= t).length;
    text(L.title, 24, 32, { w: 600, size: 20 });
    text(`середній час перебування ${fmt(mean)} хв`, W - 24, 32, { w: 600, size: 18, fill: C.accent, align: 'right' });
    g.font = font(600, 18);
    const wW = g.measureText(`середній час перебування ${fmt(mean)} хв`).width;
    text(`повернень: ${returns}`, W - 24 - wW - 28, 32, { w: 500, size: 16, fill: C.ret, align: 'right' });

    g.lineWidth = 4; g.lineJoin = 'round'; g.lineCap = 'round';
    g.strokeStyle = C.rule; g.beginPath(); g.moveTo(ENTRY_X, top + BELT_Y); g.lineTo(BELT_END, top + BELT_Y); g.stroke();
    g.strokeStyle = C.retLine; g.beginPath();
    g.moveTo(BELT_END, top + BELT_Y); g.lineTo(BELT_END, top + RET_Y); g.lineTo(RET_LEFT, top + RET_Y); g.lineTo(RET_LEFT, top + BELT_Y);
    g.stroke();
    g.fillStyle = C.mute; g.beginPath();
    g.moveTo(X0 - 30, top + BELT_Y - 7); g.lineTo(X0 - 30, top + BELT_Y + 7); g.lineTo(X0 - 18, top + BELT_Y); g.fill();
    text('4/хв', ENTRY_X - 4, BELT_Y - 14, { size: 13, fill: C.mute });
    text('повернення · 5 хв', (RET_LEFT + BELT_END) / 2, RET_Y + 22, { size: 13, fill: C.ret, align: 'center' });

    const qi = last(L.queue, t);
    const queue = qi >= 0 ? L.queue[qi].slice(1) : L.buffers.map(() => 0);
    const doneIdx = last(L.done, t);
    const done = L.buffers.map(() => 0);
    for (let k = 0; k <= doneIdx; k++) if (L.done[k][0] > T.t0) done[L.done[k][1]]++;
    const busy = L.buffers.map(() => null);
    for (const [i, a, b] of L.busy) if (a <= t && t < b) busy[i] = [a, b];

    L.buffers.forEach((cap, i) => {
      const x = devX(i), bx = x - BOX / 2, by = BELT_Y + 16, on = busy[i];
      g.beginPath(); g.roundRect(bx, top + by, BOX, BOX, 8);
      g.fillStyle = on ? C.accentSoft : C.paper; g.fill();
      g.lineWidth = 2; g.strokeStyle = on ? C.accent : C.rule; g.stroke();
      if (on) dot(x, by + BOX / 2, C.accent, DOT + 2);
      text(`Пристрій ${i + 1}`, x, BELT_Y - 22, { w: 500, size: 14, fill: C.soft, align: 'center' });
      for (let k = 0; k < cap; k++) {
        const sx = bx + BOX + 8, sy = by + 4 + k * 22;
        g.beginPath(); g.roundRect(sx, top + sy, 18, 18, 4);
        g.fillStyle = k < queue[i] ? C.ink : C.paper; g.fill();
        g.lineWidth = 1.5; g.strokeStyle = C.soft; g.stroke();
      }
      text(`оброблено ${done[i]}`, x, by + BOX + 20, { size: 13, fill: C.mute, align: 'center' });
    });

    for (const [i, a, b] of L.moves) if (a <= t && t < b) dot(devX(i) + ((t - a) / (b - a)) * STEP, BELT_Y, C.accent);
    for (const [a, b] of L.backs) if (a <= t && t < b) { const [x, y] = retPoint((t - a) / (b - a)); dot(x, y, C.ret); }
  }

  const views = [...document.querySelectorAll('canvas[data-lanes]')].map(cv => ({
    cv, lanes: cv.dataset.lanes.split(',').map(k => T[k]), slide: cv.closest('.slide'), start: null,
  }));

  function render(v, t) {
    const h = v.lanes.length * LANE_H + FOOT;
    const r = v.cv.getBoundingClientRect();
    const k = Math.max(2, (r.width * devicePixelRatio) / W);
    const pw = Math.round(W * k), ph = Math.round(h * k);
    if (v.cv.width !== pw || v.cv.height !== ph) { v.cv.width = pw; v.cv.height = ph; }
    const g = v.cv.getContext('2d');
    g.setTransform(k, 0, 0, k, 0, 0);
    g.fillStyle = C.paper; g.fillRect(0, 0, W, h);
    v.lanes.forEach((L, j) => {
      drawLane(g, L, j * LANE_H, t);
      if (j) { g.strokeStyle = C.rule; g.lineWidth = 1; g.beginPath(); g.moveTo(24, j * LANE_H); g.lineTo(W - 24, j * LANE_H); g.stroke(); }
    });
    g.font = font(400, 14); g.fillStyle = C.mute; g.textAlign = 'left';
    g.fillText(`t = ${fmt(t).replace(/\B(?=(\d{3})+(?!\d))/g, ' ')} хв моделювання`, 24, h - 16);
    g.textAlign = 'right';
    g.fillText('1 с = 1 хв моделювання · рушій spn', W - 24, h - 16);
  }

  function frame(now) {
    for (const v of views) {
      if (!v.slide.classList.contains('is-active')) { v.start = null; continue; }
      if (v.start === null) v.start = now;
      render(v, T.t0 + (((now - v.start) / 1000) * SPEED) % (T.t1 - T.t0));
    }
    requestAnimationFrame(frame);
  }
  const still = () => views.forEach(v => render(v, T.t0 + 2.5));
  document.fonts.ready.then(still);
  addEventListener('beforeprint', still);
  requestAnimationFrame(frame);
})();
