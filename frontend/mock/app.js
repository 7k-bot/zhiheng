/* =========================================================
   知衡 · 前端原型逻辑（第 1 周）
   ---------------------------------------------------------
   作用：把 window.MOCK 里的假数据渲染成功能一的四个板块。
   第 2 周把 loadMock() 换成 fetch('/api/v1/tasks/xxx/precheck') 即可。
   ========================================================= */

var LEVEL_COLOR = { red: '#C9372E', yellow: '#A98200', green: '#2E8B57' };
var LEVEL_RANGE = { red: '75–100 分区间', yellow: '40–74 分区间', green: '0–39 分区间' };

/* ---------- 页面切换 ---------- */
function go(name) {
  var ids = ['entry', 'loading', 'result', 'marks', 'report'];
  ids.forEach(function (id) {
    var el = document.getElementById('screen-' + id);
    if (el) el.classList.toggle('on', id === name);
  });
  // 顶栏高亮：结果页也算“风险预检”
  var navKey = (name === 'result' || name === 'loading') ? 'entry' : name;
  document.querySelectorAll('.nav a').forEach(function (a) {
    a.classList.toggle('on', a.dataset.nav === navKey);
  });
  window.scrollTo(0, 0);
}

/* ---------- 取数据 ---------- */
function loadMock(mode) {
  // 第 2 周这里换成 fetch 真实接口
  var data = JSON.parse(JSON.stringify(window.MOCK.precheck));
  data.mode = mode;
  if (mode === 'targeted') {
    data.comparison.scope = 'targeted';
    data.comparison.ref_work = {
      work_id: 'up_0002',
      title: '参照文件A_出租屋改造原文.docx',
      author: '用户上传',
      published_at: '—'
    };
  }
  return data;
}

/* ---------- 开始任务（含假进度条） ---------- */
function startTask(mode) {
  var isSelf = mode === 'self_check';
  document.getElementById('ld-mode').textContent = isSelf ? '正在与底库比对' : '正在两份文件间比对';
  document.getElementById('ld-file').textContent = isSelf
    ? '公众号推文_出租屋改造的7个细节.docx　·　全库 12,846 部'
    : '公众号推文_出租屋改造的7个细节.docx　↔　参照文件A_出租屋改造原文.docx';

  go('loading');
  setProgress(0, 'parsing');

  var steps = [
    [600,  22, 'parsing'],
    [1400, 48, 'feature'],
    [2200, 76, 'matching'],
    [2900, 94, 'scoring'],
    [3400, 100, 'scoring']
  ];
  steps.forEach(function (s) {
    setTimeout(function () { setProgress(s[1], s[2]); }, s[0]);
  });
  setTimeout(function () {
    // 第 2 周：数据优先从后端要，连不上才用本地假数据（见 api.js）
    resolveData(mode).then(function (d) {
      renderResult(d);
      go('result');
    });
  }, 3750);
}

function setProgress(p, stage) {
  var bar = document.getElementById('ld-bar');
  if (bar) bar.style.width = p + '%';
  document.querySelectorAll('.stage').forEach(function (el) {
    el.classList.toggle('on', el.dataset.stage === stage);
  });
}

/* ---------- 渲染总入口 ---------- */
function renderResult(d) {
  renderVerdict(d);
  renderRadar(d.radar);
  renderSide(d.radar);
  renderBoard(d.board);
  renderAdjust(d.adjustments);
  renderDetails(d.details);
  renderTotal(d);

  // 页脚标明这次数据是从后端来的还是本地兜底的（自检用）
  var foot = document.getElementById('foot');
  if (foot) {
    foot.textContent = '第 2 周 · 数据源：' + (d.__backend || '本地假数据') +
      ' · 知衡 AIGC 版权合规预检系统';
  }
}

