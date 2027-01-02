'use strict';
/* AI Joke. Talks to joke_ui.py through the WebView2 host (one JSON request per message). */
let D = null, page = 'today', dayId = '', X = null, S = null, L = null, seq = 0, last = '', busy = new Set(), openIt = new Set(), editing = '', revising = false, stage = -1, tab = {past: '', library: 'ready'}, touched = false, accounts = null;
const pending = new Map();
const $ = s => document.querySelector(s), $$ = s => [...document.querySelectorAll(s)];
const esc = v => String(v ?? '').replace(/[&<>"']/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[c]));
const STATUS = {QUEUED: '准备开始', RUNNING: '制作中', PAUSED: '等额度，会自动继续', REVIEW: '等你审核剧本', STOPPED: '已停下', BLOCKED: '出错停下', WAITING: '做好了，等你审核', APPROVED: '已批准，正在提交', SCHEDULED: '已提交，等公开', PUBLISHED: '已发布'};
const EXEC = {claude: 'Claude Code', codex: 'Codex'}, PLACED = {PENDING: '等待提交', SCHEDULED: '已提交', ONLINE: '已公开', FAILED: '没有提交成功', LOST: '平台没有发出'};
const WHO = new Proxy({}, {get: (_, k) => k === 'family' ? '全家' : D.names[k] || k});
const PAGES = {today: '今天', past: '往期', library: '剧本库', flow: '完整流程', roles: '角色', people: '家庭和剧情', settings: '平台和定时'};
const MENU = [['制作', ['today', 'past', 'library']], ['设置', ['flow', 'roles', 'people', 'settings']]];
const CROSSES = {off: () => '不交叉验证，只用所选平台', fix: o => `出错时由 ${o} 修改`, check: o => `完成后由 ${o} 复核`};
const S_NAMES = {youtube: 'YouTube Shorts', tiktok: 'TikTok', instagram: 'Instagram', facebook: 'Facebook', x: 'X'};
const PLATS = Object.keys(S_NAMES);   // the host sorts the keys of answers
const CELL = {pending: '', running: '进行中', done: '完成', failed: '没有完成', dropped: '不用了'};
const isDay = () => page === 'today' || page === 'day', needs = p => ['flow', 'roles', 'people', 'settings'].includes(p);
const host = window.chrome && window.chrome.webview;
const clock = t => String(t || '').slice(5, 16).replace('T', ' ');
const named = d => /-t\d+$/.test(d) ? `${d.slice(0, 10)} 测试 ${d.split('-t')[1]}` : d;

function request(q) {
  return new Promise((resolve, reject) => {
    const req = ++seq;
    pending.set(req, {resolve, reject});
    if (host) host.postMessage({...q, req}); else reject(new Error('no host'));
  });
}
if (host) host.addEventListener('message', e => {
  const r = e.data, p = pending.get(r.req) || (r.error && [...pending.values()].pop());
  if (!p) return;
  pending.delete(r.req);
  if (r.error && !r.ok) { toast(r.error, true); p.reject(new Error(r.error)); } else p.resolve(r);
});
function toast(text, err) {
  const t = $('#toast'); t.textContent = text; t.className = 'show' + (err ? ' err' : '');
  clearTimeout(toast.h); toast.h = setTimeout(() => t.className = '', err ? 8000 : 3000);
}
async function act(q, button) {
  if (busy.has(q.cmd)) return;
  busy.add(q.cmd); touched = false;
  const old = button && button.textContent;
  if (button) { button.disabled = true; button.textContent = '请稍等…'; }
  try { const r = await request(q); if (r.message) toast(r.message); await load(); return r; }
  catch (e) { return null; }
  finally { busy.delete(q.cmd); if (button && button.isConnected) { button.disabled = false; button.textContent = old; } }
}
async function load(quiet) {
  try {
    const at = page, was = dayId, d = await request({cmd: 'state'});
    if (page === 'today' || !dayId) dayId = d.today;
    const x = isDay() && d.days.some(r => r.day === dayId) ? await request({cmd: 'day', day: dayId}) : null;
    const s = needs(page) && (!quiet || !S) ? await request({cmd: 'setup'}) : S;
    const l = page === 'library' ? await request({cmd: 'library'}) : L;
    if (at !== page || page === 'day' && was !== dayId) return;
    D = d; X = x; S = s; L = l;
  } catch (e) {
    const wait = $('#content > p.muted:only-child');
    if (wait) wait.textContent = `没有读到：${e.message}。几秒后自动再试。`;
    return;
  }
  const now = JSON.stringify([D, X, needs(page) ? S : 0, page === 'library' ? L : 0], (k, v) => k === 'req' ? undefined : v);
  if (quiet && now === last) return;
  if (quiet && (touched || $$('video,audio').some(m => !m.paused && !m.ended) || /TEXTAREA|INPUT|SELECT/.test(document.activeElement.tagName) || $$('textarea,input[type=text]').some(t => t.value !== t.defaultValue))) return;   // do not disturb watching or typing
  last = now; render();
  document.body.dataset.ready = 'yes';
}
function go(p, id) {
  if (p === 'day' && D && (id || dayId) === D.today) p = 'today';
  page = p;
  if (id) dayId = id;
  if (p === 'today' && D) dayId = D.today;
  editing = ''; revising = false; stage = -1; touched = false;
  $('#content').scrollTop = 0;
  $('#content').innerHTML = '<p class="muted">正在读取…</p>';
  return load();
}
function render() {
  const now = D.days.find(x => x.day === D.today), left = D.days.filter(x => x.day !== D.today && !x.trial && ['WAITING', 'REVIEW'].includes(x.status)).length;
  const mark = {today: now && (['WAITING', 'REVIEW'].includes(now.status) ? '等你' : now.status === 'RUNNING' ? `${now.done}/${now.total}` : ''), past: left || '', library: D.library.ready || ''};
  $('#side').innerHTML = `<div class="brand">AI Joke<span>${esc(D.series.zh)}</span></div>` + MENU.map(([g, ks]) => `<div class="group">${g}</div>` + ks.map(k => `<button class="${page === k || page === 'day' && k === 'past' ? 'on' : ''}" data-go="${k}">${PAGES[k]}${mark[k] ? `<span class="${k === 'library' || k === 'today' && now.status === 'RUNNING' ? 'prog' : 'count'}">${mark[k]}</span>` : ''}</button>`).join('')).join('') + `<div class="foot">版本 ${esc(D.version)}<br>${D.options.schedule.on ? `每天 ${esc(D.options.schedule.start)} 开始制作` : '每天定时：关'}<br>发布前都要你批准</div>`;
  $('#bar').innerHTML = `<div class="title">${page === 'day' ? `<a data-go="past">往期</a> › ${esc(named(dayId))}` : page === 'today' ? `今天 · ${esc(D.today)}` : PAGES[page]}</div>`;
  const c = $('#content'), y = c.scrollTop;
  c.innerHTML = {today: day, day, past, library, flow, roles, people, settings}[page]();
  c.scrollTop = y;
}

const talk = rows => rows.map(x => `<div class="ln"><b class="${x.who}">${WHO[x.who]}</b><div>${x.silent ? '（不说话）' : esc(x.text)}${x.said ? `<em>说中文：${esc(x.said)}</em>` : ''}<span>${esc(x.zh)}</span></div></div>`).join('');
const fold = (id, head, body, open) => `<details data-fold="${esc(id)}" ${openIt.has(id) || open && !openIt.has('-' + id) ? 'open' : ''}><summary>${head}</summary>${body}</details>`;

/* ---------------- an episode */
function fresh() {
  const p = D.options.schedule;
  return `<div class="hero"><p>现在需要你的</p><h1>今天这一集还没有开始</h1><p>${D.next ? `会用你在剧本库里定的《${esc(D.next.title)}》，不再检索。开始后先给你审核。` : '程序会上网检索，写 3 个剧本，比较后只把最好的 1 个交给你审核。'}</p>
    <div class="row" style="margin-top:14px"><button class="primary" data-act="start" data-day="${esc(D.today)}">开始制作今天这一集</button><button data-go="library">${D.next ? '改用别的剧本' : '从剧本库里挑一个'}</button></div>
    <p class="small" style="margin-top:12px">${p.on ? `已开启每天定时：${esc(p.start)} 自动开始。` : '每天定时现在是关闭的。想让它每天自动开始，请到「平台和定时」选时间。'}</p></div>${stages()}${others()}`;
}
function others() {   // what waits for him in other episodes
  const rows = D.days.filter(x => x.day !== dayId && !x.trial && ['WAITING', 'REVIEW'].includes(x.status));
  return page === 'today' && rows.length ? `<div class="card row spread" style="margin-top:14px"><span>往期还有 ${rows.length} 集等你：${rows.slice(0, 3).map(x => `<a data-go="day" data-day="${esc(x.day)}">${esc(x.title || named(x.day))}</a>`).join('、')}</span></div>` : '';
}
function who(k) {
  const p = X.people[k];
  return p.id ? `<em class="role" data-role-go="${p.id}" title="${esc(`${EXEC[p.platform]} · ${p.model || '最强模型'}，点一下看角色设置`)}">${p.id} ${esc(p.name)}</em>` : `<em>${esc(p.name)}</em>`;
}
const mins = t => { const n = t ? Math.max(0, Math.round((Date.now() - new Date(t)) / 60000)) : -1; return n < 0 ? '' : n < 1 ? '刚开始' : `${n} 分钟`; };
function step(k) {
  const s = X.steps[k];
  return `<div class="sp ${s.status}" data-step="${k}" title="${esc(s.summary || X.work[k])}"><b>${esc(X.titles[k])}</b>${who(k)}<span>${esc(k === 'choose' && X.status === 'REVIEW' ? '等你选' : s.status === 'running' ? s.doing || '进行中' : s.summary || {pending: '未开始', failed: '没有完成', done: '完成'}[s.status])}</span></div>`;
}
function working() {
  if (!['RUNNING', 'PAUSED'].includes(X.status)) return '';
  const rows = [];
  for (const k of X.order) {
    const cells = X.side.includes(k) ? Object.entries(X.lines || {}).filter(([, r]) => (r[k] || {}).status === 'running').map(([id, r]) => [`剧本 ${id.slice(1)}`, mins(r[k].since)]) : X.steps[k].status === 'running' ? [[X.steps[k].doing || '进行中', mins(X.steps[k].started)]] : [];
    if (cells.length) rows.push(`<div class="wk">${who(k)}<b>${esc(X.titles[k])}</b><div>${cells.map(([n, t]) => `<span>${esc(n)}${t ? `<i>${t}</i>` : ''}</span>`).join('')}</div></div>`);
  }
  return rows.length ? `<div class="works"><h3>正在工作的角色</h3>${rows.join('')}</div>` : '';
}
function board() {
  const ids = Object.keys(X.lines || {}).sort();
  if (!ids.length || X.steps.choose.status === 'done') return '';
  const t = Object.fromEntries(X.scripts.map(s => [s.id, s.point + (X.steps.rank.status === 'done' && !s.good ? '（没有通过，不用）' : '')]));
  return `<div class="board" style="grid-template-columns:minmax(160px,1.6fr) repeat(${X.side.length},minmax(0,1fr))"><span></span>${X.side.map(k => `<b>${esc(X.titles[k])}</b>`).join('')}${ids.map(id => `<span class="name" title="${esc(t[id])}">${id.slice(1)}. ${esc(t[id])}</span>${X.side.map(k => { const c = (X.lines[id] || {})[k] || {status: 'pending'}; return `<i class="${c.status === 'dropped' ? 'back' : c.status}" title="${esc(c.text || '')}">${CELL[c.status] || ''}</i>`; }).join('')}`).join('')}</div>`;
}
function choice(x) {
  const s = x.script, t = x.taste;
  return `<div class="choice"><div class="row spread"><span class="tag">${x.rank ? `第 ${x.rank.place} 名` : x.dropped ? '没有通过检查' : '正在写'}</span>${t ? `<span class="small muted">试看观众：笑点 ${t.laugh}/5${t.understood ? '' : '，没看懂'}</span>` : ''}</div>
    <h3 style="margin-top:8px">${esc(s ? s.title : x.point)}</h3><p class="small"><b>误会：</b>${esc(x.point)}</p><p class="small">${esc(s ? s.story : x.story)}</p>
    ${x.rank ? `<p class="small"><b>好在哪里：</b>${esc(x.rank.why)}</p><p class="small"><b>担心：</b>${esc(x.rank.worry)}</p>` : ''}${x.dropped ? `<p class="small" style="color:var(--bad)">${esc(x.dropped)}</p>` : ''}
    ${s ? fold('s-' + x.id, '看台词', talk(s.lines)) : ''}</div>`;
}
function picking() {   // the first review: one script
  const o = X.offer, s = o && o.script;
  if (!o) return '';
  return `<div class="card gate"><p class="ask">需要你：审核今天的剧本</p>${o.note ? `<p class="small" style="color:var(--warn)">${esc(o.note)}</p>` : ''}
    <div class="row"><h2 style="margin:4px 0">${esc(s.title)}</h2><span class="tag">${esc(o.origin)}</span>${X.passed ? `<span class="small muted">已换过 ${X.passed} 个</span>` : ''}</div>
    <p class="small muted">主角 ${WHO[s.lead]} · ${esc(s.place)} · 约 ${Math.round(s.seconds)} 秒${s.thread ? ` · 剧情线：${esc(s.thread)}` : ''}${o.laugh ? ` · 试看笑点 ${o.laugh}/5` : ''}</p>
    <p><b>误会：</b>${esc(s.point)}</p><p>${esc(s.story)}</p>
    ${o.why ? `<p class="small"><b>为什么选它：</b>${esc(o.why)}</p><p class="small"><b>担心：</b>${esc(o.worry)}</p>` : ''}
    <div class="row" style="margin:12px 0"><button class="primary" data-act="choose" data-script="${esc(o.id)}">同意，开始制作</button><button data-act="revising">修改</button><button data-act="another">换一个</button></div>
    ${revising ? `<div class="revise"><label>想怎么改</label><textarea id="reviseNote" placeholder="例如：开头再快一点；妈妈最后那句改成中文；Leo 多说一句"></textarea><div class="row" style="margin-top:8px"><button class="primary" data-act="revise">按要求修改</button><button data-act="revising">取消</button><span class="small muted">编剧改好、重新检查后，再给你看。</span></div></div>` : ''}
    ${fold('offer', '台词和中文意思（可以上下滚动）', `<div class="lines">${talk(s.lines)}</div>` + `<p class="small"><b>反转：</b>${esc(s.twist)}</p><p class="small"><b>为什么好笑：</b>${esc(s.why_funny)}</p>${s.change && s.change !== '无' ? `<p class="small"><b>以后的变化：</b>${esc(s.change)}</p>` : ''}`, true)}
    <p class="small muted">同意后才开始配音和画面。换一个时，这个剧本留在剧本库的备用里；没有备用时，会重新检索和写作。</p></div>`;
}
/* the card on top: one thing at a time */
function need() {
  const live = X.alive || X.status === 'QUEUED', hold = live ? '<button data-act="pause">暂停</button>' : '', box = (title, text, buttons, kind) => `<div class="card top ${kind || ''}"><div class="row spread"><div style="flex:1;min-width:240px"><p class="ask">${title}</p>${text}</div><div class="row">${buttons}</div></div></div>`;
  if (X.offer) return picking();
  if (X.status === 'WAITING') return X.trial ? box('测试做好了', '<p>这是测试，不会发布。</p>', '') + result() : `<div class="card top you"><p class="ask">需要你：看成片，决定发不发布</p><p>在下面看完短片，再选平台和时间。</p></div>${result()}`;
  if (['BLOCKED', 'STOPPED'].includes(X.status)) return box(X.status === 'BLOCKED' ? '需要你：制作停下了' : '制作已暂停', `<p style="${X.status === 'BLOCKED' ? 'color:var(--bad)' : ''}">${esc(X.error || '程序中途停下了')}</p><p class="small muted">已经做好的部分都保留，继续时从停下的地方开始。</p>`, '<button class="primary" data-act="start">继续</button>', 'you');
  if (X.status === 'PAUSED') return box('现在不需要你', `<p>${esc(X.error || '额度用尽')}${X.resume_at ? `，${esc(clock(X.resume_at))} 自动继续` : ''}</p>`, hold);
  if (['APPROVED', 'SCHEDULED', 'PUBLISHED'].includes(X.status)) {
    const bad = X.plan && Object.values(X.plan.state || {}).includes('FAILED') && !X.plan.doing;
    return box(bad ? '需要你：有平台没有提交成功' : X.status === 'PUBLISHED' ? '这一集已经发布' : '现在不需要你', `<p>${bad ? '可以在下面单独重新提交。' : X.status === 'PUBLISHED' ? '全部平台都已公开。' : '已提交，到时间由平台公开。'}</p>`, '', bad ? 'you' : '') + sent();
  }
  const ks = X.order.filter(k => X.steps[k].status === 'running');
  return box('现在不需要你', `<p>${ks.length ? `正在${esc(ks.map(k => X.titles[k]).join('、'))}：${esc(X.steps[ks[0]].doing || '进行中')}` : '正在准备开始'}</p><p class="small muted">${X.choice ? '成片做好后请你审核。' : '剧本写好后请你审核。'}关闭窗口也会继续。</p>`, hold);
}
/* five stages; the steps of one are shown when it is clicked */
function stages() {
  if (!X || X.day !== dayId) return `<div class="stages">${['检索', '剧本', '画面', '成片', '发布'].map((t, n) => `<div class="stage"><b>${n + 1}　${t}</b><span>未开始</span></div>`).join('')}</div>`;
  const halted = ['STOPPED', 'BLOCKED'].includes(X.status), rows = X.phases.map(([t, ks]) => {
    const all = ks.map(k => X.steps[k]), at = ks.find(k => X.steps[k].status === 'running'), done = all.filter(x => x.status === 'done').length;
    const now = X.offer && ks.includes('choose') ? ['you', '等你审核'] : done === ks.length ? ['done', '完成'] : all.some(x => x.status === 'failed') ? ['failed', '停下了'] : at ? ['running', X.titles[at]] : done ? [halted ? 'halt' : 'running', halted ? '已暂停' : `${done}/${ks.length}`] : ['', '未开始'];
    return [t, ...now, `<div class="steps">${ks.map(step).join('')}</div>${ks.includes('write') ? board() : ''}`];
  });
  const bad = X.plan && Object.values(X.plan.state || {}).includes('FAILED') && !X.plan.doing;
  rows.push(['发布', ...(X.trial ? ['', '测试不发布'] : {WAITING: ['you', '等你审核'], APPROVED: bad ? ['failed', '有平台没成功'] : ['running', '正在提交'], SCHEDULED: ['running', '已提交，等公开'], PUBLISHED: ['done', '完成']}[X.status] || ['', '未开始']), `<div class="steps"><div class="sp ${X.status === 'PUBLISHED' ? 'done' : ''}"><b>审核和发布</b><em>你</em><span>看成片，选平台和时间；批准后程序才提交</span></div></div>`]);
  return `<div class="stages">${rows.map(([t, c, text], n) => `<div class="stage ${c}${stage === n ? ' on' : ''}" data-act="stage" data-n="${n}" title="点一下看详细步骤"><b>${n + 1}　${t}</b><span>${esc(text)}</span></div>`).join('')}</div>
    ${rows.map(([t, , , body], n) => `<div class="card stage-box" ${stage === n ? '' : 'hidden'}>${body}</div>`).join('')}${working()}`;
}
function found() {   // what was searched and written today
  const top = X.offer && X.offer.topics || [], src = t => `${(t.sources || []).slice(0, 3).map((u, n) => `<a data-act="url" data-url="${esc(u)}">来源 ${n + 1}</a>`).join('　')}`;
  const row = t => `<div class="topic"><b>${esc(t.moment)}</b><p class="small">${esc(t.why_now)}</p><p class="small">${src(t)}</p></div>`;
  return `${X.found.length ? fold('found', `今天检索到的生活误会（${X.found.length}）${top.length ? `，这个剧本来自：${esc(top.map(t => t.moment).join('；'))}` : ''}`, X.found.map(row).join('')) : ''}${X.scripts.length ? fold('written', `今天写的剧本（${X.scripts.length}）`, `<div class="choices">${X.scripts.map(choice).join('')}</div>`) : ''}`;
}
function result() {
  if (!X.film) return '';
  const r = X.report, v = X.viewer, p = X.posts;
  return `<h2>成片</h2><div class="card watch"><video controls preload="metadata" src="../days/${X.day}/film.mp4?${X.film}#t=0.5"></video><div>
    ${X.script ? `<h3>${esc(p ? p.youtube.title : X.script.title)}</h3>` : ''}${r ? `<p class="small muted">${r.seconds} 秒 · ${r.width}×${r.height} · 响度 ${Number(r.loudness).toFixed(1)}</p>` : ''}
    ${v ? `<h3 style="margin-top:14px">试看观众</h3><p>笑点 ${v.laugh}/5，${v.understood ? '看懂了' : '没看懂'}。</p>${v.funny.map(x => `<p class="small">${x.shot}　${esc(x.why)}</p>`).join('')}${v.lost.map(x => `<p class="small" style="color:var(--warn)">${x.shot}　${esc(x.why)}</p>`).join('')}` : ''}
    ${X.open_issues.length ? `<h3 style="margin-top:14px">请你留意</h3>${X.open_issues.map(i => `<div class="issue ${esc(i.severity)}">${i.shot ? esc(i.shot) + '：' : ''}${esc(i.detail)}</div>`).join('')}` : ''}
    ${p ? `<h3 style="margin-top:14px">标题和文案</h3><p class="small">${esc(p.zh)}</p>${fold('posts', '英文文案', `<p class="small">${esc(p.youtube.text)}</p><p class="small muted">标签：${p.youtube.tags.map(esc).join('、')}</p><p class="small"><b>社交平台：</b>${esc(p.social.text)}</p>`)}` : ''}
    ${X.trial && X.status === 'WAITING' ? '<p class="small muted" style="margin-top:14px">这是测试，不会发布。</p>' : ''}</div></div>${publish()}`;
}
function publish() {
  const c = X.channels;
  if (!c) return '';
  const free = Object.keys(c.names).filter(k => !c.bad[k]);
  return `<div class="card gate" id="publish" style="margin-top:16px"><h2 style="margin-top:0">第 2 次审核：发布</h2><p>看完成片，满意再批准。发出去的就是上面这个文件。</p>
    <label>发到哪里</label><div class="plats"><label class="inline"><input type="checkbox" id="allPlats" ${free.length && free.every(k => c.chosen.includes(k)) ? 'checked' : ''}><b>全选</b></label>${PLATS.map(k => [k, c.names[k]]).map(([k, n]) => `<label class="inline${c.bad[k] ? ' off' : ''}"><input type="checkbox" data-plat="${k}" ${c.bad[k] ? 'disabled' : c.chosen.includes(k) ? 'checked' : ''}>${esc(n)}${c.bad[k] ? `<span class="small">（${esc(c.bad[k])}）</span>` : ''}</label>`).join('')}</div>
    <label>什么时候发</label><div class="row"><input type="datetime-local" id="publishAt" style="width:auto" value="${esc(c.at)}"><button class="primary" data-act="approveAt">批准，按这个时间发布</button><button data-act="approveNow">批准，立刻发布</button></div>
    <p class="small muted">只发到你勾选的平台，不更新 OzAtlas 网站。选定时间后，到点由平台自己公开，这台电脑可以关机。</p></div>`;
}
function sent() {
  const p = X.plan;
  if (!p || !p.state) return '';
  const wait = p.at && new Date(p.at) > new Date();
  return `<div class="card" style="margin-top:14px"><div class="row spread"><h3 style="margin:0">各平台${p.at ? `　${esc(clock(p.at))} 公开` : '　立刻公开'}</h3><div class="row">${p.url ? `<button data-act="url" data-url="${esc(p.url)}">打开 YouTube</button>` : ''}${wait && X.status !== 'PUBLISHED' ? '<button class="danger" data-act="recall">撤回发布</button>' : ''}</div></div>
    ${p.doing ? `<p class="small">${esc(p.doing)}…</p>` : ''}<table style="margin-top:8px">${PLATS.filter(k => p.state[k]).map(k => `<tr><td>${esc(S_NAMES[k])}</td><td>${PLACED[p.state[k]] || esc(p.state[k])}</td><td style="color:var(--bad)">${esc((p.errors || {})[k] || '')}</td><td>${p.state[k] === 'FAILED' && !p.doing ? `<button data-act="resend" data-channel="${k}">重新提交</button>` : ''}</td></tr>`).join('')}</table></div>`;
}
function shots() {
  if (!X.shots.length) return '';
  return fold('shots', `镜头（${X.shots.length}）`, `<div class="keys">${X.shots.map(s => `<figure>${s.film ? `<video controls preload="none" poster="../days/${X.day}/keys/${s.id}.png?${s.key}" src="../days/${X.day}/shots/${s.id}/shot.mp4?${s.film}"></video>` : s.key ? `<img src="../days/${X.day}/keys/${s.id}.png?${s.key}" alt="">` : '<img alt="">'}<figcaption><b>${s.id} ${WHO[s.who]}</b>${s.seconds ? ` ${s.seconds.toFixed(1)} 秒` : ''}<br>${s.silent ? esc(s.zh) : esc(s.text)}</figcaption></figure>`).join('')}</div>`);
}
function repair() {
  if (!['WAITING', 'STOPPED', 'BLOCKED'].includes(X.status) || X.offer) return '';
  const can = ['film', 'posts', 'shots', 'board', 'voice', 'choose', 'write', 'ideas'].filter(k => X.redo[k]).map(k => [k, X.redo[k]]).filter(([k]) => { const at = X.order.indexOf(X.side.includes(k) ? 'write' : k); return X.order.slice(0, at).every(s => X.steps[s].status === 'done'); });
  if (!can.length) return '';
  return fold('repair', '要求修改', `<div class="grid g2"><div><label>改什么</label><select id="redoStep">${can.map(([k, t]) => `<option value="${k}">${esc(t)}</option>`).join('')}</select></div>
    <div id="redoKeyBox"><label>针对哪一个</label><select id="redoKey"></select></div></div><label>你的要求</label><textarea id="redoNote" placeholder="例如：第 3 个镜头爸爸要更严肃；结尾停久一点。“改配音”选了镜头又不写要求，就是同一句重说一遍"></textarea><button data-act="redo" style="margin-top:8px">按要求重做</button><p class="small muted">只重做受影响的部分，其余保留。</p>`, X.status === 'WAITING');
}
function keysFor() {   // what can be named for the chosen step
  const s = $('#redoStep'), box = $('#redoKeyBox');
  if (!s) return;
  const rows = s.value === 'shots' ? X.shots.map(x => [x.id, `${x.id} ${x.text}`]) : ['board', 'voice'].includes(s.value) ? [['', '全部镜头'], ...(X.script ? X.script.lines : []).map(x => [x.id, `${x.id} ${WHO[x.who]}：${x.text || x.zh}`])] : [];
  box.style.display = rows.length ? '' : 'none';
  $('#redoKey').innerHTML = rows.map(([k, t]) => `<option value="${k}">${esc(t)}</option>`).join('');
}
function day() {
  if (!X || X.day !== dayId) return page === 'today' ? fresh() : `<div class="card"><p>${esc(named(dayId))} 还没有记录。</p></div>`;
  return `${need()}${stages()}${others()}
    <div class="folds">${found()}
    ${X.script ? fold('script', `剧本：${esc(X.script.title)}`, talk(X.script.lines) + `<p class="small"><b>反转：</b>${esc(X.script.twist)}</p><p class="small"><b>为什么好笑：</b>${esc(X.script.why_funny)}</p>${X.voice ? `<div class="row" style="margin-top:10px"><span class="small">只听配音</span><audio controls preload="none" src="../days/${X.day}/voice.wav?${X.voice}"></audio></div>` : ''}`) : ''}
    ${X.status !== 'WAITING' && X.film ? fold('film', '成片', result()) : ''}${shots()}${repair()}
    ${fold('log', `记录（AI 工作 ${X.usage.calls} 次，${Math.round(X.usage.seconds / 60)} 分钟）`, `<div class="log">${X.history.slice().reverse().map(h => `<div>${esc(clock(h.time))}　${esc(h.text)}</div>`).join('')}</div><button data-act="folder" style="margin-top:8px">打开文件夹</button>`)}</div>`;
}
const tabs = rows => `<div class="tabs">${rows.map(([k, t, n]) => `<button class="${tab[page] === k ? 'on' : ''}" data-act="tab" data-to="${k}">${esc(t)}<i>${n}</i></button>`).join('')}</div>`;
const PAST = [['out', '已发布', x => x.status === 'PUBLISHED'], ['ready', '待发布', x => ['WAITING', 'APPROVED', 'SCHEDULED'].includes(x.status)], ['open', '没做完', x => x.day !== D.today && !['PUBLISHED', 'WAITING', 'APPROVED', 'SCHEDULED'].includes(x.status)]];
function past() {
  const real = D.days.filter(x => !x.trial), rows = Object.fromEntries([...PAST.map(([k, , f]) => [k, real.filter(f)]), ['trial', D.days.filter(x => x.trial)]]);
  if (!tab.past) tab.past = ['ready', 'out', 'open', 'trial'].find(k => rows[k].length) || 'out';
  const hint = {out: '全部平台都已公开的短片。', ready: '做好了等你审核，或者已经提交、等平台公开。', open: '以前开始了、还没有做完的短片。打开后可以继续。今天正在做的在「今天」里。', trial: '测试单独放在这里，不算正式的集数，也不会发布。'}[tab.past];
  return `${tabs([...PAST.map(([k, t]) => [k, t, rows[k].length]), ['trial', '测试', rows.trial.length]])}<div class="row spread" style="margin:10px 0"><span class="small muted">${hint}</span>${tab.past === 'trial' ? '<button data-act="tryOut">从头做一次测试</button>' : ''}</div>
    ${rows[tab.past].map(film).join('') || '<div class="card empty">没有</div>'}`;
}
function film(x) {
  const p = x.plan, late = !p && x.stage && !['WAITING', 'PUBLISHED'].includes(x.status);
  return `<div class="card film" data-go="day" data-day="${esc(x.day)}">${x.cover ? `<img src="../days/${esc(x.day)}/keys/s01.png?${x.cover}" alt="">` : '<div class="nopic">还没有画面</div>'}<div>
    <div class="row"><span class="tag">${x.trial ? '测试' : x.number ? `第 ${x.number} 集` : '还没有定剧本'}</span><span class="small muted">${esc(named(x.day))}</span><span class="st ${x.status}">${STATUS[x.status] || esc(x.status)}</span></div>
    <h3 style="margin-top:8px">${esc(x.title || '还没有定剧本')}</h3>${x.story ? `<p class="small">${esc(x.story)}</p>` : ''}${late ? `<p class="small muted">做到：${esc(x.now || x.stage)}（${x.done}/${x.total}）</p>` : ''}${x.error && !p ? `<p class="small" style="color:var(--bad)">${esc(x.error)}</p>` : ''}
    ${p ? `<div class="row" style="margin-top:6px">${PLATS.filter(k => p.state[k]).map(k => `<span class="plat ${p.state[k]}" title="${esc((p.errors || {})[k] || '')}">${S_NAMES[k]}：${PLACED[p.state[k]] || esc(p.state[k])}${p.state[k] === 'FAILED' && !p.doing ? ` <button data-act="resend" data-day="${esc(x.day)}" data-channel="${k}">重新提交</button>` : ''}</span>`).join('')}</div>${p.at ? `<p class="small muted">公开时间：${esc(clock(p.at))}</p>` : ''}` : ''}</div></div>`;
}
/* ---------------- library */
function library() {
  if (!L) return '';
  const n = k => L.rows.filter(x => x.status === k), rows = n(tab.library);
  const hint = {ready: '写好、检查过、还没有拍的剧本。没找到好故事，或者你在「今天」点“换一个”时，程序从这里拿。', used: '已经用来做短片的剧本。新剧本会和它们对比，不会重复。', dropped: '你不想用的剧本。程序不会再拿它们，写新剧本时也会避开。'}[tab.library];
  return `<div class="card idea"><h3>我的点子</h3><textarea id="ideaText" maxlength="500" placeholder="用一两句话写一个好笑的生活场面。例如：妈妈去家长会，老师说 not bad，她以为老师在批评"></textarea><div class="row" style="margin-top:8px"><button class="primary" data-act="idea">写成剧本</button><span class="small muted">程序会把它写成完整剧本，检查后放进备用。不影响今天的制作。</span></div>
      ${L.ideas.map(x => `<div class="need"><div><b>${esc(x.text)}</b><p class="small" ${x.status === 'BLOCKED' ? 'style="color:var(--bad)"' : ''}>${['BLOCKED', 'STOPPED', 'PAUSED'].includes(x.status) ? esc(x.error || '中途停下了') : `正在写：${esc(x.now || '准备开始')}`}</p></div><div class="row">${['BLOCKED', 'STOPPED'].includes(x.status) ? `<button data-act="ideaAgain" data-day="${esc(x.day)}">再写一次</button><button data-act="ideaHide" data-day="${esc(x.day)}">不要了</button>` : `<button data-act="pause" data-day="${esc(x.day)}">暂停</button>`}</div></div>`).join('')}</div>
    ${tabs(['ready', 'used', 'dropped'].map(k => [k, L.names[k], n(k).length]))}<p class="small muted" style="margin:10px 0">${hint}</p>${rows.map(shelf).join('') || '<div class="card empty">没有</div>'}`;
}
function shelf(x) {
  const own = editing === x.id, id = `data-script="${esc(x.id)}"`;
  return `<div class="card shelf${x.next ? ' next' : ''}"><div class="row">${x.next ? '<span class="st WAITING">下一集用它</span>' : ''}<span class="tag">${esc(x.origin)}</span><span class="small muted">${esc(x.id)}${x.day ? ` · <a data-go="day" data-day="${esc(x.day)}">${esc(x.day)} 这一集</a>` : ''}</span></div>
    <h3 style="margin-top:8px">${esc(x.title)}</h3><p class="small muted">主角 ${WHO[x.lead]} · ${esc(x.place)} · 约 ${Math.round(x.seconds)} 秒${x.thread ? ` · 剧情线：${esc(x.thread)}` : ''}${x.laugh ? ` · 试看笑点 ${x.laugh}/5` : ''}</p><p class="small">${esc(x.story)}</p>${x.outdated ? '<p class="small" style="color:var(--warn)">后来的剧情已经走到它前面，正式集不再使用。可以改好台词再用，或只做测试。</p>' : ''}
    ${own ? '' : `<div class="row" style="margin:10px 0 4px">${x.status === 'ready' ? `${x.next ? '<button data-act="queue" data-script="">取消下一集</button>' : x.outdated ? '' : `<button class="primary" data-act="queue" ${id}>下一集用它</button>`}` : ''}${x.status !== 'used' ? `<button data-act="edit" ${id}>修改台词</button>` : ''}${x.status === 'ready' ? `<button data-act="tryScript" ${id}>做一次测试</button><button data-act="shelf" ${id} data-to="dropped">不用</button>` : x.status === 'dropped' ? `<button data-act="shelf" ${id} data-to="ready">放回备用</button>` : ''}</div>`}
    ${own ? `${x.parts.map(s => `<div class="edit" data-shot="${s.id}"><b class="small">${s.id} ${WHO[s.who]}</b><div>${s.texts.map((t, n) => `<input type="text" data-text value="${esc(t)}"><input type="text" data-said placeholder="这句说中文就写在这里" value="${esc(s.said[n])}">`).join('') || '<span class="small muted">不说话，只有表情</span>'}</div><input type="text" data-zh value="${esc(s.zh)}"></div>`).join('')}<div class="row" style="margin-top:10px"><button class="primary" data-act="rewrite" data-script="${esc(x.id)}">保存</button><button data-act="edit" data-script="">取消</button><span class="small muted">左边上面是英文台词（也是字幕），下面是要说的中文原话，不说中文就空着；右边是给你看的意思。每个镜头最多 14 个英文词。停顿不变。</span></div>`
    : fold('l-' + x.id, '看台词', `<p class="small"><b>误会：</b>${esc(x.point)}</p>` + talk(x.lines) + `<p class="small"><b>反转：</b>${esc(x.twist)}</p><p class="small"><b>为什么好笑：</b>${esc(x.why_funny)}</p>`)}</div>`;
}

/* ---------------- settings */
function flow() {
  if (!S) return '';
  const back = {facts: 'script', taste: 'script', keycheck: 'keys', screen: 'film'};
  const model = p => p.id ? `${EXEC[p.platform]} · ${esc(p.model || '最强模型')}` : '';
  return `<p class="small muted">共 ${S.steps.length + 1} 步。程序负责执行，角色负责判断，你只审核两次：剧本，成片和发布。点角色名可以改平台、模型、交叉验证和长期要求。</p>
    <div class="card" style="margin-top:10px"><table class="flowt"><tr><th>步骤</th><th>负责</th><th>做什么</th><th>平台和模型</th><th>不合格时</th></tr>${S.phases.map(([t, ks]) => `<tr class="ph"><td colspan="5">${t}</td></tr>` + ks.map(k => { const s = S.steps.find(x => x.id === k), p = S.people[k], b = back[k]; return `<tr><td>${S.steps.indexOf(s) + 1}　${esc(s.title)}</td><td>${p.id ? `<a data-role-go="${p.id}">${p.id} ${esc(p.name)}</a>${k === 'screen' ? '<br><a data-role-go="J6">J6 试看观众</a>' : ''}` : '你'}</td><td>${esc(s.work)}</td><td>${model(p)}</td><td>${b ? `最多退回 ${S.rounds[b].now} 次` : k === 'shots' ? '重拍 1 次' : k === 'choose' ? '可以修改或换一个' : ''}</td></tr>`; }).join('')).join('')}<tr class="ph"><td colspan="5">发布</td></tr><tr><td>${S.steps.length + 1}　审核和发布</td><td>你</td><td>你看成片，勾选平台，选发布时间；批准后程序才提交，并确认各平台已经公开</td><td></td><td>可以退回重做</td></tr></table></div>
    <h2>每天的剧本从哪里来</h2><div class="card"><p>1. 你在剧本库里定为“下一集用它”的剧本：直接用，不检索。</p><p>2. 没有定：自动检索，写 3 个，把最好的 1 个交给你，其余好的进剧本库。</p><p>3. 没找到好故事，或者你点“换一个”：用当天剩下的，再用剧本库的备用剧本。</p><p class="small muted">不管从哪里来，都要你同意后才开始配音和画面。</p></div>
    <h2>退回次数</h2><div class="card"><div class="row">${['script', 'keys', 'film'].map(k => [k, S.rounds[k]]).map(([k, r]) => `<div><label>${esc(r.text)}</label><select class="short" data-save="${k}">${[...Array(r.most + 1).keys()].map(n => `<option ${n === r.now ? 'selected' : ''} value="${n}">最多 ${n} 次</option>`).join('')}</select></div>`).join('')}</div>
    <p class="small muted">用完次数后：剧本不合格就不用它；画面还有严重错误就停下等你决定。</p></div>
    <h2>固定要求</h2><div class="card"><p>全屏竖屏 1080×1920，${S.seconds[0]}–${S.seconds[1]} 秒，英文对白加少量中文，全部有英文字幕，中文台词再加中文字幕。</p><p>每集讲完整的小故事，剧情接着前面走。语言点永不重复，场景和笑点类型不连着用，四个人轮流当主角。</p><p>显卡被占用时等待，并避开 AI News 的制作时间，不关闭其他程序。</p><button data-act="plan" style="margin-top:8px">打开设计方案</button></div>`;
}
function roles() {
  if (!S) return '';
  const opt = (v, t, now) => `<option value="${esc(v)}" ${v === now ? 'selected' : ''}>${esc(t)}</option>`, changed = S.roles.filter(r => r.pick || r.cross).length;
  return `<div class="row spread"><p class="small muted">默认全部用 Claude Code 最强模型，不交叉验证。“最强”会自动换成最新模型。Codex 写的内容总是由 Claude Code 检查。</p>${changed ? `<button data-act="rolesDefault">全部恢复默认（已改 ${changed} 个）</button>` : ''}</div>
    <div class="grid g3" style="margin-top:12px;align-items:start">${S.roles.map(r => { const own = (r.pick || r.executor).split(':')[0], other = EXEC[own === 'claude' ? 'codex' : 'claude'];
    return `<div class="card role-card" id="role-${r.id}"><h3>${r.id} ${esc(r.name)}</h3><p class="small muted">${esc(r.mission)}</p><p class="small">负责步骤：${r.steps.map(([, t]) => esc(t)).join('、')}${r.network ? '　<span class="tag">可以上网查资料</span>' : ''}</p>
      <label>平台和模型</label><select data-role="${r.id}" data-pick="pick">${opt('', `默认：${EXEC[r.executor]} 最强模型`, r.pick)}${S.models.map(m => opt(m.value, `${EXEC[m.platform]} · ${m.label}`, r.pick)).join('')}</select>
      <label>交叉验证</label><select data-role="${r.id}" data-pick="cross">${opt('', '默认：' + CROSSES[r.usual](other), r.cross)}${Object.entries(CROSSES).map(([k, f]) => opt(k, f(other), r.cross)).join('')}</select>
      ${fold('r-' + r.id, `职责、禁止事项与我的长期要求${r.note ? '（已填写）' : ''}`, `${r.duties.map(x => `<p class="small">· ${esc(x)}</p>`).join('')}<p class="small"><b>禁止</b></p>${r.forbidden.map(x => `<p class="small">· ${esc(x)}</p>`).join('')}
      <label>长期要求（写入该角色每次的任务说明）</label><textarea data-note="${r.id}" maxlength="1500">${esc(r.note)}</textarea><button data-act="note" data-role="${r.id}" style="margin-top:8px">保存长期要求</button>`)}</div>`; }).join('')}</div>`;
}
function people() {
  if (!S) return '';
  const groups = [...new Set(S.sets.map(x => x.group))];
  return `<div class="card famtop">${S.family ? `<img src="../cast/family.png?${S.family}" alt="">` : ''}<div><h2 style="margin-top:0">${esc(S.series.series)}　${esc(S.series.zh)}</h2><p>${esc(S.series.about)}</p><p class="small muted">${esc(S.series.warmth)}</p><p class="small muted">${esc(S.series.children)}</p><p class="small muted">四个人都是电脑生成的虚构人物，不是任何真人。</p></div></div>
    <h2>一家四口</h2><div class="cast">${S.cast.map(c => `<div class="card"><img src="../cast/${c.id}.png?${c.picture}" alt=""><div><h3>${esc(c.call)}　${esc(c.zh_name)}（${esc(c.name)}），${c.age} 岁</h3><p>${esc(c.zh)}</p><p class="small muted">说话：${esc(c.speaks)}</p>
      <label>${c.voices.length > 1 ? '声音：请试听后选一个最像的' : '声音'}</label>${c.voices.map((v, n) => `<div class="voice">${c.voices.length > 1 ? `<label class="inline"><input type="radio" name="v-${c.id}" data-voice="${esc(v.id)}" data-who="${c.id}" ${v.id === c.voice ? 'checked' : ''}>${n + 1} 号</label>` : ''}${v.sample ? `<audio controls preload="none" src="../cast/voices/try-${v.id}.wav?${v.sample}"></audio>` : '<span class="small muted">还没有试听</span>'}</div>`).join('')}
      <button data-act="sample" data-who="${c.id}" style="margin-top:6px">重新生成试听</button></div></div>`).join('')}</div>
    <h2>剧情线</h2><div class="card"><table><tr><th>剧情线</th><th>开头</th><th>方向</th><th>现在</th></tr>${S.threads.map(t => `<tr><td style="white-space:nowrap">${esc(t.zh)}</td><td>${esc(t.start)}</td><td>${esc(t.goal)}</td><td>${t.so_far.map(esc).join('<br>')}</td></tr>`).join('')}</table>${S.told.length ? fold('told', `已经播出的剧情（${S.told.length}）`, S.told.map(t => `<p class="small">${esc(t)}</p>`).join('')) : ''}</div>
    <h2>场景（${S.sets.length}）</h2><p class="small muted">场景图第一次用到时生成，以后一直用同一张。</p>${groups.map(g => `<div class="phase">${esc(g)}</div><div class="card keys">${S.sets.filter(x => x.group === g).map(s => `<figure>${s.picture ? `<img src="../cast/${s.id}.png?${s.picture}" alt="">` : ''}<figcaption><b>${esc(s.zh)}</b>${s.picture ? '' : '<br>还没有生成'}</figcaption></figure>`).join('')}</div>`).join('')}`;
}
function settings() {
  if (!S) return '';
  const o = S.options, p = o.schedule, y = S.sync, a = accounts, pf = a && a.social && a.social.profiles || [];
  return `<h2 style="margin-top:0">每天定时</h2><div class="card" id="plan"><p>${S.task ? `<span class="st done">已开启</span>　每天 ${esc(p.start)} 开始制作` : '<span class="st pending">关闭</span>　现在每一集都由你手动开始'}</p>
      <div class="row"><div><label>每天几点开始制作</label><input type="time" id="startAt" style="width:auto" value="${esc(p.start)}"></div><div><label>平时想几点发布（批准时还能改）</label><input type="time" id="outAt" style="width:auto" value="${esc(p.publish)}"></div></div>
      <div class="row" style="margin-top:12px"><button class="primary" data-act="scheduleOn">${S.task ? '按新时间保存' : '开启每天定时'}</button>${S.task ? '<button data-act="scheduleOff">关闭每天定时</button>' : '<button data-act="scheduleOff">只保存时间，不开启</button>'}</div>
      <p class="small muted">定时只负责开始写剧本，写好后停下等你审核。没有你的批准，什么都不会发布。建议和 AI News 的时间错开 2 小时以上。</p></div>
    <h2>发布平台</h2><div class="card"><p>平时默认勾选（批准时还能改）：</p><div class="plats">${PLATS.map(k => [k, S.channels[k]]).map(([k, n]) => `<label class="inline"><input type="checkbox" data-default="${k}" ${o.channels.includes(k) ? 'checked' : ''}>${esc(n)}${S.bad[k] ? `<span class="small">（${esc(S.bad[k])}）</span>` : ''}</label>`).join('')}</div>
      <div class="row" style="margin-top:8px"><button data-act="accounts">读取我的账号</button><span class="small muted">只读取，不会发布。账号和 AI Course 用的是同一套绑定。</span></div>
      ${a ? `<p class="small">YouTube：${a.youtube.ok ? esc(a.youtube.channel) : esc(a.youtube.error || '没有绑定')}</p>${a.social.ok === false ? `<p class="small" style="color:var(--bad)">Socialync：${esc(a.social.error)}</p>` : ''}${pf.length ? `<label>Socialync 资料组</label><div class="row">${pf.map(x => `<button data-act="profile" data-id="${esc(x.id)}" class="${x.id === o.profile ? 'primary' : ''}">${esc(x.name || x.id)}：${PLATS.filter(k => x.accounts[k] && k !== 'youtube').map(k => [k, x.accounts[k]]).map(([k, v]) => `${esc(S.channels[k])} ${esc(v.name || '')}${v.ok ? '' : '（要重新授权）'}`).join('、')}</button>`).join('')}</div><p class="small muted">${o.profile ? '紫色是正在用的。' : '请点一下要用的资料组。'}</p>` : ''}` : o.profile ? '<p class="small muted">已选好 Socialync 资料组。</p>' : ''}
      <label>TikTok 谁可以看</label><select data-save="tiktok_privacy" style="width:auto">${[['PUBLIC_TO_EVERYONE', '所有人'], ['MUTUAL_FOLLOW_FRIENDS', '互相关注的人'], ['FOLLOWER_OF_CREATOR', '关注我的人'], ['SELF_ONLY', '只有我自己']].map(([k, t]) => `<option value="${k}" ${k === o.tiktok_privacy ? 'selected' : ''}>${t}</option>`).join('')}</select></div>
    <h2>代码库</h2><div class="card"><p>程序代码保存在 AI Course 的代码库 lofophil/course 的 joke 文件夹。剧本、图片、声音和视频不上传。</p><p class="small">${y.last_ok ? `上次同步：${esc(clock(y.last_ok))}` : '还没有同步过'}${y.error ? `　<span style="color:var(--bad)">${esc(y.error)}</span>` : ''}</p>
      <label class="inline"><input type="checkbox" data-save="repo_sync" ${o.repo_sync ? 'checked' : ''}>每次发布后自动更新代码</label><div class="row"><button data-act="sync">现在同步</button>${y.url ? `<button data-act="url" data-url="${esc(y.url)}">在 GitHub 打开</button>` : ''}</div></div>`;
}

document.addEventListener('toggle', e => { const id = e.target.dataset && e.target.dataset.fold; if (id) { openIt.delete(id); openIt.delete('-' + id); openIt.add(e.target.open ? id : '-' + id); } }, true);
document.addEventListener('change', e => {
  const t = e.target;
  if (t.closest('#publish') || t.closest('#plan')) {   // kept until he presses a button
    touched = true;
    if (t.id === 'allPlats') $$('[data-plat]:not(:disabled)').forEach(x => x.checked = t.checked);
    else if (t.dataset.plat) $('#allPlats').checked = $$('[data-plat]:not(:disabled)').every(x => x.checked);
  }
  else if (t.dataset.default) { const on = $$('[data-default]').filter(x => x.checked).map(x => x.dataset.default); t.blur(); act({cmd: 'save', channels: on}); }
  else if (t.dataset.voice) { t.blur(); act({cmd: 'save', who: t.dataset.who, voice: t.dataset.voice}); }
  else if (t.dataset.save) { t.blur(); act({cmd: 'save', [t.dataset.save]: t.type === 'checkbox' ? t.checked : t.value}); }
  else if (t.dataset.role && t.tagName === 'SELECT') { t.blur(); act({cmd: 'role', role: t.dataset.role, [t.dataset.pick]: t.value}); }
  else if (t.id === 'redoStep') keysFor();
});
document.addEventListener('click', async e => {
  const t = e.target.closest('[data-role-go],[data-go],[data-act]');
  if (!t) return;
  if (t.dataset.roleGo) { await go('roles'); return show('#role-' + t.dataset.roleGo); }
  if (t.dataset.go) return void go(t.dataset.go, t.dataset.day);
  const a = t.dataset.act, d = t.dataset.day || dayId;
  if (a === 'start') act({cmd: 'start', day: d}, t);
  else if (a === 'stage') { stage = stage === +t.dataset.n ? -1 : +t.dataset.n; render(); }
  else if (a === 'tab') { tab[page] = t.dataset.to; render(); }
  else if (a === 'another') act({cmd: 'another', day: dayId}, t);
  else if (a === 'revising') { revising = !revising; render(); if (revising) $('#reviseNote').focus(); }
  else if (a === 'revise') {
    const note = $('#reviseNote').value.trim();
    if (!note) return toast('请写明你的要求', true);
    revising = false;
    if (!await act({cmd: 'revise', day: dayId, note}, t)) revising = true;
  }
  else if (a === 'idea') {
    const text = $('#ideaText').value.trim();
    if (text.length < 5) return toast('请用一两句话写下你的点子', true);
    act({cmd: 'idea', text}, t);
  }
  else if (a === 'ideaAgain' || a === 'ideaHide') act({cmd: a, day: t.dataset.day}, t);
  else if (a === 'queue') act({cmd: 'queue', script: t.dataset.script}, t);
  else if (a === 'approveNow' || a === 'approveAt') {
    const channels = $$('[data-plat]').filter(x => x.checked).map(x => x.dataset.plat), at = $('#publishAt').value;
    if (!channels.length) return toast('请至少勾选一个平台', true);
    if (a === 'approveAt' && !at) return toast('请先选发布日期和时间', true);
    const r = await act({cmd: 'approve', day: dayId, channels, at: a === 'approveAt' ? at : ''}, t);
    if (!r) touched = true;
  }
  else if (a === 'recall' || a === 'resend') act({cmd: a, day: d, channel: t.dataset.channel || ''}, t);
  else if (a === 'scheduleOn' || a === 'scheduleOff') act({cmd: 'schedule', on: a === 'scheduleOn', start: $('#startAt').value, publish: $('#outAt').value}, t);
  else if (a === 'accounts') { const r = await act({cmd: 'accounts'}, t); if (r) { accounts = r; render(); } }
  else if (a === 'profile') { const x = accounts.social.profiles.find(p => p.id === t.dataset.id); act({cmd: 'save', profile: x.id, accounts: Object.fromEntries(Object.entries(x.accounts).filter(([, v]) => v.ok).map(([k, v]) => [k, v.id]))}, t); }
  else if (a === 'sync') act({cmd: 'sync'}, t);
  else if (a === 'url') request({cmd: 'show', what: 'url', url: t.dataset.url}).catch(() => 0);
  else if (a === 'pause') act({cmd: 'pause', day: d}, t);
  else if (a === 'choose') act({cmd: 'choose', day: dayId, script: t.dataset.script}, t);
  else if (a === 'redo') {
    const s = $('#redoStep').value, n = $('#redoNote').value.trim();
    if (!n && !['choose', 'voice', 'shots', 'film'].includes(s)) return toast('请写明你的要求', true);
    $('#redoNote').defaultValue = $('#redoNote').value;
    act({cmd: 'redo', day: dayId, step: s, key: $('#redoKey').value || '', note: n}, t);
  }
  else if (a === 'tryOut' || a === 'tryScript') { const r = await act({cmd: 'tryOut', script: t.dataset.script || ''}, t); if (r) go('day', r.day); }
  else if (a === 'edit') { editing = t.dataset.script; render(); }
  else if (a === 'rewrite') {
    const lines = Object.fromEntries($$('.edit').map(x => [x.dataset.shot, {texts: [...x.querySelectorAll('[data-text]')].map(i => i.value), said: [...x.querySelectorAll('[data-said]')].map(i => i.value), zh: x.querySelector('[data-zh]').value}]));
    const was = editing; editing = '';
    if (!await act({cmd: 'rewrite', script: t.dataset.script, lines}, t)) editing = was;
  }
  else if (a === 'shelf') act({cmd: 'shelf', script: t.dataset.script, status: t.dataset.to}, t);
  else if (a === 'note') { const x = $(`textarea[data-note="${t.dataset.role}"]`); x.defaultValue = x.value; act({cmd: 'role', role: t.dataset.role, note: x.value}, t); }
  else if (a === 'rolesDefault') act({cmd: 'rolesDefault'}, t);
  else if (a === 'sample') act({cmd: 'sample', who: t.dataset.who}, t);
  else if (a === 'folder') request({cmd: 'show', what: 'day', day: dayId}).catch(() => 0);
  else if (a === 'plan') request({cmd: 'show', what: 'plan'}).catch(() => 0);
});
new MutationObserver(() => { const k = $('#redoKey'); if (k && !k.dataset.ready) { k.dataset.ready = 1; keysFor(); } }).observe($('#content'), {childList: true});
function show(q) { const x = $(q); if (x) { x.scrollIntoView({block: 'center'}); x.classList.add('flash'); setTimeout(() => x.classList.remove('flash'), 1800); } }
function selfTest() {
  const bad = [], c = $('#content');
  if (!D) bad.push('no state');
  if ($('#content > p.muted:only-child')) bad.push('page not read');
  if (isDay() && X && $$('.sp[data-step]').length !== X.order.length || isDay() && $$('.stage').length !== 5) bad.push('steps');
  if (page === 'past' && $$('.tabs button').length !== 4 || page === 'library' && $$('.tabs button').length !== 3) bad.push('tabs');
  if (page === 'roles' && $$('.role-card').length !== S.roles.length) bad.push('roles');
  if (page === 'flow' && $$('.flowt tr').length !== S.steps.length + S.phases.length + 3) bad.push('flow');
  if (c.scrollWidth > c.clientWidth + 2) bad.push('too wide');
  const lost = $$('img[src]').filter(x => x.complete && !x.naturalWidth).length;
  if (lost) bad.push(lost + ' pictures missing');
  if (/undefined|NaN|\[object/.test(c.textContent)) bad.push('undefined');
  return {page, passed: !bad.length, bad, videos: $$('video').map(x => [x.readyState, Math.round(x.duration) || 0, x.videoWidth])};
}
setInterval(() => { if (D && !document.hidden && !busy.size) load(true); else if (!D) load(); }, 4000);
load();
