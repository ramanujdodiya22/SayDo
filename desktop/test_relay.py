import relay as r, unittest, json, base64
from cryptography.exceptions import InvalidTag

class Tests(unittest.TestCase):
    def setUp(self):
        self.s=r.pair('SAYDO1:project:sd'+'x'*30+':'+base64.urlsafe_b64encode(bytes(range(32))).decode().rstrip('=')+':QQ:p:Qg')
        self.phone=dict(self.s,device='phone')
        self.t=dict(id='a',title='Milk',project='p',notes='keep me',done=False)
        self.sent=[]
        self.events=[]
    def io(self,path,body=None):
        if body:
            self.sent.append(r.unpack(self.phone,body))
            return b''
        return b'\n'.join(self.events)
    def push(self,ops,kind='ops'):
        self.events.append(json.dumps(dict(id=str(len(self.events)),event='message',topic=self.s['topic'],message=r.seal(self.phone,dict(type=kind,ops=ops)).decode())).encode())
    def test_live(self):
        self.push({'t:a':self.t,'p:p':{},'t:b':dict(self.t,id='b',project='q')},'full')
        r.sync(self.s,self.io)
        self.assertEqual(self.s['tasks'],{'t:a':self.t})
        r.queue(self.s,dict(self.t,done=True))
        r.sync(self.s,self.io)
        self.assertEqual([m['type'] for m in self.sent],['want','ops'])
        self.assertEqual(self.sent[-1]['ops'],{'t:a':dict(self.t,done=True)})
        self.push({'t:a':None})
        r.sync(self.s,self.io)
        self.assertFalse(self.s['tasks'])
    def test_conflict(self):
        self.push({'t:a':self.t},'full')
        r.sync(self.s,self.io)
        r.queue(self.s,dict(self.t,title='Bread'))
        self.push({'t:a':dict(self.t,title='Tea')})
        self.assertIn('Conflict',r.sync(self.s,self.io))
        self.assertEqual(len(self.sent),1)
        self.assertIn('t:a',self.s['pending'])
    def test_offline(self):
        r.queue(self.s,self.t)
        with self.assertRaises(OSError):
            r.sync(self.s,lambda *a: (_ for _ in ()).throw(OSError()))
        self.assertIn('t:a',self.s['pending'])
        self.push({'p:p':{}},'full')
        r.sync(self.s,self.io)
        self.assertFalse(self.s['pending'])
    def test_auth(self):
        data=bytearray(base64.b64decode(r.seal(self.s,{})))
        data[-1]^=1
        with self.assertRaises(InvalidTag):r.unpack(self.s,base64.b64encode(data))
    def test_bad_invite(self):
        with self.assertRaises(ValueError):r.pair('not an invite')
    def test_wait_for_full(self):
        r.queue(self.s,self.t)
        r.sync(self.s,self.io)
        self.assertEqual([m['type'] for m in self.sent],['want'])