/* ---------- ① 顶部结论区 ---------- */
function renderVerdict(d) {
  var color = LEVEL_COLOR[d.level] || '#C9372E';

  ['red', 'yellow', 'green'].forEach(function (k) {
    var el = document.getElementById('lamp-' + k);
    el.className = 'lamp' + (k === d.level ? ' on ' + k : '');
  });

  var lv = document.getElementById('v-level');
  lv.textContent = d.level_label;
  lv.style.color = color;
  document.getElementById('v-range').textContent = LEVEL_RANGE[d.level] || '';

  var sn = document.getElementById('v-score');
  sn.textContent = d.score;
  sn.style.color = color;

  var g = document.getElementById('v-gauge');
  g.style.width = d.score + '%';
  g.style.background = 'linear-gradient(90deg,#E7A27C,' + color + ')';

  // 标签（数量随模态变化，不写死 3 个）
  var tags = document.getElementById('v-tags');
  var labels = d.tags_label || [];
  var clsMap = ['t-rd', 't-od', 't-yd'];
  var rows = [[], []];
  labels.forEach(function (t, i) {
    rows[i < 2 ? 0 : 1].push('<span class="tag ' + (clsMap[i] || 't-gy') + '">' + t + '</span>');
  });
  rows[1].push('<span class="tag t-gy">' +
    (d.board && d.board.exemption_applied ? '已触发二创豁免' : '未触发二创豁免') + '</span>');
  tags.innerHTML = rows.map(function (r) {
    return '<div class="tagrow">' + r.join('') + '</div>';
  }).join('');

  // 溯源
  var isSelf = d.mode === 'self_check';
  document.getElementById('v-trace').innerHTML =
    '<div><span class="k">待测文件　</span><b>' + d.file.filename + '</b>　' +
      d.file.char_count + ' 字</div>' +
    '<div><span class="k">' + (isSelf ? '比对参照　' : '参照文件　') + '</span>' +
      (isSelf
        ? '底库作品《' + d.comparison.ref_work.title + '》<b>（' + d.comparison.ref_work.published_at + '）</b>'
        : '《' + d.comparison.ref_work.title + '》') + '</div>' +
    '<div><span class="k">模式　　　</span>' +
      (isSelf
        ? '智能自查 · 全库 ' + d.comparison.kb_total.toLocaleString() + ' 部检索'
        : '定向对比 · 仅在两份文件间比对') +
      ' · 耗时 ' + (d.comparison.elapsed_ms / 1000).toFixed(1) + ' 秒</div>';
}

/* ---------- ② 雷达图 ---------- */
function renderRadar(r) {
  var W = 400, H = 280, cx = 200, cy = 140, R = 86;
  var n = r.dims.length;
  document.getElementById('radar-sub').textContent = '文本模态 · ' + n + ' 维';

  function pt(i, ratio) {
    var a = (-90 + i * 360 / n) * Math.PI / 180;
    return [cx + Math.cos(a) * R * ratio, cy + Math.sin(a) * R * ratio];
  }

  var svg = '<svg width="' + W + '" height="' + H + '" viewBox="0 0 ' + W + ' ' + H + '">';

  // 网格圈
  [0.25, 0.5, 0.75, 1].forEach(function (f) {
    var pts = [];
    for (var i = 0; i < n; i++) { var p = pt(i, f); pts.push(p[0].toFixed(1) + ',' + p[1].toFixed(1)); }
    svg += '<polygon points="' + pts.join(' ') + '" fill="none" stroke="' +
      (f === 1 ? '#DCE2EC' : '#EDF0F5') + '" stroke-width="1"/>';
  });

  // 轴线
  for (var i = 0; i < n; i++) {
    var e = pt(i, 1);
    svg += '<line x1="' + cx + '" y1="' + cy + '" x2="' + e[0].toFixed(1) + '" y2="' + e[1].toFixed(1) +
      '" stroke="#E1E6EE" stroke-width="1"/>';
  }

  // 数据多边形
  var dps = [], dots = '';
  r.dims.forEach(function (dim, i) {
    var p = pt(i, dim.value);
    dps.push(p[0].toFixed(1) + ',' + p[1].toFixed(1));
    dots += '<circle cx="' + p[0].toFixed(1) + '" cy="' + p[1].toFixed(1) +
      '" r="3.2" fill="#fff" stroke="#C9372E" stroke-width="1.8"/>';
  });
  svg += '<polygon points="' + dps.join(' ') +
    '" fill="rgba(201,55,46,0.16)" stroke="#C9372E" stroke-width="1.8" stroke-linejoin="round"/>' + dots;

  // 轴标签 + 数值
  r.dims.forEach(function (dim, i) {
    var a = (-90 + i * 360 / n) * Math.PI / 180;
    var lx = cx + Math.cos(a) * (R + 24);
    var ly = cy + Math.sin(a) * (R + 24);
    var anchor = Math.abs(Math.cos(a)) < 0.2 ? 'middle' : (Math.cos(a) > 0 ? 'start' : 'end');
    var dy = Math.abs(Math.sin(a)) > 0.7 ? (Math.sin(a) < 0 ? -6 : 12) : 4;
    svg += '<text x="' + lx.toFixed(1) + '" y="' + (ly + dy).toFixed(1) + '" text-anchor="' + anchor +
      '" font-size="11" font-weight="700" fill="#414B59">' + dim.name +
      ' <tspan fill="#C9372E">' + Math.round(dim.value * 100) + '%</tspan></text>';
  });

  // 中心总分
  svg += '<circle cx="' + cx + '" cy="' + cy + '" r="29" fill="#fff" stroke="#E6E9EF" stroke-width="1"/>' +
    '<text x="' + cx + '" y="' + (cy - 2) + '" text-anchor="middle" font-size="18" font-weight="800" ' +
    'fill="#16202E" font-family="Segoe UI">' + r.total + '</text>' +
    '<text x="' + cx + '" y="' + (cy + 12) + '" text-anchor="middle" font-size="8.5" ' +
    'fill="#8B95A3">综合相似度</text>';

  svg += '</svg>';
  document.getElementById('radar').innerHTML = svg;
}

