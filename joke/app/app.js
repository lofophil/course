'use strict';
/* AI Joke. Talks to joke_ui.py through the WebView2 host (one JSON request per message). */
let D = null, page = 'today', dayId = '', X = null, S = null, L = null, seq = 0, last = '', busy = new Set(), openIt = new Set(), editing = '', touched = false, accounts = null;
const pending = new Map();
const $ = s => document.querySelector(s), $$ = s => [...document.querySelectorAll(s)];
const esc = v => String(v ?? '').replace(/[&<>"']/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[c]));
const STATUS = {QUEUED: '准备开始', RUNNING: '制作中', PAUSED: '等额度，会自动继续', REVIEW: '等你选剧本', STOPPED: '已停下', BLOCKED: '出错停下', WAITING: '做好了，等你审核', APPROVED: '已批准，正在提交', SCHEDULED: '已提交，等公开', PUBLISHED: '已发布'};
const EXEC = {claude: 'Claude Code', codex: 'Codex'}, PLACED = {PENDING: '等待提交', SCHEDULED: '已提交', ONLINE: '已公开', FAILED: '没有提交成功', LOST: '平台没有发出'};
const WHO = new Proxy({}, {get: (_, k) => k === 'family' ? '全家' : D.names[k] || k});
const PAGES = {today: '今天', past: '往期和测试', library: '剧本库', flow: '完整流程', roles: '角色', people: '家庭和剧情', settings: '平台和定时'};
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
    const l = page === 'library' && (!quiet || !L) ? await request({cmd: 'library'}) : L;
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
  editing = ''; touched = false;
  $('#content').scrollTop = 0;
  $('#content').innerHTML = '<p class="muted">正在读取…</p>';
  return load();
}
function render() {
  const now = D.days.find(x => x.day === D.today), left = D.days.filter(x => x.day !== D.today && ['WAITING', 'REVIEW'].includes(x.status)).length;
  const mark = {today: now && (['WAITING', 'REVIEW'].includes(now.status) ? '等你' : now.status === 'RUNNING' ? `${now.done}/${now.total}` : ''), past: left || '', library: D.library.ready || ''};
  $('#side').innerHTML = `<div class="brand">AI Joke<span>${esc(D.series.zh)}</span></div>` + MENU.map(([g, ks]) => `<div class="group">${g}</div>` + ks.map(k => `<button class="${page === k || page === 'day' && k === 'past' ? 'on' : ''}" data-go="${k}">${PAGES[k]}${mark[k] ? `<span class="${k === 'library' || k === 'today' && now.status === 'RUNNING' ? 'prog' : 'count'}">${mark[k]}</span>` : ''}</button>`).join('')).join('') + `<div class="foot">版本 ${esc(D.version)}<br>${D.options.schedule.on ? `每天 ${esc(D.options.schedule.start)} 开始制作` : '每天定时：关'}<br>发布前都要你批准</div>`;
  $('#bar').innerHTML = `<div class="title">${page === 'day' ? `<a data-go="past">往期和测试</a> › ${esc(named(dayId))}` : page === 'today' ? `今天 · ${esc(D.today)}` : PAGES[page]}</div>`;
  const c = $('#content'), y = c.scrollTop;
  c.innerHTML = {today: day, day, past, library, flow, roles, people, settings}[page]();
  c.scrollTop = y;
}

const talk = rows => rows.map(x => `<div class="ln"><b class="${x.who}">${WHO[x.who]}</b><div>${x.silent ? '（不说话）' : esc(x.text)}${x.said ? `<em>说中文：${esc(x.said)}</em>` : ''}<span>${esc(x.zh)}</span></div></div>`).join('');
const fold = (id, head, body, open) => `<details data-fold="${esc(id)}" ${openIt.has(id) || open && !openIt.has('-' + id) ? 'open' : ''}><summary>${head}</summary>${body}</details>`;

/* ---------------- an episode */
function fresh() {
  return `<div class="hero"><h1>${esc(D.series.series)}</h1><p>今天（${esc(D.today)}）这一集还没有开始。会先接着前面的剧情写 6 个剧本，排出前 3 个请你选。你选好后才配音和拍摄，成片也要你审核后才发布。</p>
    <div class="row" style="margin-top:14px"><button class="primary" data-act="start" data-day="${esc(D.today)}">开始制作今天这一集</button></div></div>
    <div class="card"><h3>已有现成的剧本？</h3><p>剧本库里有 ${D.library.ready} 个可用的剧本。可以直接用来做今天这一集，也可以只做测试，都会从配音开始。</p><button data-go="library" style="margin-top:8px">打开剧本库</button></div>`;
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
function choice(x, pick) {
  const s = x.script, t = x.taste;
  return `<div class="choice"><div class="row spread"><span class="tag">${x.rank ? `第 ${x.rank.place} 名` : x.dropped ? '没有通过' : '备选'}</span>${t ? `<span class="small muted">试看观众：笑点 ${t.laugh}/5${t.understood ? '' : '，没看懂'}</span>` : ''}</div>
    <h3 style="margin-top:8px">${esc(s ? s.title : x.point)}</h3>${s ? `<p class="small muted">主角 ${WHO[s.lead]} · ${esc(s.place)} · 约 ${Math.round(s.seconds)} 秒${s.thread ? ` · 剧情线：${esc(s.thread)}` : ''}</p><p class="small"><b>误会：</b>${esc(s.point)}</p><p class="small">${esc(s.story)}</p>` : `<p class="small">${esc(x.story)}</p>`}
    ${x.rank ? `<p class="small"><b>好在哪里：</b>${esc(x.rank.why)}</p><p class="small"><b>担心：</b>${esc(x.rank.worry)}</p>` : ''}${x.dropped ? `<p class="small" style="color:var(--bad)">${esc(x.dropped)}</p>` : ''}
    ${pick && x.good ? `<button class="${x.rank && x.rank.place === 1 ? 'primary' : ''}" data-act="choose" data-script="${x.id}" style="margin:8px 0">用这个剧本</button>` : ''}
    ${s ? fold('s-' + x.id, '台词和中文意思', talk(s.lines) + `<p class="small"><b>反转：</b>${esc(s.twist)}</p>${s.change && s.change !== '无' ? `<p class="small"><b>以后的变化：</b>${esc(s.change)}</p>` : ''}`, pick && x.rank) : ''}</div>`;
}
function picking() {
  if (X.status !== 'REVIEW' && !(X.steps.rank.status === 'done' && X.steps.choose.status !== 'done')) return '';
  const top = X.scripts.filter(x => x.rank), more = X.scripts.filter(x => x.good && !x.rank);
  return `<div class="card gate" style="margin-bottom:16px"><h2 style="margin-top:0">第 1 次审核：请选剧本</h2><p>选 1 个。选好后才开始配音和拍摄。都不满意，可以在下面“要求修改”里退回重写。</p><div class="choices" style="margin-top:10px">${top.map(x => choice(x, true)).join('')}</div>
    ${more.length ? fold('more', `其他通过检查的剧本（${more.length}）`, `<div class="choices">${more.map(x => choice(x, true)).join('')}</div>`) : ''}
    ${X.spare.length ? `<label>或者用剧本库里的</label><div class="row"><select id="spare" style="width:auto;max-width:60%">${X.spare.map(s => `<option value="${esc(s.id)}">${esc(s.title)}</option>`).join('')}</select><button data-act="chooseSpare">用它</button></div>` : ''}</div>`;
}
function result() {
  if (!X.film) return '';
  const r = X.report, v = X.viewer, p = X.posts;
  return `<h2>成片</h2><div class="card watch"><video controls preload="metadata" src="../days/${X.day}/film.mp4?${X.film}#t=0.5"></video><div>
    ${X.script ? `<h3>${esc(p ? p.youtube.title : X.script.title)}</h3>` : ''}${r ? `<p class="small muted">${r.seconds} 秒 · ${r.width}×${r.height} · 响度 ${Number(r.loudness).toFixed(1)}</p>` : ''}
    ${v ? `<h3 style="margin-top:14px">试看观众</h3><p>笑点 ${v.laugh}/5，${v.understood ? '看懂了' : '没看懂'}。</p>${v.funny.map(x => `<p class="small">${x.shot}　${esc(x.why)}</p>`).join('')}${v.lost.map(x => `<p class="small" style="color:var(--warn)">${x.shot}　${esc(x.why)}</p>`).join('')}` : ''}
    ${X.open_issues.length ? `<h3 style="margin-top:14px">请你留意</h3>${X.open_issues.map(i => `<div class="issue ${esc(i.severity)}">${i.shot ? esc(i.shot) + '：' : ''}${esc(i.detail)}</div>`).join('')}` : ''}
    ${p ? `<h3 style="margin-top:14px">标题和文案</h3><p class="small">${esc(p.zh)}</p>${fold('posts', '英文文案', `<p class="small">${esc(p.youtube.text)}</p><p class="small muted">标签：${p.youtube.tags.map(esc).join('、')}</p><p class="small"><b>社交平台：</b>${esc(p.social.text)}</p>`)}` : ''}
    ${X.trial && X.status === 'WAITING' ? '<p class="small muted" style="margin-top:14px">这是测试，不会发布。</p>' : ''}</div></div>${publish()}${sent()}`;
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
  return `<div class="card" style="margin-top:16px"><div class="row spread"><h3 style="margin:0">发布${p.at ? `　${esc(clock(p.at))}` : '　立刻'}</h3><div class="row">${p.url ? `<button data-act="url" data-url="${esc(p.url)}">打开 YouTube</button>` : ''}${Object.values(p.state).some(v => v === 'FAILED') && !p.doing ? '<button class="primary" data-act="resend">重新提交没成功的</button>' : ''}${wait && X.status !== 'PUBLISHED' ? '<button class="danger" data-act="recall">撤回发布</button>' : ''}</div></div>
    ${p.doing ? `<p class="small">${esc(p.doing)}…</p>` : ''}<table style="margin-top:8px">${PLATS.filter(k => p.state[k]).map(k => [k, p.state[k]]).map(([k, v]) => `<tr><td>${esc(S_NAMES[k] || k)}</td><td>${PLACED[v] || esc(v)}</td><td style="color:var(--bad)">${esc((p.errors || {})[k] || '')}</td></tr>`).join('')}</table></div>`;
}
function shots() {
  if (!X.shots.length) return '';
  return `<h2>镜头（${X.shots.length}）</h2><div class="card keys">${X.shots.map(s => `<figure>${s.film ? `<video controls preload="none" poster="../days/${X.day}/keys/${s.id}.png?${s.key}" src="../days/${X.day}/shots/${s.id}/shot.mp4?${s.film}"></video>` : s.key ? `<img src="../days/${X.day}/keys/${s.id}.png?${s.key}" alt="">` : '<img alt="">'}<figcaption><b>${s.id} ${WHO[s.who]}</b>${s.seconds ? ` ${s.seconds.toFixed(1)} 秒` : ''}<br>${s.silent ? esc(s.zh) : esc(s.text)}</figcaption></figure>`).join('')}</div>`;
}
function repair() {
  if (!['WAITING', 'STOPPED', 'BLOCKED', 'REVIEW'].includes(X.status)) return '';
  const can = ['film', 'posts', 'shots', 'board', 'voice', 'choose', 'write', 'ideas'].filter(k => X.redo[k]).map(k => [k, X.redo[k]]).filter(([k]) => { const at = X.order.indexOf(X.side.includes(k) ? 'write' : k); return X.order.slice(0, at).every(s => X.steps[s].status === 'done'); });
  if (!can.length) return '';
  return `<h2>要求修改</h2><div class="card"><div class="grid g2"><div><label>改什么</label><select id="redoStep">${can.map(([k, t]) => `<option value="${k}">${esc(t)}</option>`).join('')}</select></div>
    <div id="redoKeyBox"><label>针对哪一个</label><select id="redoKey"></select></div></div><label>你的要求</label><textarea id="redoNote" placeholder="例如：第 3 个镜头爸爸要更严肃；结尾停久一点。“改配音”选了镜头又不写要求，就是同一句重说一遍"></textarea><button data-act="redo" style="margin-top:8px">按要求重做</button><p class="small muted">只重做受影响的部分，其余保留。</p></div>`;
}
function keysFor() {   // what can be named for the chosen step
  const s = $('#redoStep'), box = $('#redoKeyBox');
  if (!s) return;
  const rows = s.value === 'write' ? [['', '全部剧本'], ...X.scripts.map(x => [x.id, `${x.id.slice(1)}. ${x.point}`])] : s.value === 'shots' ? X.shots.map(x => [x.id, `${x.id} ${x.text}`]) : ['board', 'voice'].includes(s.value) ? [['', '全部镜头'], ...(X.script ? X.script.lines : []).map(x => [x.id, `${x.id} ${WHO[x.who]}：${x.text || x.zh}`])] : [];
  box.style.display = rows.length ? '' : 'none';
  $('#redoKey').innerHTML = rows.map(([k, t]) => `<option value="${k}">${esc(t)}</option>`).join('');
}
function day() {
  if (!X || X.day !== dayId) return page === 'today' ? fresh() : `<div class="card"><p>${esc(named(dayId))} 还没有记录。</p></div>`;
  const live = X.alive || X.status === 'QUEUED';
  return `${picking()}<div class="card"><div class="row spread"><div class="row"><span class="st ${X.status}">${STATUS[X.status] || esc(X.status)}</span><span class="muted small">AI 工作 ${X.usage.calls} 次，${Math.round(X.usage.seconds / 60)} 分钟</span></div><div class="row">
      ${live ? '<button data-act="pause">暂停</button>' : ''}${['STOPPED', 'BLOCKED'].includes(X.status) ? '<button class="primary" data-act="start">继续</button>' : ''}<button data-act="folder">打开文件夹</button></div></div>
      ${X.error ? `<p style="color:var(--bad)">${esc(X.error)}</p>` : ''}${X.resume_at ? `<p class="small">${esc(clock(X.resume_at))} 自动继续</p>` : ''}${working()}
      ${X.phases.map(([t, ks], n) => `<div class="phase">${n + 1}　${t}</div><div class="steps">${ks.map(step).join('')}</div>`).join('')}${board()}</div>
    ${result()}
    ${X.script ? `<h2>选定的剧本</h2><div class="card">${fold('script', esc(X.script.title), talk(X.script.lines) + `<p class="small"><b>反转：</b>${esc(X.script.twist)}</p><p class="small"><b>为什么好笑：</b>${esc(X.script.why_funny)}</p>`)}${X.voice ? `<div class="row" style="margin-top:10px"><span class="small">只听配音</span><audio controls preload="none" src="../days/${X.day}/voice.wav?${X.voice}"></audio></div>` : ''}</div>` : ''}
    ${shots()}${repair()}
    <h2>记录</h2><div class="card log">${X.history.slice().reverse().map(h => `<div>${esc(clock(h.time))}　${esc(h.text)}</div>`).join('')}</div>`;
}
function past() {
  const rows = D.days.filter(x => x.day !== D.today);
  return `<div class="row" style="margin-bottom:12px"><button data-act="tryOut">从头做一次测试</button><span class="small muted">从找生活误会到成片走完全部步骤，约调用 AI 30 多次，做好后不会发布。想快一点，可以在剧本库里用现成的剧本测试。</span></div>
    <div class="card list" style="padding:0">${rows.map(x => `<div class="item" data-go="day" data-day="${esc(x.day)}"><b>${esc(named(x.day))}</b><div>${esc(x.title || x.now || '')}${x.error ? `<div class="small" style="color:var(--bad)">${esc(x.error)}</div>` : ''}</div><span class="st ${x.status}">${STATUS[x.status] || esc(x.status)}</span></div>`).join('') || '<p class="empty">还没有往期和测试</p>'}</div>`;
}

/* ---------------- library */
function library() {
  if (!L) return '';
  return `<p class="small muted">写好但当天没有选上的好剧本会自动放进来。新剧本会和这里的全部剧本对比，不会重复。</p>${['ready', 'used', 'dropped'].map(k => [k, L.names[k]]).map(([k, t]) => { const rows = L.rows.filter(x => x.status === k); return `<h2>${esc(t)}（${rows.length}）</h2>${rows.map(shelf).join('') || '<div class="card empty">没有</div>'}`; }).join('')}`;
}
function shelf(x) {
  const own = editing === x.id;
  return `<div class="card" style="margin-bottom:12px"><div class="row spread"><div><h3>${esc(x.title)}</h3><p class="small muted">${esc(x.id)} · 主角 ${WHO[x.lead]} · ${esc(x.place)} · 约 ${Math.round(x.seconds)} 秒 · ${esc(x.point)}${x.thread ? ` · 剧情线：${esc(x.thread)}` : ''}${x.laugh ? ` · 试看笑点 ${x.laugh}/5` : ''}${x.day ? ` · ${esc(x.day)} 用过` : ''}</p>${x.outdated ? '<p class="small" style="color:var(--warn)">后来的剧情已经走到它前面，正式集不再使用，可以改好台词再用或只做测试。</p>' : ''}</div><div class="row">
      ${x.status === 'ready' ? `${!D.days.some(d => d.day === D.today) && !x.outdated ? `<button class="primary" data-act="startWith" data-script="${esc(x.id)}">用它做今天这一集</button>` : ''}<button data-act="tryScript" data-script="${esc(x.id)}">用它做一次测试</button>` : ''}${x.status !== 'used' && !own ? `<button data-act="edit" data-script="${esc(x.id)}">修改台词</button>` : ''}${x.status === 'ready' ? `<button data-act="shelf" data-script="${esc(x.id)}" data-to="dropped">不用</button>` : x.status === 'dropped' ? `<button data-act="shelf" data-script="${esc(x.id)}" data-to="ready">恢复可用</button>` : ''}</div></div>
    ${own ? `${x.parts.map(s => `<div class="edit" data-shot="${s.id}"><b class="small">${s.id} ${WHO[s.who]}</b><div>${s.texts.map((t, n) => `<input type="text" data-text value="${esc(t)}"><input type="text" data-said placeholder="这句说中文就写在这里" value="${esc(s.said[n])}">`).join('') || '<span class="small muted">不说话，只有表情</span>'}</div><input type="text" data-zh value="${esc(s.zh)}"></div>`).join('')}<div class="row" style="margin-top:10px"><button class="primary" data-act="rewrite" data-script="${esc(x.id)}">保存</button><button data-act="edit" data-script="">取消</button><span class="small muted">左边上面是英文台词（也是字幕），下面是要说的中文原话，不说中文就空着；右边是给你看的意思。每个镜头最多 14 个英文词。停顿不变。</span></div>`
    : fold('l-' + x.id, '台词和中文意思', talk(x.lines) + `<p class="small"><b>反转：</b>${esc(x.twist)}</p><p class="small"><b>为什么好笑：</b>${esc(x.why_funny)}</p>`)}</div>`;
}

/* ---------------- settings */
function flow() {
  if (!S) return '';
  const back = {facts: 'script', taste: 'script', keycheck: 'keys', screen: 'film'};
  const model = p => p.id ? `${EXEC[p.platform]} · ${esc(p.model || '最强模型')}` : '';
  return `<p class="small muted">共 ${S.steps.length + 1} 步。程序负责执行，角色负责判断，你只审核两次：选剧本，看成片并决定发布。点角色名可以改平台、模型、交叉验证和长期要求。</p>
    <div class="card" style="margin-top:10px"><table class="flowt"><tr><th>步骤</th><th>负责</th><th>做什么</th><th>平台和模型</th><th>不合格时</th></tr>${S.phases.map(([t, ks]) => `<tr class="ph"><td colspan="5">${t}</td></tr>` + ks.map(k => { const s = S.steps.find(x => x.id === k), p = S.people[k], b = back[k]; return `<tr><td>${S.steps.indexOf(s) + 1}　${esc(s.title)}</td><td>${p.id ? `<a data-role-go="${p.id}">${p.id} ${esc(p.name)}</a>${k === 'screen' ? '<br><a data-role-go="J6">J6 试看观众</a>' : ''}` : '你'}</td><td>${esc(s.work)}</td><td>${model(p)}</td><td>${b ? `最多退回 ${S.rounds[b].now} 次` : k === 'shots' ? '重拍 1 次' : k === 'choose' ? '可以退回重做' : ''}</td></tr>`; }).join('')).join('')}<tr class="ph"><td colspan="5">发布</td></tr><tr><td>${S.steps.length + 1}　审核和发布</td><td>你</td><td>你看成片，勾选平台，选发布时间；批准后程序才提交，并确认各平台已经公开</td><td></td><td>可以退回重做</td></tr></table></div>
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
      <p class="small muted">定时只负责开始写剧本，写好后停下等你选。没有你的批准，什么都不会发布。建议和 AI News 的时间错开 2 小时以上。</p></div>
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
  else if (a === 'startWith') { const r = await act({cmd: 'start', day: D.today, script: t.dataset.script}, t); if (r) go('today'); }
  else if (a === 'approveNow' || a === 'approveAt') {
    const channels = $$('[data-plat]').filter(x => x.checked).map(x => x.dataset.plat), at = $('#publishAt').value;
    if (!channels.length) return toast('请至少勾选一个平台', true);
    if (a === 'approveAt' && !at) return toast('请先选发布日期和时间', true);
    const r = await act({cmd: 'approve', day: dayId, channels, at: a === 'approveAt' ? at : ''}, t);
    if (!r) touched = true;
  }
  else if (a === 'recall' || a === 'resend') act({cmd: a, day: dayId}, t);
  else if (a === 'scheduleOn' || a === 'scheduleOff') act({cmd: 'schedule', on: a === 'scheduleOn', start: $('#startAt').value, publish: $('#outAt').value}, t);
  else if (a === 'accounts') { const r = await act({cmd: 'accounts'}, t); if (r) { accounts = r; render(); } }
  else if (a === 'profile') { const x = accounts.social.profiles.find(p => p.id === t.dataset.id); act({cmd: 'save', profile: x.id, accounts: Object.fromEntries(Object.entries(x.accounts).filter(([, v]) => v.ok).map(([k, v]) => [k, v.id]))}, t); }
  else if (a === 'sync') act({cmd: 'sync'}, t);
  else if (a === 'url') request({cmd: 'show', what: 'url', url: t.dataset.url}).catch(() => 0);
  else if (a === 'pause') act({cmd: 'pause', day: dayId}, t);
  else if (a === 'choose') act({cmd: 'choose', day: dayId, script: t.dataset.script}, t);
  else if (a === 'chooseSpare') act({cmd: 'choose', day: dayId, script: $('#spare').value}, t);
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
  if (isDay() && X && $$('.sp[data-step]').length !== X.order.length) bad.push('steps');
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
