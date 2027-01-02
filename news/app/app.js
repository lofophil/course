'use strict';
/* AI News. Talks to news_ui.py through the WebView2 host (one JSON request per message). */
let D = null, page = 'today', dayId = '', X = null, S = null, conns = null, seq = 0, last = '', busy = new Set(), openEv = new Set();
const pending = new Map();
const $ = s => document.querySelector(s), $$ = s => [...document.querySelectorAll(s)];
const esc = v => String(v ?? '').replace(/[&<>"']/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[c]));
const STATUS = {QUEUED: '准备开始', RUNNING: '制作中', PAUSED: '等额度，会自动继续', REVIEW: '等你审核选题', STOPPED: '已停下', BLOCKED: '出错停下', WAITING: '等你看视频、批准', APPROVED: '正在发布', PUBLISHED: '已发布'};
const PUB = {PENDING: '等待发布', ONLINE: '已上线', SUBMITTED: '已提交，待确认', FAILED: '没有成功'};
const EXEC = {claude: 'Claude Code', codex: 'Codex'};
const FILMS = {'full-zh': '完整版 · 中文', 'full-en': '完整版 · 英文', 'short-zh': 'Shorts · 中文', 'short-en': 'Shorts · 英文'};
const CONT = {EU: '欧洲', AF: '非洲', AS: '亚洲', OC: '大洋洲', NA: '北美洲', SA: '南美洲'};
const LEAN = {strong: '很可能', moderate: '较可能', slight: '也可能'};
const TREND = {rising: '热度上升', falling: '热度回落', steady: '热度平稳'};
const PAGES = {today: '今天', past: '往期', schedule: '每天定时', roles: '角色', settings: '声音和账号'};
const MENU = [['制作', ['today', 'past']], ['设置', ['schedule', 'roles', 'settings']]];
const PHASES = [['找新闻', ['collect', 'cluster', 'select', 'topics']], ['分析和写稿', ['analyse', 'verify', 'network', 'material', 'pick', 'script', 'chinese', 'english', 'proof', 'frame']], ['做视频', ['voice', 'film', 'check']], ['审片和发布', ['posts', 'screen']]];
const isDay = () => page === 'today' || page === 'day';
const CROSSES = {off: () => '不交叉验证，只用所选平台', fix: o => `出错时由 ${o} 修改`, check: o => `完成后由 ${o} 复核`};
const LINES = ['analyse', 'verify', 'network', 'material', 'pick', 'script', 'chinese', 'english', 'proof'], CELL = {pending: '', running: '进行中', done: '完成', back: '退回修改', failed: '没有完成'};
const LENS = k => S && S.lenses[k] ? S.lenses[k].split('：')[0] : ({geopolitics: '地缘政治', economy: '经济账', history: '历史对照', security: '军事与安全', law: '法律与制度', people: '普通人的代价', technology: '技术与产业', doubt: '拆解说法'})[k] || k;
const SURE = {low: '把握较小', medium: '把握中等', high: '把握较大'};
const when = t => String(t || '').slice(5, 16).replace('T', ' ');
const host = window.chrome && window.chrome.webview;

function request(q) {
  return new Promise((resolve, reject) => {
    const req = ++seq;
    pending.set(req, {resolve, reject});
    if (host) host.postMessage({...q, req}); else reject(new Error('no host'));
  });
}
if (host) host.addEventListener('message', e => {
  const r = e.data;
  if (r.reload) return load();
  const p = pending.get(r.req) || (r.error && [...pending.values()].pop());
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
  busy.add(q.cmd);
  const old = button && button.textContent;
  if (button) { button.disabled = true; button.textContent = '请稍等…'; }
  try { const r = await request(q); if (r.message) toast(r.message); await load(); return r; }
  catch (e) { return null; }
  finally { busy.delete(q.cmd); if (button && button.isConnected) { button.disabled = false; button.textContent = old; } }
}
async function load(quiet) {
  try {
    const at = page, was = dayId, d = await request({cmd: 'state'});
    if (page === 'today' || page === 'roles' || !dayId) dayId = d.today;
    const known = d.days.some(x => x.day === dayId);
    const x = (isDay() || page === 'roles') && known ? await request({cmd: 'day', day: dayId}) : null;
    const s = ['settings', 'roles', 'schedule'].includes(page) && (!quiet || !S) ? await request({cmd: 'setup'}) : S;
    if (at !== page || page === 'day' && was !== dayId) return;
    D = d; X = x; S = s;
  } catch (e) {
    const wait = $('#content > p.muted:only-child');   // say it on the page too: it stays when the note in the corner is gone
    if (wait) wait.textContent = `没有读到：${e.message}。几秒后自动再试。`;
    return;
  }
  const now = JSON.stringify([D, X, ['settings', 'roles', 'schedule'].includes(page) ? S : 0], (k, v) => k === 'req' || k === 'updated' || k === 'heartbeat' ? undefined : v);
  if (quiet && now === last) return;
  if (quiet && ($$('video,audio').some(m => !m.paused && !m.ended) || /TEXTAREA|INPUT|SELECT/.test(document.activeElement.tagName) || $$('input[name=keep]').some(x => !x.checked))) return;   // do not disturb watching or typing
  last = now; render();
  document.body.dataset.ready = 'yes';
}
const tried = d => /-t\d+$/.test(d);
const named = d => tried(d) ? `${d.slice(0, 10)} 手动测试 ${d.split('-t')[1]}` : d.slice(0, 10) + (d.endsWith('-pm') ? ' 晚间版' : ((D && D.days.find(x => x.day === d)) || {}).edition === 'am' ? ' 早间版' : '');
function go(p, id) {
  if (p === 'home' || p === 'day' && D && (id || dayId) === D.today) p = 'today';
  page = p;
  if (id) dayId = id;
  if (p === 'today' && D) dayId = D.today;
  $('#content').scrollTop = 0;
  if (D && (p === 'past' || !isDay() && S)) render(); else $('#content').innerHTML = '<p class="muted">正在读取…</p>';
  return load();
}

function render() {
  const now = D.days.find(x => x.day === D.today), left = D.days.filter(x => x.day !== D.today && ['WAITING', 'REVIEW'].includes(x.status)).length;
  const mark = {today: now && ['WAITING', 'REVIEW'].includes(now.status) ? '等你' : now && now.status === 'RUNNING' ? `${now.done}/${now.total}` : '', past: left || ''};
  $('#side').innerHTML = `<div class="brand">AI News<span>每日世界大事</span></div>` + MENU.map(([g, ks]) => `<div class="group">${g}</div>` + ks.map(k => `<button class="${page === k || page === 'day' && k === 'past' ? 'on' : ''}" data-go="${k}">${PAGES[k]}${mark[k] ? `<span class="${k === 'today' && now.status === 'RUNNING' ? 'prog' : 'count'}">${mark[k]}</span>` : ''}</button>`).join('')).join('') + `<div class="foot">${D.auto ? `每天 ${esc(D.auto)} 开始制作<br>${D.options.schedule.mode === 'auto' ? `${[D.options.schedule, D.options.schedule.second].filter(Boolean).map(r => esc(r.publish)).join('、')} 自动发布` : '发布前等你批准'}` : '没有开启每天定时'}</div>`;
  const c = $('#content'), y = c.scrollTop;
  $('#bar').innerHTML = `<div class="title">${page === 'day' ? `<a data-go="past">往期</a> › ${esc(named(dayId))}` : page === 'today' ? `今天 · ${esc(named(D.today))}` : PAGES[page]}</div>`;
  c.innerHTML = {today: day, day, past, schedule, roles, settings}[page]();
  c.scrollTop = y;
  c.classList.remove('x');
}

function fresh() {   // today, before anything was started
  return `<div class="hero"><h1>${esc(named(D.today))}</h1><p>这一期还没有开始。${D.auto ? `每天 ${esc(D.auto)} 自动开始。` : ''}${D.options.review_topics ? '选好大事后会先请你审核。' : '选题不审核，直接制作。'}</p>
    <div class="row" style="margin-top:14px"><button class="primary" data-act="start" data-day="${esc(D.today)}">开始制作这一期新闻</button></div></div>${media()}`;
}
function media() {
  return `<h2>社交媒体</h2><div class="card">${D.options.omnideck && D.linked.found ? `<p>使用 OmniDeck 里的登录：${D.linked.have.map(esc).join('、')}</p>${D.linked.miss.length ? `<p class="small muted">OmniDeck 里没有登录：${D.linked.miss.map(esc).join('、')}。在 OmniDeck 里添加并登录后会自动包括${D.linked.miss.includes('Reddit') ? '；Reddit 目前读公开内容' : ''}。</p>` : ''}` : '<p>没有使用 OmniDeck 的登录，只读取公开内容。</p>'}</div>`;
}
function past() {
  const rows = D.days.filter(x => x.day !== D.today);
  return `<div class="row" style="margin-bottom:12px"><button data-act="tryOut">开始一次手动测试</button><span class="small muted">从检索到视频走完全部步骤，做好后只供你查看，不会发布。</span></div><div class="card list" style="padding:0">${rows.map(x => `<div class="item" data-go="day" data-day="${esc(x.day)}"><b>${esc(named(x.day))}</b><div>${esc(x.title || x.events.slice(0, 3).join('；') || x.now || '')}${x.held && x.status === 'WAITING' ? `<div class="small" style="color:var(--warn)">没有自动发布：${esc(x.held)}</div>` : ''}${x.error && x.status !== 'PUBLISHED' ? `<div class="small" style="color:var(--bad)">${esc(x.error)}</div>` : ''}</div><span class="st ${x.status}">${STATUS[x.status]}</span></div>`).join('') || '<p class="empty">还没有往期</p>'}</div>`;
}

const both = (rows, k = 'zh') => `<ul>${rows.map(x => `<li>${esc(x[k])}${x.status && x.status !== 'confirmed' ? ` <span class="tag">${x.status === 'single' ? '单一来源' : '有争议'}</span>` : ''}${(x.sources || []).map((u, n) => ` <a data-url="${esc(u)}">[${n + 1}]</a>`).join('')}</li>`).join('')}</ul>`;
function event(e, n) {
  const m = X.metrics[e.id], a = X.analysis[e.id], top = m && Math.max(...m.trend.hours, 1);
  return `<details class="ev" data-ev="${e.id}" ${openEv.has(e.id) ? 'open' : ''}><summary><i>${n + 1}</i><b>${esc(e.title.zh)}</b><span class="muted small">${m ? `${m.outlets} 家媒体 · ${Object.keys(m.countries).length} 国 · ${TREND[m.trend.state]}` : ''}</span></summary><div class="in">
    <p>${esc(e.summary.zh)}</p><p class="muted">${esc(e.why.zh)}</p>
    ${m ? `<div class="row"><div class="bars" title="过去 24 小时每小时报道量">${m.trend.hours.map(v => `<u style="height:${v / top * 100}%"></u>`).join('')}</div><span class="small muted">${Object.entries(m.continents).map(([k, v]) => `${CONT[k]} ${v}`).join('，')}；影响力 ${m.influence}${Object.keys(m.social).length ? '；社交媒体 ' + Object.entries(m.social).map(([k, v]) => `${esc(k)} ${v}`).join('，') : ''}</span></div>` : ''}
    ${X.drawn.includes(e.id) ? `<h4>来龙去脉图（视频里的画面）</h4><img src="../days/${X.day}/networks/${e.id}-zh.png" alt="" style="width:100%;border-radius:8px">` : ''}
    ${a && a.view ? `<div class="view"><h4>评论：我们的观点 <span class="tag">${esc(LENS(a.view.lens))}</span> <span class="tag">${SURE[a.view.confidence]}</span></h4><p><b>${esc(a.view.claim.zh)}</b></p>${both(a.view.evidence)}${why(a.view)}<p class="small"><b>最有力的反对意见：</b>${esc(a.view.counter.zh)}</p><p class="small"><b>回应：</b>${esc(a.view.answer.zh)}</p><p class="small"><b>据此判断：</b>${esc(a.view.outlook.zh)}</p></div>` : ''}${a ? `<h4>事实</h4>${both(a.facts)}${(a.disputes || []).length ? '<h4>有争议的地方</h4>' + both(a.disputes) : ''}<h4>前因</h4>${both([...a.causes.direct, ...a.causes.deep])}<h4>后果</h4>${both(a.effects)}<h4>${a.forecasts.some(f => f.probability) ? '预测' : '走势判断'}</h4>${a.forecasts.map(f => `<div class="fc"><b>${f.probability ? esc(f.probability) + '%' : LEAN[f.leaning] || ''}</b><div>${esc(f.zh)} <span class="tag">截至 ${esc(f.until)}</span><div class="small muted">依据：${esc(f.basis.zh)}</div><div class="small muted">观察：${esc(f.signals.zh)}</div></div></div>`).join('')}` : ''}</div></details>`;
}
function board() {
  const rows = X.events.filter(e => X.lines && X.lines[e.id]), cols = LINES.filter(k => X.order.includes(k));
  if (!rows.length || !X.order.includes('topics') || X.steps.proof.status === 'done' && X.steps.frame.status === 'done') return '';
  return `<div class="board" style="grid-template-columns:minmax(140px,1.6fr) repeat(${cols.length},minmax(0,1fr))"><span></span>${cols.map(k => `<b>${esc(X.titles[k])}</b>`).join('')}${rows.map(e => `<span class="name" title="${esc(e.title.zh)}">${esc(e.title.zh)}</span>${cols.map(k => { const c = (X.lines[e.id] || {})[k] || {status: 'pending'}; return `<i class="${c.status}" title="${esc(c.text || '')}">${CELL[c.status]}</i>`; }).join('')}`).join('')}</div>`;
}
const why = (v, l = 'zh') => `${(v.precedents || []).length ? `<h4>过往的新闻和事实</h4><ul>${v.precedents.map(x => `<li><b>${esc(x.when)}</b>　${esc(x[l])}<div class="small muted">相同：${esc(x.alike[l])}</div><div class="small muted">这次不同：${esc(x.differs[l])}${(x.sources || []).map((u, n) => ` <a data-url="${esc(u)}">[${n + 1}]</a>`).join('')}</div></li>`).join('')}</ul>` : ''}${(v.reasoning || []).length ? `<h4>由证据推出走向</h4><ol>${v.reasoning.map(x => `<li>${esc(x[l])}</li>`).join('')}</ol>` : ''}`;
const PART = {open: '开头', news: '新闻', sources: '媒体怎样报道', causes: '前因后果', view: '评论', outlook: '走向判断', forecast: '走势预测', links: '大事之间的联系', close: '结尾'};
let textLang = 'zh', textEv = '';
function manuscript() {
  const t = X.texts || {}, ready = X.events.filter(e => t[e.id] || X.analysis[e.id]);
  if (!ready.length) return '';
  const list = [...ready.map(e => [e.id, e.title.zh]), ...(t.all ? [['all', '开头、联系和结尾']] : [])];
  if (!list.some(x => x[0] === textEv)) textEv = list[0][0];
  const x = t[textEv], a = X.analysis[textEv], l = textLang, para = s => `<div class="para ${['view', 'outlook'].includes(s.part) ? 'view' : ''}"><h4>${PART[s.part] || ''}　<span class="muted">${esc(s.head ? s.head[l] : '')}</span></h4><p>${esc(s[l].join(l === 'zh' ? '' : ' '))}</p></div>`;
  const sources = a ? [...new Set([...a.facts, ...a.causes.direct, ...a.causes.deep, ...(a.view ? [...a.view.evidence, ...(a.view.precedents || [])] : [])].flatMap(f => f.sources || []))] : [];
  return `<h2 id="texts">稿件</h2><div class="card"><div class="row spread"><select id="textEv" style="width:auto;max-width:70%">${list.map(([k, n], i) => `<option value="${k}" ${k === textEv ? 'selected' : ''}>${k === 'all' ? '' : i + 1 + '. '}${esc(n)}</option>`).join('')}</select><div class="chips">${[['zh', '中文稿'], ['en', '英文稿']].map(([k, n]) => `<button class="chip ${l === k ? 'on' : ''}" data-act="textLang" data-lang="${k}">${n}</button>`).join('')}</div></div>
    ${x ? `<h3 style="margin-top:14px">完整版：新闻稿和评论</h3>${x.full.map(para).join('')}${x.short.length ? `<h3 style="margin-top:14px">Shorts：只讲新闻</h3>${x.short.map(para).join('')}` : ''}` : '<p class="muted">这件大事的视频稿还在写，先看评论全文。</p>'}
    ${a && a.view ? `<details ${x ? '' : 'open'}><summary>评论全文和证据</summary><p><b>${esc(a.view.claim[l])}</b></p>${both(a.view.evidence, l)}${why(a.view, l)}${[['counter', '反对意见'], ['answer', '回应'], ['outlook', '据此判断']].map(([k, n]) => `<p class="small"><b>${n}：</b>${esc(a.view[k][l])}</p>`).join('')}</details>` : ''}
    ${sources.length ? `<details><summary>全部来源（${sources.length}）</summary>${sources.map(u => `<p class="small"><a data-url="${esc(u)}">${esc(u)}</a></p>`).join('')}</details>` : ''}</div>`;
}
function review() {
  if (X.status !== 'REVIEW') return '';
  return `<h2>审核选题</h2><div class="card gate"><p>去掉不想做的，留下的马上开始制作。素材已经在后台寻找。</p>
    ${X.events.map((e, n) => `<label class="topic"><input type="checkbox" name="keep" value="${e.id}" checked><div><b>${n + 1}. ${esc(e.title.zh)}</b> <span class="tag">${esc(e.place.zh)}</span><div>${esc(e.summary.zh)}</div><div class="small muted">${esc(e.why.zh)}</div></div></label>`).join('')}
    ${X.left_out.length ? `<details><summary class="small">没有选的主要候选</summary>${X.left_out.map(x => `<p class="small">${esc(x.candidate)}　${esc(x.why)}</p>`).join('')}</details>` : ''}
    <div class="row" style="margin-top:10px"><button class="primary" data-act="topics">确认，开始制作</button></div>
    <label>想换选题就写明要求</label><textarea id="againNote" style="min-height:60px" placeholder="例如：加入某某国家的选举；不要体育"></textarea><button data-act="again" style="margin-top:8px">按要求重新选</button></div>`;
}
function who(k) {
  const p = (X.people || {})[k];
  if (!p) return '';
  if (!p.id) return `<em>${esc(p.name)}</em>`;
  return `<em class="role" data-role-go="${p.id}" title="${esc(`${EXEC[p.platform]} · ${p.model || '最强模型'}，点一下看角色设置`)}">${p.id} ${esc(p.name)}</em>`;
}
function step(k) {
  const s = X.steps[k];
  return `<div class="sp ${s.status}" data-step="${k}" title="${esc(s.summary || '')}"><b>${esc(X.titles[k])}</b>${who(k)}<span>${esc(s.status === 'running' ? s.doing || '进行中' : s.summary || {pending: '未开始', failed: '没有完成', done: '完成'}[s.status])}</span></div>`;
}
function release() {
  const p = X.publish, st = p ? Object.values(p.state) : [], ok = st.filter(x => x === 'ONLINE').length, auto = p ? p.by === 'auto' : X.auto && D.options.schedule.mode === 'auto' && D.options.schedule.on;
  return `<div class="sp ${p ? st.includes('FAILED') ? 'failed' : ok === st.length ? 'done' : 'running' : 'pending'}"><b>发布</b>${X.order.includes('posts') ? who('posts') : `<em>${auto ? '程序 · 自动' : '你批准'}</em>`}<span>${p ? `${ok}/${st.length} 个渠道已上线` : X.status === 'WAITING' ? '等你决定' : X.held ? '等你决定' : auto ? '到时间自动上传' : '等你批准后上传'}</span></div>`;
}
const mins = t => { const n = t ? Math.max(0, Math.round((Date.now() - new Date(t)) / 60000)) : -1; return n < 0 ? '' : n < 1 ? '刚开始' : `${n} 分钟`; };
function working() {
  if (!['RUNNING', 'PAUSED'].includes(X.status) || !X.people) return '';
  const names = Object.fromEntries(X.events.map(e => [e.id, e.title.zh])), rows = [];
  for (const k of X.order) {
    const cells = LINES.concat('frame').includes(k) ? Object.entries(X.lines || {}).filter(([, r]) => (r[k] || {}).status === 'running').map(([id, r]) => [names[id] || '全片', mins(r[k].since)]) : X.steps[k].status === 'running' ? [[X.steps[k].doing || '进行中', mins(X.steps[k].started)]] : [];
    if (cells.length) rows.push(`<div class="wk">${who(k)}<b>${esc(X.titles[k])}${cells.length > 1 ? ` · ${cells.length} 件同时` : ''}</b><div>${cells.map(([n, t]) => `<span>${esc(n)}${t ? `<i>${t}</i>` : ''}</span>`).join('')}</div></div>`);
  }
  return rows.length ? `<div class="works"><h3>正在工作的角色</h3>${rows.join('')}</div>` : '';
}
function day() {
  if (!X || X.day !== dayId) return page === 'today' && !D.days.some(x => x.day === D.today) ? fresh() : `<div class="card"><p>${esc(named(dayId))} 还没有记录。</p></div>`;
  const live = ['RUNNING', 'PAUSED', 'QUEUED', 'REVIEW'].includes(X.status), done = X.status === 'WAITING', src = n => `../days/${X.day}/video/${n}`;
  const steps = PHASES.map(([t, ks], n) => { const mine = ks.filter(k => X.order.includes(k)); return mine.length ? `<div class="phase">${n + 1}　${t}${n === 1 && X.lines && Object.keys(X.lines).length ? '<span>各件大事同时进行</span>' : ''}</div><div class="steps">${mine.map(step).join('')}${n === 3 ? release() : ''}</div>` : ''; }).join('');
  const v = X.videos && !X.films_gone && Object.entries(FILMS).map(([k, t]) => { const x = X.videos[k], [kind, lang] = k.split('-'); return [kind, `<div><h3>${t} <span class="muted small">${Math.floor(x.seconds / 60)}:${String(Math.floor(x.seconds % 60)).padStart(2, '0')}</span></h3><video controls preload="metadata" src="${src(k)}.mp4#t=1"></video><p class="small">${esc(X.posts[kind][lang].title)}</p></div>`]; });
  const p = X.publish;
  return `<div class="card"><div class="row spread"><div class="row"><span class="st ${X.status}">${STATUS[X.status]}</span><span class="muted small">AI 工作 ${X.usage.calls} 次，${Math.round(X.usage.seconds / 60)} 分钟</span></div><div class="row">
      ${live ? '<button data-act="pause">暂停</button>' : ''}${['STOPPED', 'BLOCKED'].includes(X.status) ? '<button class="primary" data-act="start">继续</button>' : ''}<button data-act="folder">打开文件夹</button></div></div>
      ${X.error && !p ? `<p style="color:var(--bad)">${esc(X.error)}</p>` : ''}${X.resume_at ? `<p class="small">${esc(X.resume_at.slice(5, 16).replace('T', ' '))} 自动继续</p>` : ''}${working()}${steps}${board()}</div>${review()}
    ${X.films_gone ? '<h2>视频</h2><div class="card"><p>已经发布，电脑里的视频和下载的素材已自动删除。请用上面「发布」中的链接观看。</p></div>' : ''}${v ? `<h2>视频</h2><div class="card"><div class="films">${v.filter(x => x[0] === 'full').map(x => x[1]).join('')}</div><div class="shorts" style="margin-top:16px">${v.filter(x => x[0] === 'short').map(x => x[1]).join('')}</div>
      <p class="small muted">配音：${X.voice && X.voice.zh ? `中文 ${esc(X.voice.zh)}，英文 ${esc(X.voice.en)}` : '旧版声音'}</p>${X.unsure.length ? `<details><summary class="small">有 ${X.unsure.length} 句配音，机器听到的和原文不同，请留意（多半是人名、地名）</summary>${X.unsure.map(u => `<div class="issue">原文：${esc(u.text)}<br>听到：${esc(u.heard)}</div>`).join('')}</details>` : ''}</div>` : ''}
    ${X.open_issues.length && done ? `<h2>核查员留下的意见</h2><div class="card">${X.open_issues.map(i => `<div class="issue ${esc(i.severity)}">${esc(i.detail)}</div>`).join('')}</div>` : ''}
    ${done && tried(X.day) ? '<h2>手动测试</h2><div class="card"><p>这是测试，不会发布。需要修改的地方可以在下面写明。</p></div>' : done ? `<h2>你的决定</h2><div class="card gate"><h3>批准并发布</h3>${X.held ? `<p style="color:var(--warn)">没有自动发布：${esc(X.held)}</p>` : ''}<p class="small">公开之后不能在这里撤回。</p><div class="picks2">${Object.entries(X.channel_names).map(([k, t]) => `<label title="${esc(X.cannot[k] || '')}"><input type="checkbox" name="ch" value="${k}" ${X.cannot[k] ? 'disabled' : D.options.channels.includes(k) ? 'checked' : ''}>${esc(t)}${X.cannot[k] ? ` <span class="muted small">${esc(X.cannot[k])}</span>` : ''}</label>`).join('')}</div>
      <div class="row" style="margin-top:8px">${X.publish_at && new Date(X.publish_at) > new Date() ? `<button class="primary" data-act="approve" data-timed="1">批准，${when(X.publish_at)} 发布</button><button data-act="approve">批准，立即发布</button>` : '<button class="primary" data-act="approve">批准，立即发布</button>'}</div></div>` : ''}
    ${p ? `<h2>发布</h2><div class="card">${p.at && new Date(p.at) > new Date() && X.status === 'APPROVED' ? `<div class="row spread"><p>${p.by === 'auto' ? '全部检查通过，' : ''}${when(p.at)} 自动公开。</p><button data-act="recall">撤回</button></div>` : ''}${Object.entries(p.state).map(([k, s]) => `<div class="need"><div><b>${esc(X.channel_names[k])}</b>${p.errors[k] ? `<div class="small" style="color:var(--bad)">${esc(p.errors[k])}</div>` : ''}${k === 'youtube' ? Object.entries(p.films).filter(([, f]) => f.url).map(([n, f]) => `<div><a data-url="${esc(f.url)}">${FILMS[n]}</a></div>`).join('') : k === 'website' && p.website ? `<div><a data-url="${esc(p.website.url_zh)}">中文页面</a>　<a data-url="${esc(p.website.url)}">英文页面</a></div>` : ''}</div><span class="st ${s === 'FAILED' ? 'failed' : s === 'ONLINE' ? 'done' : 'running'}">${PUB[s]}</span></div>`).join('')}
      <div class="row" style="margin-top:8px">${Object.values(p.state).includes('FAILED') ? '<button class="primary" data-act="retry">重试没有成功的渠道</button>' : ''}${Object.values(p.state).includes('SUBMITTED') ? '<button data-act="look">查看各平台结果</button>' : ''}${p.doing ? `<span class="muted">${esc(p.doing)}</span>` : ''}</div></div>` : ''}
    ${manuscript()}
    ${X.events.length ? `<h2>大事</h2><div class="card">${X.events.map(event).join('')}</div>` : ''}
    ${!p && !live ? `<h2>要求修改</h2><div class="card"><div class="grid g2"><div><label>从哪一步重做</label><select id="redoStep">${[['select', '重新选大事'], ['analyse', '重写分析'], ['network', '重画来龙去脉图'], ['material', '重新找素材'], ['pick', '重新挑选画面'], ['script', '重写脚本'], ['chinese', '重新校正中文语言'], ['english', '重新校正英文语言（澳洲英语）'], ['frame', '重写开头、联系和结尾'], ['voice', '重新配音（换声音后用）'], ['film', '重新剪辑'], ['posts', '重写标题和简介']].map(([k, t]) => `<option value="${k}" ${k === 'script' ? 'selected' : ''}>${t}</option>`).join('')}</select></div><div><label>只针对一件大事（选题、开头结尾、配音、剪辑和标题除外）</label><select id="redoEvent"><option value="">全部</option>${X.events.map(e => `<option value="${e.id}">${esc(e.title.zh)}</option>`).join('')}</select></div></div><label>你的要求</label><textarea id="redoNote" placeholder="例如：第 3 件换成实景画面；开头更直接"></textarea><button data-act="redo" style="margin-top:8px">按要求重做</button></div>` : ''}
    ${!p ? `<h2>导入你自己的新闻影像</h2><div class="card"><p class="small">只导入你有权使用的视频和照片。来源会显示在画面上。</p><div class="grid g2"><div><label>来源或作者（必填）</label><input id="fCredit" placeholder="例如：某某电视台，已获授权"></div><div><label>用于哪件大事</label><select id="fEvent"><option value="">由编导决定</option>${X.events.map(e => `<option value="${e.id}">${esc(e.title.zh)}</option>`).join('')}</select></div><div><label>画面内容</label><input id="fAbout" placeholder="时间、地点、画面里有什么"></div><div><label>原始链接（可不填）</label><input id="fPage"></div></div><div class="row" style="margin-top:8px"><button data-act="footage">选择文件并导入</button>${(X.imports || []).length && X.steps.material.status === 'done' && !live ? '<button data-act="remake">用新素材重做</button>' : ''}</div>
      ${(X.imports || []).map(f => `<div class="need"><div>${esc(f.file)}<div class="small muted">${esc(f.credit)}　${esc(f.about)}</div></div><button data-act="drop" data-file="${esc(f.file)}">移除</button></div>`).join('')}</div>` : ''}
    ${X.assets ? `<h2>素材（${X.assets.filter(a => a.used).length} 个用在视频里）</h2><div class="card thumbs">${X.assets.filter(a => a.used).map(a => `<div><img src="../days/${X.day}/thumbs/${a.id}.jpg" alt="">${esc(a.name.slice(0, 70))}<div class="muted">${esc(a.author)} · ${esc(a.license)}${a.fresh ? '' : ' · 资料画面'}${a.page ? ` · <a data-url="${esc(a.page)}">来源</a>` : ''}</div></div>`).join('')}</div>` : ''}
    ${X.collect ? `${X.stories ? `<h2>聚类和趋势</h2><div class="card"><details><summary>${X.stories.stories.length} 件事，按影响范围排序</summary>${X.stories.stories.map(s => `<p class="small"><span class="tag">${TREND[s.trend] || ''}</span> <b>${esc(s.name.zh)}</b>　<span class="muted">${esc(s.why)}</span></p>`).join('')}</details></div>` : ''}<h2>检索范围</h2><div class="card"><p>有当天新闻的媒体：${Object.entries(X.collect.continents || {}).map(([k, n]) => `${CONT[k]} ${n} 家`).join('，')}</p>${(X.collect.low || []).length ? `<p style="color:var(--bad)">不到 10 家：${X.collect.low.map(k => CONT[k]).join('、')}</p>` : ''}<p class="small muted">${Object.entries((X.collect.social || []).filter(s => !/^(大V|政要)：/.test(s.what || '')).reduce((o, s) => ({...o, [s.platform]: (o[s.platform] || 0) + (s.ok ? s.items : 0)}), {})).map(([k, n]) => `${esc(k)} ${n || '没有读到'}`).join('，')}</p>${X.collect.official ? `<p>各国官方发布：${X.collect.official.countries} 个国家，${X.collect.official.answered} / ${X.collect.official.asked} 个来源，${X.collect.official.items} 条</p><p class="small">新闻大V和政治人物：读到 ${X.collect.voices.read.length} 人，${X.collect.voices.posts} 条公开内容</p>` : ''}${(X.collect.again || []).length ? `<p class="small">检索员补充：${X.collect.again.map(q => `${esc(q.q)}（${q.items} 条）`).join('，')}</p>` : ''}</div>` : ''}
    <h2>记录</h2><div class="card log">${X.history.slice().reverse().map(h => `<div>${esc(h.time.slice(5, 16).replace('T', ' '))}　${esc(h.text)}</div>`).join('')}</div>`;
}

function schedule() {
  if (!S) return '';
  const p = S.options.schedule, on = !!S.auto, b = p.second || {start: '18:00', publish: '21:00'}, two = !('second' in p) || !!p.second;
  return `<div class="card"><div class="row spread"><h3>${on ? `已开启：每天 ${esc(S.auto)} 开始` : '没有开启'}</h3>${on ? '<button data-act="planOff">关闭每天定时</button>' : ''}</div>
      <p class="small muted">到时间自动检索新闻并制作视频。每一期都重新检索，只讲新发生的事和有新变化的事。电脑要登录着；睡眠时会被唤醒，关机错过的会在开机后补做。</p>
      <h3>早间版</h3><div class="grid g2"><div><label>开始制作</label><input id="pStart" type="time" value="${esc(p.start)}"></div><div><label>发布</label><input id="pPublish" type="time" value="${esc(p.publish)}"></div></div>
      <label class="inline" style="margin-top:12px"><input type="checkbox" id="pTwo" ${two ? 'checked' : ''}><b>每天再做一期晚间版</b></label>
      <div class="grid g2"><div><label>开始制作</label><input id="pStart2" type="time" value="${esc(b.start)}"></div><div><label>发布</label><input id="pPublish2" type="time" value="${esc(b.publish)}"></div></div>
      ${on && two && !p.second ? '<p style="color:var(--warn)">晚间版还没有开启。点下面的「保存」后生效。</p>' : ''}
      <label>发布方式</label>
      <label class="topic"><input type="radio" name="mode" value="manual" ${p.mode !== 'auto' ? 'checked' : ''}><div><b>手动</b><div class="small muted">做好后等你看视频。批准时可以选“到发布时间公开”或“立即发布”。</div></div></label>
      <label class="topic"><input type="radio" name="mode" value="auto" ${p.mode === 'auto' ? 'checked' : ''}><div><b>自动</b><div class="small muted">全部检查通过就按时公开，不等你看。核查员留下重要意见、配音可能读错、YouTube 没有绑定或做好得太晚时，不发布，等你决定。渠道用你上次选的：${S.options.channels.map(k => ({youtube: 'YouTube', website: 'OzAtlas 网站', tiktok: 'TikTok', instagram: 'Instagram', facebook: 'Facebook', x: 'X'})[k]).join('、')}。</div></div></label>
      <button class="primary" data-act="planOn" style="margin-top:10px">${on ? '保存' : '开启每天定时'}</button></div>
    <h2>选题审核</h2><div class="card"><label class="inline"><input type="checkbox" data-save="review_topics" ${S.options.review_topics ? 'checked' : ''}>选好大事后，先给我审核再制作</label><p class="small muted">${S.options.review_topics ? '开启时，每天会停在这一步，等你确认才继续。想让自动发布全程无人值守，请关闭。' : '不审核，选好后直接制作。'}</p></div>`;
}
function today(r) {   // what a role has done today: [state, words]
  const x = X && X.day === D.today ? X : null, steps = (r.steps || []).map(s => s[0]);
  if (!x || !x.steps) return ['', '还没有开始'];
  const back = (...ks) => Object.entries(x.rounds || {}).filter(([k]) => ks.some(p => k.startsWith(p))).reduce((n, [, v]) => n + v, 0);
  const parts = [], on = steps.some(k => x.steps[k] && (x.steps[k].status === 'running' && !LINES.concat('frame').includes(k) || Object.values(x.lines || {}).some(l => (l[k] || {}).status === 'running')));
  for (const k of steps) {
    const s = x.steps[k]; if (!s) continue;
    const n = Object.entries(x.lines || {}).filter(([id, l]) => id !== 'all' && (l[k] || {}).status === 'done').length;
    parts.push((steps.length > 1 ? x.titles[k] + ' ' : '') + (LINES.includes(k) ? `完成 ${n}/${x.events.length || '?'} 件` : {pending: '等待', running: '进行中', done: '完成', failed: '没有完成'}[s.status]));
  }
  const times = {N2: back('verify:'), N3: back('verify:', 'proof:'), N5: back('proof:e'), N6: back('proof:all'), N7: back('screen:')}[r.id] || 0;
  if (times) parts.push(['N3', 'N7'].includes(r.id) ? `退回 ${times} 次` : `被退回 ${times} 次`);
  return [on && x.status === 'RUNNING' ? '正在工作' : steps.every(k => (x.steps[k] || {}).status === 'done') ? '已完成' : '等待', parts.join('，')];
}
function roles() {
  if (!S) return '';
  const opt = (v, t, now) => `<option value="${esc(v)}" ${v === now ? 'selected' : ''}>${esc(t)}</option>`, changed = S.roles.filter(r => r.pick || r.cross).length;
  return `<div class="row spread"><p class="small muted">默认全部用 Claude Code 最强模型，不交叉验证。读取、计算、合成和上传由程序执行，判断由角色负责。每件大事各走一条线，同时制作；“最强”会自动换成最新模型。</p>${changed ? `<button data-act="rolesDefault">全部恢复默认（已改 ${changed} 个）</button>` : ''}</div>
    <div class="card" style="margin-top:10px"><label style="margin-top:0">评论视角</label><select data-save="lens"><option value="auto">自动：每件大事选最能解释它的视角</option>${Object.entries(S.lenses).map(([k, t]) => opt(k, t, S.options.lens)).join('')}</select></div>
    <div class="grid g3" style="margin-top:12px;align-items:start">${S.roles.map(r => { const own = (r.pick || r.executor).split(':')[0], other = EXEC[own === 'claude' ? 'codex' : 'claude'];
    const [state, text] = today(r);
    return `<div class="card role-card" id="role-${r.id}"><div class="row spread"><h3>${r.id} ${esc(r.name)}</h3>${state ? `<span class="st ${state === '正在工作' ? 'RUNNING' : state === '已完成' ? 'PUBLISHED' : ''}">${state}</span>` : ''}</div><p class="small muted">${esc(r.mission)}</p>
      <p class="small">负责步骤：${(r.steps || []).map(([k, t]) => `<a data-go="today" data-to="${k}">${esc(t)}</a>`).join('、')}</p><p class="small">今天：${text}</p>
      <label>平台和模型</label><select data-role="${r.id}" data-pick="pick">${opt('', `默认：${EXEC[r.executor]} 最强模型`, r.pick)}${S.models.map(m => opt(m.value, `${EXEC[m.platform]} · ${m.label}`, r.pick)).join('')}</select>
      <label>交叉验证</label><select data-role="${r.id}" data-pick="cross">${opt('', '默认：' + CROSSES[r.usual](other), r.cross)}${Object.entries(CROSSES).map(([k, f]) => opt(k, f(other), r.cross)).join('')}</select>
      <details><summary>职责、禁止事项与我的长期要求${r.note ? '（已填写）' : ''}</summary>${r.duties.map(x => `<p class="small">· ${esc(x)}</p>`).join('')}<p class="small"><b>禁止</b></p>${r.forbidden.map(x => `<p class="small">· ${esc(x)}</p>`).join('')}
      <label>长期要求（写入该角色每次的任务说明）</label><textarea data-note="${r.id}" maxlength="1500">${esc(r.note)}</textarea><button data-act="note" data-role="${r.id}" style="margin-top:8px">保存长期要求</button></details></div>`; }).join('')}</div>`;
}
function settings() {
  if (!S) return '';
  const o = S.options, side = {zh: '中文', en: '英文'}, prof = conns && conns.social.profiles || [];
  return `<h2 style="margin-top:0">配音</h2><div class="card"><p>中文：<b>${esc(S.voice.zh)}</b></p><p>英文：<b>${esc(S.voice.en)}</b></p><p class="small muted">两个声音每天不变，由电脑合成，不是任何真人的录音。</p>
      ${S.voice_error ? `<p style="color:var(--bad)">${esc(S.voice_error)}</p>` : ''}
      ${['zh', 'en'].map(l => `<div class="row" style="margin-top:8px"><button data-act="sample" data-lang="${l}">生成${side[l]}试听</button>${S.tests[l] ? `<audio controls preload="none" src="../days/voice-test-${l}.wav?${Date.now()}"></audio>` : ''}</div>`).join('')}</div>
    <h2>发布账号</h2><div class="card"><p>${[['youtube', 'YouTube'], ['social', 'Socialync'], ['github', '网站'], ['research', '代码库']].map(([k, t]) => `${t}：${S.bound[k] ? '已绑定' : '<span style="color:var(--bad)">未绑定</span>'}`).join('　')}</p><p class="small muted">和 AI Course 共用同一套账号。绑定和更换请在 AI Course 的「设置」中操作。</p>
      <div class="row" style="margin-top:8px"><button data-act="accounts">读取账号</button>${conns ? `<span class="small">${conns.youtube.ok ? 'YouTube 频道：' + esc(conns.youtube.channel) : esc(conns.youtube.error || '')}　${conns.social.ok ? `Socialync 今天还能发 ${esc(conns.social.remaining ?? '')} 条` : esc(conns.social.error || '')}</span>` : ''}</div>
      <div class="grid g2"><div><label>Socialync 资料组（TikTok、Instagram、Facebook、X）</label><select id="profile">${prof.length ? `<option value="">不使用</option>` + prof.map(p => `<option value="${esc(p.id)}" ${p.id === o.profile ? 'selected' : ''}>${esc(p.name || p.id)}（${Object.keys(p.accounts).join('、') || '没有连接平台'}）</option>`).join('') : `<option>${o.profile ? '已选择：' + esc(Object.keys(o.accounts).join('、')) : '先点「读取账号」'}</option>`}</select></div>
      <div><label>TikTok 谁可以看</label><select data-save="tiktok_privacy">${[['PUBLIC_TO_EVERYONE', '所有人'], ['MUTUAL_FOLLOW_FRIENDS', '互相关注的朋友'], ['FOLLOWER_OF_CREATOR', '关注者'], ['SELF_ONLY', '只有自己']].map(([k, t]) => `<option value="${k}" ${o.tiktok_privacy === k ? 'selected' : ''}>${t}</option>`).join('')}</select></div></div></div>
    <h2>社交媒体</h2><div class="card"><label class="inline"><input type="checkbox" data-save="omnideck" ${o.omnideck ? 'checked' : ''}>每天自动使用 OmniDeck 里的登录读取社交媒体</label><p class="small muted">只打开热点页和当天大事的搜索页，不发帖、不点赞、不关注，也不读取或复制密码和 cookie。OmniDeck 开着或关着都可以。平台可能限制自动读取，每个平台每天只读约 4 页。</p><div class="row"><button data-act="readNow" data-day="${esc(D.today)}">现在读取一次</button><button data-act="reader">改用单独的窗口登录其他平台</button></div></div>
    <h2>代码同步</h2><div class="card"><p>每天制作结束后，程序、配置和说明同步到 GitHub 的 ${esc(S.publishing.repo)}/${esc(S.publishing.repo_folder)}。已经发布的日子，还上传当天的分析、统计数字、脚本和来源（days/日期/）。录音、视频、下载的素材、运行记录和密钥不上传。</p><label class="inline"><input type="checkbox" data-save="repo_sync" ${o.repo_sync ? 'checked' : ''}>每天自动同步</label> <button data-act="sync">现在同步</button>${S.sync ? `<p class="small ${S.sync.error ? '' : 'muted'}">${S.sync.error ? '没有成功：' + esc(S.sync.error) : `上次同步 ${esc(String(S.sync.last_ok).slice(0, 16).replace('T', ' '))}，共 ${S.sync.files} 个文件 <a data-url="${esc(S.sync.url)}">打开</a>`}</p>` : ''}</div>
    ${keeping()}
    <h2>新闻媒体</h2><div class="card"><p>${Object.entries(S.outlets).map(([k, n]) => `${CONT[k]} ${n} 家`).join('，')}</p><p class="small muted">名单在 config/sources.json。</p>${S.wider ? `<p style="margin-top:8px">各国官方发布 ${S.wider.official} 个来源，${S.wider.lands} 个国家。</p><p class="small muted">政府、军队、外交、央行、财政、统计、卫生、内政和国际组织。名单在 config/official.json。</p><p style="margin-top:8px">世界500强企业 ${S.wider.companies} 家：能直接读的企业新闻页 ${S.wider.rooms} 个，已知 CEO ${S.wider.chiefs} 人，每天读取的企业和 CEO 账号 ${S.wider.chiefs_x} 个。</p><p class="small muted">企业的话是企业一方的说法。每月核对一次 CEO 和新闻页。名单在 config/companies.json。</p><p style="margin-top:8px">新闻大V ${S.wider.voices} 人，政治人物 ${S.wider.politicians} 人。</p><p class="small muted">YouTube、Bluesky 和 Telegram 的公开内容每天全部读取；X 上的 ${S.wider.x} 个账号每天分组搜索，全部读到；选好大事后再读一次当事国的政治人物。其他平台 5 天内读完一轮。名单在 config/voices.json。</p>` : ''}</div>`;
}

function keeping() {
  const k = S.upkeep;
  if (!k) return '';
  const line = h => `<div class="small">${esc(h.time.slice(5, 16).replace('T', ' '))}　${esc(h.text)}</div>`;
  return `<h2>来源自动更新</h2><div class="card"><p>每天做完新闻后，自动检查全部媒体、官方机构、新闻大V和政治人物。读不到的会自动找新地址或新账号，打开核对后才替换；领导人换届也会更新。世界500强的名单、CEO 和新闻页每月核对一次。</p>
    <p class="small muted">${k.checked ? `上次检查 ${esc(k.checked.slice(0, 16).replace('T', ' '))}。正在跟踪 ${k.watched} 个来源和账号，最近读不到 ${k.failing} 个，停读 ${k.rest} 个（每周再试），等待再次确认 ${k.waiting} 项。` : '还没有检查过。'}</p>
    ${k.faults.length ? `<p class="small" style="color:var(--bad)">没有完成的部分：${esc(k.faults.join('，'))}。明天会再做。</p>` : ''}
    ${k.history.length ? `<details><summary>最近的更新</summary>${k.history.map(line).join('')}</details>` : ''}
    ${k.left.length ? `<details><summary>还没有找到新地址的来源</summary>${k.left.map(x => `<div class="small">${esc(x.name)}（${esc(x.country)}）　<span class="muted">${esc(x.why)}</span></div>`).join('')}</details>` : ''}
    <div class="row" style="margin-top:8px"><button data-act="sources" ${k.busy ? 'disabled' : ''}>${k.busy ? '正在检查…' : '现在检查'}</button></div></div>`;
}

document.addEventListener('toggle', e => { const id = e.target.dataset && e.target.dataset.ev; if (id) e.target.open ? openEv.add(id) : openEv.delete(id); }, true);
document.addEventListener('change', e => {
  const t = e.target;
  if (t.dataset.save) act({cmd: 'save', [t.dataset.save]: t.type === 'checkbox' ? t.checked : t.value});
  else if (t.dataset.role && t.tagName === 'SELECT') act({cmd: 'role', role: t.dataset.role, [t.dataset.pick]: t.value});
  else if (t.id === 'textEv') { textEv = t.value; t.blur(); render(); }
  else if (t.id === 'profile' && conns) { const p = (conns.social.profiles || []).find(x => x.id === t.value); act({cmd: 'save', profile: t.value, accounts: p ? Object.fromEntries(Object.entries(p.accounts).filter(([, a]) => a.ok).map(([k, a]) => [k, a.id])) : {}}); }
});
document.addEventListener('click', async e => {
  const t = e.target.closest('[data-role-go],[data-go],[data-act],[data-url]');
  if (!t) return;
  if (t.dataset.url) return void request({cmd: 'show', what: 'url', url: t.dataset.url}).catch(() => 0);
  if (t.dataset.roleGo) { await go('roles'); return show('#role-' + t.dataset.roleGo); }
  if (t.dataset.go) { await go(t.dataset.go, t.dataset.day); if (t.dataset.to) show(`[data-step="${t.dataset.to}"]`); return; }
  const a = t.dataset.act, d = t.dataset.day || dayId;
  if (a === 'start') { const r = await act({cmd: 'start', day: d}, t); if (r) go('day', r.day); }
  else if (a === 'reader') {
    const s = await request({cmd: 'setup'}).catch(() => null), known = D.days.some(x => x.day === d), x = known ? await request({cmd: 'day', day: d}).catch(() => null) : null;
    if (s) request({cmd: 'reader', day: d, sites: s.platforms, events: (x ? x.events : []).map(v => v.search)}).catch(() => 0);
  }
  else if (a === 'readNow') act({cmd: 'readNow', day: d}, t);
  else if (a === 'folder') request({cmd: 'show', what: 'day', day: dayId}).catch(() => 0);
 
  else if (['pause', 'retry', 'look', 'recall'].includes(a)) act({cmd: a, day: dayId}, t);
  else if (a === 'approve') {
    const ch = $$('input[name=ch]:checked').map(x => x.value);
    if (!ch.length) return toast('请至少选择一个渠道', true);
    if (t.dataset.sure) act({cmd: 'approve', day: dayId, channels: ch, timed: !!t.dataset.timed}, t);
    else twice(t, '再点一次：确认公开发布');
  }
  else if (a === 'redo') { const s = $('#redoStep').value, n = $('#redoNote').value; if (!n.trim() && s !== 'voice') return toast('请写明你的要求', true); act({cmd: 'redo', day: dayId, step: s, note: n, event: LINES.includes(s) && s !== 'proof' ? $('#redoEvent').value : ''}, t); }
  else if (a === 'remake') act({cmd: 'redo', day: dayId, step: 'material', note: '优先使用 Phil 新导入的素材'}, t);
  else if (a === 'footage') { if (!$('#fCredit').value.trim()) return toast('请先写明来源或作者', true); act({cmd: 'footage', day: dayId, credit: $('#fCredit').value, about: $('#fAbout').value, page: $('#fPage').value, event: $('#fEvent').value}, t); }
  else if (a === 'drop') act({cmd: 'drop', day: dayId, file: t.dataset.file}, t);
  else if (a === 'sample') act({cmd: 'sample', lang: t.dataset.lang}, t);
  else if (a === 'planOn' || a === 'planOff') {
    const mode = ($('input[name=mode]:checked') || {}).value;
    if (a === 'planOn' && mode === 'auto' && !t.dataset.sure) return twice(t, '再点一次：以后不等我看就公开发布');
    act({cmd: 'schedule', on: a === 'planOn', start: $('#pStart').value, publish: $('#pPublish').value, second: $('#pTwo').checked ? {start: $('#pStart2').value, publish: $('#pPublish2').value} : null, mode}, t);
  }
  else if (a === 'topics') act({cmd: 'topics', day: dayId, keep: $$('input[name=keep]:checked').map(x => x.value)}, t);
  else if (a === 'again') { const n = $('#againNote').value; if (!n.trim()) return toast('请写明你想要怎样的选题', true); act({cmd: 'again', day: dayId, note: n}, t); }
  else if (a === 'textLang') { textLang = t.dataset.lang; render(); }
  else if (a === 'rolesDefault') act({cmd: 'rolesDefault'}, t);
  else if (a === 'sync') act({cmd: 'sync'}, t);
  else if (a === 'tryOut') { const r = await act({cmd: 'tryOut'}, t); if (r) go('day', r.day); }
  else if (a === 'sources') act({cmd: 'sources'}, t);
  else if (a === 'accounts') { t.disabled = true; t.textContent = '请稍等…'; try { conns = await request({cmd: 'accounts'}); } catch (x) { /* shown */ } render(); }
  else if (a === 'note') act({cmd: 'role', role: t.dataset.role, note: $(`textarea[data-note="${t.dataset.role}"]`).value}, t);
});
function show(q) { const x = $(q); if (x) { x.scrollIntoView({block: 'center'}); x.classList.add('flash'); setTimeout(() => x.classList.remove('flash'), 1800); } }
function twice(t, text) {
  const old = t.textContent;
  t.dataset.sure = 1; t.textContent = text;
  setTimeout(() => { if (t.isConnected && !t.disabled) { delete t.dataset.sure; t.textContent = old; } }, 6000);
}
function selfTest() {
  const bad = [];
  if (!D) bad.push('no state');
  if ($('#content > p.muted:only-child')) bad.push('page not read');
  if (isDay() && X && $$('.sp[data-step]').length !== X.order.length) bad.push('day');
  const v = $$('video').map(x => [x.readyState, Math.round(x.duration), x.videoWidth]);
  const wide = $('#content').scrollWidth > $('#content').clientWidth + 2;
  if (wide) bad.push('too wide');
  return {passed: !bad.length, bad, videos: v};
}
window.selfTest = selfTest; window.go = go;
setInterval(() => { if (!busy.size && document.visibilityState === 'visible') load(true); }, 6000);
load();