/* ---------- 雷达右侧：权重构成 ---------- */
function renderSide(r) {
  var html = '';
  r.dims.forEach(function (d, i) {
    html += '<div class="wt">' +
      '<span class="d">' + d.name + '</span>' +
      '<span class="w">×' + Math.round(d.weight * 100) + '%</span>' +
      '<span class="barwrap"><i style="width:' + (d.value * 100) + '%' +
        (i === 0 ? ';background:#C9372E' : '') + '"></i></span>' +
      '<span class="c">' + d.contribution.toFixed(1) + '</span>' +
    '</div>';
  });
  html += '<div class="wt sum">' +
    '<span class="d">加权合计</span><span class="w">100%</span>' +
    '<span class="barwrap"><i style="width:' + r.total + '%;background:#C9372E"></i></span>' +
    '<span class="c">' + r.total + '</span></div>';

  html += '<div style="margin-top:10px;padding-top:9px;border-top:1px solid #EFF1F5;' +
    'font-size:10.5px;color:#8B95A3;line-height:1.85">' +
    '<div style="display:flex;gap:7px"><span style="width:34px;font-weight:700">图片</span>' +
      '<span>角色形象 · 动作与站位 · 色彩与画风 · 画面文字 / Logo</span></div>' +
    '<div style="display:flex;gap:7px"><span style="width:34px;font-weight:700">视频</span>' +
      '<span>画面直接搬运 · 人物形象 · 原声台词 · 声纹特征 · 故事剧情</span></div>' +
    '</div>';

  document.getElementById('rside').innerHTML = html;
}

/* ---------- ③ 防伪与合规看板 ---------- */
function renderBoard(b) {
  var html = '';

  b.items.forEach(function (it) {
    html += '<div class="tile">';
    html += '<div class="lb">' + it.name + '</div>';

    if (it.key === 'ai') {
      html += '<div class="big" style="color:#C9372E">' + Math.round(it.value * 100) +
        '<small>%</small></div>';
      html += '<div class="cap">高位 · 疑似 AI 辅助写作</div>';
      html += '<div class="judge">判定：' + it.note + ' → 风险加权 <b>+6.0</b></div>';
      html += '<div class="bare"><i style="width:' + (it.value * 100) +
        '%;background:linear-gradient(90deg,#F0A78F,#C9372E)"></i></div>';
      html += '<div class="mttl"><span>0%</span><span>阈值 60%</span><span>100%</span></div>';
    }

    if (it.key === 'commercial') {
      var lvl = { high: '高', medium: '中', low: '低' }[it.value] || '低';
      var fill = { high: 3, medium: 2, low: 1 }[it.value] || 0;
      html += '<div class="big" style="color:#BE6520">' + lvl + '<small>级</small></div>';
      html += '<div class="cap">' + it.note + '</div>';
      html += '<div class="judge">判定：构成商业使用场景 → 风险加权 <b>+3.0</b></div>';
      html += '<div class="segs">' +
        [0, 1, 2].map(function (i) {
          return '<i class="' + (i < fill ? 'f' + (i + 1) : '') + '"></i>';
        }).join('') + '</div>';
      html += '<div class="mttl"><span>低</span><span>中</span><span>高</span></div>';
    }

    if (it.key === 'originality') {
      var pct = Math.round(it.value * 100);
      html += '<div class="big" style="color:#2B4FCC">' + pct + '<small>%</small></div>';
      html += '<div class="cap">原创占比 ' + pct + '% · 复用表述 ' + (100 - pct) + '%</div>';
      html += '<div class="judge">判定：未达 40% 豁免线 → 仅降级 <b>−6.0</b></div>';
      html += '<div style="display:flex;height:7px;border-radius:4px;overflow:hidden">' +
        '<div style="width:' + pct + '%;background:#94A6C8"></div>' +
        '<div style="width:' + (100 - pct) + '%;background:#E9EDF3"></div></div>';
      html += '<div class="mttl"><span>未触发二创豁免</span><span>仅降级 −6</span></div>';
    }

    html += '</div>';
  });

  document.getElementById('board').innerHTML = html;
}

