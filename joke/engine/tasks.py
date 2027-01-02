"""What the AI roles are asked, and the checks of what they hand in. Files are relative to the folder of the episode."""
import re
from core import *
import scripts
import course_media as media

OTHERS = re.compile(r"\b(someone|somebody|another (?:person|woman|man)|other (?:person|woman|man)|friend|dad|mum|mom|ethan|leo|father|mother|brother|sons?|parents?|hands?|fingers?|arms?|phone|cup|mug|glass|tears?|crying|weeps?)\b", re.I)


def head(role, cfg, day):
    note = settings().get('role_notes', {}).get(role['id'])
    return '\n\n'.join([f'# 你的角色\n你是「{role["name"]}」（{role["id"]}），家庭情景剧流程 AI Joke 中的一名智能体。使命：{role["mission"]}\n' + '\n'.join('- ' + x for x in role['duties']) + '\n不能做：' + '；'.join(role['forbidden']) + '。',
                        '# 规则\n' + '\n'.join('- ' + x for x in cfg['rules']),
                        f'# 任务\n- 这一期的日期：{day[:10]}\n- 所有路径相对当前工作目录\n- 文件一律 UTF-8 JSON，字符串里的英文双引号要转义，中文引用用“”'] + ([f'# Phil 对本角色的长期要求\n{note}'] if note else []))


def told(notes):
    return '\n\n# 需要处理的意见（逐条处理，其余保留，在原文件上改）\n' + '\n'.join(f'- 来自 {n["from"]}：{n["text"]}' for n in notes) if notes else ''


def recheck(prompt, maker, path):
    return f'''# 交叉验证
另一个 AI 平台（{dict(claude='Claude Code', codex='Codex')[maker]}）已经按下面的任务写好了 {path}。请独立复核，发现错误就直接在 {path} 上改正；没有错误就保持原样，不要为了改而改。

# 原来的任务
{prompt}'''


def dump(x):
    return json.dumps(x, ensure_ascii=False, indent=1)


def cast():
    s = config('series')
    return f'剧名 {s["series"]}（{s["zh"]}）。{s["about"]}\n{s["warmth"]}\n{s["children"]}\n' + '\n'.join(f'- {k}（{x["call"]} {x["name"]}，{x["zh_name"]}，{x["age"]} 岁）：{x["zh"]}说话：{x["speaks"]}' for k, x in s['people'].items()) + '\n不出镜、只能被提到：' + '；'.join(s['offscreen'].values())


def before(day):
    """What has happened in the series so far."""
    t = scripts.story(day)
    return f'这是第 {scripts.number(day)} 集。\n' + ('\n'.join(t['episodes']) or '还没有播出过，这是第一批故事。') + '\n六条剧情线：\n' + '\n'.join(f'- {k}（{x["name"]}）开头：{x["start"]}方向：{x["goal"]}现在：{"；".join(x["so_far"])}' for k, x in t['threads'].items())


def who(s):
    return 'FAMILY' if s['who'] == 'family' else s['who'].upper()


def plain(script):
    """The dialogue as a viewer gets it, without a word about what is meant."""
    row = lambda s: ' '.join(f'（停 {y["pause"]} 秒）' if isinstance(y, dict) and 'pause' in y else y if isinstance(y, str) else y['text'] + ('（说中文）' if y.get('zh') else '') for y in s['say'])
    return '\n'.join(f'{s["id"]} {who(s)}: {"（没说话，只有表情）" if scripts.silent(s) else ""}{row(s)}' for s in scripts.shots(script))


def text_of(x, least=1, most=600):
    return isinstance(x, str) and least <= len(x.strip()) <= most


# ---------------------------------------------------------------- J1, J2

def research(day, cfg, notes):
    return f'''# 要做的事
上网查澳洲华人家庭（父母来自中国，孩子在澳洲长大）日常生活里的文化和语言误会：客气话、关心和唠叨、成绩和兴趣班、学校通知和活动、带饭、家庭群、买东西、邻居、节日、俚语和成语。写进 trends.json：
{{"topics": [{{"id": "t1", "moment": "中文，具体的时刻", "east": "中文，父母怎么说、真正的意思和道理", "west": "中文，在澳洲长大的孩子或当地人怎么说、怎么理解", "phrases": ["中文或英文原话"], "why_now": "中文，为什么很多人有共鸣；和最近的季节、学校日程或新闻有关就写出来", "risk": "中文，哪里可能变成刻板印象或冒犯人，没有就写“无”", "sources": ["https://…"]}}]}}
- 8–12 个，彼此不同。每个至少 1 个你实际打开过的来源。至少 3 个和中小学生有关，至少 3 个的核心是一个词或一句话的误会。
- 核对澳洲当地的说法和习俗，不要写成美国或英国的。
- 只记处境和说法。不抄别人的段子，也不写笑话。避开疾病、灾难、政治、宗教。{told(notes)}'''


