/* =========================================================
   知衡 · 数据接入层（第 2 周）
   ---------------------------------------------------------
   作用：优先问后端要真结果；后端没开就退回本地假数据。

   为什么这么设计：
     演示时经常只有前端（双击 html），后端没起。
     如果直接报错，页面就白屏了 —— 对答辩是灾难。
     所以"能连就连，连不上就用本地兜底"，两条路都能演示。

   后端跑起来后，刷新页面就自动变成真数据，代码一行不用改。
   ========================================================= */

var API_BASE = 'http://127.0.0.1:8000/api/v1';
var API_TIMEOUT = 1500;      // 健康检查超时（毫秒），超时就直接走本地

/* 带超时的 fetch —— 后端没开时不会卡住页面 */
function fetchTimeout(url, options, ms) {
  return new Promise(function (resolve, reject) {
    var timer = setTimeout(function () { reject(new Error('timeout')); }, ms || API_TIMEOUT);
    fetch(url, options || {})
      .then(function (r) {
        clearTimeout(timer);
        if (!r.ok) throw new Error('HTTP ' + r.status);
        return r.json();
      })
      .then(resolve)
      .catch(function (e) { clearTimeout(timer); reject(e); });
  });
}

function postJson(url, body) {
  return fetchTimeout(url, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body)
  });
}

/* 轮询任务状态，直到 done / failed 或超时 */
function pollTask(taskId, triesLeft) {
  if (triesLeft <= 0) return Promise.reject(new Error('poll timeout'));
  return fetchTimeout(API_BASE + '/tasks/' + taskId).then(function (t) {
    if (t.status === 'done') {
      return fetchTimeout(API_BASE + '/tasks/' + taskId + '/precheck');
    }
    if (t.status === 'failed') throw new Error('任务失败');
    return new Promise(function (r) { setTimeout(r, 400); })
      .then(function () { return pollTask(taskId, triesLeft - 1); });
  });
}

/* 走一遍真实后端：健康检查 → 建文件 → 建任务 → 轮询 → 取结果 */
function loadFromApi(mode) {
  return fetchTimeout(API_BASE + '/health', {}, 800)
    .then(function () {
      return postJson(API_BASE + '/files', {
        filename: mode === 'self_check'
          ? '公众号推文_出租屋改造的7个细节.docx'
          : '公众号推文_出租屋改造的7个细节.docx',
        modality: 'text',
        char_count: 1842
      });
    })
    .then(function (file) {
      return postJson(API_BASE + '/tasks', {
        mode: mode,
        file_ids: mode === 'self_check' ? [file.file_id] : [file.file_id, file.file_id]
      });
    })
    .then(function (task) { return pollTask(task.task_id, 25); });
}

/* 统一入口：先试真接口，失败退回本地假数据 */
function resolveData(mode) {
  return loadFromApi(mode)
    .then(function (d) {
      d.__source = 'api';
      d.__backend = '真实接口';
      return d;
    })
    .catch(function (err) {
      console.log('[知衡] 后端未连接，使用本地数据：', err.message);
      var d = JSON.parse(JSON.stringify(window.MOCK.precheck));
      d.mode = mode;
      if (mode === 'targeted') {
        d.comparison.scope = 'targeted';
        d.comparison.ref_work = {
          work_id: 'up_0002',
          title: '参照文件A_出租屋改造原文.docx',
          author: '用户上传',
          published_at: '—'
        };
      }
      d.__source = 'mock';
      d.__backend = '本地假数据（后端未启动）';
      return d;
    });
}
