"""Append-only events, Markdown view. Python 3.9+, no network or packages."""
import argparse
import datetime as dt
import html
import json
import os
from pathlib import Path
import re
import sys
import tempfile

MARK = "\n<!-- ai-vision-log/v1 -->\n"
TAIL = "\n```\n</details>\n"
OPEN = "<details>\n<summary>完整记录 · 每行一个事件</summary>\n\n```jsonl\n"
FIELDS = {
    'progress': 'topic evidence next',
    'ask': 'prompt rubric',
    'answer': 'qid response result feedback',
    'review': 'qid note',
    'regrade': 'attempt result feedback',
}
RESULTS = ('正确', '部分正确', '错误', '未判定')
def require(ok, reason):
    if not ok:
        raise ValueError(reason)

def load(p):
    t = p.read_text(encoding='utf8')
    require(t.count(MARK)==1, '未识别日志或有冲突，不覆盖')
    b = t.split(MARK)[1]
    require(b.startswith(OPEN) and b.endswith(TAIL), '日志不完整')
    events = [json.loads(s) for s in b[len(OPEN):-len(TAIL)].split('\n') if s]
    require(render(events)==t, '视图有手动变动，先核对并保留修改')
    return events

def state(events):
    ids, qs, attempts, roots, reviews = {}, {}, {}, {}, {}
    progress = None
    last = ''
    for e in events:
        require(isinstance(e,dict), '请用 JSON 对象')
        kind = e.get('kind')
        require(kind in FIELDS, '未知事件')
        eid = e.get('id','')
        require(re.fullmatch('[a-zA-Z0-9_-]{1,80}',eid) and eid not in ids,'ID 无效或重复')
        date = dt.date.fromisoformat(e['date']).isoformat()
        require(date==e['date'], '日期用 YYYY-MM-DD')
        last = max(last,date)
        require(type(e['lesson']) is int and 1<=e['lesson']<=72, '讲号须为 1–72')
        for field in FIELDS[kind].split():
            require(isinstance(e.get(field),str) and e[field].strip(), '缺少 '+field)
        ids[eid]=e
        if kind=='progress':
            progress=e
        elif kind=='ask':
            parent=e.get('parent')
            require(not parent or parent in qs,'复测需关联已有原题')
            roots[eid]=roots[parent] if parent else eid
            qs[eid]=e
        elif kind in ('answer','review'):
            q=e['qid']
            require(q in qs and qs[q]['lesson']==e['lesson'], '核对题号与讲号')
            if kind=='review':
                reviews.setdefault(roots[q],[]).append(e)
            else:
                attempts[eid]=dict(e)
        elif kind=='regrade':
            a=attempts.get(e['attempt'])
            require(a and a['lesson']==e['lesson'], '找不到原作答')
            a.update({k:e.get(k) for k in ['result','feedback','cause','fix','score','out_of']})
            a['regraded']=eid
        if kind in ('answer','regrade'):
            require(e['result'] in RESULTS, '判定不合法')
            if e['result'] in ('部分正确','错误'):
                require(all(isinstance(e.get(k),str) and e[k].strip() for k in ('cause','fix')), '请写错因与改法')
            if 'score' in e or 'out_of' in e:
                require(e['result']!='未判定' and all(type(e.get(k)) in (int,float) for k in ('score','out_of')) and 0<=e['score']<=e['out_of'] and e['out_of']>0,'核对得分与满分')
    require(progress, '请添加 progress')
    first, wrong, tried = {}, {}, set()
    for a in attempts.values():
        q=a['qid']
        tried.add(q)
        root=roots[q]
        if a['result']=='未判定':
            continue
        if q==root:
            first.setdefault(q,a['result'])
        if a['result']!='正确':
            wrong[root]={'last_error':a,'status':'待复测'}
        elif root in wrong and a.get('independent') is True and q!=root and qs[q]['prompt'].strip()!=qs[root]['prompt'].strip():
            wrong[root]['status']='变式已通过'
    return dict(progress=progress,updated=last,questions=qs,attempts=attempts,roots=roots,
                reviews=reviews,wrong=wrong,pending=[q for q in qs if q not in tried],
                undecided=[a['id'] for a in attempts.values() if a['result']=='未判定'],
                first_correct=list(first.values()).count('正确'),first_total=len(first))

def safe(t):
    return html.escape(str(t),quote=False).replace('\\','\\\\').replace('`','\\`').replace('[','\\[').replace('|','\\|').replace('\r','').replace('\n','<br>')

