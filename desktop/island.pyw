import tkinter as tk
from tkinter import simpledialog, messagebox
import os, time, datetime, json, copy, threading, queue, uuid, ctypes
from pathlib import Path
import relay, sys, tempfile
smoke = "--smoke-test" in sys.argv

WIN=os.name=='nt'
if WIN:
    import win32crypt
    ctypes.windll.user32.SetProcessDPIAware()
    handle=ctypes.windll.kernel32.CreateMutexW(None,False,'Local\\SayDoDesktopPrototype')
    if ctypes.windll.kernel32.GetLastError()==183:
        raise SystemExit
folder=Path(os.getenv('LOCALAPPDATA',str(Path.home())))/'SayDoDesktop'
if smoke:
    folder=folder/'smoke'
    folder.mkdir(parents=True,exist_ok=True)
    isolated=tempfile.TemporaryDirectory(dir=folder)
    folder=Path(isolated.name)
file=folder/'state.dat'
from tkinterdnd2 import TkinterDnD
root=TkinterDnD.Tk()
if smoke:
    def report(*args):
        import traceback
        (folder.parent.parent/'failure.txt').write_text(''.join(traceback.format_exception(*args)),encoding='utf8')
        os._exit(1)
    root.report_callback_exception=report
    sys.excepthook=report
root.withdraw()
wide=min(738,root.winfo_screenwidth()-16)
scale=wide/738
root.maxsize(max(738,root.winfo_screenwidth()),max(640,root.winfo_screenheight()))
root.overrideredirect(True)
root.attributes('-topmost',True)
bg='#000000'
white='#f8f8f9'
blue='#95baff'
grey='#aaaeb8'
root.configure(bg=bg)
root.option_add('*Font','{Segoe UI} 10')
state={'tasks':{},'pending':{},'project':''}
if file.exists():
    try:
        state=json.loads(win32crypt.CryptUnprotectData(file.read_bytes(),None,None,None,1)[1])
    except Exception:
        messagebox.showerror('SayDo','Cannot open your saved tasks. The file was left untouched.')
        raise SystemExit
def save():
    if not WIN: return
    folder.mkdir(exist_ok=True)
    tmp=file.with_suffix('.tmp')
    tmp.write_bytes(win32crypt.CryptProtectData(json.dumps(state).encode(),'SayDo',None,None,None,1))
    tmp.replace(file)

opened=False
pinned=False
busy=False
dialog=False
page=0
finished=False
until=0
status='Local only' if 'topic' not in state else 'Checking'
result=queue.Queue()
def tasks():
    return {**state['tasks'],**{k:p['value'] for k,p in state['pending'].items()}}
def lines():
    return sorted(tasks().values(),key=lambda t:(bool(t.get('done')),t.get('dueAt') or 10**16,-t.get('createdAt',0)))
