'use strict';
/* AI News. Talks to news_ui.py through the WebView2 host (one JSON request per message). */
let D = null, page = 'home', dayId = '', X = null, S = null, conns = null, seq = 0, last = '', busy = new Set(), openEv = new Set();
const pending = new Map();
const $ = s => document.querySelector(s), $$ = s => [...document.querySelectorAll(s)];
const esc = v => String(v ?? '').replace(/[&<>"']/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[c]));
const STATUS = {QUEUED: '准备开始', RUNNING: '制作中', PAUSED: '等额度，会自动继续', STOPPED: '已停下', BLOCKED: '出错停下', WAITING: '等你看视频、批准', APPROVED: '正在发布', PUBLISHED: '已发布'};
const PUB = {PENDING: '等待发布', ONLINE: '已上线', SUBMITTED: '已提交，待确认', FAILED: '没有成功'};
const EXEC = {claude: 'Claude Code', codex: 'Codex'};
const FILMS = {'full-zh': '完整版 · 中文', 'full-en': '完整版 · 英文', 'short-zh': 'Shorts · 中文', 'short-en': 'Shorts · 英文'};
const CONT = {EU: '欧洲', AF: '非洲', AS: '亚洲', OC: '大洋洲', NA: '北美洲', SA: '南美洲'};
const TREND = {rising: '热度上升', falling: '热度回落', steady: '热度平稳'};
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
  if (r.error) { toast(r.error, true); p.reject(new Error(r.error)); } else p.resolve(r);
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
    const at = page + dayId, d = await request({cmd: 'state'});
    if (!dayId) dayId = d.days.length ? d.days[0].day : d.today;
    const known = d.days.some(x => x.day === dayId);
    const x = page === 'day' && known ? await request({cmd: 'day', day: dayId}) : null;
    const s = page === 'settings' && (!quiet || !S) ? await request({cmd: 'setup'}) : S;
    if (at !== page + dayId && at !== page) return;
    D = d; X = x; S = s;
  } catch (e) { return; }
  const now = JSON.stringify([D, X, page === 'settings' ? S : 0], (k, v) => k === 'req' || k === 'updated' || k === 'heartbeat' ? undefined : v);
  if (quiet && now === last) return;
  if (quiet && ($$('video,audio').some(m => !m.paused && !m.ended) || /TEXTAREA|INPUT|SELECT/.test(document.activeElement.tagName))) return;   // do not disturb watching or typing
  last = now; render();
  document.body.dataset.ready = 'yes';
}
function go(p, id) { page = p; if (id) dayId = id; $('#content').scrollTop = 0; if (D && (p === 'home' || p === 'settings' && S)) render(); else $('#content').innerHTML = '<p class="muted">正在读取…</p>'; load(); }

function render() {
  const wait = D.days.filter(x => x.status === 'WAITING').length;
  $('#side').innerHTML = `<div class="brand">AI News<span>每日世界大事</span></div>` + [['home', '每一天', wait], ['day', '当天详情', 0], ['settings', '声音和设置', 0]].map(([k, t, n]) => `<button class="${page === k ? 'on' : ''}" data-go="${k}">${t}${n ? `<span class="count">${n}</span>` : ''}</button>`).join('') + `<div class="foot">${D.auto ? `每天 ${esc(D.auto)} 自动开始` : '没有设置自动开始'}</div>`;
  const c = $('#content'), y = c.scrollTop;
  $('#bar').innerHTML = `<div class="title">${{home: '每一天', day: esc(dayId), settings: '声音和设置'}[page]}</div>`;
  c.innerHTML = {home, day, settings}[page]();
  c.scrollTop = y;
  c.classList.remove('x');
}