def render(events):
    s=state(events)
    p=s['progress']
    qs=s['questions']
    active=[q for q,v in s['wrong'].items() if v['status']=='待复测']
    score=f"{s['first_correct']}/{s['first_total']}" if s['first_total'] else '暂无已判分原题'
    lines=['# 人工智能学习进度','',f"第 {p['lesson']:02d} 讲 · {safe(p['topic'])}　｜　更新于 {s['updated']}",'',
           '**上次学到**　'+safe(p['evidence']),'','**下次从这里继续**　'+safe(p['next']),'',
           '## 练习概况','',f"已出 {len(qs)} 题，作答 {len(s['attempts'])} 次，待答 {len(s['pending'])} 题，待判 {len(s['undecided'])} 次，待复测 {len(active)} 题。",'',
           f'原题首次答对　{score}。变式与重答单独保留。','']
    if s['pending']:
        for preview,heading in [(False,'待答题'),(True,'预习题 · 到对应内容再答')]:
            rows=['- '+q+'　'+safe(qs[q]['prompt']) for q in s['pending'] if bool(qs[q].get('preview'))==preview]
            if rows:lines+=['## '+heading,'']+rows+['']
    lines+=['## 错题与复测','']
    if not s['wrong']:
        lines+=['目前没有已判定的错题。','']
    for root,w in reversed(list(s['wrong'].items())):
        a=w['last_error']
        lines += [f"### {root} · {w['status']}",'',safe(qs[root]['prompt']),'',
                  '最近误答（'+a['qid']+'）　'+safe(a['response']),'',
                  '原因　'+safe(a['cause']),'','改法　'+safe(a['fix']),'']
        for r in s['reviews'].get(root,[]):
            lines += [r['date']+'　'+safe(r['note']),'']
    lines+=['## 测试记录','']
    if not qs:
        lines+=['新题在出题时登记，收到答案后再评。','']
    for q,t in reversed(list(qs.items())):
        lines+=[f"### {q} · 第 {t['lesson']:02d} 讲"+(' · 复测 '+t['parent'] if t.get('parent') else ''),'',safe(t['prompt']),'']
        for a in s['attempts'].values():
            if q!=a['qid']:continue
            mark=a['result']+(f" {a['score']}/{a['out_of']}" if a.get('score') is not None else '')
            lines += [f"- {a['date']}　{a['id']}　{mark}　"+safe(a['response']),
                      '  - '+safe(a['feedback'])+('（已更正）' if a.get('regraded') else '')]
            if a.get('fix'):lines+=['  - '+safe(a['cause'])+'　'+safe(a['fix'])]
        lines+=['']
    lines+=['## 学习足迹','']
    for e in reversed(events):
        if e['kind']=='progress':
            lines+=[f"- {e['date']} · 第 {e['lesson']:02d} 讲　"+safe(e['evidence'])+'　下次　'+safe(e['next'])]
            if e.get('archive'):lines += ['','<details>','<summary>建档时的原始笔记</summary>','',e['archive'].rstrip(),'','</details>','']
    log='\n'.join(json.dumps(e,ensure_ascii=False,separators=(',',':'),allow_nan=False).replace('<','\\u003c').replace('>','\\u003e').replace('`','\\u0060').replace('\u2028','\\u2028').replace('\u2029','\\u2029') for e in events)
    return '\n'.join(lines)+'\n'+MARK+OPEN+log+TAIL

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('action',choices=['new','add','status','mistakes','history','check'])
    ap.add_argument('journal',type=Path)
    ap.add_argument('--qid')
    args=ap.parse_args()
    p=args.journal
    if args.action=='new':
        require(not p.exists(), '文件已存在，用 add')
        events=[]
    else:
        events=load(p)
    if args.action in ('new','add'):
        old=list(events)
        seen={x['id']:x for x in events}
        for line in sys.stdin:
            if not line.strip():continue
            e=json.loads(line)
            if e['id'] in seen:
                require(e==seen[e['id']], '同 ID 内容不符，不覆盖')
            else:
                events.append(e)
                seen[e['id']]=e
        view=render(events)
        if events!=old:
            with tempfile.NamedTemporaryFile('w',encoding='utf8',dir=p.parent,delete=False) as f:
                f.write(view)
                temp=Path(f.name)
            try:
                require(load(temp)==events,'写入验证失败')
                if args.action=='new':
                    os.link(temp,p)
                else:
                    require(load(p)==old,'有并发更改，请重新合并')
                    os.replace(temp,p)
            finally:
                temp.unlink(missing_ok=True)
    s=state(events)
    if args.action=='history':
        if args.qid:
            root=s['roots'][args.qid]
            qids={k for k,v in s['roots'].items() if v==root}
            aids={k for k,a in s['attempts'].items() if a['qid'] in qids}
            events=[e for e in events if e['id'] in qids or e.get('qid') in qids or e.get('attempt') in aids]
        result=events
    elif args.action=='mistakes':
        result={k:dict(w,question=s['questions'][k],reviews=s['reviews'].get(k,[])) for k,w in s['wrong'].items()}
    elif args.action=='check':
        result={'events':len(events),'checked':True}
    else:
        result={k:s[k] for k in ('updated','progress','pending','undecided','first_correct','first_total')}
        result['questions_count']=len(s['questions'])
        result['attempts_count']=len(s['attempts'])
        result['preview']=[q for q in s['pending'] if s['questions'][q].get('preview')]
        result['pending']=[q for q in s['pending'] if q not in result['preview']]
        result['progress']={k:v for k,v in s['progress'].items() if k!='archive'}
        result['retest']=[q for q,w in s['wrong'].items() if w['status']=='待复测']
    print(json.dumps(result,ensure_ascii=False,indent=2))

if __name__=='__main__':
    try:main()
    except (KeyError,TypeError,ValueError,OSError) as e:sys.exit('未保存，请核对输入或版本。'+str(e))
