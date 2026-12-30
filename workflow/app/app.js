'use strict';
/* AI Course. Talks to course_ui.py through the WebView2 host (one JSON request per message). */
let D = null, page = 'home', runId = '', detailData = null, docTab = 0, seq = 0, picked = '', view = '';
let film = 0, words = [['', '']], conns = null, lastView = '', putNote = '', composing = false, newRefs = [], doctorResult = null;
const pending = new Map();
const $ = s => document.querySelector(s);
const esc = v => String(v ?? '').replace(/[&<>"']/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[c]));
const when = t => esc(String(t || '').slice(5, 16).replace('T', ' '));
const STATUS = {QUEUED: '准备开始', RUNNING: '进行中', WAITING_H1: '等你看样片、确认方案', WAITING_H2: '等你看视频、验收', PAUSED: '已暂停', BLOCKED: '需要你决定', ACCEPTED: '已验收', CANCELLED: '已终止'};
const STEP = {pending: '等待中', running: '进行中', done: '完成', revise: '要求修改', blocked: '需要你决定', waiting: '等你', hold: '等额度'};
const EXEC = {claude: 'Claude Code', codex: 'Codex', local: '本机程序'};
const PUB = {PENDING: '等待发布', SCHEDULED: '已排期', SENDING: '发布中', SUBMITTED: '已提交，待核对上线', ONLINE: '已上线', FAILED: '失败，可重试', UNKNOWN: '结果未知，请先核对', DRYRUN: '演练'};
const SOCIAL = ['youtube', 'shorts', 'x', 'facebook', 'instagram', 'tiktok'];
const EFFORTS = [['', '默认（xhigh）'], ['high', 'high'], ['xhigh', 'xhigh'], ['max', 'max（最深，最耗额度）']];

const host = window.chrome && window.chrome.webview;
function request(q) {
  return new Promise((resolve, reject) => {
    const req = ++seq;
    pending.set(req, {resolve, reject});
    const msg = {...q, req};
    if (host) host.postMessage(msg); else setTimeout(() => window.mockReply(msg), 30);
  });
}

function onReply(r) {
  const p = pending.get(r.req);
  if (!p) return;
  pending.delete(r.req);
  if (r.error) { toast(r.error, true); p.reject(new Error(r.error)); } else p.resolve(r);
}

function toast(text, err) {
  const t = $('#toast'); t.textContent = text; t.className = 'show' + (err ? ' err' : '');
  clearTimeout(toast.h); toast.h = setTimeout(() => t.className = '', err ? 6000 : 2600);
}
if (host) host.addEventListener('message', e => onReply(e.data));
else { const s = document.createElement('script'); s.src = 'mock.js'; s.onload = () => load(); document.head.appendChild(s); }
window.onReply = onReply;

async function act(q, then) {
  try { const r = await request(q); if (r.message) toast(r.message); if (then) await then(r); await load(); return r; }
  catch (e) { return null; }
}
async function load(quiet) {
  const at = page + runId;
  try {
    const d = await request({cmd: 'state'});
    if (page === 'run' && runId) { const r = await request({cmd: 'run', id: runId}); if (at === page + runId) detailData = r; }
    D = d;
  } catch (e) { if (page === 'run' && !detailData) page = 'home'; return; }
  const now = JSON.stringify([D, page === 'run' ? detailData : 0], (k, v) => k === 'req' || k === 'updated' || k === 'heartbeat' ? undefined : v);
  if (quiet && now === lastView) return;   // nothing new: leave the page and what Phil is typing alone
  if (quiet && [...document.querySelectorAll('video,audio')].some(m => !m.paused && !m.ended)) return;   // do not interrupt what Phil is watching
  lastView = now;
  render();
  document.body.dataset.ready = 'yes';
}
function go(p, id) {
  page = p; $('#content').scrollTop = 0;
  if (id !== undefined) { runId = id; docTab = 0; picked = ''; view = ''; film = 0; words = [['', '']]; }
  if (p === 'run') detailData = null;
  render(); if (p === 'run') load();
}
window.go = go;

const needsPhil = r => ['WAITING_H1', 'WAITING_H2', 'BLOCKED'].includes(r.status) || (r.todo || []).length > 0;
const statusText = r => r.status === 'PAUSED' && r.resume_at ? (r.waiting_for === 'network' ? '稍后重试，' : '等额度恢复，') + when(r.resume_at) + ' 自动继续' : STATUS[r.status];

function keepForm(draw) {   // redrawing must not lose what Phil typed, opened or scrolled to
  const key = page + runId, same = keepForm.key === key, old = {}, open = {};
  if (same) {
    document.querySelectorAll('#content [id]').forEach(e => { if (e.matches('input,select:not([data-pick]),textarea')) old[e.id] = ['checkbox', 'radio'].includes(e.type) ? e.checked : e.value; });
    document.querySelectorAll('#content details[id]').forEach(d => open[d.id] = d.open);
  }
  const f = document.activeElement, at = same && f && f.id && f.matches('textarea') ? [f.id, f.selectionStart, f.selectionEnd, f.scrollTop] : null;
  const media = same ? [...document.querySelectorAll('#content video[id],#content audio[id]')].map(m => [m.id, m.getAttribute('src'), m.currentTime]) : [];
  const top = $('#content').scrollTop, tab = view + docTab, docTop = same && keepForm.tab === tab && $('#content .doc') ? $('#content .doc').scrollTop : 0;
  draw();
  for (const [id, v] of Object.entries(old)) { const e = document.getElementById(id); if (e) { if (['checkbox', 'radio'].includes(e.type)) e.checked = v; else if (e.tagName !== 'SELECT' || [...e.options].some(o => o.value === v)) e.value = v; } }
  for (const [id, v] of Object.entries(open)) { const d = document.getElementById(id); if (d) d.open = v; }
  for (const [id, src, at] of media) { const m = document.getElementById(id); if (m && at && m.getAttribute('src') === src) m.currentTime = at; }
  if ($('#content .doc')) $('#content .doc').scrollTop = docTop;
  if (same) $('#content').scrollTop = top;
  const talk = $('#talk'); if (talk) talk.scrollTop = talk.scrollHeight;
  if (at && document.getElementById(at[0])) { const e = document.getElementById(at[0]); e.focus({preventScroll: true}); e.setSelectionRange(at[1], at[2]); e.scrollTop = at[3]; }
  keepForm.key = key; keepForm.tab = tab;
}
function render() {
  if (!D) return;
  const nav = [['home', '首页'], ['roles', '角色'], ['settings', '设置']], w = D.runs.filter(needsPhil).length;
  $('#side').innerHTML = `<div class="brand">AI Course<span>课程工作流</span></div>` +
    nav.map(([k, t]) => `<button data-go="${k}" class="${page === k || (page === 'run' && k === 'home') ? 'on' : ''}">${t}${k === 'home' && w ? `<span class="count">${w}</span>` : ''}</button>`).join('') +
    `<div class="foot">版本 ${esc(D.version)}<br>你只需要看样片、确认方案（H1），再看视频、验收（H2）。过程中可以随时写意见。</div>`;
  const u = D.usage;
  $('#bar').innerHTML = `<div class="title">${{home: '首页', roles: '角色', settings: '设置', run: '课程'}[page]}</div><span class="small muted">最近 ${D.window} 小时：Claude ${u.claude.window} 次 · Codex ${u.codex.window} 次</span><button data-act="refresh">刷新</button>`;
  keepForm(() => { $('#content').innerHTML = ({home, roles: roleList, settings: settingsPage, run: runPage})[page](); });
}

/* ---------------------------------------------------------------- home */
function home() {
  const w = D.runs.filter(needsPhil), live = D.runs.filter(r => !needsPhil(r) && r.status !== 'ACCEPTED'), done = D.runs.filter(r => r.status === 'ACCEPTED' && !needsPhil(r));
  const list = (title, rows) => rows.length ? `<h2>${title}</h2><div class="card list">${rows.map(item).join('')}</div>` : '';
  return `<div class="hero"><h1>写下你要的课程</h1>
    <p>AI 先写方案，设计人物和场景，并做一段真人样片，你看过画面、听过声音再确认。之后制作各集：剧本、审查、英文配音、真人镜头、教学画面、试学，最后把完整视频交给你。</p>
    <textarea id="direction" maxlength="3000" placeholder="例：做一套 3 集的视频课，教没有基础的学生看懂植被指数 NDVI，每集约 4 分钟，一位农场主和一位遥感专家对话。&#10;写明给谁看、学完能做什么、几集、想要什么人物和场景会更准；没写的由方案提出，你来选。"></textarea>
    <div class="opts"><div><label>项目</label><select id="project">${D.projects.map(p => `<option value="${esc(p.id)}">${esc(p.name)} · ${esc(p.id.split('/')[1])}</option>`).join('')}<option value="__new">＋ 新建项目…</option></select></div>
      <div><label>新项目名称（选择“新建项目”时填写）</label><input id="newProject" maxlength="60" placeholder="例：遥感入门"></div>
      <button class="primary" data-act="create" style="height:38px">开始</button></div>
      <div class="row" style="margin-top:10px"><button data-act="pickRefs">添加参考资料</button><span class="small">${newRefs.length ? newRefs.map((f, i) => `${esc(f.split(/[\\/]/).pop())} <a data-act="dropRef" data-i="${i}" style="color:#fff;text-decoration:underline">移除</a>`).join('　') : '可选：讲义、大纲、论文。AI 会先读再写，内容会发送给订阅模型。'}</span></div></div>
    ${list('等你处理', w)}${list('进行中', live)}${list('已完成', done)}${D.runs.length ? '' : '<div class="card empty">还没有课程</div>'}`;
}
function item(r) {
  const line = r.todo.length ? '等你：' + r.todo.join('、') : r.now.length ? '正在做：' + r.now.join('、') : '';
  return `<div class="item" data-run="${esc(r.id)}"><span class="tag E">${r.episodes ? r.episodes + ' 集' : '新课程'}</span>
    <div><b>${named(r, r.direction)}</b><div class="small muted">${esc(r.project_name)} · 创建 ${when(r.created)} · ${r.done}/${r.total} 步${line ? ' · ' + esc(line) : ''}</div>
    ${r.error && !r.todo.length ? `<div class="small" style="color:var(--warn)">${esc(r.error.slice(0, 200))}</div>` : ''}<div class="progress"><i style="width:${Math.round(100 * r.done / r.total)}%"></i></div></div>
    <span class="st ${r.status}">${statusText(r)}</span></div>`;
}

/* ---------------------------------------------------------------- one course */
const look = x => x.status === 'pending' && x.hold ? 'hold' : x.status || 'pending';
function lane(steps) {   // the steps of one episode belong together, as small buttons
  const parts = [...new Set(steps.map(x => x.part || ''))];
  return parts.map(p => { const own = steps.filter(x => (x.part || '') === p);
    return p ? `<div class="ep"><b>第 ${+p.slice(2)} 集</b>${own.map(x => { const k = look(x); return `<button class="mini ${k} ${picked === x.id ? 'on' : ''}" data-step="${esc(x.id)}"><span>${esc(x.title.split('：')[0])}</span><span class="who">${k === 'pending' ? '' : esc(STEP[k])}</span></button>`; }).join('')}</div>` : own.map(box).join(''); }).join('');
}
function box(x) {
  const k = look(x), a = x.acting, model = m => m ? ' · ' + esc(m) : '';
  const line = k === 'running' ? (a ? `${esc(a.role)} · ${EXEC[a.provider]}${model(a.model)} · 从 ${esc((a.since || x.started || '').slice(11, 16))} 开始` : '本机程序：' + esc(x.doing || '正在执行'))
    : k === 'hold' ? `${x.hold.kind === 'network' ? '稍后重试' : '等额度恢复'}，${when(x.hold.until)} 继续` : k === 'done' ? esc(x.role ? [x.role, EXEC[x.provider]].filter(Boolean).join(' · ') : x.kind === 'gate' ? '已确认' : '本机程序')
    : k === 'pending' ? (x.waits.length ? '等：' + esc(x.waits.slice(0, 2).join('、')) + (x.waits.length > 2 ? ` 等 ${x.waits.length} 步` : '') : '排队，马上开始') : esc(STEP[k]);
  return `<button class="box ${k} ${picked === x.id ? 'on' : ''}" data-step="${esc(x.id)}"><b>${esc(x.title)}</b>${x.attempts > 1 && k !== 'done' ? ` <span class="who">第 ${x.attempts} 次</span>` : ''}<div class="who">${line}</div></button>`;
}
function stepDetail(x) {
  const k = look(x), v = x.verdict;
  return `<div class="card" style="margin-top:10px"><div class="row spread"><h3>${esc(x.title)} <span class="small muted">${esc(x.role || '')} ${esc(x.role_name)}</span></h3><div class="row"><span class="st ${k}">${STEP[k]}</span><a data-step="">收起</a></div></div>
    <p class="small muted">${x.after.length ? '需要先完成：' + esc(x.after.join('、')) : '一开始就可以做'}${x.will ? ` · 将由 ${EXEC[x.will]}${x.will_model ? ' · ' + esc(x.will_model) : '（最强模型）'} 执行` : ''}${x.provider ? ` · 由 ${EXEC[x.provider] || esc(x.provider)}${x.model ? ' · ' + esc(x.model) : ''} 完成` : ''}${x.seconds ? ` · ${Math.max(1, Math.round(x.seconds / 60))} 分钟` : ''}</p>
    ${x.hold ? `<p class="small">${esc(x.hold.why)}</p>` : ''}${x.summary ? `<p class="small" style="white-space:pre-line">${esc(x.summary)}</p>` : ''}${x.before && x.status !== 'done' ? `<p class="small muted">上一版：${esc(x.before)}</p>` : ''}
    ${x.check ? `<p class="small">${EXEC[x.check.provider] || 'Claude Code'} 复核：${x.check.verdict === 'pass' ? '✅ 通过' : '↩ 要求修改'} · ${esc(x.check.summary)}</p>` : ''}
    ${v ? `<p class="small">${v.verdict === 'pass' ? '✅ 通过' : '↩ 要求修改'}${v.score != null ? ' · ' + esc(v.score) + '/10' : ''} · ${esc(v.summary)}</p>${(v.issues || []).slice(0, 12).map(i => `<div class="issue ${esc(i.severity)}">${esc(i.detail)}</div>`).join('')}` : ''}
    ${x.status !== 'done' ? (x.problems || []).slice(0, 6).map(p => `<div class="issue blocker">${esc(p)}</div>`).join('') : ''}
    ${x.files.length ? `<div class="step"><div></div><div class="files">${x.files.map(o => `<a data-file="${esc(o)}">${esc(o.split('/').slice(-2).join('/'))}</a>`).join('')}${x.more ? `<span class="small muted">另有 ${x.more} 个</span>` : ''}</div></div>` : ''}</div>`;
}
function runPage() {
  if (!detailData) return '<p class="muted">正在读取…</p>';
  const {run: s, steps, phases} = detailData, final = ['ACCEPTED', 'CANCELLED'].includes(s.status), at = steps.find(x => x.id === picked), b = [];
  if (s.alive && !s.pause) b.push('<button data-act="pause">做完手上的再暂停</button><button data-act="pauseNow">立即暂停</button>');
  if (s.alive && s.pause) b.push('<span class="small muted">正在暂停…</span>');
  if (!s.alive && ['PAUSED', 'QUEUED', 'RUNNING'].includes(s.status)) b.push(`<button class="primary" data-act="resume">${s.resume_at ? '立即继续' : '继续'}</button>`);
  if (!final) b.push(`<button class="danger" data-act="cancel">${s.revising ? '放弃修订' : '终止'}</button>`);
  b.push('<button data-act="openProject">打开项目目录</button>');
  const need = steps.filter(x => x.status === 'blocked').map(decideCard).join('');
  return `<div class="card"><div class="row spread"><div style="flex:1;min-width:300px"><span class="st ${s.status}">${statusText(s)}</span>${s.version > 1 ? ` <span class="tag">第 ${s.version} 版${s.revising ? '（修订中，已发布的版本仍在线）' : ''}</span>` : ''}
    <h1 style="margin-top:8px">${named(s, s.direction.slice(0, 160))}</h1>${s.title ? `<p class="small">${esc(s.direction.slice(0, 200))}${s.direction.length > 200 ? '…' : ''}</p>` : ''}<p class="small muted">${esc(s.id)} · ${esc(s.project_name)}${(s.episodes || []).length ? ` · ${s.episodes.length} 集` : ''} · AI 调用 ${s.usage.calls} 次（${s.cap >= 1e6 ? "不限次数" : "上限 " + s.cap}）</p></div><div class="row">${b.join('')}</div></div>
    ${s.status === 'PAUSED' && s.error && !need ? `<p class="small" style="color:var(--warn)">${esc(s.error)}</p>` : ''}
    <p class="small"><b>参考资料</b> ${(s.references || []).map(r => esc(r.name)).join('、') || '<span class="muted">未添加</span>'} ${final ? '' : '<a data-act="addRefs">添加</a>'}</p></div>
    ${need}${s.status === 'WAITING_H1' || steps.some(x => x.id === 'H1' && x.status === 'waiting') ? planCard(s) : ''}${s.status === 'WAITING_H2' ? watchAndAccept(s) : detailData.films.length && !final ? `<div class="card" style="margin-top:14px"><h3>已合成的视频</h3><p class="small muted">可以先看。试学和审查还没做完，内容可能再改。</p>${player(detailData.films)}</div>` : ''}${detailData.can_tune ? soundCard(s) : ''}${s.status === 'ACCEPTED' ? acceptedCard(s) : ''}
    <div class="card" style="margin-top:14px"><div class="row spread"><h3>进度</h3><span class="small muted">同一列里没有互相等待的步骤会同时进行。点一步看详情。</span></div>
      <div class="lanes" style="margin-top:8px">${Object.entries(phases).map(([k, t]) => `<div class="lane"><h4>${k} ${esc(t)}</h4>${lane(steps.filter(x => String(x.phase) === k))}</div>`).join('')}</div>${at ? stepDetail(at) : ''}</div>
    ${final ? '' : (s.status.startsWith('WAITING') ? '' : commentCard()) + talkCard(s)}
    ${(s.open_issues || []).length ? `<div class="card" style="margin-top:14px"><details id="issues"><summary>遗留问题 ${s.open_issues.length} 项</summary>${s.open_issues.map(i => `<div class="issue ${esc(i.severity)}">[${esc((steps.find(x => x.id === i.step) || {}).title || i.step)}] ${esc(i.detail)}</div>`).join('')}</details></div>` : ''}
    ${(s.decisions || []).length ? `<div class="card" style="margin-top:14px"><details id="decisions"><summary>你的决定和意见 ${s.decisions.length} 条</summary>${s.decisions.slice().reverse().map(d => `<p class="small" style="white-space:pre-line"><span class="muted">${when(d.time)} ${esc(d.gate)}</span> ${esc(d.note || '同意')}</p>`).join('')}</details></div>` : ''}
    <div class="card" style="margin-top:14px"><details id="history"><summary>运行记录</summary><div class="log" style="margin-top:8px">${s.history.slice().reverse().map(h => `<div><span class="muted">${when(h.time)}</span> ${esc(h.text)}</div>`).join('')}</div></details></div>`;
}
const para = t => esc(t).replace(/([。；？！])\s*(?=(?:[A-D](?:（[^）]{1,6}）)?|\d)\s*[：:.．、])/g, '$1\n');   // options and numbered questions on their own lines
function decideCard(x) {
  const id = 'note-' + x.id;
  return `<div class="card blocked" style="margin-top:14px"><h3>${x.ask.kind === 'question' ? '需要你决定' : '需要你处理'} · ${esc(x.title)}</h3><p style="white-space:pre-line">${para(x.ask.text)}</p>
    ${x.ask.cause ? `<details id="why-${esc(x.id)}"><summary class="small">为什么停下</summary><p class="small" style="white-space:pre-line">${esc(x.ask.cause)}</p></details>` : ''}
    <p class="small muted">不受影响的步骤会继续做。</p><label>你的意见（C5 先读懂，再安排从哪里继续）</label><textarea id="${esc(id)}" maxlength="4000" placeholder="例：选 A，……"></textarea>
    <div class="row spread" style="margin-top:8px"><div class="row"><button data-act="retryStep" data-id="${esc(x.id)}">不写意见，重新执行</button><button data-act="acceptStep" data-id="${esc(x.id)}">带着问题继续</button></div>
    <button class="primary" data-act="decide" data-id="${esc(x.id)}">提交意见并继续</button></div></div>`;
}
const restartList = (id, first) => `<select id="${id}" style="width:auto">${first ? `<option value="">${first}</option>` : ''}${detailData.redo.map(o => `<option value="${esc(o.id)}">${esc(o.title)}（${esc(o.role)}）</option>`).join('')}</select>`;
function commentCard() {
  return `<div class="card" style="margin-top:14px"><h3>随时写意见</h3><p class="small muted">不用等到停下来。默认之后开始的步骤都会看到；要改已经做过的内容，就选从哪一步重做，只有受影响的步骤会重做。</p>
    <textarea id="comment" maxlength="4000" style="min-height:64px" placeholder="例：第 2 集的例子换成澳大利亚的农田。"></textarea>
    <div class="row end" style="margin-top:8px">${restartList('commentStep', '不重做，之后的步骤参考')}<button class="primary" data-act="comment">提交意见</button></div></div>`;
}
const named = (r, text) => esc(r.title || text);
const tabs = docs => docs.length ? `<div class="tabs">${docs.map((d, i) => `<button class="${i === docTab ? 'on' : ''}" data-tab="${i}">${esc(d.title)}</button>`).join('')}</div><div class="doc">${esc((docs[docTab] || docs[0]).text || '（空）')}</div>` : '';
const clock = t => t == null ? '' : `${String(Math.floor(t / 60)).padStart(2, '0')}:${String(Math.floor(t % 60)).padStart(2, '0')}`;
const sheetList = f => f.sheets.length ? `<details id="sheets-${f.id}"><summary class="small">每句话的画面 ${f.sheets.length} 张</summary><div class="figs" style="margin-top:8px">${f.sheets.map(u => `<div><img src="${esc(u)}" alt="" loading="lazy"></div>`).join('')}</div></details>` : '';
function player(list) {   // one episode at a time; the remark button takes the exact place with it
  const f = list[Math.min(film, list.length - 1)];
  if (!f) return '<p class="muted">还没有视频</p>';
  return `${list.length > 1 ? `<div class="tabs">${list.map((x, i) => `<button class="${x === f ? 'on' : ''}" data-film="${i}">第 ${+x.id.slice(2)} 集</button>`).join('')}</div>` : ''}
    <p style="margin-top:8px"><b>${esc(f.title)}</b> <span class="small muted">${clock(f.seconds)}</span></p><div class="watch"><video id="v-${f.id}" src="${esc(f.video)}" controls preload="metadata"></video><div>
      ${f.chapters.length ? `<p class="small"><b>章节</b></p>${f.chapters.map(c => `<p class="small"><a data-seek="${c.start}" data-for="v-${f.id}">${clock(c.start)}</a> ${esc(c.title)}</p>`).join('')}` : ''}
      <button data-act="mark" data-ep="${f.id}" style="margin-top:8px">在当前时间写意见</button><button data-open="${esc(f.path)}" style="margin-top:6px">用播放器打开</button></div></div>${sheetList(f)}
    ${f.short ? `<details id="short-${f.id}"><summary class="small">竖屏短视频</summary><video id="s-${f.id}" class="tall" src="${esc(f.short)}" controls preload="metadata"></video></details>` : ''}`;
}
const voiceList = (now, sex) => detailData.voices.filter(v => !sex || v.sex === sex).map(v => `<option value="${esc(v.id)}" ${v.id === now ? 'selected' : ''}>${esc(v.name)}</option>`).join('');
const rateList = now => Object.entries(detailData.rates).map(([k, t]) => `<option value="${k}" ${k === (now || 'normal') ? 'selected' : ''}>${esc(t)}</option>`).join('');
const longHours = min => { const h = min / 60; return h < 1 ? `${Math.max(Math.round(min / 10) * 10, 10)} 分钟` : `${h < 10 ? h.toFixed(1) : Math.round(h)} 小时`; };
function castCard(p) {
  return `<div class="cast">${p.cast.map(c => `<div>${c.picture ? `<img src="${esc(c.picture)}" alt="${esc(c.name)}" loading="lazy">` : ''}<b>${esc(c.name)}</b><p class="small muted">${esc(c.role)}</p></div>`).join('')}</div>${p.sets.length ? `<details id="setsBox"><summary class="small">场景 ${p.sets.length} 个</summary><div class="figs" style="margin-top:8px">${p.sets.map(x => `<div><img src="${esc(x.picture)}" alt="${esc(x.id)}" loading="lazy"><p class="small">${esc(x.id)}</p></div>`).join('')}</div></details>` : ''}`;
}
function planCard(s) {
  const d = detailData.decisions || [], p = detailData.plan || {episodes: []}, f = detailData.sample;
  return `<div class="card gate" style="margin-top:14px"><h3>H1 · 看样片，确认方案</h3><p class="small muted">确认后不再逐步打断你。拿不准可以先在下面和 AI 讨论。</p>
    ${f ? `<h3 style="margin-top:14px">样片（真实的画面、声音和字幕）</h3>${player([f])}<h3 style="margin-top:14px">人物</h3><p class="small muted">全部是虚构人物，全课程使用同样的外貌和服装。不满意就在下面写意见，退回到“人物、场景和样片剧本”。</p>${castCard(detailData.people)}` : ''}
    <div class="choice"><b>每个人物的声音</b><p class="small muted">先选的是样片里用的声音。AI 听不到声音，请你来判断。</p><div class="row">${detailData.people.cast.map(c => `<div><label>${esc(c.name)}</label><select class="castVoice" id="cv-${esc(c.id)}" data-c="${esc(c.id)}" style="width:auto">${voiceList(c.voice, c.sex)}</select></div>`).join('')}</div>
      <details id="hearBox"><summary class="small">试听全部声音（读的是同一段话）</summary><div class="voices">${detailData.voices.map(v => `<div><span>${esc(v.name)}</span>${v.sample ? `<audio id="a-${esc(v.id)}" src="${esc(v.sample)}" controls preload="none"></audio>` : ''}</div>`).join('')}</div></details>
      <div class="row"><span class="small">语速</span><select id="rate" style="width:auto">${rateList(s.rate)}</select></div></div>
    ${tabs(detailData.docs || [])}
    <div class="choice"><b>制作几集</b><div class="row"><select id="count" style="width:auto">${p.episodes.map((e, i) => `<option value="${i + 1}" ${i + 1 === p.episodes.length ? 'selected' : ''}>${i + 1 === p.episodes.length ? `全部 ${i + 1} 集` : `先做前 ${i + 1} 集`}</option>`).join('')}</select><span class="small muted">约 ${p.episodes.reduce((n, e) => n + e.minutes, 0)} 分钟的视频。一次通过时 AI 共调用 ${4 + 6 * p.episodes.length} 次；本机生成真人画面约 ${longHours(p.episodes.reduce((n, e) => n + e.minutes, 0) * 0.65 * p.pace)}，可以放着不管。</span></div></div>
    ${d.length ? `<h3 style="margin-top:14px">请逐项选择（${d.length} 项）</h3>${d.map(q => `<div class="choice"><b>${esc(q.id)} ${esc(q.question)}</b>${q.why ? `<p class="small muted">${esc(q.why)}</p>` : ''}
      ${q.options.map((o, i) => `<label><input type="radio" class="pick" id="dec-${esc(q.id)}-${i}" name="dec-${esc(q.id)}" data-d="${esc(q.id)}" value="${esc(o.id)}" ${String(o.id) === String(q.recommend) ? 'checked' : ''}><span>${esc(o.id)}：${esc(o.text)}${String(o.id) === String(q.recommend) ? ' <span class="tag">推荐</span>' : ''}</span></label>`).join('')}</div>`).join('')}` : ''}
    <label>你的意见（退回时必填；批准时可选，会交给后面所有步骤）</label><textarea id="note" maxlength="4000"></textarea>
    <div class="row spread" style="margin-top:10px"><div class="row"><span class="small muted">退回后修改：</span>${restartList('restart')}<button data-act="reject" data-gate="H1">退回修改</button></div>
    <button class="primary" data-act="approve" data-gate="H1">同意方案和样片，开始制作</button></div></div>`;
}
function soundCard(s) {
  return `<div class="card" style="margin-top:14px"><details id="soundBox"><summary><b>读错字、换声音</b> <span class="small muted">不调用 AI，本机重新配音；声音有变化的人物镜头要重新生成口型</span></summary>
    <label>读错的字（按字幕上的写法填，右边写正确读法，如 NDVI → N D V I，Landsat → Land sat）</label>${words.map((w, i) => `<div class="row" style="margin-bottom:6px;flex-wrap:nowrap"><input id="w-${i}-0" class="word" maxlength="40" placeholder="字幕上的写法"><span>→</span><input id="w-${i}-1" class="word" maxlength="40" placeholder="读作"></div>`).join('')}
    <div class="row spread"><button data-act="addWord">再加一行</button><div class="row"><select id="wordEp" style="width:auto"><option value="">所有集</option>${s.episodes.map(e => `<option value="${esc(e.id)}">第 ${+e.id.slice(2)} 集</option>`).join('')}</select><button data-act="fixWords">按这个读法重新配音</button></div></div>
    <label>换声音或语速（全部各集）</label><div class="row">${detailData.people.cast.map(c => `<span class="small">${esc(c.name)}</span><select class="newVoice" id="nv-${esc(c.id)}" data-c="${esc(c.id)}" style="width:auto">${voiceList(c.voice, c.sex)}</select>`).join('')}<select id="newRate" style="width:auto">${rateList(s.rate)}</select><button data-act="newSound">重新配音</button></div></details></div>`;
}
const RESULT = {pass: '答对', fail: '答错', unverified: '未验证'};
function proofOf(e) {
  return `<div class="crit"><h3>第 ${+e.id.slice(2)} 集 ${esc(e.title)}</h3>${e.objectives.map(o => `<p><span class="st ${o.state}">${RESULT[o.state]}</span> <b>${esc(o.id)}</b> ${esc(o.text)}</p>`).join('')}
    <details id="quiz-${e.id}"><summary class="small">练习和试学员的回答</summary>${e.objectives.flatMap(o => o.questions).map(q => `<div class="quiz"><p><b>${esc(q.id)}</b> ${esc(q.question)}${q.options.length ? `<br><span class="small">${q.options.map(esc).join('　')}</span>` : ''}</p><p class="small">${q.ok === true ? '✅' : q.ok === false ? '❌' : '⚪'} 试学员：${esc(q.said || '没有回答')}${q.at ? `（${esc(q.at)}）` : ''}<br>正确答案：${esc(q.right)}　<span class="muted">${esc(q.why)}</span>${q.note ? `<br>审查员：${esc(q.note)}` : ''}</p></div>`).join('')}</details>
    ${e.confusing.length ? `<details id="conf-${e.id}"><summary class="small">试学员觉得不清楚的地方 ${e.confusing.length} 处</summary>${e.confusing.map(c => `<p class="small">${esc(c.time)} ${esc(c.detail)}</p>`).join('')}</details>` : ''}</div>`;
}
function product() {
  const e = detailData.evidence || {episodes: []}, t = [['films', '视频'], ['proof', '学习目标和练习'], ['docs', '讲义和报告']], v = t.some(x => x[0] === view) ? view : 'films';
  return `<div class="tabs">${t.map(([k, n]) => `<button class="${v === k ? 'on' : ''}" data-view="${k}">${n}</button>`).join('')}</div>` +
    (v === 'films' ? player(detailData.films) : v === 'proof' ? `<p class="small muted">“答对”表示 AI 试学员只看画面和字幕后答对了练习，不代表真实学生的学习效果。</p>${e.episodes.map(proofOf).join('')}` : `<div class="row" style="margin-top:8px"><button data-open="${esc(detailData.pdf)}">打开讲义 PDF</button></div>${tabs(detailData.docs || [])}`);
}
function watchAndAccept(s) {
  const c = (detailData.evidence || {}).count || {};
  return `<div class="card gate" style="margin-top:14px"><h3>H2 · 看视频，验收</h3><p>学习目标：<span class="st pass">答对 ${c.pass || 0}</span> <span class="st fail">答错 ${c.fail || 0}</span> <span class="st unverified">未验证 ${c.unverified || 0}</span></p><p class="small muted">AI 已检查内容和画面，但听不到声音。请重点听读音和语气，看口型是否自然。</p>${product()}</div>
    <div class="card gate" style="margin-top:14px"><h3>决定</h3><p class="small muted">验收后归档到 11_Products，并按你的选择发布。</p>${publishChoice()}
    <label>你的意见（退回时必填）</label><textarea id="note" maxlength="4000" placeholder="在视频下面点“在当前时间写意见”，会自动填入集数和时间。"></textarea>
    <div class="row spread" style="margin-top:10px"><div class="row"><span class="small muted">退回后从这一步修改：</span>${restartList('restart', '请选择')}<button data-act="reject" data-gate="H2">退回修改</button></div>
    <button class="primary" data-act="approve" data-gate="H2">验收通过，归档并发布所选渠道</button></div></div>`;
}
function publishChoice() {
  const pv = detailData.preview || {}, social = Object.keys(pv).some(c => SOCIAL.includes(c)), yt = detailData.youtube, profiles = conns && conns.social.profiles || [];
  return `<h3 style="margin-top:14px">发布（勾选即同意公开；不勾选只归档）</h3>${Object.entries(pv).map(([c, v]) => `<div class="card" style="margin-top:6px;padding:8px 12px"><label style="margin:0;color:var(--ink)"><input type="checkbox" class="chan" id="ch-${c}" value="${c}" style="width:auto" ${v.problem ? 'disabled' : ''}> <b>${esc(v.name)}</b>
      ${v.problem ? `<span class="small" style="color:var(--warn)">暂不可发布：${esc(v.problem)}</span>` : `<span class="small muted">${v.posts.length ? `${v.posts.length} 条${c === 'youtube' ? `完整视频 → ${yt ? '频道 ' + esc(yt.title) : '还没有绑定 YouTube，请到「设置」绑定'}` : '竖屏短视频，经 Socialync'}` : `${v.files.length} 个文件 → ${esc(v.url)}${v.replaces ? '（替换现有版本）' : ''}`}</span>`}</label>
      ${v.card ? `<p class="small">${v.card.category_zh ? `类别（项目还没有类别时使用）：<b>${esc(v.card.category_zh)}</b> / ${esc(v.card.category_en)}<br>` : ''}列表显示：<b>${esc(v.card.title_zh)}</b> ${esc(v.card.summary_zh)}<br><b>${esc(v.card.title_en)}</b> ${esc(v.card.summary_en)}</p>` : ''}
      ${v.problem ? '' : `<details id="pub-${c}"><summary class="small">查看将公开的内容</summary>${v.posts.map(p => `<p class="small"><b>${esc(p.key)} ${esc(p.title || '')}</b>（${esc(p.file.split('/').slice(-2).join('/'))}）</p><div class="doc" style="max-height:170px">${esc(p.text)}</div>`).join('')}${v.files.map(f => `<p class="small">${esc(f.dest)} <span class="muted">← ${esc(f.path)}</span></p>`).join('')}</details>`}</div>`).join('')}
    ${social ? `<div class="grid g2" style="margin-top:8px"><div><label>Socialync 资料组（短视频） <a data-act="conns">读取账号</a></label><select id="profile">${profiles.length ? profiles.map(p => `<option value="${esc(p.id)}">${esc(p.name || p.id)}：${esc(Object.entries(p.accounts).map(([k, a]) => k + (a.ok ? ' ' + (a.name || '') : '（需重连）')).join('、') || '无账号')}</option>`).join('') : `<option value="">${D.keys.social ? '点上方「读取账号」' : '尚未绑定，请到「设置」绑定'}</option>`}</select></div>
      <div><label>TikTok 可见范围</label><select id="privacy"><option value="">请选择</option><option value="PUBLIC_TO_EVERYONE">公开</option><option value="MUTUAL_FOLLOW_FRIENDS">互关好友</option><option value="FOLLOWER_OF_CREATOR">粉丝</option><option value="SELF_ONLY">仅自己</option></select></div></div>
      <label>自动发布方式</label><select id="pace"><option value="">每天早上 9:00 公开一集</option><option value="1">最近的一个早上 9:00 一次公开全部集</option></select>
      <p class="small muted">从最近的一个 9:00 开始，整集和短视频同时发布。不想等的话，验收后在课程页面点“立刻发布”。</p>` : ''}`;
}
const postText = (c, p) => p.status && p.status !== 'scheduled' ? p.status : !p.post ? '' : new Date(p.when) > Date.now() ? '等待发布' : '正在核对';
const channelText = (k, c) => SOCIAL.includes(k) && c.state === 'SCHEDULED' && c.posts.some(p => new Date(p.when) <= Date.now()) ? (c.posts.some(p => p.seen) ? '部分已上线' : '已到时间，正在核对') : PUB[c.state] || c.state;
const waitingPosts = s => Object.entries((s.publish || {}).channels || {}).filter(([k, c]) => SOCIAL.includes(k) && ['PENDING', 'FAILED', 'SCHEDULED'].includes(c.state))
  .flatMap(([k, c]) => c.posts.filter(p => !p.now && (p.post ? new Date(p.when) > Date.now() : c.state !== 'SCHEDULED')).map(p => ({name: c.name, key: p.key})));
function acceptedCard(s) {
  const cs = Object.entries((s.publish || {}).channels || {}), open = c => ['PENDING', 'FAILED'].includes(c.state), redo = cs.some(([, c]) => open(c)), busy = cs.some(([, c]) => c.state === 'SENDING'), rest = waitingPosts(s).length;
  return `${cs.length ? `<div class="card" style="margin-top:14px"><div class="row spread"><h3>发布</h3><div class="row">${redo ? '<button data-act="publishAgain">执行未完成的发布</button>' : ''}${rest ? `<button class="primary" data-act="publishNow" ${busy ? 'disabled title="正在上传，完成后再点"' : ''}>立刻发布</button>` : ''}</div></div>${rest ? '<p class="small muted">到下表的时间自动公开。点“立刻发布”会马上公开全部未发布的集。</p>' : ''}<table>${cs.map(([k, c]) => `<tr><td><b>${esc(c.name)}</b></td><td>${esc(channelText(k, c))}${c.error ? `<div class="issue">${esc(c.error)}</div>` : ''}${c.state === 'UNKNOWN' ? `<div class="row"><button data-act="resolve" data-ch="${k}" data-ok="1">平台上已有，标记为已提交</button><button data-act="resolve" data-ch="${k}">平台上没有，允许重试</button></div>` : ''}</td><td class="small">${c.url ? esc(c.url) : c.posts.map(p => (p.url ? `<a data-act="openVideo" data-url="${esc(p.url)}">${esc(p.key)}</a>` : esc(p.key)) + ' ' + esc(new Date(p.when).toLocaleString('zh-CN')) + (postText(c, p) ? ' · ' + esc(postText(c, p)) : '')).join('<br>')}</td></tr>`).join('')}${Object.entries(detailData.missed || {}).map(([k, v]) => `<tr><td><b>${esc(v.name)}</b></td><td>没有发布${v.problem ? `<div class="issue">${esc(v.problem)}</div>` : ''}</td><td class="small">${v.problem ? '' : `<button data-act="addChannel" data-ch="${k}">补发</button><details id="miss-${k}"><summary>查看将公开的内容</summary>${v.posts.map(p => `<p><b>${esc(p.key)} ${esc(p.title || '')}</b></p><p>${esc(p.text)}</p>`).join('')}</details>`}</td></tr>`).join('')}</table></div>` : ''}
    <div class="card" style="margin-top:14px"><h3>成品</h3>${product()}</div>
    <div class="card" style="margin-top:14px"><details id="reviseBox"><summary><b>修订这门课</b> <span class="small muted">发现错误或需要补充时使用</span></summary>
      <p class="small muted" style="margin-top:8px">这一步和受影响的步骤会重做，然后再请你验收。${s.online.length ? '网站页面会在你验收后替换，之前的版本一直在线。社交平台不支持替换视频，已发布的视频要在平台上处理。' : ''}</p>
      <label>要更正的内容</label><textarea id="note" maxlength="4000"></textarea><div class="row end" style="margin-top:8px">${restartList('restart', '请选择从哪一步开始')}<button class="primary" data-act="revise">开始修订</button></div></details></div>`;
}
function talkCard(s) {
  const all = s.discussion || [], last = all.map(m => !!m.proposal).lastIndexOf(true);
  return `<div class="card" style="margin-top:14px"><h3>和 AI 讨论</h3><p class="small muted">可以提问或说想法。AI 只读不改文件，每次占用 1 次额度。谈定后点「放入我的意见」再提交。</p>
    ${all.length || s.talking ? `<div id="talk">${all.map((m, i) => `<div class="msg ${esc(m.by)}"><div class="small muted">${m.by === 'phil' ? '你' : m.by === 'error' ? '未能回答' : esc(EXEC[m.by])} · ${when(m.time)}</div>${m.text ? `<div class="say">${esc(m.text)}</div>` : ''}
      ${m.proposal ? `<div class="prop"><div class="row spread"><b class="small">修改意见清单${i === last ? '（最新）' : '（较早）'}</b>${i === last ? `<button data-act="useProposal" data-i="${i}">放入我的意见</button>` : ''}</div><div class="say">${esc(m.proposal)}</div></div>` : ''}</div>`).join('')}
      ${s.talking ? '<div class="msg"><div class="small muted">AI 正在阅读并回答，通常需要 1–5 分钟，可以离开此页…</div></div>' : ''}</div>` : ''}
    <textarea id="ask" maxlength="4000" style="min-height:64px;margin-top:8px" placeholder="例：为什么分成 3 集？"></textarea>
    <div class="row end" style="margin-top:8px"><span class="small muted">回答者</span><select id="askTo" style="width:auto">${['claude', 'codex'].map(p => D.settings[p] ? `<option value="${p}">${EXEC[p]}</option>` : '').join('')}</select>
      <button data-act="ask" ${s.talking ? 'disabled' : ''}>${s.talking ? '正在回答…' : '发送'}</button></div></div>`;
}

/* ---------------------------------------------------------------- roles */
const CROSSES = {off: () => '不交叉验证，只用所选平台', fix: o => `出错时由 ${o} 修改`, check: o => `完成后由 ${o} 复核`};
function roleList() {
  const ids = D.roles.map(r => r.id), changed = ids.filter(r => D.settings.role_provider[r] || D.settings.role_cross[r]).length;
  return `<div class="row spread"><p class="small muted">选完立即生效：正在执行的步骤改由新选择接着做。“最强”会随 Claude 和 Codex 更新自动换成最新模型。</p>${changed ? `<button data-act="rolesDefault">全部恢复默认（已改 ${changed} 个）</button>` : ''}</div><div class="grid g3" style="margin-top:12px">${D.roles.map(roleCard).join('')}</div>`;
}
function roleCard(r) {
  const v = D.roleViews[r.id], model = D.settings.role_provider[r.id] || '', cross = D.settings.role_cross[r.id] || '', work = D.runs.flatMap(x => x.acting).filter(a => a.role === r.id);
  const opt = (value, text, now) => `<option value="${esc(value)}" ${value === now ? 'selected' : ''}>${esc(text)}</option>`;
  const models = opt('', v.auto ? '默认：由没有制作它的平台审查' : `默认：${EXEC[v.default]} · 最强`, model) + (!model || D.modelOptions.some(o => o.value === model) ? '' : opt(model, '已不可用，请重选：' + model, model)) +
    ['claude', 'codex'].map(p => `<optgroup label="${EXEC[p]}">${D.modelOptions.filter(o => o.platform === p).map(o => opt(o.value, EXEC[p] + ' · ' + o.label, model)).join('')}</optgroup>`).join('');
  const other = EXEC[v.platform === 'codex' ? 'claude' : 'codex'];
  return `<div class="card role-card"><h3>${esc(r.id)} · ${esc(r.name)}</h3><p class="small">${esc(r.mission)}</p>${work.length ? `<p class="small"><span class="st running">正在做</span> ${esc(work.map(a => a.step).join('、'))}</p>` : ''}
    <div class="picks"><label>模型</label><select id="pick-m-${esc(r.id)}" data-pick="role_provider" data-role="${esc(r.id)}">${models}</select>
      ${v.auto ? '<label>说明</label><span class="small muted">Codex 完成的内容始终由 Claude Code 审查。</span>' : `<label>交叉验证</label><select id="pick-c-${esc(r.id)}" data-pick="role_cross" data-role="${esc(r.id)}">${opt('', '默认：' + CROSSES[v.cross](other), cross)}${Object.entries(CROSSES).map(([k, f]) => opt(k, f(other), cross)).join('')}</select>`}</div>
    <details id="role-${esc(r.id)}"><summary>职责、禁止事项与我的长期要求${D.settings.role_notes[r.id] ? '（已填写）' : ''}</summary>${r.duties.map(d => `<p class="small">· ${esc(d)}</p>`).join('')}<p class="small"><b>禁止</b></p>${r.forbidden.map(d => `<p class="small">· ${esc(d)}</p>`).join('')}
      <label>长期要求（写入该角色每次的任务说明）</label><textarea id="long-${esc(r.id)}" maxlength="1500">${esc(D.settings.role_notes[r.id] || '')}</textarea><div class="row end" style="margin-top:8px"><button data-act="saveRole" data-role="${esc(r.id)}">保存长期要求</button></div></details></div>`;
}

/* ---------------------------------------------------------------- settings */
function settingsPage() {
  const s = D.settings, L = D.limits, R = doctorResult;
  return `<div class="grid g2"><div class="card"><h3>平台和额度</h3><p class="small muted">只使用已登录的 Claude Code 与 Codex 订阅，不用付费 API。</p>
    ${['claude', 'codex'].map(p => { const m = D.models[p], u = D.usage[p]; return `<div style="margin-top:10px"><label style="font-size:14px;color:var(--ink)"><input type="checkbox" id="set-${p}" style="width:auto" ${s[p] ? 'checked' : ''}> <b>${EXEC[p]}</b> ${m && m.model ? `<span class="small muted">${esc(m.last_used || m.model)} · ${esc(m.effort)}</span>` : ''}</label>
      <p class="small muted">最近 ${D.window} 小时 ${u.window} 次 · 24 小时 ${u.day} 次 · ${(u.tokens_day / 1e6).toFixed(1)} 百万 token</p></div>`; }).join('')}
    <label><input type="checkbox" id="set-switch" style="width:auto" ${s.switch ? 'checked' : ''}> 一个平台额度用尽时自动换另一个（“不交叉验证”的角色会等待所选平台恢复）</label>
    <label>推理强度（越高越慢，也越快用完额度）</label><select id="set-effort">${EFFORTS.map(([v, t]) => `<option value="${v}" ${(s.effort || '') === v ? 'selected' : ''}>${t}</option>`).join('')}</select>
    <div class="row end" style="margin-top:8px"><button class="primary" data-act="saveSettings">保存</button></div>
    <h3 style="margin-top:12px">运行限制</h3><div class="kv"><span class="k">课程</span><span>同时 ${L.runs} 个，其余排队</span><span class="k">AI</span><span>同时最多 ${L.agents} 个</span><span class="k">审查修改</span><span>最多 ${L.rounds} 轮</span><span class="k">每门课程</span><span>${L.calls_per_run >= 1e6 ? "不限 AI 调用次数，只受订阅额度限制" : "最多 " + L.calls_per_run + " 次 AI 调用"}</span></div>
    <p class="small muted">这些设置与 AI Workflow 工作台共用；限制在 08_AI_Course/config/course.json 中调整。</p></div>
    <div class="card"><h3>发布账号</h3><p class="small muted">密钥只保存在本机 Windows 凭据管理器，AI 看不到。</p>
      <div class="row"><span>网站 OzAtlas ${D.keys.github ? '✅ 已绑定' : '⚪ 未绑定'}</span><button data-act="bindKey" data-service="github">${D.keys.github ? '更换' : '绑定'}令牌</button></div>
      <div class="row" style="margin-top:6px"><span>YouTube 整集视频 ${D.youtube ? `✅ ${esc(D.youtube.title)}` : '⚪ 未绑定'}</span><button data-act="bindKey" data-service="youtube">${D.youtube ? '重新' : ''}绑定频道</button></div>
      ${D.youtube ? '' : `<details id="ytHelp"><summary class="small">第一次绑定前要准备什么</summary><ol class="small"><li>打开 console.cloud.google.com，用拥有频道的 Google 账号登录，新建一个项目。</li><li>在“API 和服务 → 库”中启用 YouTube Data API v3。</li><li>在“Google Auth Platform”填写应用名称和邮箱，受众选“外部”，然后点“发布应用”（否则授权 7 天后失效）。</li><li>在“客户端”中新建 OAuth 客户端，类型选“桌面应用”，得到客户端 ID 和密钥。</li><li>回到这里点“绑定频道”，依次粘贴，再在浏览器中登录并同意。</li></ol></details>`}
      <div class="row" style="margin-top:6px"><span>Socialync 短视频（YouTube Shorts、TikTok、Instagram、Facebook、X）${D.keys.social ? '✅ 已绑定' : '⚪ 未绑定'}</span><button data-act="bindKey" data-service="social">${D.keys.social ? '更换' : '绑定'}密钥</button></div>
      <button data-act="conns" style="margin-top:8px">检查连接</button>${conns ? `<p class="small">${conns.social.bound ? (conns.social.ok ? `Socialync 套餐 ${esc(conns.social.plan)}，${conns.social.canPost ? '可以发布' : '不可发布：' + esc(conns.social.reason)}` : 'Socialync：' + esc(conns.social.error)) : 'Socialync 未绑定'}</p><p class="small">YouTube ${conns.youtube.bound ? (conns.youtube.ok ? '✅ ' + esc(conns.youtube.channel) : '⚠ ' + esc(conns.youtube.error)) : '未绑定'}</p><p class="small">GitHub ${esc(D.courseRepo)}：${esc(((conns.github || {}).repos || {})[D.courseRepo] || '未绑定令牌')}</p>${(conns.social.profiles || []).map(p => `<p class="small">${esc(p.name || p.id)}：${esc(Object.entries(p.accounts).map(([k, a]) => k + (a.ok ? ' ✅' : ' 需重连')).join('、') || '无账号')}</p>`).join('')}` : ''}
      <div class="syncbox"><b>网站课程页</b><p class="small">你在 H2 勾选网站后，课程页立即发布到 <a href="#" data-act="openSite">${esc(D.coursesPage.replace('https://', ''))}</a>。</p><p class="small muted">网站 Courses 栏目由 AI Course 自己更新：视频确认上线后几分钟内加入，每天再核对一次。${D.courseSync.on && D.courseSync.ready && D.keys.github ? '下次 ' + when(D.courseSync.next) : '每天更新没有打开，或令牌未绑定'}。</p></div>
      <div class="syncbox"><b>GitHub course 库</b><p class="small">课程资料在 H2 勾选后发布到 ${esc(D.courseRepo)} 的 courses/；流程代码每天更新到 workflow/。${D.courseSync.on && D.courseSync.ready ? '下次 ' + when(D.courseSync.next) : '每天更新没有打开，或令牌未绑定'}</p>${D.courseSync.error ? `<p class="small">⚠ ${esc(D.courseSync.error)}</p>` : ''}${D.courseSync.last_ok ? '' : `<details id="repoHelp"><summary class="small">如何新建这个库</summary><ol class="small"><li>登录 GitHub，点右上角 ＋ → New repository。</li><li>Owner 选 ${esc(D.courseRepo.split('/')[0])}，名称填 ${esc(D.courseRepo.split('/')[1])}，选 Public。</li><li>勾选 Add a README，再点 Create repository。</li><li>回到这里点“检查连接”，显示“可写入”就完成了。</li><li>如果看不到或没有写入权限：GitHub → Settings → Developer settings → Fine-grained tokens，打开现在绑定的科研令牌，在 Repository access 中加入这个库，Contents 选 Read and write。</li></ol></details>`}</div>
      <h3 style="margin-top:12px">本机制作</h3><p class="small">${D.filmStudio ? '⚪ ' + esc(D.filmStudio) : '✅ 真人画面：模型已就绪'}</p>${D.voices.map(v => `<p class="small">${v.why ? '⚪' : '✅'} 英文 · ${esc(v.name)}${v.why ? ` <span class="muted">${esc(v.why)}</span>` : ''}</p>`).join('')}</div></div>
    <div class="card" style="margin-top:14px"><div class="row spread"><h3>环境检查</h3><div class="row"><button data-act="doctor">检查工具与登录</button><button data-act="doctorLive">实测两个平台（各发一个极小任务）</button></div></div>
      ${R ? `<table>${Object.entries(R.auth).map(([k, v]) => `<tr><td>${esc(EXEC[k])}</td><td>${v.ok ? '✅' : '❌'} ${esc(v.detail)}${R.live && R.live[k] ? ' · 实测 ' + (R.live[k].ok ? '✅' : '❌ ' + esc(R.live[k].detail || '')) : ''}</td></tr>`).join('')}${Object.entries(R.tools).map(([k, v]) => `<tr><td>${esc(k)}</td><td>${v ? '✅ ' + esc(v) : '❌ 未安装'}</td></tr>`).join('')}</table>` : ''}</div>`;
}

/* ---------------------------------------------------------------- events */
const text = id => ($('#' + CSS.escape(id)) || {value: ''}).value.trim();
const clear = (...ids) => ids.forEach(id => { const e = document.getElementById(id); if (e) e.value = ''; });
async function send(t, q, ...ids) {   // one click, one request; the text stays if it fails
  t.disabled = true;
  const r = await act(q, () => clear(...ids));
  if (!r) t.disabled = false;
  return r;
}
document.addEventListener('click', async e => {
  if (e.target.closest('.zoom')) return e.target.closest('.zoom').remove();
  if (e.target.matches('.figs img[src]')) { const z = document.createElement('div'); z.className = 'zoom'; z.innerHTML = '<img alt="">'; z.firstChild.src = e.target.src; return document.body.appendChild(z); }
  const t = e.target.closest('[data-go],[data-act],[data-run],[data-tab],[data-view],[data-step],[data-file],[data-open],[data-film],[data-seek]');
  if (!t) return;
  const d = t.dataset, a = d.act;
  if (d.go) return go(d.go);
  if (d.run) return go('run', d.run);
  if (d.step !== undefined) { picked = picked === d.step ? '' : d.step; return render(); }
  if (d.film) { film = +d.film; return render(); }
  if (d.seek) { const v = document.getElementById(d.for); v.currentTime = +d.seek; return v.play(); }
  if (d.tab) { docTab = +d.tab; return render(); }
  if (d.view) { view = d.view; docTab = 0; return render(); }
  if (d.file) {
    if (/\.(png|jpe?g|pdf|docx)$/i.test(d.file) || !/\.(md|json|csv|txt|bib|srt|py)$/i.test(d.file)) return act({cmd: 'open', id: runId, path: d.file});
    const r = await request({cmd: 'file', id: runId, path: d.file}).catch(() => null);
    if (r) { let v = $('#fileView'); if (!v) { v = document.createElement('div'); v.id = 'fileView'; t.closest('.card').appendChild(v); } v.innerHTML = `<p class="small muted">${esc(d.file)}</p><div class="doc">${esc(r.text || '（空）')}</div>`; }
    return;
  }
  if (d.open) return act({cmd: 'open', id: runId, path: d.open});
  if (a === 'refresh') return load();
  if (a === 'create') {
    const direction = text('direction'), sel = $('#project').value;
    if (direction.length < 4) return toast('请写清需求', true);
    const q = {cmd: 'create', direction, refs: newRefs};
    if (sel === '__new') { q.newProject = text('newProject'); if (!q.newProject) return toast('请填写新项目名称', true); } else q.project = sel;
    t.disabled = true;
    const r = await act(q, r => { newRefs = []; clear('direction'); go('run', r.id); });
    if (!r) t.disabled = false;
    return;
  }
  if (a === 'pickRefs' || a === 'addRefs') {
    toast('请在弹出的窗口中选择文件');
    const r = await request({cmd: 'pickFiles'}).catch(() => null);
    if (!r || !r.files.length) return;
    if (a === 'addRefs') return act({cmd: 'addRefs', id: runId, files: r.files});
    newRefs = [...new Set([...newRefs, ...r.files])]; return render();
  }
  if (a === 'dropRef') { newRefs.splice(+d.i, 1); return render(); }
  if (a === 'mark') {
    const v = document.getElementById('v-' + d.ep), n = $('#note') || $('#comment'), at = `${d.ep === 'sample' ? '样片' : '第 ' + +d.ep.slice(2) + ' 集'} ${clock(v.currentTime)}：`; v.pause();
    if (!n) return toast('现在不能写意见', true);
    n.value = (n.value.trim() ? n.value.trimEnd() + '\n' : '') + at; n.scrollIntoView({block: 'center'}); n.focus(); return n.setSelectionRange(n.value.length, n.value.length);
  }
  if (a === 'addWord') { words.push(['', '']); return render(); }
  if (a === 'fixWords') {
    const got = Object.fromEntries(words.map((w, i) => [text(`w-${i}-0`), text(`w-${i}-1`)]).filter(x => x[0] && x[1]));
    if (!Object.keys(got).length) return toast('请填写读错的字和正确读法', true);
    t.disabled = true;
    if (!await act({cmd: 'sound', id: runId, words: got, episode: $('#wordEp').value}, () => { words.forEach((w, i) => clear(`w-${i}-0`, `w-${i}-1`)); words = [['', '']]; })) t.disabled = false;
    return;
  }
  if (a === 'newSound') { if (!confirm('全部各集重新配音，声音有变化的人物镜头会重新生成，可能需要几个小时。确认？')) return; return send(t, {cmd: 'sound', id: runId, voices: Object.fromEntries([...document.querySelectorAll('.newVoice')].map(x => [x.dataset.c, x.value])), rate: $('#newRate').value}); }
  if (a === 'approve') {
    const q = {cmd: 'approve', id: runId, gate: d.gate, note: text('note')};
    if (d.gate === 'H1') {
      q.choices = Object.fromEntries([...document.querySelectorAll('.pick:checked')].map(x => [x.dataset.d, x.value]));
      const open = (detailData.decisions || []).find(x => !q.choices[x.id]);
      if (open) return toast('请先选择 ' + open.id, true);
      q.voices = Object.fromEntries([...document.querySelectorAll('.castVoice')].map(x => [x.dataset.c, x.value])); q.rate = $('#rate').value; q.count = +$('#count').value;
      if (new Set(Object.values(q.voices)).size < Object.keys(q.voices).length) return toast('两个人物不能用同一个声音', true);
    } else {
      const chosen = [...document.querySelectorAll('.chan:checked')].map(x => x.value);
      if (chosen.length) {
        q.publish = {channels: chosen};
        if (chosen.some(c => SOCIAL.includes(c))) {
          const prof = (conns && conns.social.profiles || []).find(p => p.id === $('#profile').value) || {id: '', accounts: {}};
          if (!prof.id && chosen.some(c => SOCIAL.includes(c) && c !== 'youtube')) return toast('请先点「读取账号」并选择资料组', true);
          if (chosen.includes('tiktok') && !$('#privacy').value) return toast('请选择 TikTok 可见范围', true);
          Object.assign(q.publish, {profile: prof.id, together: !!$('#pace').value, tiktok_privacy: $('#privacy').value, accounts: Object.fromEntries(Object.entries(prof.accounts).map(([k, a]) => [k, a.id]))});
        }
        if (!confirm('将公开发布到：' + chosen.map(c => detailData.preview[c].name).join('、') + '。确认？')) return;
      }
    }
    return send(t, q, 'note');
  }
  if (['reject', 'revise'].includes(a)) {
    const note = text('note'), restart = $('#restart').value;
    if (note.length < 2) return toast('请写明要改什么', true);
    if (!restart) return toast('请选择从哪一步开始', true);
    return send(t, {cmd: a, id: runId, gate: d.gate, note, restart}, 'note');
  }
  if (a === 'comment') { const note = text('comment'); if (note.length < 2) return toast('请先写下你的意见', true); return send(t, {cmd: a, id: runId, note, restart: $('#commentStep').value}, 'comment'); }
  if (a === 'decide') { const n = 'note-' + d.id, note = text(n); if (note.length < 2) return toast('请先写下你的意见', true); return send(t, {cmd: a, id: runId, step: d.id, note}, n); }
  if (a === 'retryStep') { if (text('note-' + d.id)) return toast('你已写了意见，请点「提交意见并继续」；不需要意见请先清空', true); return send(t, {cmd: 'retry', id: runId, step: d.id}); }
  if (a === 'acceptStep') return send(t, {cmd: 'accept', id: runId, step: d.id, note: text('note-' + d.id)}, 'note-' + d.id);
  if (a === 'ask') { const q = text('ask'); if (q.length < 2) return toast('请先写下你的问题或想法', true); return send(t, {cmd: 'ask', id: runId, text: q, to: $('#askTo').value}, 'ask'); }
  if (a === 'useProposal') {
    const p = detailData.run.discussion[+d.i].proposal, n = $('#note') || $('#comment'); if (!n) return;
    const old = n.value; n.value = putNote && old.includes(putNote) ? old.replace(putNote, () => p) : old.includes(p) ? old : (old.trim() ? old.trimEnd() + '\n\n' : '') + p;
    putNote = p; n.scrollIntoView({block: 'center'}); n.focus();
    return toast(n.value.length > 4000 ? `意见共 ${n.value.length} 字，超过 4000 字，请精简` : '已放入，确认后提交', n.value.length > 4000);
  }
  if (a === 'pause' || a === 'resume') return act({cmd: a, id: runId});
  if (a === 'pauseNow') { if (confirm('立即停止正在工作的 AI？已写好的文件保留，继续时接着做。')) act({cmd: 'pause', id: runId, now: true}); return; }
  if (a === 'cancel') { if (confirm(detailData.run.revising ? '放弃本次修订，恢复为已验收的版本？' : '终止后不再继续（已有文件保留）。确认终止？')) act({cmd: a, id: runId}); return; }
  if (a === 'openProject') return act({cmd: 'open', id: runId, path: ''});
  if (a === 'addChannel') {
    const v = detailData.missed[d.ch];
    if (confirm(`把 ${v.posts.length} 条短视频公开发布到 ${v.name}。已公开的课程约 5 分钟后发出，还在排期的与整集同时公开。确认？`)) return act({cmd: a, id: runId, channel: d.ch});
    return;
  }
  if (a === 'publishNow') {
    const w = waitingPosts(detailData.run), names = [...new Set(w.map(x => x.name))], eps = [...new Set(w.map(x => x.key))];
    if (!confirm(`不等排期，现在就公开发布 ${eps.length} 集（${eps.join('、')}）到：${names.join('、')}。\n\n整集马上公开，短视频约 5 分钟后发出。公开后不能退回排期。确认？`)) return;
    return act({cmd: a, id: runId});
  }
  if (a === 'publishAgain') return act({cmd: a, id: runId});
  if (a === 'resolve') return act({cmd: a, id: runId, channel: d.ch, published: !!d.ok});
  if (a === 'conns') { toast('正在检查…'); const r = await request({cmd: 'connections'}).catch(() => null); if (r) { conns = r.connections; if (conns.social.error) toast(conns.social.error, true); render(); } return; }
  if (a === 'bindKey') return act({cmd: a, service: d.service});
  if (a === 'openVideo') { e.preventDefault(); return act({cmd: a, id: runId, url: d.url}); }
  if (a === 'openSite') { e.preventDefault(); return act({cmd: a}); }
  if (a === 'saveRole') return act({cmd: 'role', role: d.role, note: text('long-' + d.role)});
  if (a === 'rolesDefault') { if (confirm('把 6 个角色的模型和交叉验证恢复为默认？长期要求不受影响。')) act({cmd: a}); return; }
  if (a === 'saveSettings') return act({cmd: 'settings', claude: $('#set-claude').checked, codex: $('#set-codex').checked, switch: $('#set-switch').checked, effort: $('#set-effort').value});
  if (a === 'doctor' || a === 'doctorLive') {
    if (a === 'doctorLive' && !confirm('将向 Claude Code 和 Codex 各发送一个极小的真实任务（消耗少量订阅额度）。继续？')) return;
    toast('正在检查…');
    const r = await request({cmd: 'doctor', live: a === 'doctorLive'}).catch(() => null);
    if (r) { doctorResult = r.doctor; await load(); }
  }
});
document.addEventListener('change', async e => {
  const t = e.target; if (!t.dataset.pick) return;
  const busy = D.runs.flatMap(r => r.acting).find(x => x.role === t.dataset.role);
  if (busy && t.dataset.pick === 'role_provider' && !confirm(`${t.dataset.role} 正在做「${busy.step}」（${EXEC[busy.provider]}）。\n\n现在更换会停止当前执行，由新选择接着做，已写好的文件保留。确定更换？`)) return render();
  if (!await act({cmd: 'rolePick', role: t.dataset.role, key: t.dataset.pick, value: t.value})) render();
});
setInterval(() => { const f = document.activeElement; if (page !== 'settings' && !composing && !$('#fileView') && !(f && f.matches('select,input:not([type=radio]):not([type=checkbox])')) && !$('.zoom')) load(true); }, 5000);
document.addEventListener('compositionstart', () => composing = true);
document.addEventListener('compositionend', () => composing = false);

window.selfTest = function () {
  const checks = {sidebar: !!$('#side button'), roles: !!D && D.roles.length === 6, phases: !!D && Object.keys(D.phases).length === 4};
  return {passed: Object.values(checks).every(Boolean), checks};
};
if (host) load();