def research_problems(day):
    d = get(day, 'trends.json')
    rows = d.get('topics') if isinstance(d, dict) else None
    if not isinstance(rows, list) or not 8 <= len(rows) <= 12:
        return ['trends.json 的 topics 要有 8–12 个']
    out = []
    for n, x in enumerate(rows, 1):
        if x.get('id') != f't{n}':
            out.append(f'第 {n} 个的 id 要写 t{n}')
        out += [f't{n} 缺少 {k}' for k in ('moment', 'east', 'west', 'why_now', 'risk') if not text_of(x.get(k))]
        if not isinstance(x.get('phrases'), list) or not x['phrases']:
            out.append(f't{n} 缺少 phrases')
        if not isinstance(x.get('sources'), list) or not x['sources'] or not all(re.match(r'https?://[^\s/]+\.[^\s/]+', str(u)) for u in x['sources']):
            out.append(f't{n} 的 sources 要有完整网址')
    return out[:12]


def used(day):
    rows = scripts.recent(day, 10)
    return dump([dict(day=x['day'], **{k: x['script'].get(k) for k in ('lead', 'point', 'point_id', 'kind', 'scene', 'twist_kind', 'thread', 'title')}) for x in rows]) if rows else '还没有播出过'


def ideas(day, cfg, lead, notes, mine=None):
    """mine: a sentence of Phil's; then one story is made of it, for the library."""
    s, n = config('series'), 1 if mine else cfg['episode']['ideas']
    rows = '- 正好 1 个，id 为 i1。主角选最适合这个点子的家人；至少 3 个家人有戏。\n- point_id 不能用前面用过的。能自然推进一条剧情线就推进一小步，不能就把 thread 写空。\n- 两边都有道理，不分对错。' if mine else f'''- 正好 {n} 个，id 为 i1–i{n}。今天的主角是 {lead}，每个故事都由{s["people"][lead]["call"]}推动；至少 3 个家人有戏。
- {n} 个的 point_id 各不相同，也不能用前面用过的；scene、kind、twist_kind 各至少 {min(4, n)} 种。至少 {n // 3} 个推进剧情线，至少 {n // 3} 个不推进（thread 写空）。一集只把剧情线推进一小步，不能跳到结局。
- 这部剧以文化差异的笑话为主：至少 {n - max(1, n // 3)} 个的核心是中国和澳洲的习惯、礼貌或想法不同，其余可以是语言误会。两边都有道理，不分对错。'''
    task = f'''Phil 写了一个点子，把它变成 1 个完整的故事，写进 ideas.json。它会交给编剧写成 60–115 秒的竖屏情景剧，放进剧本库，以后再拍。
Phil 的点子：{mine}
- 保留 Phil 想笑的地方，不换成别的故事。缺少的误会、升级和反转由你补上。''' if mine else f'''读 trends.json 和前情，为今天这一集定 {n} 个互不相同的故事，写进 ideas.json。每个会交给一名编剧单独写成 60–115 秒的竖屏情景剧。'''
    return f'''# 要做的事
{task}
{cast()}

# 前情
{before(day)}

# 写法
{{"ideas": [{{"id": "i1", "lead": "{"主角：" + " | ".join(s["people"]) if mine else lead}", "point": "中文，这一集的语言或文化误会，例如：“随便”不是随便", "point_id": "english-slug", "kind": "笑点类型编号", "scene": "场景编号", "thread": "推进的剧情线编号，没有就写空", "story": "中文，三四句话：开头的误会、怎样一步步升级、四个人各自想要什么", "twist": "中文，反转", "twist_kind": "反转编号", "hook": "英文，第一句台词的方向", "topics": {"[]" if mine else '["t1"]'}}}]}}
{rows}
- 情境要完全真实：澳洲华人家庭真会遇到的事、真会说的话、真会有的反应和时间地点。不为了笑话安排不可能的巧合。
- 每一集没看过前面的人也要能看懂，看过的人会多笑一次。
- scene 只能用：{'；'.join(f'{s["places"][g]}：' + '、'.join(f'{k}（{x["zh"]}）' for k, x in s['sets'].items() if x['group'] == g) for g in s['places'])}
- 主要围绕家庭、超市、中学、小学、公交、游乐场、公园和海滩。{'' if mine else f'{n} 个故事里，最多 {max(1, n // 2)} 个在家里，最多 1 个在“偶尔用的地方”，其余分散开。'}故事要离不开它的地点：换个地方就不成立最好。
- kind 只能用：{'；'.join(f'{k}（{x}）' for k, x in s['kinds'].items())}
- twist_kind 只能用：{'；'.join(f'{k}（{x}）' for k, x in s['twists'].items())}
- 画面是每次一个人的近景，另有全家同框的无声反应。故事靠说话和表情，不靠动作和道具；外人不出镜。

# 最近播出的（上一集的场景不能再用；最近 2 集的 kind 和 twist_kind 不能再用；point_id 永远不重复）
{used(day)}{told(notes)}'''


