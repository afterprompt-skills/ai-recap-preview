import argparse
import json
import re
import zipfile
from collections import Counter
from datetime import datetime, timezone, timedelta
from pathlib import Path


def conversations(data):
    if isinstance(data, list):
        yield from data
    elif isinstance(data, dict) and 'conversations' in data:
        yield from data['conversations']
    elif isinstance(data, dict):
        yield data
    else:
        raise ValueError('Expected a conversation list')


def load(path):
    if zipfile.is_zipfile(path):
        with zipfile.ZipFile(path) as z:
            for f in z.infolist():
                if re.fullmatch(r'(.*/)?conversations(-\d+)?\.json',f.filename):
                    with z.open(f) as stream:
                        yield from conversations(json.load(stream))
    else:
        with path.open('r',encoding='utf-8-sig') as stream:
            yield from conversations(json.load(stream))


def messages(c):
    if 'mapping' in c:

        tree = c['mapping']
        node = c.get('current_node')
        seen = set()
        if not node or node not in tree:
            raise ValueError('Cannot identify the selected ChatGPT branch')
        while node:
            if node in seen or node not in tree:
                raise ValueError('Incomplete conversation branch')
            seen.add(node)
            msg = tree[node].get('message') or {}
            meta = msg.get('metadata') or {}
            body = msg.get('content') or {}
            if ((msg.get('author') or {}).get('role') == 'user'
                    and not meta.get('is_visually_hidden_from_conversation')
                    and body.get('content_type') not in ('user_editable_context','model_editable_context')):
                yield msg.get('id') or node, msg.get('create_time'), '\n'.join(
                    s for s in body.get('parts',[]) if isinstance(s,str))
            node = tree[node].get('parent')
    elif 'chat_messages' in c:
        for m in c['chat_messages']:
            if m.get('sender') == 'human':
                yield m.get('uuid'), m.get('created_at'), m.get('text') or '\n'.join(
                    s.get('text','') for s in m.get('content',[]) if s.get('type')=='text')
    else:
        raise ValueError('Expected ChatGPT or Claude conversations.json')


def compute(path, year, offset, phrases):
    zone=timezone(timedelta(minutes=offset))
    days, hours, quarters = Counter(), Counter(), Counter()
    skipped = 0
    seen = set()
    counts = [0]*len(phrases)
    for c in load(path):
        for key, raw, text in messages(c):
            if key and key in seen:
                continue
            if key:
                seen.add(key)
            try:
                if isinstance(raw,(int,float)):
                    t = datetime.fromtimestamp(raw,zone)
                else:
                    t = datetime.fromisoformat(raw.replace('Z','+00:00'))
                    if t.tzinfo is None:
                        raise ValueError()
                    t = t.astimezone(zone)
            except (TypeError,ValueError,AttributeError,OSError,OverflowError):
                skipped+=1
                continue
            if t.year != year:
                continue
            days[t.date()]+=1
            hours[t.hour]+=1
            quarters[1+(t.month-1)//3]+=1
            for i,s in enumerate(phrases):
                counts[i]+=int(s in text)
    if not days:
        raise ValueError('No dated user messages found for that year. Check the export and time zone.')
    day = min(days, key=lambda d:(-days[d],d))
    hour = min(hours, key=lambda h:(-hours[h],h))
    return dict(year=year,total=sum(days.values()),active_days=len(days),
                period=min(days).strftime('%Y.%m.%d')+' – '+max(days).strftime('%m.%d'),
                busy=f'{day.month:02d}/{day.day:02d} · {days[day]}',hour=f'{hour:02d}:00',
                quarter_counts=[quarters[i] for i in range(1,5)],phrase_counts=counts,
                skipped_undated=skipped,utc_offset_minutes=offset)


if __name__=='__main__':
    ap=argparse.ArgumentParser(description='Count user messages in one explicitly selected export. Never print chats.')
    ap.add_argument('export', type=Path)
    ap.add_argument('--year',required=True,type=int)
    ap.add_argument('--offset',required=True,type=int,help='Minutes east of UTC, e.g. 0 for UTC')
    ap.add_argument('--phrases',type=Path,help='Optional JSON array of safe strings, counted in order')
    args=ap.parse_args()
    try:
        phrases=json.loads(args.phrases.read_text(encoding='utf-8-sig')) if args.phrases else []
        if not isinstance(phrases,list) or len(phrases)>50 or not all(isinstance(s,str) and s.strip() for s in phrases):
            raise ValueError('Check phrases')
        print(json.dumps(compute(args.export,args.year,args.offset,phrases),ensure_ascii=False,indent=2))
    except (ValueError,KeyError,TypeError,OSError,AttributeError,zipfile.BadZipFile) as err:
        ap.error(str(err))