/* ---------- 分数调整条 ---------- */
function renderAdjust(a) {
  var html = '<span>加权相似度 <b>' + a.base + '</b></span>';
  a.items.forEach(function (it) {
    var cls = it.delta >= 0 ? 'plus' : 'minus';
    var sign = it.delta >= 0 ? '+' : '';
    html += '<span style="width:1px;height:11px;background:#DCE2EA"></span>' +
      '<span title="' + it.reason + '">' + it.name + ' <span class="' + cls + '">' +
      sign + it.delta.toFixed(1) + '</span></span>';
  });
  html += '<span style="color:#8B95A3">＝</span>' +
    '<span>综合风险分数 <span class="fin">' + a.final + '</span></span>';
  document.getElementById('adj').innerHTML = html;
}

/* ---------- ④ 维度明细 ---------- */
function renderDetails(list) {
  var dotColor = { high: '#C9372E', medium: '#BE6520', low: '#2E8B57' };
  var html = '';
  var sum = 0;

  list.forEach(function (d) {
    var val = (typeof d.value === 'number')
      ? Math.round(d.value * 100) + '%'
      : ({ high: '高', medium: '中', low: '低' }[d.value] || d.value);
    var sign = d.contribution >= 0 ? '+' : '−';
    var cls = d.contribution >= 0 ? 'plus' : 'minus';
    sum += d.contribution;

    html += '<div class="tr">' +
      '<div class="c1"><span class="sw" style="background:' + dotColor[d.status] + '"></span>' +
        '<b style="font-weight:700;color:#16202E;font-size:12px">' + d.name + '</b></div>' +
      '<div class="c2">' + d.category + '</div>' +
      '<div class="c3"><span class="numv">' + val + '</span></div>' +
      '<div class="c4"><span class="st ' + d.status + '">' +
        ({ high: '严重', medium: '关注', low: '偏低' }[d.status]) + '</span></div>' +
      '<div class="c5"><span class="' + cls + '">' + sign + Math.abs(d.contribution).toFixed(1) + '</span></div>' +
      '<div class="c6">' + d.basis + '</div>' +
    '</div>';
  });

  document.getElementById('details').innerHTML = html;
  document.getElementById('t-count').textContent = list.length;
}

/* ---------- 底部合计 ---------- */
function renderTotal(d) {
  var plus = 0, minus = 0;
  d.adjustments.items.forEach(function (it) {
    if (it.delta >= 0) plus += it.delta; else minus += it.delta;
  });
  document.getElementById('t-formula').innerHTML =
    d.adjustments.base + ' <span class="plus">+' + plus.toFixed(1) + '</span> ' +
    '<span class="minus">' + minus.toFixed(1) + '</span> ＝';
  document.getElementById('t-score').textContent = d.score;
}

/* ---------- 启动 ----------
   直接访问 index.html#result 会跳过入口，直接看结果页。
   录屏或截图时用这个地址，省得每次点两下。 */
(function boot() {
  if (location.hash === '#result') {
    renderResult(loadMock('self_check'));
    go('result');
  } else if (location.hash === '#entry') {
    go('entry');
  }
})();