def ideas_problems(day, cfg, lead, mine=None):
    d, s, n = get(day, 'ideas.json'), config('series'), 1 if mine else cfg['episode']['ideas']
    rows = d.get('ideas') if isinstance(d, dict) else None
    if not isinstance(rows, list) or [x.get('id') for x in rows if isinstance(x, dict)] != [f'i{k}' for k in range(1, n + 1)]:
        return [f'ideas.json 的 ideas 要正好是 i1–i{n}']
    out, topics = [], {t['id'] for t in (get(day, 'trends.json') or {}).get('topics', [])}
    for x in rows:
        out += [f'{x["id"]} 缺少 {k}' for k in ('point', 'story', 'twist', 'hook') if not text_of(x.get(k), 1, 900)]
        for k, allowed in (('lead', list(s['people']) if mine else [lead]), ('scene', s['sets']), ('kind', s['kinds']), ('twist_kind', s['twists']), ('thread', ['', *s['threads']])):
            if (x.get(k) or '') not in allowed:
                out.append(f'{x["id"]} 的 {k} 只能是 ' + '、'.join(a or '空' for a in allowed))
        if not re.fullmatch(r'[a-z][a-z0-9-]{2,40}', str(x.get('point_id'))):
            out.append(f'{x["id"]} 的 point_id 用小写英文和连字符')
        if not mine and (not isinstance(x.get('topics'), list) or not x['topics'] or not set(x['topics']) <= topics):
            out.append(f'{x["id"]} 的 topics 要写 trends.json 里的编号')
        out += [f'{x["id"]} 的{t}' for t in scripts.rested(x, day)]
    if len({x.get('point_id') for x in rows}) < n:
        out.append('每个故事的 point_id 要不同')
    out += [f'{k} 至少要用 {min(4, n)} 种' for k in ('scene', 'kind', 'twist_kind') if len({x.get(k) for x in rows}) < min(4, n)]
    if (g := [s['sets'].get(x.get('scene'), {}).get('group') for x in rows]).count('home') > max(1, n // 2) or g.count('other') > 1:
        out.append(f'最多 {max(1, n // 2)} 个在家里，最多 1 个在偶尔用的地方')
    if not n // 3 <= sum(bool(x.get('thread')) for x in rows) <= n - n // 3:
        out.append(f'至少 {n // 3} 个推进剧情线，至少 {n // 3} 个不推进')
    return out[:12]


# ---------------------------------------------------------------- J3–J6: the scripts

FORMAT = '''{"id": "%(k)s", "title": "English title, without the twist", "lead": "%(lead)s", "point": "中文", "point_id": "%(point_id)s", "kind": "%(kind)s", "scene": "%(scene)s", "thread": "%(thread)s", "story": "中文，这一集讲什么", "twist": "中文", "twist_kind": "%(twist_kind)s", "why_funny": "中文，两三句：哪里好笑，误会在哪里",
 "recap": "中文，一句话：这一集发生了什么，给以后的编剧看", "change": "中文，以后要记住的变化；没有就写“无”",
 "chapters": [{"title": "Short English name", "shots": [
  {"id": "s01", "kind": "talk", "set": "%(scene)s", "who": "dad", "say": ["Barry says my lawn is not bad."], "zh": "台词的中文意思", "acting": "中文，表情和语气"},
  {"id": "s02", "kind": "talk", "set": "%(scene)s", "who": "mum", "say": [{"zh": "他什么意思？", "text": "What does he mean by that?"}], "zh": "台词的中文意思", "acting": "中文"},
  {"id": "s03", "kind": "talk", "set": "%(scene)s", "who": "family", "say": [{"pause": 1.2}], "zh": "全家一起愣住", "acting": "中文，四个人的表情"}]}]}'''


def craft(cfg):
    e = cfg['episode']
    return f'''# 写法
- {e["shots"][0]}–{e["shots"][1]} 个镜头，id 从 s01 起连续。一个镜头只有一个人说话，最多 {e["words_per_shot"]} 个英文词。至少 {e["speakers"]} 个家人说话。
- 全片大约 130–270 个英文词，加上停顿 60–115 秒；故事需要多长就多长，不为凑时间加词。
- 第一句台词就进入误会，不介绍人物。误会一步步升级，每个人都有自己的道理。反转越晚露出来越好。最后一两句要好笑，也让人觉得这家人可爱。
- 中文台词写成 {{"zh": "中文", "text": "英文字幕"}}，最多 {e["characters_per_shot"]} 个字。一集 1–5 句，只放在最要紧或最自然的地方。两个儿子的中文可以说错词，英文字幕按他实际说出的意思写。
- 无声反应镜头：say 里只有停顿，合计 {e["silent"][0]}–{e["silent"][1]} 秒，who 写一个人或 family（全家同框，只能无声）。全片最多 {e["silent_most"]} 个，family 最多 {e["family_most"]} 个，放在笑点后面。
- 关掉声音只看字幕也要看得懂、笑得出来。英文简单，像澳洲普通家庭说话（Mum、brekkie、arvo 可以用，但别堆俚语）。
- 停顿 {{"pause": 秒}} 在 {e["pause"][0]}–{e["pause"][1]} 秒之间，用在笑点前后。每个字符串就是一条字幕，最多 40 个字符左右，更长就拆成几个字符串。
- 不写舞台说明、表情符号、星号和括号。不写拿东西、碰别人、走动；动作只用挑眉、停顿、慢慢转头、眨眼、叹气。'''


def write(day, cfg, idea, notes):
    return f'''# 要做的事
只为下面这一个故事写剧本，写进 scripts/{idea["id"]}.json。不要看别的故事和剧本。
故事：{dump(idea)}

# 剧和人物
{cast()}

# 前情
{before(day)}

# 文件格式
{FORMAT % dict(idea, k=idea["id"], thread=idea.get("thread") or "")}

{craft(cfg)}{told(notes)}'''


def polish(day, cfg, k, notes):
    return f'''# 要做的事
修改 scripts/{k}.json，原地保存，格式不变。
1. 把每个多余的词删掉；两句能合成一句就合。
2. 第一句就进入误会，前 3 秒要让人想看下去。
3. 反转之前不要露出暗示反转的话。
4. 遮住名字也要听得出是谁在说话；不像这个人会说的话就改。
5. 台词改了，镜头的 zh 和 acting 也跟着改；剧情变了，recap 和 change 也跟着改。已经很好的句子不要动。
lead、point_id、kind、scene、thread、twist_kind 不能改。

# 人物
{cast()}

{craft(cfg)}{told(notes)}'''


VERDICT = '''写进 {path}：
{{"verdict": "pass 或 revise", "summary": "中文，一句话", "issues": [{{"severity": "blocker | major | minor", "where": "镜头编号", "detail": "中文：哪里不对，怎样改"}}]{more}}}
blocker = 不能用；major = 必须改；minor = 可改可不改。有 blocker 或 major 才判 revise。'''


def facts(day, cfg, k):
    return f'''# 要做的事
独立检查剧本 scripts/{k}.json。只检查，不修改它。
1. 雷同：用至少 3 句关键台词或反转实际上网检索。题材相同可以，台词、情节和反转不能相同。
2. 语言和文化：中文台词自然吗，英文字幕的意思对吗？澳洲的说法、学校和习俗准确吗？华人父母和澳洲观众会不会觉得被误解？
3. 冒犯：有没有拿口音、外貌、身材、种族、宗教、性别、疾病或某个国家开玩笑？是不是把父母写成刻板印象？两边是否都被善意对待？
4. 孩子：两个儿子 13 岁和 8 岁，他们的台词和情节合适吗？有没有羞辱、体罚、恋爱或危险行为？
5. 前后一致：人物和剧情与下面的前情有没有矛盾？recap 和 change 写得对吗？
6. 平台：有没有粗话、性暗示、真人、品牌，或会被限流的词？

# 人物
{cast()}

# 前情
{before(day)}

''' + VERDICT.format(path=f'verdicts/facts-{k}.json', more=', "searched": ["实际检索的词"], "similar": ["相似内容的网址，没有就空"]')


def verdict_problems(day, name, where=None):
    v = get(day, f'verdicts/{name}.json')
    if not isinstance(v, dict) or v.get('verdict') not in ('pass', 'revise') or not isinstance(v.get('issues'), list) or not all(isinstance(i, dict) and i.get('severity') in ('blocker', 'major', 'minor') and text_of(i.get('detail'), 1, 1500) for i in v['issues']):
        return [f'verdicts/{name}.json 要有 verdict（pass 或 revise）和 issues（severity、where、detail）']
    hard = any(i['severity'] in ('blocker', 'major') for i in v['issues'])
    if hard != (v['verdict'] == 'revise'):
        return ['有 blocker 或 major 问题时判 revise，没有时判 pass']
    if where and (bad := [i.get('where') for i in v['issues'] if i['severity'] != 'minor' and i.get('where') not in where]):
        return [f'where 只能写一个镜头编号（{"、".join(where)}），不能写 {bad[0]}']
    if name.startswith('facts-') and (not isinstance(v.get('searched'), list) or len(v['searched']) < 3):
        return ['searched 要列出至少 3 个实际检索过的词']
    return []


TASTE = '''写进 {path}：
{{"about": "中文，这家人在误会什么；没看出来就写“没看懂”", "funny": [{{"shot": "s02", "why": "中文，为什么笑"}}], "lost": [{{"shot": "s05", "why": "中文，哪里没懂"}}], "last_line": "中文，最后一句好笑或动人在哪里；没看懂就写“没看懂”", "more": "中文，想不想看下一集，为什么", "understood": true, "laugh": 3, "share": false, "scroll_away": "最想划走的镜头编号，没有就写空"}}
laugh 是 1–5：1 没笑，3 嘴角动了，5 笑出声。understood：误会和最后一句都看懂了才写 true。'''


def taste(script):
    return f'''# 要做的事
下面是一条竖屏短片的全部字幕。你不懂中文，也没有看过它的任何说明。像刷手机一样从头读一遍，然后如实回答。不要打开任何别的文件。

{plain(script)}

''' + TASTE.format(path='taste.json')


def watch(seconds):
    return f'''# 要做的事
frames/ 里是一条 {seconds:.0f} 秒竖屏短片的画面，按顺序放在 sheet-01.jpg、sheet-02.jpg … 里，每一格写着时间，字幕就在画面上。你没有看过它的任何说明。逐张打开，像刷手机一样从头看到尾，然后如实回答。不要打开别的文件。

''' + TASTE.format(path='taste.json')


def taste_problems(where, ids):
    d = read_json(where / 'taste.json')
    if not isinstance(d, dict) or not all(text_of(d.get(k)) for k in ('about', 'last_line')) or not isinstance(d.get('understood'), bool) or d.get('laugh') not in (1, 2, 3, 4, 5):
        return ['taste.json 要有 about、last_line、understood（true 或 false）和 laugh（1–5）']
    for k in ('funny', 'lost'):
        if not isinstance(d.get(k), list) or not all(isinstance(x, dict) and x.get('shot') in ids and text_of(x.get('why')) for x in d[k]):
            return [f'{k} 的每一项要有 shot（镜头编号）和 why']
    return []


def rank(day, cfg, good, notes):
    n = len(good)
    return f'''# 要做的事
这些剧本通过了检查：{'、'.join(good)}。读 scripts/ 里的剧本、tastes/ 里试看观众的反应和 verdicts/facts-*.json，从最好的到最差的排好。只有第 1 名会给 Phil 看，Phil 不想用才看下一个。写进 rank.json：
{{"order": [{{"id": "{good[0]}", "why": "中文，一两句：哪里好笑、适合谁", "worry": "中文，最担心的一点"}}]}}
- {n} 个都要排进去，最好的在前。没看懂的、要解释才好笑的排在后面。
- 看重：前 3 秒、反转是否意外、四个人是不是像真的一家人、只看字幕能不能笑、看完想不想看下一集。{told(notes)}'''


def rank_problems(day, cfg, good):
    d = get(day, 'rank.json')
    rows, n = d.get('order') if isinstance(d, dict) else None, len(good)
    if not isinstance(rows, list) or len(rows) != n or len({x.get('id') for x in rows}) != n or not {x.get('id') for x in rows} <= set(good) or not all(text_of(x.get('why')) and text_of(x.get('worry')) for x in rows):
        return [f'rank.json 的 order 要有 {n} 个不同的剧本，只能从 {"、".join(good)} 里选，都写 why 和 worry']
    return []


def fit(day, cfg, trouble, notes):
    return f'''# 要做的事
Phil 同意的剧本 script.json 用真实配音读过，有下面的问题。只改必要的地方，原地保存，格式不变：
{chr(10).join('- ' + t for t in trouble)}
- 太短：先加长笑点前后的停顿，再考虑补一句真正好笑的话。太长：先删词。
- 读音不对：给那一句加 "read"（让配音读对的写法，中文句子用中文写同音字）；英文句子写成 {{"text": "字幕上的原话", "read": "…"}}。太快或太慢加 "rate": "slow" 或 "fast"。短问句听起来不像提问时加 "rise": 8（抬高句尾，0–9）。
- 其他台词一字不改。

{craft(cfg)}{told(notes)}'''


# ---------------------------------------------------------------- J7, J8: pictures

def board(day, cfg, notes):
    s = get(day, 'script.json')
    talk = list(dict.fromkeys(x['who'] for x in scripts.shots(s) if x['who'] != 'family'))
    return f'''# 要做的事
为 script.json 的每个镜头写分镜，写进 board.json：
{{"sides": {{{', '.join(f'"{w}": "{config("series")["people"][w]["side"]}"' for w in talk)}}}, "shots": [{{"id": "s01", "size": "medium close-up", "look": "other", "face": "a pleading, serious face, eyebrows slightly raised in the middle, lips pressed", "motion": "He speaks with great seriousness, a slow blink, a small firm nod at the end.", "take": 1}}]}}
- sides：这一集每个出镜的人朝画面哪一边说话（left 或 right），整集不变。说话最多的两个人要一左一右，像面对面坐着；上面是建议，可以改。
- 镜头和顺序与剧本完全一致：{'、'.join(x['id'] for x in scripts.shots(s))}
- size：medium close-up 或 close-up；who 是 family 的镜头写 family。笑点、反应和真心话用 close-up。两种都要用。
- look：other（看着家人说，程序按 sides 定方向）或 camera（看镜头，只用在无奈地看观众那一下，全片最多 4 个）。family 写 camera。
- face：英文，20–300 个字符，只写这个镜头开口前一瞬间的表情：眉毛、眼睛、嘴。要在手机小屏幕上也看得出来，但像真人，不做鬼脸；不写皱眉、皱额头和 eyebrows pulled together，会画出很深的皱纹。无声镜头和 family 镜头写反应的表情，嘴要闭着，不写张嘴、大笑、吸气，不然像有人说话却没有声音。
- motion：英文，20–400 个字符，表情怎样变化、头怎样小幅移动。和剧本的 acting、停顿对应。无声镜头只写表情变化，不说话。
- 一个人的镜头里永远只有这一个人。face 和 motion 里不要提到别人、名字、手、道具、眼泪，一提到就会被画出来。爸爸和两个儿子用 He，妈妈用 She，不写年龄和 boy、kid 一类的词。family 镜头以 All four 开头，写四个人共同的表情。
- 长相、衣服、场景、光线和构图由程序固定，不要写。
- take：平时写 1。画面要重画但描述没有错时，加 1。{told(notes)}'''


OPEN = re.compile(r'(?i)\b(open(s|ed|ing)?[ -]mouth(ed|s)?|mouths? (slightly |wide |half |falls? |drops? |hangs? )*open|jaws? (drop|drops|dropped|falls?|hangs?)|gasp\w*|laugh\w*|shout\w*)\b')


def board_problems(day):
    d, lines, out = get(day, 'board.json'), scripts.shots(get(day, 'script.json')), []
    ids, people = [x['id'] for x in lines], {x['who'] for x in lines} - {'family'}
    rows = d.get('shots') if isinstance(d, dict) else None
    if not isinstance(rows, list) or [x.get('id') for x in rows if isinstance(x, dict)] != ids:
        return ['board.json 的 shots 要按顺序包含每个镜头：' + '、'.join(ids)]
    sides = d.get('sides')
    if not isinstance(sides, dict) or set(sides) != people or not set(sides.values()) <= {'left', 'right'}:
        return ['sides 要写每个出镜的人朝 left 还是 right：' + '、'.join(sorted(people))]
    if len(people) > 1 and len(set(sides.values())) < 2:
        out.append('sides 里要有人朝左，也有人朝右')
    if sum(x.get('look') == 'camera' for x, l in zip(rows, lines) if l['who'] != 'family') > 4:
        out.append('一个人看镜头的最多 4 个')
    for x, l in zip(rows, lines):
        if l['who'] == 'family':
            if (x.get('size'), x.get('look')) != ('family', 'camera') or not str(x.get('face')).startswith('All four') or not str(x.get('motion')).startswith('All four'):
                out.append(f'{x["id"]} 是全家同框：size 写 family，look 写 camera，face 和 motion 以 All four 开头')
        if not scripts.said(l) and (m := OPEN.search(f'{x.get("face")} {x.get("motion")}')):
            out.append(f'{x["id"]} 没有台词，嘴要闭着，不能写「{m[0]}」')
        if l['who'] != 'family' and x.get('size') not in ('medium close-up', 'close-up'):
            out.append(f'{x["id"]} 的 size 只能是 medium close-up 或 close-up')
        if x.get('look') not in ('camera', 'other'):
            out.append(f'{x["id"]} 的 look 只能是 camera 或 other')
        if type(x.get('take', 1)) is not int or not 1 <= x.get('take', 1) <= 99:
            out.append(f'{x["id"]} 的 take 是 1–99 的整数')
        for k, most in (('face', 300), ('motion', 400)):
            out += media.described(f'{x["id"]} 的 {k}', x.get(k), 20, most)
            if m := OTHERS.search(str(x.get(k) or '')):
                out.append(f'{x["id"]} 的 {k} 不能提到「{m[0]}」，它会被画出来')
    if len({x.get('size') for x in rows} - {'family'}) < 2:
        out.append('两种 size 都要用')
    return out[:12]


SEEN = '''- 是不是 cast/ 里的同一个人：脸型、五官、发型、年龄、衣服
- 脸和眼睛有没有变形；有没有多出来的人、手、肩膀或影子
- 眼神方向对不对：look 是 camera 的看镜头；look 是 other 的，按 board.json 的 sides 看画面左边或右边
- family 镜头：正好四个人，从左到右是爸爸、妈妈、大儿子、小儿子，只有爸爸戴眼镜，两个孩子的年龄看着是 13 岁和 8 岁
- 每个人都穿着定妆图里的整套衣服，在海滩也一样；两个孩子穿着得体、表情自然。衣服少了、露出身体，或者背景里有看得清的陌生人，一律判 blocker（市集远处模糊的行人可以）'''


def keycheck(day, cfg):
    return f'''# 要做的事
视频最费时间，所以先检查每个镜头的第一张图。逐张打开 keys/s01.png 等全部图片，并打开 keys/cast-*.png 定妆图对照，再看 board.json 和 script.json。
{SEEN}
- 表情和 board.json 的 face 是否相符，在手机小屏幕上看得出来吗
- 眼睛大约在画面上方三分之一处，脸不贴边，胸口的位置能放字幕而不遮脸（字幕在画面高度 61%–73% 处）
- 场景和光线前后一致，没有可读的文字、商标
''' + VERDICT.format(path='verdicts/keycheck.json', more='')


def screen(day, cfg):
    return f'''# 要做的事
审查做好的短片。frames/ 里是成片画面：每个镜头的开头、中间和结尾各一张，按顺序拼在 sheet-01.jpg、sheet-02.jpg … 里，每格写着镜头编号和时间。逐张打开，并对照 keys/cast-*.png、script.json 和 board.json；report.json 是程序测量的结果。
{SEEN}
- 同一个镜头从头到尾，脸有没有越变越不像
- 字幕和台词一致，没有遮住嘴，没有超出画面
- 表演和 acting 是否相符
只有观众会注意到的问题才判 major。你听不到声音，不要评价声音。
''' + VERDICT.format(path='verdicts/screen.json', more='')


# ---------------------------------------------------------------- J10, J11: what the program made, before it becomes the film

def takes(day, cfg):
    return f'''# 要做的事
真人镜头刚生成好，还没有合成。takes/ 里每个镜头有开头、中间和结尾三格，按顺序拼在 sheet-01.jpg、sheet-02.jpg … 里，每格写着镜头编号。逐张打开，对照 keys/<镜头>.png（它的首帧）和 keys/cast-*.png。
找出必须重拍的镜头，写进 takes.json：
{{"retakes": [{{"shot": "s05", "why": "中文，哪里坏了"}}], "summary": "中文，一句话"}}
- 要重拍：脸或眼睛变形、变成另一个人、多出手或别的人、衣服少了或变了、画面突然跳动、结尾变糊、明显看错方向。
- 不要重拍：正常的眨眼、说话时的嘴形、头发轻微变化、只是表情不够强。
- 每个镜头重拍要 2 分钟左右。没有坏的就写空列表。
'''


def takes_problems(day, ids):
    d = get(day, 'takes.json')
    rows = d.get('retakes') if isinstance(d, dict) else None
    if not isinstance(rows, list) or not text_of(d.get('summary')) or not all(isinstance(x, dict) and x.get('shot') in ids and text_of(x.get('why')) for x in rows) or len({x['shot'] for x in rows}) != len(rows):
        return ['takes.json 要有 retakes（每项有 shot 和 why，镜头不重复）和 summary']
    return []


def cuttable(day):
    """Sentences that are long enough to appear in two parts."""
    return [dict(shot=s['id'], line=k, text=text, seconds=round(b - a, 2)) for s in get(day, 'timing.json')['shots'] for k, (a, b, text) in enumerate(s['lines']) if not (s.get('zh') or {}).get(str(k)) and len(text.split()) >= 4 and b - a >= 1.2]


def cut(day, cfg, rows, notes):
    return f'''# 要做的事
字幕默认整句一起出现。有些句子的笑点在后半句，整句出现会让观众先看到答案。读 script.json，从下面的句子里挑出需要断开的，写进 edit.json：
{{"cuts": [{{"shot": "s02", "line": 0, "parts": ["Translation:", "we will never meet again."]}}]}}
- 各段按顺序连起来要和原句一字不差，标点也一样。分 2–3 段，每段至少说 0.5 秒。
- 只断真正需要的句子；不需要断的不写。没有就写空列表。

可以断的句子（seconds 是说这句话的时间）：
{dump(rows)}{told(notes)}'''


def cut_problems(day, rows):
    import film
    d, c = get(day, 'edit.json'), config()['subtitle']
    cuts = d.get('cuts') if isinstance(d, dict) else None
    if not isinstance(cuts, list) or not all(isinstance(x, dict) and isinstance(x.get('parts'), list) and all(text_of(p) for p in x['parts']) for x in cuts):
        return ['edit.json 要有 cuts，每项有 shot、line 和 parts']
    out, known = [], {(x['shot'], x['line']): x for x in rows}
    for x in cuts:
        r, name = known.get((x.get('shot'), x.get('line'))), f'{x.get("shot")} 第 {x.get("line")} 句'
        if not r:
            out.append(f'{name} 不在可以断的句子里')
        elif not 2 <= len(x['parts']) <= 3 or ' '.join(x['parts']).split() != r['text'].split():
            out.append(f'{name} 的各段连起来要和原句一字不差，分 2–3 段')
        elif min(b - a for a, b, _ in film.cut((0, r['seconds'], r['text']), x['parts'])) < .5:
            out.append(f'{name} 有一段不到 0.5 秒')
        elif not all(film.fit(p, c['size'], c['width'], c['stroke'])[1] for p in x['parts']):
            out.append(f'{name} 有一段太长，放不进两行')
    return out + (['同一句只能写一次'] if len({(x.get('shot'), x.get('line')) for x in cuts}) != len(cuts) else [])


# ---------------------------------------------------------------- J9

def posts(day, cfg, notes):
    s = config('series')
    return f'''# 要做的事
这是情景剧 {s["series"]} 的第 {scripts.number(day)} 集。读 script.json，写发布文案，写进 posts.json：
{{"youtube": {{"title": "英文，最多 70 个字符", "text": "英文", "tags": ["3–8 个，不带 #"]}}, "social": {{"text": "英文，最多 265 个字符，含 2–4 个 #话题"}}, "question": "英文，一个容易回答的问题", "zh": "中文，给 Phil 看：这一集讲什么、误会在哪里"}}
- 标题说清看点，不剧透反转。不全大写，不用“你一定会笑”之类的话。youtube.text 第一行写 {s["series"]}, Episode {scripts.number(day)}.
- youtube.text 和 social.text 都要包含 question 里的问题，并写明 AI-generated people and voices。social.text 再写一句 More on the YouTube channel PL&RS.
- 问题问观众自己家里的事，不问孩子的长相和隐私。
- 短片本身就是完整的一集，不要写 full episode。{told(notes)}'''


def posts_problems(day):
    p = get(day, 'posts.json')
    y, s = (p.get('youtube'), p.get('social')) if isinstance(p, dict) else (None, None)
    if not isinstance(y, dict) or not isinstance(s, dict) or not text_of(y.get('title'), 8, 70) or not text_of(y.get('text'), 20, 1500) or not text_of(s.get('text'), 20, 265) or not text_of(p.get('question'), 5, 150) or not text_of(p.get('zh')):
        return ['posts.json 要有 youtube（title 8–70 字符、text、tags）、social（text 20–265 字符）、question 和 zh']
    out, every = [], ' '.join((y['title'], y['text'], s['text']))
    if not isinstance(y.get('tags'), list) or not 3 <= len(y['tags']) <= 8 or not all(text_of(t, 2, 30) and '#' not in t for t in y['tags']):
        out.append('youtube.tags 要有 3–8 个，不带 #')
    for name, t in (('youtube.text', y['text']), ('social.text', s['text'])):
        if 'ai-generated people and voices' not in t.lower():
            out.append(f'{name} 要写明 AI-generated people and voices')
        if p['question'].strip().lower() not in t.lower():
            out.append(f'{name} 要包含 question 里的问题')
    if config('series')['series'] not in y['text']:
        out.append(f'youtube.text 第一行要写 {config("series")["series"]}, Episode 集数')
    if 'PL&RS' not in s['text']:
        out.append('social.text 要写 More on the YouTube channel PL&RS.')
    if re.search(r'full episode', every, re.I):
        out.append('不要写 full episode')
    if re.search(r'ozatlas', every, re.I):
        out.append('不要提 OzAtlas')
    if re.search(r'[\u3400-\u9fff]', every):
        out.append('文案要用英文')
    return out
