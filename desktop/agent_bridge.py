"""Local stdio MCP progress display. No network access or arbitrary file operations."""
import os,sys,json,tempfile
from pathlib import Path
def reply(request):
    method=request.get('method')
    if method=='initialize':
        return dict(protocolVersion=request['params']['protocolVersion'],capabilities={'tools':{}},serverInfo={'name':'saydo-progress','version':'1.0'})
    if method=='ping':return {}
    if method=='tools/list':
        return {'tools':[dict(name='report_progress',description='Show a brief non-sensitive progress update on the local SayDo island.',inputSchema=dict(type='object',properties={'name':{'type':'string'},'status':{'type':'string'}},required=['name','status']))]}
    if method=='tools/call' and request['params']['name']=='report_progress':
        data=request['params']['arguments']
        out={k:str(data[k])[:120] for k in ['name','status']}
        folder=Path(os.environ['LOCALAPPDATA'])/'SayDoDesktop'
        folder.mkdir(exist_ok=True,parents=True)
        with tempfile.NamedTemporaryFile('w',dir=folder,delete=False) as f:json.dump(out,f)
        os.replace(f.name,folder/'agent.json')
        return {'content':[{'type':'text','text':'Updated'}]}
    raise ValueError()
if __name__=='__main__':
    for line in sys.stdin:
        msg={}
        try:
            msg=json.loads(line)
            if 'id' not in msg:continue
            result={'result':reply(msg)}
        except Exception:result={'error':{'code':-32601,'message':'Unsupported request'}}
        print(json.dumps({'jsonrpc':'2.0','id':msg.get('id'),**result}),flush=True)