def size(w,h):
    global lastsize
    if lastsize==(w,h):return
    lastsize=(w,h)
    root.geometry('%dx%d+%d+0'%(w,h,(root.winfo_screenwidth()-w)//2))
    if WIN:
        root.update_idletasks()
        api=ctypes.windll.user32
        hwnd=api.GetParent(root.winfo_id()) or root.winfo_id()
        gdi=ctypes.windll.gdi32
        region=gdi.CreateRoundRectRgn(0,-26,w+1,h+1,46 if h>55 else 24,46 if h>55 else 24)
        if not api.SetWindowRgn(hwnd,region,True):
            ctypes.windll.gdi32.DeleteObject(region)
def button(parent,title,fn,color=white):
    return tk.Button(parent,text=title,command=fn,bg=bg,fg=color,activebackground='#30323b',activeforeground=white,relief='flat',bd=0,cursor='hand2',padx=5)
bar=tk.Frame(root,bg=bg)
bar.pack(fill='x',padx=9,pady=4)
logo=tk.Canvas(bar,width=26,height=26,bg=bg,highlightthickness=0)
logo.pack(side='left',padx=3)
logo.create_oval(1,1,25,25,fill='#2f5bea',outline='')
logo.create_rectangle(6,7,20,17,fill='white',outline='')
logo.create_polygon(9,16,9,21,14,16,fill='white')
logo.create_line(9,12,12,15,17,9,fill='#2f5bea',width=2)
menu=button(bar,'•••',lambda:popup(),grey)
menu.pack(side='right')
clock=button(bar,'',lambda:focus(),blue)
clock.pack(side='right')
title=button(bar,'',lambda:pin())
title.pack(side='left',fill='x',expand=True)
panel=tk.Frame(root,bg=bg)
top=tk.Frame(panel,bg=bg)
top.pack(fill='x')
switch=button(top,'Open',lambda:change())
switch.pack(side='left')
button(top,'›',lambda:change(1),grey).pack(side='right')
button(top,'‹',lambda:change(-1),grey).pack(side='right')
timer=button(top,'Focus 25m',lambda:focus(),blue)
timer.pack(side='right')
rows=tk.Frame(panel,bg=bg)
rows.pack(fill='x')
entry=tk.Entry(panel,bg='#292b32',fg=white,insertbackground=white,relief='flat')
entry.pack(fill='x',ipady=6,padx=5,pady=5)
entry.bind('<Return>',lambda e:add())
foot=button(panel,'',lambda:sync(),grey)
foot.pack(fill='x')
prefsfile=folder/'desktop.dat'
prefs={}
if WIN and prefsfile.exists():
    prefs=json.loads(win32crypt.CryptUnprotectData(prefsfile.read_bytes(),None,None,None,1)[1])
def saveprefs():
    if not WIN:return
    folder.mkdir(parents=True,exist_ok=True)
    tmp=prefsfile.with_suffix('.tmp')
    tmp.write_bytes(win32crypt.CryptProtectData(json.dumps(prefs).encode(),'SayDo options',None,None,None,1))
    tmp.replace(prefsfile)
def enabled(k):return prefs.get(k,True)
def window(name):
    global dialog
    dialog=True
    w=tk.Toplevel(root,bg=bg)
    w.title(name)
    w.attributes('-topmost',True)
    w.geometry('+%d+110'%(root.winfo_screenwidth()//2-185))
    w.update_idletasks()
    w.grab_set()
    return w
def close(w):
    global dialog
    w.destroy()
    dialog=False
def notes():
    if dialog:return
    w=window('Quick note · on this PC')
    field=tk.Text(w,width=42,height=10,bg='#26272b',fg=white,insertbackground=white,wrap='word',relief='flat',padx=12,pady=12)
    field.pack(padx=12,pady=12)
    field.insert('1.0',prefs.get('note',''))
    def done(*args):
        prefs['note']=field.get('1.0','end-1c')
        saveprefs()
        close(w)
    button(w,'Save and close   Ctrl+Enter',done,blue).pack(pady=6)
    w.protocol('WM_DELETE_WINDOW',done)
    w.bind('<Control-Return>',done)
    field.focus_force()
def settings():
    if dialog:return
    w=window('SayDo · Settings')
    tk.Label(w,text='Desktop',bg=bg,fg=white,font=('Segoe UI',16,'bold')).pack(anchor='w',padx=20,pady=14)
    button(w,'Keyboard shortcuts',lambda:shortcuts(w),blue).pack()
    for level in ['Best','Balanced','Light','Still']:
        button(w,level,lambda level=level:(prefs.update(level=level),saveprefs(),close(w)),blue if prefs.get('level','Balanced')==level else white).pack()
    for k,label in [('clipboard','Keep clipboard history in memory'),('hover','Expand on hover'),('motion','Animate the notch'),('alerts','Task and focus notifications'),('battery','Battery percentage'),('keys','Global keyboard shortcuts')]:
        flag=tk.BooleanVar(w,value=prefs.get(k,k!="clipboard"))
        def toggle_pref(key=k,v=flag):
            prefs[key]=v.get()
            if key=='clipboard' and not v.get():history.clear()
            saveprefs()
            if key=='keys' and not smoke:register()
            tick(False)
        box=tk.Checkbutton(w,text=label,variable=flag,command=toggle_pref,bg=bg,fg=white,selectcolor='#343942',activebackground=bg,activeforeground=blue)
        box.var=flag
        box.pack(anchor='w',padx=18,pady=5)
    button(w,'Done',lambda:close(w),blue).pack(pady=12)
    w.protocol('WM_DELETE_WINDOW',lambda:close(w))
def capture():
    global page,finished
    if dialog:return
    root.deiconify()
    page=0
    finished=False
    show('Tasks')
    root.lift()
    entry.focus_force()
def shortcuts(w):
    for action,default in [('Capture','SPACE'),('Next track','N'),('Timer','T')]:
        key=simpledialog.askstring(action,'Ctrl + Alt + which letter? SPACE also works.',initialvalue=prefs.get(action,default),parent=w)
        if key is None:break
        key=key.upper().strip()
        if key=='SPACE' or re.fullmatch('[A-Z]',key):prefs[action]=key
    saveprefs()
    register()
def register():
    if WIN and not smoke and hotkey_thread:
        ctypes.windll.user32.PostThreadMessageW(hotkey_thread,0x8001,0,0)
hotkey_thread=0
def keys():
    global hotkey_thread
    user=ctypes.windll.user32
    msg=ctypes.wintypes.MSG()
    user.PeekMessageW(ctypes.byref(msg),None,0,0,0)
    hotkey_thread=ctypes.windll.kernel32.GetCurrentThreadId()
    register()
    while user.GetMessageW(ctypes.byref(msg),None,0,0)>0:
        if msg.message==786:
            fn={831:capture,832:lambda:media(176),833:focus}.get(msg.wParam)
            if fn:root.after(0,fn)
        elif msg.message==0x8001:
            for i in range(831,834):user.UnregisterHotKey(None,i)
            if enabled('keys'):
                for i,(name,default) in enumerate([('Capture','SPACE'),('Next track','N'),('Timer','T')]):
                    key=prefs.get(name,default)
                    if not user.RegisterHotKey(None,831+i,0x4003,32 if key=='SPACE' else ord(key)):
                        root.after(0,lambda k=key:messagebox.showinfo('SayDo','Shortcut in use: Ctrl+Alt+'+k))
tray=None
def alert(title_,body):
    if tray and enabled('alerts'):
        try:tray.notify(body,title_)
        except Exception:root.bell()
def reminders():
    now=relay.now()
    seen=prefs.get('seen',[])
    for t in lines():
        if t.get('done'):continue
        for stamp in t.get('reminders',[]):
            key=t['id']+str(stamp)
            if now-300000<stamp<=now and key not in seen and enabled('alerts'):
                alert('SayDo reminder',t['title'])
                seen.append(key)
                prefs['seen']=seen[-200:]
                saveprefs()
    root.after(15000,reminders)
def due(t):
    if not t.get('dueAt'):return ''
    dt=datetime.datetime.fromtimestamp(t['dueAt']/1000)
    day=dt.date()
    today=datetime.date.today()
    return ('Today' if day==today else 'Tomorrow' if day==today+datetime.timedelta(days=1) else dt.strftime('%d %b'))+('' if t.get('allDay') else dt.strftime(' %H:%M'))
def schedule(t):
    global dialog
    if not allowed(t):return
    dialog=True
    stamp=t.get('dueAt') or relay.now()+3600000
    value=simpledialog.askstring('Schedule task','Local date and time (YYYY-MM-DD HH:MM)\nSets one reminder at the deadline. Blank clears both.',initialvalue=datetime.datetime.fromtimestamp(stamp/1000).strftime('%Y-%m-%d %H:%M'),parent=root)
    dialog=False
    if value is None:return
    try:dueAt=int(datetime.datetime.strptime(value.strip(),'%Y-%m-%d %H:%M').timestamp()*1000) if value.strip() else 0
    except (ValueError,OverflowError,OSError):
        messagebox.showerror('SayDo','Enter a date like 2027-01-25 14:30.')
        return
    if allowed(t):commit(dict(t,dueAt=dueAt,allDay=False,reminders=[dueAt] if dueAt else [],changedAt=relay.now()))
def start_tray():
    global tray
    import pystray
    from PIL import Image,ImageDraw
    icon=Image.new('RGBA',(64,64))
    draw=ImageDraw.Draw(icon)
    draw.ellipse((1,1,63,63),fill='#2f5bea')
    draw.line([(15,32),(27,44),(49,20)],fill='white',width=7)
    def action(fn):return lambda:root.after(0,fn)
    item=pystray.MenuItem
    tray=pystray.Icon('SayDo',icon,'SayDo',pystray.Menu(item('Add task',action(capture),default=True),item('Quick note',action(notes)),item('Settings',action(settings)),item('Hide notch',action(root.withdraw)),item('Quit',action(root.destroy))))
    tray.run_detached()
def battery():
    if WIN and enabled('battery'):
        data=(ctypes.c_ubyte*12)()
        if ctypes.windll.kernel32.GetSystemPowerStatus(data) and data[2]<=100:
            return '  '+str(data[2])+'%'
    return ''
motion=None
goal=None
lastsize=(0,0)
def resize(w,h):
    global motion,goal
    if goal==(w,h):return
    goal=(w,h)
    if motion is not None:root.after_cancel(motion);motion=None
    x,y=lastsize
    level=prefs.get('level','Balanced')
    if level=='Still' or not enabled('motion') or not x:return size(w,h)
    period=(.248 if w>x else .183) if level!='Light' else .145
    start=time.perf_counter()
    def frame():
        global motion
        motion=None
        t=min(1,(time.perf_counter()-start)/period)
        f=(1-t)**3*(1+1.5*t)
        size(round(w+(x-w)*f),round(h+(y-h)*f))
        if t<1:motion=root.after({'Best':7,'Balanced':12,'Light':20}[level],frame)
    frame()

def short(s,n):
    s=' '.join(s.split())
    return s if len(s)<=n else s[:n-1]+'…'
def render():
    global page
    data=lines()
    current=next((t['title'] for t in data if not t.get('done')),'SayDo')
    title.config(text=short(current,32 if opened else 21))
    data=[t for t in data if bool(t.get('done'))==finished]
    page=max(0,min(page,(len(data)-1)//5))
    switch.config(text=('Done' if finished else 'Open')+'  '+str(len(data))+'   /   '+str(page+1))
    for c in rows.winfo_children(): c.destroy()
    for t in data[page*5:page*5+5]:
        row=tk.Frame(rows,bg=bg)
        row.pack(fill='x')
        button(row,'✓' if finished else '○',lambda t=t:toggle(t),blue).pack(side='left')
        button(row,due(t) or '+ Time',lambda t=t:schedule(t),grey).pack(side='right')
        button(row,short(t['title'],27),lambda t=t:edit(t)).pack(side='left')
    if not data:
        tk.Label(rows,bg=bg,fg=grey,text='No completed tasks' if finished else 'Type below and press Enter to add a task').pack(pady=12)
    foot.config(text=status+('   ·   '+str(len(state['pending']))+' pending' if state['pending'] else '')+'   ·   '+('Refresh' if 'topic' in state else 'Pair phone'))
    root.update_idletasks()
    draw()
def expand(*args):
    if not opened:show(view)
def pin():
    global pinned
    pinned=not pinned
    expand()
    title.config(fg=blue if pinned else white)
def collapse():
    global opened,pinned
    if dialog or not opened:return
    lookup.place_forget()
    pinned=opened=False
    root.focus_set()
    title.config(fg=white)
    panel.place_forget()
    render()
def leave():
    x,y=root.winfo_pointerxy()
    if not (dialog or pinned or drag or root.focus_get()==lookup or entry.get() or root.focus_get()==entry or root.winfo_containing(x,y)):
        collapse()
def change(d=0):
    global finished,page
    if not d: finished=not finished
    page=page+d if d else 0
    render()
def commit(t):
    global status
    if 'topic' in state:
        relay.queue(state,t)
        status='Queued'
    else:
        state['tasks']['t:'+t['id']]=t
    save()
    render()
    if 'topic' in state: root.after(300,sync)
def add():
    global finished,page
    name=entry.get().strip()
    if not name:return
    finished=False
    page=0
    t=dict(id=str(uuid.uuid4()),title=name,createdAt=relay.now(),changedAt=relay.now(),done=False,project=state['project'],addedBy='Desktop',recurrence='none',dueAt=0)
    commit(t)
    entry.delete(0,'end')
def allowed(t):
    if tasks().get('t:'+t['id'])!=t:return False
    if t.get('recurrence','none')!='none':
        messagebox.showinfo('SayDo','Manage recurring tasks on your phone.')
        return False
    return True
def toggle(t):
    if not allowed(t):return
    done=not t.get('done')
    commit(dict(t,done=done,completedAt=relay.now() if done else 0,doneBy='Desktop' if done else '',changedAt=relay.now()))
def edit(t):
    global dialog
    dialog=True
    name=simpledialog.askstring('SayDo','Task title',initialvalue=t['title'],parent=root)
    dialog=False
    if name and name.strip() and allowed(t):commit(dict(t,title=name.strip(),changedAt=relay.now()))
def pair():
    global state,status,dialog
    if state['tasks']:
        if not messagebox.askyesno('Pair phone','Keep your current tasks in an encrypted archive on this PC and switch to your phone list?'):return
    dialog=True
    code=simpledialog.askstring('Pair SayDo','On Android tap your initials → Pair Windows.\nPaste the private invite here, then return to Today on your phone.',show='*',parent=root)
    dialog=False
    if not code:return
    try: new=relay.pair(code)
    except ValueError:
        messagebox.showerror('SayDo','Invalid invite code.')
        return
    if state['tasks'] and file.exists():
        import shutil
        shutil.copyfile(file,folder/('archive-'+str(relay.now())+'.dat'))
    state=new
    save()
    sync()
def sync():
    global busy,status
    if busy or dialog:return
    if 'topic' not in state:return pair()
    busy=True
    status='Checking'
    initial=copy.deepcopy(state)
    snapshot=copy.deepcopy(state)
    render()
    def worker():
        try: result.put((snapshot,relay.sync(snapshot)))
        except Exception: result.put((None,'Sync failed · retry'))
    threading.Thread(target=worker,daemon=True).start()
    root.after(200,finish)
def finish():
    global state,busy,status
    if result.empty() or dialog:
        root.after(200,finish)
        return
    new,status=result.get()
    if new:
        for k,p in state['pending'].items():
            if p!=initial['pending'].get(k):
                if k in initial['pending'] and k not in new['pending']:p['base']=new['tasks'].get(k)
                new['pending'][k]=p
        state=new
        save()
    busy=False
    render()
def periodic():
    if 'topic' in state:sync()
    root.after(30000,periodic)
def request():
    if busy:return
    state.update(want=True,ready=False)
    save()
    sync()
def archive():
    global state,status
    if busy or state['pending']:return
    if not messagebox.askyesno('SayDo','Archive the local copy and return to local mode? Your phone stays unchanged.'):return
    if file.exists():file.rename(folder/('archive-'+str(relay.now())+'.dat'))
    state={'tasks':{},'pending':{},'project':''}
    status='Local only'
    render()
def resolve():
    global dialog
    if busy:return
    dialog=True
    for k,p in list(state['pending'].items()):
        if p['base']!=state['tasks'].get(k):
            if messagebox.askyesno('Conflict','Discard desktop edit to "'+p['value']['title']+'" and keep the phone version?'):
                del state['pending'][k]
    dialog=False
    save()
    render()
def popup():
    m=tk.Menu(root,tearoff=False)
    m.add_command(label='Tasks',command=capture)
    m.add_command(label='Quick note',command=notes)
    m.add_command(label='Settings',command=settings)
    m.add_command(label='Unpin' if pinned else 'Pin open',command=pin)
    if 'topic' in state:
        m.add_command(label='Request fresh phone copy',command=request)
        m.add_command(label='Review conflicts',command=resolve)
    else:m.add_command(label='Pair phone',command=pair)
    m.add_command(label='Archive and disconnect',command=archive,state='disabled' if busy or state['pending'] else 'normal')
    m.add_command(label='Quit',command=root.destroy)
    m.tk_popup(*root.winfo_pointerxy())
def focus():
    global until,held
    if until:held=remaining();until=0
    else:until=time.time()+(held or duration);held=0
    tick(False)
compact_key=None
def tick(schedule=True):
    global until
    if until and time.time()>=until:
        until=0
        root.bell()
        alert("Focus complete","Take a short break")
    remaining=max(0,int(until-time.time()+0.99))
    clock.config(text='%02d:%02d'%divmod(remaining,60) if until else time.strftime('%H:%M')+battery())
    timer.config(text='Stop focus' if until else 'Focus 25m')
    if not drag and motion is None:
        if opened and view=='Widgets':
            update_timer()
            for i,value in enumerate(stats()):canvas.itemconfigure('stat'+str(i),text=value)
        elif opened and view in ('Music','Customise','Agents'):paint()
        elif not opened:
            global compact_key
            key=((remaining or held) if until or held else 0,time.strftime('%H:%M'),song.get('title'),song.get('playing'))
            if compact_key!=key:compact_key=key;paint()
    if schedule:
        root.after(1000,tick)
import math,re,io,asyncio
from tkinter import filedialog
from PIL import Image, ImageTk, ImageGrab
from tkinterdnd2 import DND_FILES
bar.pack_forget()
canvas=tk.Canvas(root,bg='black',highlightthickness=0,width=300,height=42)
canvas.place(relx=0.5,y=0,anchor='n')
view='Widgets'
order=prefs.get('cards',['Tasks','Notepad','Timer','Events'])
palette={'Tasks':'#296de8','Timer':'#7441d5','Notepad':'#da5d16','Events':'#e03d77'}
history=[]
category='All'
offset=0
search=tk.StringVar()
lookup=tk.Entry(root,textvariable=search,bg='#202024',fg='white',insertbackground='white',relief='flat')
search.trace_add('write',lambda *_:filter_by(category))
started=None
held=0
duration=1500
mode='Focus'
song={}
art=None
lyrics=[]
drag=None
targets=[]
pictures=[]
def label(x,y,s,n=10,c='white',font='Segoe UI',anchor='w',bold=False):
    return canvas.create_text(x,y,text=s,font=(font,-n,'bold' if bold else 'normal'),fill=c,anchor=anchor)
def hit(x,y,w,h,fn):
    targets.append((x,y,x+w,y+h,fn))
def box(x,y,w,h,color,r=12):
    r=min(r,h/2,w/2)
    canvas.create_polygon(x+r,y,x+w-r,y,x+w,y,x+w,y+r,x+w,y+h-r,x+w,y+h,x+w-r,y+h,x+r,y+h,x,y+h,x,y+h-r,x,y+r,x,y,fill=color,smooth=True,splinesteps=20)
def chip(x,y,w,s,fn,selected=False):
    box(x,y,w,25,'#fafafa' if selected else '#ffffff' if False else '#24242a',13)
    label(x+w/2,y+12,s,12,'black' if selected else 'white',anchor='center')
    hit(x,y,w,25,fn)
def ask(title_,prompt,value=''):
    global dialog
    dialog=True
    try:return simpledialog.askstring(title_,prompt,initialvalue=value,parent=root)
    finally:dialog=False
def show(v):
    global view,opened
    view=v
    opened=True
    panel.place_forget()
    lookup.place_forget()
    root.focus_set()
    if v=='Tasks':panel.place(relx=0.5,y=38,anchor='n',width=wide-28)
    render()
def settime(sec):
    global duration,until,held
    duration=max(1,min(sec,86400))
    until=held=0
    render()
def customtime():
    s=ask('Timer','Minutes or mm:ss' if mode!='Alarm' else 'Alarm time HH:MM')
    if not s:return
    try:
        if mode=='Alarm':
            now=datetime.datetime.now()
            alarm=now.replace(hour=int(s.split(':')[0]),minute=int(s.split(':')[1]),second=0)
            settime(int((alarm-now).total_seconds())%86400)
            focus()
        else:
            a,b=(s+':0').split(':')[:2]
            settime(int(a)*60+int(b))
    except (ValueError,IndexError):messagebox.showerror('Time','Check the time format.')
def switchmode(m):
    global mode
    if until or held:return
    mode=m
    settime(1500 if m=='Focus' else 300)
    if m=='Alarm':customtime()
def remaining():
    return max(0,math.ceil(until-time.time())) if until else held or duration
def fmt(n):return '%02d:%02d'%divmod(int(n),60)
from PIL import ImageDraw,ImageFilter,ImageOps
from functools import lru_cache
colors={
 'Tasks':('#154bcb','#1c5fe0','#276ee9','#4786ee'),
 'Timer':('#5731bc','#693dd3','#784bdd','#8962e2'),
 'Notepad':('#cc510c','#db6016','#e66c1e','#ed8747'),
 'Events':('#c12762','#d33570','#e3407b','#ea6095')}
widths={'Tasks':218,'Timer':158,'Notepad':150,'Events':164}
def layout():
    x=17
    for k in order:
        yield k,x,widths[k]
        x+=widths[k]+8
@lru_cache(maxsize=4)
def surface(k):
    w=widths[k];h=228
    a,b,c,_=colors[k]
    im=Image.new('RGB',(w,h),a)
    d=ImageDraw.Draw(im)
    for y,tint in [(36,b),(96,c),(218,'#2ab455'),(222,'#8bd82c'),(225,'#ddf146')]:
        for x in range(0,w,3):
            dy=round(math.sin(x/(17 if y<200 else 10)+y)*4)
            d.rectangle((x,min(h,y+dy),x+2,h),fill=tint)
    if k in ('Timer','Tasks'):
        for x,y in [(w-24,24),(w//2,125),(w-41,193)]:
            d.line((x,y,x+10,y),fill='#ffffff',width=1)
            d.line((x+3,y-1,x+6,y-1),fill='#d1e1ff')
    mask=Image.new('L',(w*3,h*3))
    ImageDraw.Draw(mask).rounded_rectangle((0,0,w*3-1,h*3-1),radius=57,fill=255)
    im.putalpha(mask.resize((w,h),Image.Resampling.LANCZOS))
    return ImageTk.PhotoImage(im.resize((round(w*scale),round(h*scale)),Image.Resampling.LANCZOS))
digits=['0e11131519110e','040c040404040e','0e11010204081f','1e01010e01011e','02060a121f0202','1f10101e01011e','0e10101e11110e','1f010204080808','0e11110e11110e','0e11110f01010e']
@lru_cache(maxsize=32)
def dotted(s):
    im=Image.new('RGBA',(124*3,36*3))
    d=ImageDraw.Draw(im)
    for i,ch in enumerate(s):
        for j,value in enumerate(bytes.fromhex(digits[int(ch)]) if ch!=':' else [0,0,4,0,4,0,0]):
            for k in range(5):
                x=(i*26+k*5)*3;y=j*15+2
                d.ellipse((x,y,x+10,y+10),fill='white' if value&(16>>k) else '#ffffff20')
    return ImageTk.PhotoImage(im.resize((round(124*scale),round(36*scale)),Image.Resampling.LANCZOS))
def togglebar(x,y,w,items,current,fn,tint):
    box(x,y,w,27,tint,11)
    unit=(w-4)/len(items)
    for i,s in enumerate(items):
        left=x+2+i*unit
        if current==i:box(left,y+2,unit,23,'white',9)
        label(left+unit/2,y+13,s,11,'#111111' if i==current else 'white',anchor='center',bold=True)
        hit(left,y,unit,27,lambda i=i:fn(i))
def event():
    name=ask('Add event','Event title')
    if name and name.strip():
        t=dict(id=str(uuid.uuid4()),title=name.strip(),createdAt=relay.now(),changedAt=relay.now(),done=False,project=state['project'],addedBy='Desktop',recurrence='none',dueAt=0)
        value=ask('Add event','Date and time',datetime.datetime.fromtimestamp(time.time()+3600).strftime('%Y-%m-%d %H:%M'))
        if value:
            try:stamp=int(datetime.datetime.strptime(value,'%Y-%m-%d %H:%M').timestamp()*1000)
            except (ValueError,OverflowError,OSError):return messagebox.showerror('Event','Use YYYY-MM-DD HH:MM')
            commit(dict(t,dueAt=stamp,reminders=[stamp],allDay=False))
def stats():
    import psutil
    return ('CPU  %d%%'%psutil.cpu_percent(),'RAM  %d%%'%psutil.virtual_memory().percent)
def widgets():
    now=datetime.date.today()
    suffix='th' if 11<=now.day<=13 else {1:'st',2:'nd',3:'rd'}.get(now.day%10,'th')
    label(20,42,now.strftime('%A, ')+str(now.day)+suffix+now.strftime(' %B %Y'),19,font='Georgia')
    for i,s in enumerate(stats()):
        box(568+i*80,31,75,22,'#181818')
        canvas.itemconfig(label(606+i*80,42,s,11,anchor='center',bold=True),tags='stat'+str(i))
    for k,x,w in layout():
        before=canvas.find_all()[-1]
        canvas.create_image(x,62,image=surface(k),anchor='nw')
        tint=colors[k][-1]
        box(x+w/2-12,67,24,4,tint)
        if k=='Timer':
            names=['Focus','Timer','Alarm']
            togglebar(x+11,80,w-22,names,names.index(mode),lambda i:switchmode(names[i]),tint)
            canvas.create_image(x+w/2,137,image=dotted(fmt(remaining())),tags='digits')
            canvas.itemconfig(label(x+w/2,165,'Running' if until else 'Paused' if held else 'Ready',11,anchor='center'),tags='phase')
            box(x+18,182,w-36,3,tint)
            canvas.create_rectangle(x+18,182,x+18,185,fill='white',outline='',tags='elapsed')
            box(x+11,194,97,32,'white',16)
            canvas.itemconfig(label(x+60,210,'Start',13,'#2571d8',anchor='center',bold=True),tags='start')
            hit(x+11,194,97,32,focus)
            box(x+113,194,32,32,tint,16)
            label(x+129,210,'↻',19,anchor='center')
            hit(x+113,194,32,32,lambda:settime(duration))
            for j,v in enumerate([15,25,45,0]):
                left=x+11+j*30
                width=28 if v else 45
                active=duration==v*60
                box(left,234,width,15,'white' if active else tint)
                label(left+width/2,241,str(v)+'m' if v else 'Custom',9,'#3678d8' if active else 'white',anchor='center')
                hit(left,229,width,26,lambda v=v:settime(v*60) if v else customtime())
        else:
            label(x+13,89,"Today's tasks" if k=='Tasks' else k,17,font='Georgia')
            if k=='Tasks':
                togglebar(x+13,108,147,['To do','Completed'],int(finished),lambda i:pick(bool(i)),'#437aeb')
                data=[t for t in lines() if bool(t.get('done'))==finished]
                if not data:label(x+14,153,"You're all caught up.",12)
                for j,t in enumerate(data[:4]):
                    label(x+14,153+j*22,('✓ ' if finished else '○ ')+short(t['title'],24),13)
                    hit(x+10,143+j*22,w-20,21,lambda t=t:toggle(t))
            elif k=='Notepad':
                label(x+13,108,now.strftime('%d %b %Y'),11)
                note=prefs.get('note','')
                canvas.create_text(x+13,123,width=w-26,text=short(note,80),fill='white',font=('Segoe UI',-13),anchor='nw')
                label(x+12,269,str(len(note.split()))+' words',11)
                hit(x,80,w,200,notes)
            else:
                label(x+13,110,now.strftime('Today  ·  %a %d %b'),11)
                data=[t for t in lines() if t.get('dueAt') and not t.get('done')]
                if not data:label(x+13,135,'No events today.',12)
                for j,t in enumerate(data[:3]):
                    label(x+12,135+j*37,due(t),11)
                    label(x+12,150+j*37,short(t['title'],17),12,bold=True)
                    hit(x,122+j*37,w,37,lambda t=t:schedule(t))
            if k in ('Tasks','Events'):
                box(x+12,250,w-24,27,tint,12)
                label(x+19,263,'＋  Add a task…' if k=='Tasks' else '＋  Add an event…',12)
                label(x+w-26,263,'◷',15,anchor='center')
                hit(x+12,247,w-24,32,capture if k=='Tasks' else event)
        for obj in reversed(canvas.find_all()):
            if obj==before:break
            canvas.addtag_withtag('card'+k,obj)
    update_timer()
def update_timer():
    n=remaining()
    x=next(x for k,x,w in layout() if k=='Timer')
    canvas.itemconfig('digits',image=dotted(fmt(n)))
    canvas.itemconfig('phase',text='Running' if until else 'Paused' if held else 'Ready')
    canvas.itemconfig('start',text='Pause' if until else 'Resume' if held else 'Start')
    canvas.coords('elapsed',*[v*(scale if scale<1 and not painting else 1) for v in (x+18,182,x+18+122*(1-n/duration),185)])
def pick(b):
    global finished
    finished=b
    paint()
def keep(kind,value):
    item=(kind,value)
    if item in history:history.remove(item)
    history.insert(0,item)
    del history[30:]
    if opened and view=='Tray':paint()
def clipboard():
    global sequence
    seq=ctypes.windll.user32.GetClipboardSequenceNumber()
    if prefs.get('clipboard') and seq!=sequence:
        sequence=seq
        try:
            s=root.clipboard_get()
            if s and len(s)<50000 and 'SAYDO1:' not in s:
                keep('Links' if s.startswith('http') else 'Colors' if re.fullmatch('#[0-9a-fA-F]{6}',s) else 'Code' if '\n' in s else 'Text',s)
        except tk.TclError:
            try:
                obj=ImageGrab.grabclipboard()
                if isinstance(obj,list):drop(obj)
                elif isinstance(obj,Image.Image) and obj.width*obj.height<2000000:keep('Images',obj)
            except Exception:pass
    root.after(800,clipboard)
def drop(paths):
    for p in paths:
        if os.path.exists(p):keep('Files',p)
    if paths:show('Tray')
def choosefiles():
    global dialog
    dialog=True
    try:drop(filedialog.askopenfilenames(parent=root))
    finally:dialog=False
def copyitem(item):
    k,v=item
    if k=='Images':
        import win32clipboard as cb
        buf=io.BytesIO()
        v.convert('RGB').save(buf,'BMP')
        cb.OpenClipboard()
        try:cb.EmptyClipboard();cb.SetClipboardData(8,buf.getvalue()[14:])
        finally:cb.CloseClipboard()
    else:root.clipboard_clear();root.clipboard_append(v)
def filter_by(k):
    global category,offset
    category=k
    offset=0
    paint()
def trayview():
    lookup.place(x=round(225*scale),y=4,width=round(248*scale),height=round(22*scale))
    chip(510,4,84,'+ Files',choosefiles)
    chip(600,4,70,'Clear',lambda:(history.clear(),paint()))
    for i,k in enumerate(['All','Text','Links','Code','Colors','Files','Images']):
        chip(17+i*91,42,87,k,lambda k=k:filter_by(k),category==k)
    items=[i for i in history if category in ('All',i[0]) and search.get().lower() in str(i[1]).lower()]
    for i,item in enumerate(items[offset:offset+4]):
        k,v=item;x=16+i*178
        box(x,82,168,141,'#1a1a20')
        if k=='Images':
            im=v.copy();im.thumbnail((140,95));pictures.append(ImageTk.PhotoImage(im))
            canvas.create_image(x+84,140,image=pictures[-1])
        elif k=='Colors':box(x+14,94,140,82,v)
        else:canvas.create_text(x+12,97,text=short(Path(v).name if k=='Files' else v,65),width=142,anchor='nw',fill='white',font=('Segoe UI',-13))
        label(x+12,204,k+'   ·   Copy'+(' path' if k=='Files' else ''),12,blue)
        hit(x,82,168,141,lambda item=item:copyitem(item))
    if not items:label(370,146,'Drop files here or enable clipboard history in Settings',15,grey,anchor='center')
    label(20,243,'Scroll for more   ·   Right-click to remove   ·   Session only',12,grey)
def media(v):
    ctypes.windll.user32.keybd_event(v,0,0,0)
    ctypes.windll.user32.keybd_event(v,0,2,0)
def listen():
    global song,art
    async def worker():
        global song,art
        from winrt.windows.media.control import GlobalSystemMediaTransportControlsSessionManager as Manager
        from winrt.windows.storage.streams import DataReader
        manager=await Manager.request_async()
        while True:
            try:
                s=manager.get_current_session()
                if not s:song={};art=None;lyrics.clear()
                else:
                    p=await s.try_get_media_properties_async()
                    tl=s.get_timeline_properties()
                    if song.get('title')!=p.title:
                        art=None
                        lyrics.clear()
                        if p.thumbnail:
                            stream=await p.thumbnail.open_read_async()
                            reader=DataReader(stream)
                            n=await reader.load_async(min(stream.size,3000000))
                            buf=bytearray(n);reader.read_bytes(buf)
                            im=Image.open(io.BytesIO(buf));im.thumbnail((68,68));art=im
                    song=dict(title=p.title,artist=p.artist,pos=tl.position.total_seconds(),end=tl.end_time.total_seconds(),playing=int(s.get_playback_info().playback_status)==4)
            except Exception:pass
            await asyncio.sleep(2)
    try:asyncio.run(worker())
    except Exception:pass
def importlyrics():
    global lyrics,dialog
    dialog=True
    try:
        path=filedialog.askopenfilename(filetypes=[('Timed lyrics','*.lrc')])
        if path:lyrics[:]=[(int(m)*60+float(s),line) for m,s,line in re.findall(r'\[(\d+):([\d.]+)\](.*)',Path(path).read_text(encoding='utf-8-sig',errors='replace'))]
    finally:dialog=False
def music():
    if art:
        wash=ImageOps.fit(art.convert('RGB'),(724,154)).filter(ImageFilter.GaussianBlur(36))
        wash=Image.blend(Image.new('RGB',wash.size,'black'),wash,.36)
        pictures.append(ImageTk.PhotoImage(wash))
        canvas.create_image(7,33,anchor='nw',image=pictures[-1])
    canvas.create_line(461,42,461,180,fill='#343439')
    if art:
        pictures.append(ImageTk.PhotoImage(art));canvas.create_image(57,82,image=pictures[-1])
    else:label(54,80,'♫',35,blue,anchor='center')
    label(104,68,short(song.get('title') or 'No media playing',31),21,font='Georgia')
    label(104,95,short(song.get('artist','Spotify or browser media'),40),14,grey)
    pos=song.get('pos',0);end=song.get('end',0)
    label(24,130,fmt(pos),11);label(406,130,fmt(end),11)
    box(67,128,325,4,'#42434c')
    if pos and end:box(67,128,min(325,325*pos/end),4,blue)
    for i,(s,v) in enumerate([('◀◀',177),('Ⅱ' if song.get('playing') else '▶',179),('▶▶',176)]):
        label(175+i*60,161,s,18,anchor='center')
        hit(147+i*60,142,56,40,lambda v=v:media(v))
    widget=prefs.get('widget','Lyrics')
    if widget=='Lyrics':
        active=[l for t,l in lyrics if t<=pos]
        canvas.create_text(480,89,text=active[-1] if active else 'Load timed lyrics (.lrc)',width=230,anchor='w',fill='white',font=('Segoe UI',-15))
        hit(470,38,250,96,importlyrics)
    else:
        import psutil
        value={'Clock':time.strftime('%H:%M:%S'),'Calendar':time.strftime('%a, %d %b'),'Focus':fmt(remaining()),'System':str(psutil.virtual_memory().percent)+'% RAM'}[widget]
        label(490,91,value,26,font='Georgia')
    if widget=='Lyrics':chip(614,142,106,'Find lyrics',fetchlyrics)
    chip(486,142,125,'Customise',lambda:show('Customise'))
    if view=='Customise':
        for i,v in enumerate(['Lyrics','Clock','Calendar','Focus','System']):
            chip(18+i*123,203,114,v,lambda v=v:(prefs.update(widget=v),saveprefs(),show('Music')),widget==v)
def online(url,params,done):
    def request_data():
        from urllib.request import Request,urlopen
        from urllib.parse import urlencode
        try:
            with urlopen(Request(url+'?'+urlencode(params),headers={'User-Agent':'SayDoDesktop/0.3'}),timeout=10) as res:
                data=json.loads(res.read(1500000))
            root.after(0,lambda:done(data))
        except Exception:root.after(0,lambda:done(None))
    threading.Thread(target=request_data,daemon=True).start()
def translate():
    w=window('Translation')
    tk.Label(w,text='Language pair    •    en|fr, en|hi, en|te',bg=bg,fg=grey).pack(pady=10)
    pairbox=tk.Entry(w)
    pairbox.insert(0,'en|fr')
    pairbox.pack()
    source=tk.Text(w,width=36,height=4,wrap='word',bg='#215bb7',fg='white',insertbackground='white',padx=10,pady=8)
    source.pack(padx=16,pady=12)
    output=tk.Text(w,width=36,height=5,wrap='word',bg='#212128',fg=white,padx=10,pady=8)
    output.pack(padx=16)
    def result_(s):
        if w.winfo_exists():
            output.delete('1.0','end');output.insert('1.0',s)
    def submit():
        text=source.get('1.0','end').strip()
        if not text or len(text.encode())>500:return result_('Enter 1–500 bytes of text.')
        result_('Translating…')
        online('https://api.mymemory.translated.net/get',dict(q=text,langpair=pairbox.get()),lambda data:result_(((data or {}).get('responseData') or {}).get('translatedText') or 'Translation unavailable. Check language pair.'))
    button(w,'Send to MyMemory and translate',submit,blue).pack(pady=10)
    w.protocol('WM_DELETE_WINDOW',lambda:close(w))
    source.focus_force()
def fetchlyrics():
    if not song.get('title'):return
    track=song.copy()
    if not messagebox.askyesno('Lyrics','Send this song title and artist to LRCLIB for timed lyrics?'):return
    def receive(data):
        if song.get('title')!=track['title']:return
        raw=next((v.get('syncedLyrics') for v in data if v.get('syncedLyrics')),'') if isinstance(data,list) else ''
        lyrics[:]=[(int(m)*60+float(s),line) for m,s,line in re.findall(r'\[(\d+):(\d+\.?' + r'\d*)\](.*)',raw)]
        if not lyrics:messagebox.showinfo('Lyrics','No timed lyrics found. Click the lyric area to load an LRC file.')
    online('https://lrclib.net/api/search',{'track_name':track['title'],'artist_name':track.get('artist','')},receive)
def agents():
    path=folder/'agent.json'
    try:
        obj=json.loads(path.read_text(encoding='utf8'))
        label(40,94,short(str(obj['name']),30),20)
        label(40,140,short(str(obj['status']),70),15,blue)
    except Exception:
        label(30,92,'Waiting for local agent status',19)
        label(30,132,str(path),12,grey)
    bridge=str(Path(sys.executable).with_name('SayDoAgent.exe'))
    setup=json.dumps({'mcpServers':{'saydo':{'command':bridge,'args':[]}}})
    chip(500,165,190,'Copy MCP configuration',lambda:copyitem(('Text',setup)))
def toolscreen():
    for i,(name,sub,glyph,sky,fn) in enumerate([
        ('Audio','Per-app volume','▂▅▇▃▆','#5296ef',lambda:os.startfile('ms-settings:apps-volume')),
        ('Camera','Photo and video','◉','#9053ec',lambda:os.startfile('microsoft.windows.camera:')),
        ('Agents','Live status','▣','#f5b33a',lambda:show('Agents')),
        ('Notifications','System history','♟','#fa657a',lambda:combo(78))]):
        x=14+i*179
        box(x,44,170,184,'#17171a',18)
        box(x,44,170,120,sky,17)
        for y,c in [(130,'#6fd650'),(140,'#b7ed35'),(150,'#d5f54a')]:
            canvas.create_rectangle(x,y,x+170,y+11,fill=c,outline='')
        def pix(xx,yy,w,h,color):
            canvas.create_rectangle(x+xx,yy,x+xx+w,yy+h,fill=color,outline='')
        for j in range(7):
            pix(j*24,128-(j%3)*4,25,12,'#7fdb39')
        if i==0:
            for j,h in enumerate([36,56,48,37,28,44,35,23,16,29]):pix(21+j*13,134-h,9,h,'white')
        elif i==1:
            pix(55,96,60,36,'white');pix(65,91,18,6,'white');pix(73,101,24,24,'#151533');pix(79,107,12,12,'#489dee')
        elif i==2:
            pix(54,91,62,40,'white');pix(61,100,48,22,'#13131a');pix(72,107,6,8,'white');pix(93,107,6,8,'white');pix(83,80,4,13,'white')
        else:
            pix(69,96,32,29,'white');pix(76,89,18,10,'white');pix(62,122,46,7,'white');pix(80,130,10,5,'#ff9a00')
        label(x+12,185,name,18,font='Georgia')
        label(x+12,209,sub,12,grey)
        hit(x,44,170,184,fn)
    chip(18,238,150,'Translate ↗',translate)
    chip(178,238,150,'Settings',settings)
def combo(key):
    for v,flag in [(91,0),(key,0),(key,2),(91,2)]:ctypes.windll.user32.keybd_event(v,0,flag,0)
painting=False
def paint():
    global painting
    painting=True
    paint_content()
    painting=False
    if opened and scale<1:
        canvas.scale('all',0,0,scale,scale)
        for obj in canvas.find_all():
            if canvas.type(obj)=='text':
                font=root.tk.splitlist(canvas.itemcget(obj,'font'))
                canvas.itemconfigure(obj,font=(font[0],round(int(font[1])*scale),*font[2:]))
                width=float(canvas.itemcget(obj,'width'))
                if width:canvas.itemconfigure(obj,width=round(width*scale))
def paint_content():
    targets.clear();pictures.clear();canvas.delete('all')
    if not opened:
        if until or held:
            canvas.create_oval(10,5,37,32,outline='#444444',width=3)
            canvas.create_arc(10,5,37,32,start=90,extent=-359.9*remaining()/duration,style='arc',outline='#ffd245',width=3)
        label(48 if until or held else 18,19,fmt(remaining()) if until or held else short(song.get('title') or next((t['title'] for t in lines() if not t.get('done')),'SayDo'),25),14)
        label(249,19,'Ⅱ' if song.get('playing') else time.strftime('%H:%M'),13,blue,anchor='e')
        hit(0,0,265,38,expand)
        return
    box(13,2,151,24,'#151515')
    for i,(icon,v) in enumerate(zip(['⌂','▤','▦','⊞','✓'],['Music','Tray','Widgets','Tools','Tasks'])):
        if view==v:box(15+i*30,3,27,22,'#39393b')
        label(28+i*30,14,icon,16,'white' if view==v else '#97979b',anchor='center',bold=True)
        hit(13+i*30,0,30,27,lambda v=v:show(v))
    if view!='Tray':label(655,17,battery(),12,anchor='e')
    label(702,17,'⚙',18,anchor='center')
    hit(680,0,50,34,popup)
    if view=='Widgets':widgets()
    elif view=='Tray':trayview()
    elif view in ('Music','Customise'):music()
    elif view=='Tools':toolscreen()
    elif view=='Agents':agents()
def draw():
    height={'Widgets':303,'Tray':260,'Music':199,'Customise':243,'Tools':276,'Agents':220,'Tasks':35}[view] if opened else 38
    if opened:height=round(height*scale)
    canvas.config(width=wide if opened else 266,height=height)
    paint()
    root.update_idletasks()
    resize(wide if opened else 266,height+(panel.winfo_reqheight()+16 if opened and view=='Tasks' else 0))
def logical(e):
    if opened:e.x,e.y=round(e.x/scale),round(e.y/scale)
def down(e):
    logical(e)
    global drag
    drag=(e.x,e.y)
def up(e):
    logical(e)
    global drag
    if not drag:return
    x,y=drag;drag=None
    if view=='Widgets' and opened and 62<=y<=81 and abs(e.x-x)>5:
        nearest=lambda p:min(range(4),key=lambda i:abs(p-centres[i]))
        centres=[l+w/2 for _,l,w in layout()]
        order.insert(nearest(e.x),order.pop(nearest(x)))
        prefs['cards']=order;saveprefs();paint();return
    for a,b,c,d,fn in reversed(targets):
        if a<=x<c and b<=y<d:fn();break
def wheel(e):
    global offset
    if view=='Tray':
        offset=max(0,min(max(0,len(history)-1),offset+(-1 if e.delta>0 else 1)))
        paint()
def remove(e):
    logical(e)
    if view=='Tray' and 82<e.y<223:
        items=[i for i in history if category in ('All',i[0]) and search.get().lower() in str(i[1]).lower()]
        i=offset+(e.x-16)//178
        if 0<=i<len(items):history.remove(items[i]);paint()
    else:popup()
def slide(e):
    logical(e)
    if drag and opened and view=='Widgets' and 62<=drag[1]<=81:
        for k,x,w in layout():
            if x<=drag[0]<=x+w:
                tag='card'+k
                canvas.tag_raise(tag)
                canvas.move(tag,(x+e.x-drag[0])*scale-canvas.bbox(tag)[0],0)
                break
canvas.bind('<B1-Motion>',slide)
canvas.bind('<ButtonPress-1>',down)
canvas.bind('<ButtonRelease-1>',up)
canvas.bind('<MouseWheel>',wheel)
canvas.bind('<Button-3>',remove)
root.drop_target_register(DND_FILES)
root.dnd_bind('<<Drop>>',lambda e:drop(root.tk.splitlist(e.data)))

leave_id=None
blocked=False
def entering(e):
    global leave_id
    if leave_id is not None:root.after_cancel(leave_id);leave_id=None
    if not smoke and not blocked and enabled('hover') and not dialog:expand()
def leaving(e):
    if smoke:return
    global leave_id
    if leave_id is not None:root.after_cancel(leave_id)
    def check():
        global leave_id,blocked
        leave_id=None
        x,y=root.winfo_pointerxy()
        if not root.winfo_containing(x,y):
            blocked=False
            leave()
    leave_id=root.after(145,check)
def escape(e):
    global blocked
    blocked=True
    collapse()
root.bind('<Enter>',entering)
logo.bind('<Button-1>',lambda e:capture())
root.bind('<Leave>',leaving)
root.bind('<Escape>',escape)
tick()
render()
root.deiconify()
def smoke_test():
    import win32process, win32api
    start_tray()
    settings()
    close(root.grab_current())
    translate()
    close(root.grab_current())
    notes()
    close(root.grab_current())
    for name in ['Widgets','Tools','Agents','Music','Customise','Tray','Tasks']:show(name)
    keep('Text','hello')
    assert history[0][1]=='hello'
    settime(60)
    focus();focus()
    assert held>0
    settime(1500)
    entry.insert(0,'Sample task')
    add()
    assert len(lines())==1
    toggle(lines()[0])
    assert lines()[0]['done']
    restored=json.loads(win32crypt.CryptUnprotectData(file.read_bytes(),None,None,None,1)[1])
    assert restored==state
    focus()
    assert until>time.time()
    focus()
    collapse()
    def stress(i):
        if i<16:
            if i%2:collapse()
            else:show('Widgets')
            root.after(47,stress,i+1)
        else:root.after(350,verify)
    def verify():
        settime(1500)
        assert motion is None and lastsize==(266,38) and not opened
        show('Widgets')
        root.after(550,shot)
    def shot():
        assert motion is None and lastsize==(wide,round(303*scale))
        x,y=root.winfo_rootx(),root.winfo_rooty()
        assert root.winfo_width()==wide and root.winfo_height()==round(303*scale)
        import win32gui,win32ui
        hwnd=win32gui.GetParent(root.winfo_id()) or root.winfo_id()
        dc=win32gui.GetWindowDC(hwnd)
        source=win32ui.CreateDCFromHandle(dc)
        dest=source.CreateCompatibleDC()
        bitmap=win32ui.CreateBitmap()
        bitmap.CreateCompatibleBitmap(source,*lastsize)
        dest.SelectObject(bitmap)
        ctypes.windll.user32.PrintWindow(hwnd,dest.GetSafeHdc(),2)
        Image.frombuffer('RGB',lastsize,bitmap.GetBitmapBits(True),'raw','BGRX',0,1).save('widgets.png')
        dest.DeleteDC()
        source.DeleteDC()
        win32gui.ReleaseDC(hwnd,dc)
        win32gui.DeleteObject(bitmap.GetHandle())
        ImageGrab.grab((x,y,x+wide,y+round(303*scale))).save('screen.png')
        collapse()
        root.after(3000,measure)
    stress(0)

def measure():
    import win32process, win32api
    memory=win32process.GetProcessMemoryInfo(win32api.GetCurrentProcess())
    mb=memory['WorkingSetSize']/1048576
    (folder.parent.parent/'passed').write_text(f'UI and storage smoke test passed. App process working set after 3 seconds: {mb:.1f} MiB. Excludes bootloader.')
    root.destroy()
if smoke:
    root.after(500,smoke_test)
else:
    root.after(600,periodic)
    if WIN:
        import ctypes.wintypes
        sequence=ctypes.windll.user32.GetClipboardSequenceNumber()
        clipboard()
        threading.Thread(target=listen,daemon=True).start()
        register()
        threading.Thread(target=keys,daemon=True).start()
        start_tray()
        root.after(1000,reminders)
root.mainloop()
if tray:tray.stop()
