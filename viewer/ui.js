// The parts that the pages of the viewer share: escape a text, colour a district, a long list, filters.
// Nothing here knows what a row of the data is. index.html loads this file before app.js, in one scope,
// so no name may stand in both (tests/test_viewer_ui.py).

function escapeHtml(t) {
  return String(t).replace(/[&<>"']/g, c => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
  }[c]));
}

const DISTRICT_COLORS = [
  "#3b82f6", "#ef4444", "#22c55e", "#f59e0b", "#8b5cf6", "#06b6d4",
  "#ec4899", "#84cc16", "#f97316", "#14b8a6", "#6366f1", "#a16207",
];

function districtColor(d) {
  let h = 0;
  for (const ch of d) h = (h * 31 + ch.codePointAt(0)) >>> 0;
  return DISTRICT_COLORS[h % DISTRICT_COLORS.length];
}

// windowed-list: render only the rows near the viewport. Written once for
// both lists (the viewer's project list and the dashboard's future drill-
// down), per the board's E3: the helper takes the container, the row data,
// a row factory, and the row height; it renders [first - buffer, last +
// buffer] and spacers top and bottom so the scrollbar never jumps. The
// container re-renders when the reader scrolls past a row height. The
// offset comes from the container's scrollTop (the browser's; the harness's
// stub agrees).
const WINDOW_BUFFER_ROWS = 8;

function renderWindowedList(container, rows, makeItem, rowHeight, emptyText) {
  const viewH = (container.clientHeight && container.clientHeight > 0)
    ? container.clientHeight : 920;
  const scrollTop = container.scrollTop || 0;
  const firstVisible = Math.floor(scrollTop / rowHeight);
  const viewportRows = Math.ceil(viewH / rowHeight);
  const start = Math.max(0, firstVisible - WINDOW_BUFFER_ROWS);
  const end = Math.min(rows.length, firstVisible + viewportRows + WINDOW_BUFFER_ROWS);
  container.innerHTML = "";
  if (!rows.length) {
    const empty = document.createElement("div");
    empty.className = "empty-item";
    empty.textContent = emptyText;
    container.appendChild(empty);
    return;
  }
  const padTop = document.createElement("div");
  padTop.className = "window-spacer";
  padTop.style.height = (start * rowHeight) + "px";
  container.appendChild(padTop);
  for (let i = start; i < end; i++) {
    const el = makeItem(rows[i]);
    el.dataset.windowIndex = String(i);
    container.appendChild(el);
  }
  const padBottom = document.createElement("div");
  padBottom.className = "window-spacer";
  padBottom.style.height = ((rows.length - end) * rowHeight) + "px";
  container.appendChild(padBottom);
}

// One drop-down of check boxes for each dimension {key, label, options, text?, count?}: text(option) is what the
// reader sees, count(option) a number behind it. chosen[key] is the Set of the checked options; it is changed in
// place, and `changed(key)` is called after each change. Returns the elements in the order of the dimensions. One drop-down is open at a time, and a click elsewhere closes it.
function filterDropdowns(dims, chosen, changed) {
  const panels = [];
  const close = () => panels.forEach(panel => { panel.hidden = true; });
  document.addEventListener("click", close);
  return dims.map(dim => {
    const picked = chosen[dim.key];
    const wrap = document.createElement("div");
    wrap.className = "dd";
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "dd-btn";
    const panel = document.createElement("div");
    panel.className = "dd-panel";
    panel.hidden = true;
    panels.push(panel);

    function refreshBtn() {
      btn.textContent = dim.label + (picked.size ? `（${picked.size}）` : "") + " ▾";
      btn.className = picked.size ? "dd-btn on" : "dd-btn";
    }
    // 全選 or 清除: every option of this drop-down at once
    function actionButton(text, on) {
      const b = document.createElement("button");
      b.type = "button";
      b.textContent = text;
      b.onclick = e => {
        e.stopPropagation();
        picked.clear();
        if (on) dim.options.forEach(opt => picked.add(opt));
        panel.querySelectorAll("input[type=checkbox]").forEach(cb => cb.checked = on);
        refreshBtn();
        changed(dim.key);
      };
      return b;
    }
    function buildOptions() {
      panel.innerHTML = "";
      const actions = document.createElement("div");
      actions.className = "dd-actions";
      actions.append(actionButton("全選", true), actionButton("清除", false));
      panel.appendChild(actions);
      dim.options.forEach(opt => {
        const lab = document.createElement("label");
        lab.className = "dd-opt";
        const cb = document.createElement("input");
        cb.type = "checkbox";
        cb.value = opt;
        cb.checked = picked.has(opt);
        cb.onchange = () => {
          if (cb.checked) picked.add(opt);
          else picked.delete(opt);
          refreshBtn();
          changed(dim.key);
        };
        const span = document.createElement("span");
        span.textContent = dim.text ? dim.text(opt) : opt;
        lab.append(cb, span);
        if (dim.count) {
          const n = document.createElement("span");
          n.className = "n";
          n.textContent = dim.count(opt).toLocaleString("en");
          lab.append(n);
        }
        panel.appendChild(lab);
      });
    }
    btn.onclick = e => {
      e.stopPropagation();
      const wasHidden = panel.hidden;
      close();
      if (wasHidden) {
        buildOptions();
        panel.hidden = false;
      }
      refreshBtn();
    };
    wrap.append(btn, panel);
    refreshBtn();
    return wrap;
  });
}
