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
root.withdraw()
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
    root.geometry('%dx%d+%d+0'%(w,h,(root.winfo_screenwidth()-w)//2))
    if WIN:
        root.update_idletasks()
        api=ctypes.windll.user32
        hwnd=api.GetParent(root.winfo_id()) or root.winfo_id()
        region=ctypes.windll.gdi32.CreateRoundRectRgn(0,0,w+1,h+1,40,40)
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
motion=0
def resize(w,h):
    global motion
    motion+=1
    token=motion
    x,y=root.winfo_width(),root.winfo_height()
    level=prefs.get('level','Balanced')
    steps={'Best':22,'Balanced':15,'Light':7,'Still':1}[level]
    if smoke or level=='Still' or not enabled('motion') or y<10 or abs(h-y)<20:return size(w,h)
    def frame(i):
        if token!=motion:return
        f=(1-i/steps)**3*(1-1.65*i/steps)
        size(round(w+(x-w)*f),round(h+(y-h)*f))
        if i<steps:root.after(12 if level=="Best" else 16,frame,i+1)
    frame(1)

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
    if dialog: return
    lookup.place_forget()
    pinned=opened=False
    root.focus_set()
    title.config(fg=white)
    panel.pack_forget()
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
def tick(schedule=True):
    global until
    if until and time.time()>=until:
        until=0
        root.bell()
        alert("Focus complete","Take a short break")
    remaining=max(0,int(until-time.time()+0.99))
    clock.config(text='%02d:%02d'%divmod(remaining,60) if until else time.strftime('%H:%M')+battery())
    timer.config(text='Stop focus' if until else 'Focus 25m')
    if not drag:paint()
    if schedule:
        root.after(1000,tick)
import math,re,io,asyncio
from tkinter import filedialog
from PIL import Image, ImageTk, ImageGrab
from tkinterdnd2 import DND_FILES
bar.pack_forget()
canvas=tk.Canvas(root,bg='black',highlightthickness=0,width=300,height=42)
canvas.pack(fill='both',expand=True)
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
    panel.pack_forget()
    lookup.place_forget()
    root.focus_set()
    if v=='Tasks':panel.pack(fill='x',padx=16,pady=8)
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
def widgets():
    label(20,51,datetime.date.today().strftime('%A, %d %B %Y'),21,font='Georgia')
    import psutil
    label(714,51,'CPU %d%%     RAM %d%%'%(psutil.cpu_percent(),psutil.virtual_memory().percent),12,grey,anchor='e')
    for i,k in enumerate(order):
        x=14+i*179
        box(x,73,171,215,palette[k],20)
        box(x+68,78,35,3,'#ded9ef')
        if k=='Timer':
            for j,m in enumerate(('Focus','Timer','Alarm')):
                chip(x+7+j*53,91,51,m,lambda m=m:switchmode(m),mode==m)
            n=remaining()
            canvas.create_arc(x+38,121,x+132,215,start=90,extent=-359.9*n/duration,style='arc',outline='#eddcff',width=3)
            label(x+85,167,fmt(n),24,font='Consolas',anchor='center')
            chip(x+14,222,100,'Pause' if until else 'Resume' if held else 'Start',focus,True)
            chip(x+119,222,37,'↻',lambda:settime(duration))
            for j,v in enumerate((5,25,45,0)):
                label(x+12+j*37,266,str(v)+'m' if v else 'Edit',12)
                hit(x+7+j*37,251,36,30,lambda v=v:settime(v*60) if v else customtime())
            continue
        label(x+12,103,"Today's tasks" if k=='Tasks' else k,18,font='Georgia')
        if k=='Tasks':
            for j,b in enumerate([False,True]):chip(x+10+j*72,123,71,'Done' if b else 'To do',lambda b=b:pick(b),finished==b)
            todo=[t for t in lines() if bool(t.get('done'))==finished]
            if not todo:label(x+12,174,'All caught up.',13)
            for j,t in enumerate(todo[:4]):
                label(x+10,167+j*23,('✓ ' if finished else '○ ')+short(t['title'],18),13)
                hit(x+6,156+j*23,158,22,lambda t=t:toggle(t))
            label(x+11,269,'+  Add or edit tasks',13)
            hit(x,250,167,34,capture)
        elif k=='Notepad':
            canvas.create_text(x+12,128,width=146,text=short(prefs.get('note','') or 'Click to write…',110),fill='white',font=('Segoe UI',-14),anchor='nw')
            hit(x,95,170,190,notes)
        else:
            upcoming=[t for t in lines() if t.get('dueAt') and not t.get('done')]
            if not upcoming:label(x+12,144,'No deadlines.',13)
            for j,t in enumerate(upcoming[:3]):
                label(x+12,139+j*46,due(t),12)
                label(x+12,157+j*46,short(t['title'],19),13,bold=True)
                hit(x,128+j*46,170,44,lambda t=t:schedule(t))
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
    lookup.place(x=225,y=6,width=248,height=22)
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
    box(12,38,445,148,'#151821',20)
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
def paint():
    targets.clear();pictures.clear();canvas.delete('all')
    if not opened:
        if until or held:
            canvas.create_oval(10,5,37,32,outline='#444444',width=3)
            canvas.create_arc(10,5,37,32,start=90,extent=-359.9*remaining()/duration,style='arc',outline='#ffd245',width=3)
        label(48 if until or held else 18,19,fmt(remaining()) if until or held else short(song.get('title') or next((t['title'] for t in lines() if not t.get('done')),'SayDo'),25),14)
        label(249,19,'Ⅱ' if song.get('playing') else time.strftime('%H:%M'),13,blue,anchor='e')
        hit(0,0,265,38,expand)
        return
    for i,(icon,v) in enumerate(zip(['⌂','▤','▦','⊞','✓'],['Music','Tray','Widgets','Tools','Tasks'])):
        chip(13+i*35,4,32,icon,lambda v=v:show(v),view==v)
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
    canvas.config(height=height)
    paint()
    root.update_idletasks()
    resize(738 if opened else 266,height+(panel.winfo_reqheight()+16 if opened and view=='Tasks' else 0))
def down(e):
    global drag
    drag=(e.x,e.y)
def up(e):
    global drag
    if not drag:return
    x,y=drag;drag=None
    if view=='Widgets' and opened and 73<=y<=96 and 14<=x<730 and 14<=e.x<730 and abs(e.x-x)>35:
        order.insert((e.x-14)//179,order.pop((x-14)//179))
        prefs['cards']=order;saveprefs();paint();return
    for a,b,c,d,fn in reversed(targets):
        if a<=x<c and b<=y<d:fn();break
def wheel(e):
    global offset
    if view=='Tray':
        offset=max(0,min(max(0,len(history)-1),offset+(-1 if e.delta>0 else 1)))
        paint()
def remove(e):
    if view=='Tray' and 82<e.y<223:
        items=[i for i in history if category in ('All',i[0]) and search.get().lower() in str(i[1]).lower()]
        i=offset+(e.x-16)//178
        if 0<=i<len(items):history.remove(items[i]);paint()
    else:popup()
canvas.bind('<ButtonPress-1>',down)
canvas.bind('<ButtonRelease-1>',up)
canvas.bind('<MouseWheel>',wheel)
canvas.bind('<Button-3>',remove)
root.drop_target_register(DND_FILES)
root.dnd_bind('<<Drop>>',lambda e:drop(root.tk.splitlist(e.data)))

root.bind('<Enter>',lambda e:expand() if enabled('hover') else None)
logo.bind('<Button-1>',lambda e:capture())
root.bind('<Leave>',lambda e:root.after(250,leave))
root.bind('<Escape>',lambda e:collapse())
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
    root.after(3000,measure)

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