function home() {
  const t = D.days.find(x => x.day === D.today);
  return `<div class="hero"><h1>${esc(D.today)}</h1><p>${t ? `${STATUS[t.status]}${t.now ? '：' + esc(t.now) : ''}（${t.done}/${t.total}）` : '今天还没有开始。制作大约需要一到两个小时，做好后等你批准。'}</p>
    <div class="row" style="margin-top:14px">${!t || ['STOPPED', 'BLOCKED', 'QUEUED'].includes(t.status) ? `<button class="primary" data-act="start" data-day="${esc(D.today)}">${t ? '继续制作' : '开始制作今天的新闻'}</button>` : `<button class="primary" data-go="day" data-day="${esc(t.day)}">打开今天</button>`}
    <button data-act="reader" data-day="${esc(D.today)}">读取社交媒体</button></div>
    <p class="small" style="margin-top:10px">${Object.keys(D.signed).length ? '今天已读取：' + Object.entries(D.signed).map(([k, v]) => esc(k) + ' ' + esc(v)).join('，') : '微博、X、抖音等需要登录的平台，请在开始制作之前点「读取社交媒体」。不读取也能制作。'}</p></div>
  <div class="card list" style="padding:0">${D.days.map(x => `<div class="item" data-go="day" data-day="${esc(x.day)}"><b>${esc(x.day)}</b><div>${esc(x.title || x.events.slice(0, 3).join('；') || x.now || '')}${x.error && x.status !== 'PUBLISHED' ? `<div class="small" style="color:var(--bad)">${esc(x.error)}</div>` : ''}</div><span class="st ${x.status}">${STATUS[x.status]}</span></div>`).join('') || '<p class="empty">还没有记录</p>'}</div>`;
}

