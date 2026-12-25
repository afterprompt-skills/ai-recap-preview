import argparse
import base64
import html
import json
import time
import re
from pathlib import Path

ASSETS = Path(__file__).resolve().parents[1] / 'assets'


def check(ok, field):
    if not ok:
        raise ValueError('Check ' + field)


def string(s, field, limit, lines=1):
    check(isinstance(s, str) and s.strip() and len(s) <= limit and
          len(s.split('\n')) <= lines and not re.search(r'[\x00-\x09\x0b-\x1f]', s), field)
    return s.strip()


def group(d, name, n, width=None):
    a = d[name]
    check(isinstance(a, list) and len(a) == n, name)
    if width:
        check(all(isinstance(row, list) and len(row) == width for row in a), name)
    return a


def fonts():
    css = []
    for file, family, weight, stretch in [
            ('pretendard', 'Pretendard', '100 900', 'normal'),
            ('archivo', 'Archivo', '500 900', '62% 125%'),
            ('black-han-sans', 'Black Han Sans', '400', 'normal')]:
        data = (ASSETS / (file+'.woff2')).read_bytes()
        check(data.startswith(b'wOF2'), file)
        css.append("@font-face{font-family:'%s';font-weight:%s;font-stretch:%s;src:url(data:font/woff2;base64,%s) format('woff2')}" %
                   (family, weight, stretch, base64.b64encode(data).decode('ascii')))
    return '\n'.join(css)


def render(d):
    yr = d['year']
    check(type(yr) is int and 2000 <= yr <= 2099, 'year')
    fields = {}
    for k, limit in dict(name=8, scope=45, frequency=40, short=14, remark=32,
                         question=82, answer=138, note=40, period=24, keyword=15,
                         typesplit=21, description=67, pair=32).items():
        fields[k] = string(d[k], k, limit, {'typesplit':2,'description':2,'answer':4,'question':3}.get(k,1))
    fields['typename'] = fields['typesplit'].replace('\n',' ')
    fields.update(year=str(yr), nextyear=str(yr+1))
    for k, y in [('yr',yr), ('ny',yr+1)]:
        fields.update({k+str(i): c for i,c in enumerate(str(y))})
    total = d.get('total')
    check(total is None or type(total) is int and 0 < total < 10000000, 'total')
    fields['total'] = format(total, ',') if total else '—'
    for k in ('busy', 'hour'):
        fields[k] = string(d.get(k) or '—', k, 16)
    clock = d.get('clock')
    check(clock is None or isinstance(clock,str) and re.fullmatch(r'(?:[01][0-9]|2[0-3]):[0-5][0-9]',clock), 'clock')
    fields['clock'] = clock or '--:--'
    fields['nightHeading'] = string(d.get('nightHeading') if clock else 'A memorable\nquestion','nightHeading',29,2)
    for i, s in enumerate(group(d,'topics',5)):
        fields['topic'+str(i)] = string(s,'topics',26)
    qs = group(d,'quiz',3,3)
    for title, options, key in qs:
        string(title,'quiz title',36,2)
        check(isinstance(options,list) and len(options)==3 and type(key) is int and 0<=key<=2,'quiz')
        check(len({string(o,'quiz option',15) for o in options})==3,'distinct options')
    fields['quizTitle'] = qs[0][0]
    fields['quizIndex'] = '1 of 3'
    for i,s in enumerate(qs[0][1]):
        fields['choice'+str(i)] = s
    for i,(era,detail) in enumerate(group(d,'eras',4,2)):
        fields['era'+str(i)] = string(era,'era',21)
        fields['eraText'+str(i)] = string(detail,'era detail',36)
    last = float('inf')
    for i,(quote,n) in enumerate(group(d,'phrases',5,2)):
        check(n is None or type(n) is int and 0<n<=last,'phrases in descending order')
        if n is not None:
            last=n
        fields['q'+str(i)] = '"'+string(quote,'phrases',19 if i else 11)+'"'
        count = format(n,',')+'×' if n else '—'
        if i:
            fields['count'+str(i)] = count
        elif n:
            fields['remark'] = count+' · '+fields['remark']
    amounts = []
    for i,(label,n) in enumerate(group(d,'receipt',5,2)):
        fields['item'+str(i)] = string(label,'receipt label',25)
        check(n is None or type(n) is int and -9999<=n<=9999, 'receipt hours')
        amounts.append(n)
        fields['hours'+str(i)] = ('+' if n>=0 else '−')+str(abs(n))+'h' if n is not None else '—'
    check(all(n is None for n in amounts) or None not in amounts,'complete receipt or all null')
    fields['net'] = str(sum(amounts))+'h' if None not in amounts else '—'
    fields['equiv'] = string(d.get('equiv') or 'No time data available','equiv',28)
    for i,(task,tip) in enumerate(group(d,'tasks',3,2)):
        fields['task'+str(i)] = string(task,'task',23,2)
        check(max(map(len,task.split('\n')))<=12,'task line length')
        fields['tip'+str(i)] = string(tip,'tip',40,2)
    data = {k:html.escape(v,quote=False).replace('\n','<br>') for k,v in fields.items()}
    data['createdAt'] = str(time.time_ns() // 1_000_000)
    data['quizJson'] = json.dumps(qs,ensure_ascii=True).replace('<',r'\u003c').replace('>',r'\u003e').replace('&',r'\u0026')
    data['fonts'] = fonts()
    notices = [ASSETS.parent / 'LICENSE', *sorted(ASSETS.glob('*-OFL.txt'))]
    data['licenses'] = '\n'.join(html.escape(f.read_text(encoding='utf-8-sig')) for f in notices)
    src = (ASSETS/'story.html').read_text(encoding='utf8')
    for i,n in enumerate(amounts):
        if n is not None:
            src = re.sub(r'class="[pm]">(?=\{\{hours'+str(i)+r'\}\})',
                         'class="'+('m' if n<0 else 'p')+'">',src)
    if None not in amounts and sum(amounts)<0:
        src = src.replace('Time saved','Extra time').replace('>Credit<','>Debit<')
        data['net'] = str(abs(sum(amounts)))+'h'
    return re.sub(r'\{\{(\w+)\}\}',lambda m:data[m[1]],src)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Render one portable, self-contained AI Recap. Standard library only.')
    parser.add_argument('data',type=Path)
    parser.add_argument('output',type=Path)
    args = parser.parse_args()
    try:
        page = render(json.loads(args.data.read_text(encoding='utf-8-sig')))
        check(args.output.suffix.lower()=='.html','output extension')
        with args.output.open('x',encoding='utf8') as out:
            out.write(page)
    except (ValueError,TypeError,KeyError,OSError) as e:
        parser.error(str(e))
