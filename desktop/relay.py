import base64, json, re, time, uuid
from urllib.request import build_opener, HTTPRedirectHandler, Request
from secrets import token_bytes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

def now():
    return int(time.time()*1000)

def pair(code):
    match = re.search(r'SAYDO1:(mine|project):(sd[a-z0-9]{30}):([A-Za-z0-9_-]{43}):[A-Za-z0-9_-]*:([A-Za-z0-9_-]+):',code)
    if not match:
        raise ValueError('Invalid SayDo invite')
    kind,topic,key,project=match.groups()
    if (kind=='mine') != (project=='-'):
        raise ValueError('Invalid project')
    return dict(topic=topic,key=key,project='' if project=='-' else project,device=str(uuid.uuid4()),since=0,seen=[],tasks={},pending={},want=True,ready=False)

def cipher(s):
    return AESGCM(base64.urlsafe_b64decode(s['key']+'='))

def seal(s,msg):
    iv=token_bytes(12)
    payload=json.dumps(dict(msg,v=1,at=now(),name='Desktop',**{'from':s['device']}),ensure_ascii=False).encode()
    return base64.b64encode(iv+cipher(s).encrypt(iv,payload,None))

def unpack(s,body):
    raw=base64.b64decode(body.strip(),validate=True)
    return json.loads(cipher(s).decrypt(raw[:12],raw[12:],None))

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,*args):
        return None

def fetch(path,body=None):
    headers={'Content-Type':'text/plain'}
    if body and len(body)>3800:
        headers['Filename']='saydo.txt'
    req=Request('https://ntfy.sh/'+path,body,headers)
    with build_opener(NoRedirect).open(req,timeout=12) as conn:
        data=conn.read(8388609)
        if len(data)>8388608:
            raise ValueError('Too large')
        return data

def receive(s,msg):
    if msg.get('from')==s['device'] or msg.get('type') not in ('ops','full'):
        return
    if msg['type']=='full':
        s['tasks'].clear()
        s['ready']=True
    for k,t in msg['ops'].items():
        if not k.startswith('t:'):
            continue
        if t is None:
            s['tasks'].pop(k,None)
        elif k=='t:'+t['id'] and (not s['project'] or t.get('project')==s['project']):
            s['tasks'][k]=t

def queue(s,t):
    k='t:'+t['id']
    base=s['pending'].get(k,{}).get('base',s['tasks'].get(k))
    s['pending'][k]=dict(base=base,value=t)

def sync(s,io=fetch):
    topic=s['topic']
    if s['want']:
        io(topic,seal(s,dict(type='want')))
        s['want']=False
    since=max(1,s['since']-2) if s['since'] else '2m'
    start=int(time.time())
    for line in io(topic+'/json?poll=1&since='+str(since)).splitlines():
        ev=json.loads(line)
        if ev.get('event')!='message' or ev.get('topic')!=topic or ev['id'] in s['seen']:
            continue
        url=ev.get('attachment',{}).get('url')
        if url:
            if not re.fullmatch(r'https://ntfy\.sh/file/[A-Za-z0-9_.-]+',url):
                raise ValueError('Unexpected file URL')
            body=io(url[len('https://ntfy.sh/'):])
        else:
            body=ev['message'].encode()
        receive(s,unpack(s,body))
        s['seen'].append(ev['id'])
        s['seen']=s['seen'][-2000:]
    if s['since'] and start-s['since']>39600:
        s['ready']=False
        s['want']=True
    s['since']=start
    if not s['ready']:
        return 'Waiting for phone'
    for k,p in list(s['pending'].items()):
        current=s['tasks'].get(k)
        if current==p['value']:
            del s['pending'][k]
        elif current!=p['base']:
            continue
        else:
            io(topic,seal(s,dict(type='ops',ops={k:p['value']})))
            s['tasks'][k]=p['value']
            del s['pending'][k]
    return 'Conflict - see menu' if s['pending'] else 'Checked '+time.strftime('%H:%M')