const both = (rows, k = 'zh') => `<ul>${rows.map(x => `<li>${esc(x[k])}${x.status && x.status !== 'confirmed' ? ` <span class="tag">${x.status === 'single' ? '单一来源' : '有争议'}</span>` : ''}${(x.sources || []).map((u, n) => ` <a data-url="${esc(u)}">[${n + 1}]</a>`).join('')}</li>`).join('')}</ul>`;
function event(e, n) {
  const m = X.metrics[e.id], a = X.analysis[e.id], top = m && Math.max(...m.trend.hours, 1);
  return `<details class="ev" data-ev="${e.id}" ${openEv.has(e.id) ? 'open' : ''}><summary><i>${n + 1}</i><b>${esc(e.title.zh)}</b><span class="muted small">${m ? `${m.outlets} 家媒体 · ${Object.keys(m.countries).length} 国 · ${TREND[m.trend.state]}` : ''}</span></summary><div class="in">
    <p>${esc(e.summary.zh)}</p><p class="muted">${esc(e.why.zh)}</p>
    ${m ? `<div class="row"><div class="bars" title="过去 24 小时每小时报道量">${m.trend.hours.map(v => `<u style="height:${v / top * 100}%"></u>`).join('')}</div><span class="small muted">${Object.entries(m.continents).map(([k, v]) => `${CONT[k]} ${v}`).join('，')}；影响力 ${m.influence}${Object.keys(m.social).length ? '；社交媒体 ' + Object.entries(m.social).map(([k, v]) => `${esc(k)} ${v}`).join('，') : ''}</span></div>` : ''}
    ${a ? `<h4>事实</h4>${both(a.facts)}${(a.disputes || []).length ? '<h4>有争议的地方</h4>' + both(a.disputes) : ''}<h4>前因</h4>${both([...a.causes.direct, ...a.causes.deep])}<h4>后果</h4>${both(a.effects)}<h4>预测</h4>${a.forecasts.map(f => `<div class="fc"><b>${esc(f.probability)}%</b><div>${esc(f.zh)} <span class="tag">截至 ${esc(f.until)}</span><div class="small muted">依据：${esc(f.basis.zh)}</div><div class="small muted">观察：${esc(f.signals.zh)}</div></div></div>`).join('')}` : ''}</div></details>`;
}
function day() {
  if (!X) return `<div class="card"><p>${esc(dayId)} 还没有记录。</p></div>`;
  const live = ['RUNNING', 'PAUSED', 'QUEUED'].includes(X.status), done = X.status === 'WAITING', src = n => `../days/${X.day}/video/${n}`;
  const steps = X.order.map(k => { const s = X.steps[k]; return `<div class="sp ${s.status}" title="${esc(s.summary || '')}"><b>${esc(X.titles[k])}</b><span>${esc(s.status === 'running' ? s.doing || '进行中' : s.summary || {pending: '未开始', failed: '没有完成', done: '完成'}[s.status])}</span></div>`; }).join('');
  const v = X.videos && Object.entries(FILMS).map(([k, t]) => { const x = X.videos[k], [kind, lang] = k.split('-'); return [kind, `<div><h3>${t} <span class="muted small">${Math.floor(x.seconds / 60)}:${String(Math.floor(x.seconds % 60)).padStart(2, '0')}</span></h3><video controls preload="metadata" src="${src(k)}.mp4#t=1"></video><p class="small">${esc(X.posts[kind][lang].title)}</p></div>`]; });
  const p = X.publish;
  return `<div class="card"><div class="row spread"><div class="row"><span class="st ${X.status}">${STATUS[X.status]}</span><span class="muted small">AI 工作 ${X.usage.calls} 次，${Math.round(X.usage.seconds / 60)} 分钟</span></div><div class="row">
      ${live ? '<button data-act="pause">暂停</button>' : ''}${['STOPPED', 'BLOCKED'].includes(X.status) ? '<button class="primary" data-act="start">继续</button>' : ''}<button data-act="folder">打开文件夹</button></div></div>
      ${X.error && !p ? `<p style="color:var(--bad)">${esc(X.error)}</p>` : ''}${X.resume_at ? `<p class="small">${esc(X.resume_at.slice(5, 16).replace('T', ' '))} 自动继续</p>` : ''}<div class="steps" style="margin-top:12px">${steps}</div></div>
    ${v ? `<h2>视频</h2><div class="card"><div class="films">${v.filter(x => x[0] === 'full').map(x => x[1]).join('')}</div><div class="shorts" style="margin-top:16px">${v.filter(x => x[0] === 'short').map(x => x[1]).join('')}</div>
      <p class="small muted">配音：${['zh', 'en'].map(l => `${l === 'zh' ? '中文' : '英文'}用${(X.voice || {})[l] === 'mine' ? '你的声音' : '通用声音'}`).join('，')}</p>${X.unsure.length ? `<details><summary class="small">有 ${X.unsure.length} 句配音，机器听到的和原文不同，请留意（多半是人名、地名）</summary>${X.unsure.map(u => `<div class="issue">原文：${esc(u.text)}<br>听到：${esc(u.heard)}</div>`).join('')}</details>` : ''}</div>` : ''}
    ${X.open_issues.length && done ? `<h2>核查员留下的意见</h2><div class="card">${X.open_issues.map(i => `<div class="issue ${esc(i.severity)}">${esc(i.detail)}</div>`).join('')}</div>` : ''}
    ${done ? `<h2>你的决定</h2><div class="card gate"><h3>批准并发布</h3><p class="small">批准后立即公开，之后不能在这里撤回。</p><div class="picks2">${Object.entries(X.channel_names).map(([k, t]) => `<label title="${esc(X.cannot[k] || '')}"><input type="checkbox" name="ch" value="${k}" ${X.cannot[k] ? 'disabled' : D.options.channels.includes(k) ? 'checked' : ''}>${esc(t)}${X.cannot[k] ? ` <span class="muted small">${esc(X.cannot[k])}</span>` : ''}</label>`).join('')}</div>
      <button class="primary" data-act="approve" style="margin-top:8px">批准，发布到选中的渠道</button></div>` : ''}
    ${p ? `<h2>发布</h2><div class="card">${Object.entries(p.state).map(([k, s]) => `<div class="need"><div><b>${esc(X.channel_names[k])}</b>${p.errors[k] ? `<div class="small" style="color:var(--bad)">${esc(p.errors[k])}</div>` : ''}${k === 'youtube' ? Object.entries(p.films).filter(([, f]) => f.url).map(([n, f]) => `<div><a data-url="${esc(f.url)}">${FILMS[n]}</a></div>`).join('') : k === 'website' && p.website ? `<div><a data-url="${esc(p.website.url_zh)}">中文页面</a>　<a data-url="${esc(p.website.url)}">英文页面</a></div>` : ''}</div><span class="st ${s === 'FAILED' ? 'failed' : s === 'ONLINE' ? 'done' : 'running'}">${PUB[s]}</span></div>`).join('')}
      <div class="row" style="margin-top:8px">${Object.values(p.state).includes('FAILED') ? '<button class="primary" data-act="retry">重试没有成功的渠道</button>' : ''}${Object.values(p.state).includes('SUBMITTED') ? '<button data-act="look">查看各平台结果</button>' : ''}${p.doing ? `<span class="muted">${esc(p.doing)}</span>` : ''}</div></div>` : ''}
    ${X.events.length ? `<h2>大事</h2><div class="card">${X.events.map(event).join('')}</div>` : ''}
    ${!p && !live ? `<h2>要求修改</h2><div class="card"><div class="grid g2"><div><label>从哪一步重做</label><select id="redoStep">${[['select', '重新选大事'], ['analyse', '重写分析'], ['material', '重新找素材'], ['script', '重写脚本和选画面'], ['voice', '重新配音（换声音后用）']].map(([k, t]) => `<option value="${k}" ${k === 'script' ? 'selected' : ''}>${t}</option>`).join('')}</select></div><div><label>只针对一件大事（重写分析时可选）</label><select id="redoEvent"><option value="">全部</option>${X.events.map(e => `<option value="${e.id}">${esc(e.title.zh)}</option>`).join('')}</select></div></div><label>你的要求</label><textarea id="redoNote" placeholder="例如：第 3 件换成实景画面；开头更直接"></textarea><button data-act="redo" style="margin-top:8px">按要求重做</button></div>` : ''}
    ${!p ? `<h2>导入你自己的新闻影像</h2><div class="card"><p class="small">只导入你有权使用的视频和照片。来源会显示在画面上。</p><div class="grid g2"><div><label>来源或作者（必填）</label><input id="fCredit" placeholder="例如：某某电视台，已获授权"></div><div><label>用于哪件大事</label><select id="fEvent"><option value="">由编导决定</option>${X.events.map(e => `<option value="${e.id}">${esc(e.title.zh)}</option>`).join('')}</select></div><div><label>画面内容</label><input id="fAbout" placeholder="时间、地点、画面里有什么"></div><div><label>原始链接（可不填）</label><input id="fPage"></div></div><div class="row" style="margin-top:8px"><button data-act="footage">选择文件并导入</button>${(X.imports || []).length && X.steps.material.status === 'done' && !live ? '<button data-act="remake">用新素材重做</button>' : ''}</div>
      ${(X.imports || []).map(f => `<div class="need"><div>${esc(f.file)}<div class="small muted">${esc(f.credit)}　${esc(f.about)}</div></div><button data-act="drop" data-file="${esc(f.file)}">移除</button></div>`).join('')}</div>` : ''}
    ${X.assets ? `<h2>素材（${X.assets.filter(a => a.used).length} 个用在视频里）</h2><div class="card thumbs">${X.assets.filter(a => a.used).map(a => `<div><img src="../days/${X.day}/thumbs/${a.id}.jpg" alt="">${esc(a.name.slice(0, 70))}<div class="muted">${esc(a.author)} · ${esc(a.license)}${a.fresh ? '' : ' · 资料画面'}${a.page ? ` · <a data-url="${esc(a.page)}">来源</a>` : ''}</div></div>`).join('')}</div>` : ''}
    ${X.collect ? `<h2>检索范围</h2><div class="card"><p>有当天新闻的媒体：${Object.entries(X.collect.continents || {}).map(([k, n]) => `${CONT[k]} ${n} 家`).join('，')}</p>${(X.collect.low || []).length ? `<p style="color:var(--bad)">不到 10 家：${X.collect.low.map(k => CONT[k]).join('、')}</p>` : ''}<p class="small muted">${(X.collect.social || []).map(s => `${esc(s.platform)} ${s.ok ? s.items : '没有读到'}`).join('，')}</p></div>` : ''}
    <h2>记录</h2><div class="card log">${X.history.slice().reverse().map(h => `<div>${esc(h.time.slice(5, 16).replace('T', ' '))}　${esc(h.text)}</div>`).join('')}</div>`;
}

function settings() {
  if (!S) return '';
  const o = S.options, side = {zh: '中文', en: '英文'}, prof = conns && conns.social.profiles || [];
  return `<h2 style="margin-top:0">你的声音</h2><div class="card"><p>把录音放进 <a data-act="voicebox">我的声音</a> 文件夹。每种语言一段 10–30 秒就能用。只放你自己的声音，录音不会离开这台电脑。</p>
      <label class="inline"><input type="checkbox" data-save="my_voice" ${o.my_voice ? 'checked' : ''}>有录音时，用我的声音配音</label>
      ${!S.installed ? '<p style="color:var(--bad)">声音克隆程序没有装好。</p>' : ''}
      ${['zh', 'en'].map(l => `<h3 style="margin-top:12px">${side[l]}视频：${S.use[l] ? `你的声音${S.use[l] !== l ? `（没有${side[l]}录音，借用${side[S.use[l]]}录音，口音会不自然）` : ''}` : '通用声音'}</h3>
        ${S.mine[l].map(r => `<div class="rec"><b>${esc(r.name)}</b> <span class="muted small">${r.seconds} 秒</span> ${r.notes.map(n => `<span class="tag">${esc(n)}</span>`).join(' ')}<label>录音里说的原话（不填会自动识别，识别错的字可以在这里改正）</label><textarea data-side="${l}" data-name="${esc(r.name)}">${esc(r.text)}</textarea><button data-act="script" data-side="${l}" data-name="${esc(r.name)}">保存文字稿</button></div>`).join('') || `<p class="small muted">「${side[l]}」文件夹里还没有录音。</p>`}
        ${S.use[l] ? `<div class="row"><button data-act="sample" data-lang="${l}">生成${side[l]}试听</button>${S.tests[l] ? `<audio controls preload="none" src="../days/voice-test-${l}.wav?${Date.now()}"></audio>` : ''}</div>` : ''}`).join('')}
      <div class="grid g2" style="margin-top:10px">${['zh', 'en'].map(l => `<div><label>没有录音时的${side[l]}声音</label><select data-save="voice_${l}">${S.voices[l].map(v => `<option value="${v.id}" ${o['voice_' + l] === v.id ? 'selected' : ''}>${esc(v.name)}</option>`).join('')}</select></div>`).join('')}</div></div>
    <h2>每天自动开始</h2><div class="card"><p>到时间自动制作当天的新闻，做好后等你批准。需要电脑开机并已登录。</p><div class="row"><input id="autoAt" type="time" value="${esc(S.auto || '07:00')}" style="width:130px"><button data-act="auto">${S.auto ? '改为这个时间' : '开启'}</button>${S.auto ? '<button data-act="autoOff">关闭</button>' : ''}</div></div>
    <h2>发布账号</h2><div class="card"><p>${[['youtube', 'YouTube'], ['social', 'Socialync'], ['github', '网站'], ['research', '代码库']].map(([k, t]) => `${t}：${S.bound[k] ? '已绑定' : '<span style="color:var(--bad)">未绑定</span>'}`).join('　')}</p><p class="small muted">和 AI Course 共用同一套账号。绑定和更换请在 AI Course 的「设置」中操作。</p>
      <div class="row" style="margin-top:8px"><button data-act="accounts">读取账号</button>${conns ? `<span class="small">${conns.youtube.ok ? 'YouTube 频道：' + esc(conns.youtube.channel) : esc(conns.youtube.error || '')}　${conns.social.ok ? `Socialync 今天还能发 ${esc(conns.social.remaining ?? '')} 条` : esc(conns.social.error || '')}</span>` : ''}</div>
      <div class="grid g2"><div><label>Socialync 资料组（TikTok、Instagram、Facebook、X）</label><select id="profile">${prof.length ? `<option value="">不使用</option>` + prof.map(p => `<option value="${esc(p.id)}" ${p.id === o.profile ? 'selected' : ''}>${esc(p.name || p.id)}（${Object.keys(p.accounts).join('、') || '没有连接平台'}）</option>`).join('') : `<option>${o.profile ? '已选择：' + esc(Object.keys(o.accounts).join('、')) : '先点「读取账号」'}</option>`}</select></div>
      <div><label>TikTok 谁可以看</label><select data-save="tiktok_privacy">${[['PUBLIC_TO_EVERYONE', '所有人'], ['MUTUAL_FOLLOW_FRIENDS', '互相关注的朋友'], ['FOLLOWER_OF_CREATOR', '关注者'], ['SELF_ONLY', '只有自己']].map(([k, t]) => `<option value="${k}" ${o.tiktok_privacy === k ? 'selected' : ''}>${t}</option>`).join('')}</select></div></div></div>
    <h2>代码同步</h2><div class="card"><p>程序、配置和说明同步到 GitHub 的 ${esc(S.publishing.repo)}/${esc(S.publishing.repo_folder)}。录音、视频、运行记录和密钥不上传。</p><label class="inline"><input type="checkbox" data-save="repo_sync" ${o.repo_sync ? 'checked' : ''}>每次发布后自动同步</label> <button data-act="sync">现在同步</button>${S.sync ? `<p class="small ${S.sync.error ? '' : 'muted'}">${S.sync.error ? '没有成功：' + esc(S.sync.error) : `上次同步 ${esc(String(S.sync.last_ok).slice(0, 16).replace('T', ' '))}，共 ${S.sync.files} 个文件 <a data-url="${esc(S.sync.url)}">打开</a>`}</p>` : ''}</div>
    <h2>AI 角色</h2><div class="grid g2">${S.roles.map(r => `<div class="card"><h3>${r.id} ${esc(r.name)}</h3><p class="small muted">${esc(r.mission)}</p><label>平台和模型</label><select data-role="${r.id}"><option value="">默认：${EXEC[r.executor]} 最强模型</option>${S.models.map(m => `<option value="${esc(m.value)}" ${m.value === r.pick ? 'selected' : ''}>${EXEC[m.platform]} · ${esc(m.label)}</option>`).join('')}</select><label>长期要求</label><textarea data-note="${r.id}">${esc(r.note)}</textarea><button data-act="note" data-role="${r.id}">保存要求</button></div>`).join('')}</div>
    <h2>新闻媒体</h2><div class="card"><p>${Object.entries(S.outlets).map(([k, n]) => `${CONT[k]} ${n} 家`).join('，')}</p><p class="small muted">名单在 config/sources.json。</p></div>`;
}

document.addEventListener('toggle', e => { const id = e.target.dataset && e.target.dataset.ev; if (id) e.target.open ? openEv.add(id) : openEv.delete(id); }, true);
document.addEventListener('change', e => {
  const t = e.target;
  if (t.dataset.save) act({cmd: 'save', [t.dataset.save]: t.type === 'checkbox' ? t.checked : t.value});
  else if (t.dataset.role && t.tagName === 'SELECT') act({cmd: 'role', role: t.dataset.role, pick: t.value});
  else if (t.id === 'profile' && conns) { const p = (conns.social.profiles || []).find(x => x.id === t.value); act({cmd: 'save', profile: t.value, accounts: p ? Object.fromEntries(Object.entries(p.accounts).filter(([, a]) => a.ok).map(([k, a]) => [k, a.id])) : {}}); }
});
document.addEventListener('click', async e => {
  const t = e.target.closest('[data-go],[data-act],[data-url]');
  if (!t) return;
  if (t.dataset.url) return void request({cmd: 'show', what: 'url', url: t.dataset.url}).catch(() => 0);
  if (t.dataset.go) return go(t.dataset.go, t.dataset.day);
  const a = t.dataset.act, d = t.dataset.day || dayId;
  if (a === 'start') { const r = await act({cmd: 'start', day: d}, t); if (r) go('day', r.day); }
  else if (a === 'reader') {
    const s = await request({cmd: 'setup'}).catch(() => null), known = D.days.some(x => x.day === d), x = known ? await request({cmd: 'day', day: d}).catch(() => null) : null;
    if (s) request({cmd: 'reader', day: d, sites: s.platforms, events: (x ? x.events : []).map(v => v.search)}).catch(() => 0);
  }
  else if (a === 'folder') request({cmd: 'show', what: 'day', day: dayId}).catch(() => 0);
  else if (a === 'voicebox') request({cmd: 'show', what: 'voice'}).catch(() => 0);
  else if (['pause', 'retry', 'look'].includes(a)) act({cmd: a, day: dayId}, t);
  else if (a === 'approve') {
    const ch = $$('input[name=ch]:checked').map(x => x.value);
    if (!ch.length) return toast('请至少选择一个渠道', true);
    if (t.dataset.sure) act({cmd: 'approve', day: dayId, channels: ch}, t);
    else { t.dataset.sure = 1; t.textContent = '再点一次：确认公开发布'; setTimeout(() => { if (t.isConnected && !t.disabled) { delete t.dataset.sure; t.textContent = '批准，发布到选中的渠道'; } }, 6000); }
  }
  else if (a === 'redo') { const s = $('#redoStep').value, n = $('#redoNote').value; if (!n.trim() && s !== 'voice') return toast('请写明你的要求', true); act({cmd: 'redo', day: dayId, step: s, note: n, event: s === 'analyse' ? $('#redoEvent').value : ''}, t); }
  else if (a === 'remake') act({cmd: 'redo', day: dayId, step: 'material', note: '优先使用 Phil 新导入的素材'}, t);
  else if (a === 'footage') { if (!$('#fCredit').value.trim()) return toast('请先写明来源或作者', true); act({cmd: 'footage', day: dayId, credit: $('#fCredit').value, about: $('#fAbout').value, page: $('#fPage').value, event: $('#fEvent').value}, t); }
  else if (a === 'drop') act({cmd: 'drop', day: dayId, file: t.dataset.file}, t);
  else if (a === 'script') act({cmd: 'script', side: t.dataset.side, name: t.dataset.name, text: $$('textarea[data-name]').find(x => x.dataset.name === t.dataset.name && x.dataset.side === t.dataset.side).value}, t);
  else if (a === 'sample') act({cmd: 'sample', lang: t.dataset.lang}, t);
  else if (a === 'auto') act({cmd: 'autostart', at: $('#autoAt').value}, t);
  else if (a === 'autoOff') act({cmd: 'autostart', at: ''}, t);
  else if (a === 'sync') act({cmd: 'sync'}, t);
  else if (a === 'accounts') { t.disabled = true; t.textContent = '请稍等…'; try { conns = await request({cmd: 'accounts'}); } catch (x) { /* shown */ } render(); }
  else if (a === 'note') act({cmd: 'role', role: t.dataset.role, note: $(`textarea[data-note="${t.dataset.role}"]`).value}, t);
});
function selfTest() {
  const bad = [];
  if (!D) bad.push('no state');
  if (page === 'day' && (!X || $$('.sp').length !== 12)) bad.push('day');
  const v = $$('video').map(x => [x.readyState, Math.round(x.duration), x.videoWidth]);
  const wide = $('#content').scrollWidth > $('#content').clientWidth + 2;
  if (wide) bad.push('too wide');
  return {passed: !bad.length, bad, videos: v};
}
window.selfTest = selfTest; window.go = go;
setInterval(() => { if (!busy.size && document.visibilityState === 'visible') load(true); }, 6000);
load();
