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
root=tk.Tk()
root.withdraw()
root.overrideredirect(True)
root.attributes('-topmost',True)
bg='#15161a'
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
    root.geometry('%dx%d+%d+6'%(w,h,(root.winfo_screenwidth()-w)//2))
    if WIN:
        root.update_idletasks()
        api=ctypes.windll.user32
        hwnd=api.GetParent(root.winfo_id()) or root.winfo_id()
        region=ctypes.windll.gdi32.CreateRoundRectRgn(0,0,w+1,h+1,30,30)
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
    for k,label in [('hover','Expand on hover'),('motion','Animate the notch'),('alerts','Task and focus notifications'),('battery','Battery percentage'),('keys','Ctrl+Alt+Space to capture a task')]:
        flag=tk.BooleanVar(w,value=enabled(k))
        def toggle_pref(key=k,v=flag):
            prefs[key]=v.get()
            saveprefs()
            if key=='keys':register()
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
    expand()
    root.lift()
    entry.focus_force()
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
        if msg.message==786:root.after(0,capture)
        elif msg.message==0x8001:
            user.UnregisterHotKey(None,831)
            if enabled('keys') and not user.RegisterHotKey(None,831,0x4003,32):
                root.after(0,lambda:messagebox.showinfo('SayDo','Ctrl+Alt+Space is in use. Click the notch to open it.'))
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
    if smoke or not enabled('motion') or y<10 or abs(h-y)<20:return size(w,h)
    def frame(i):
        if token!=motion:return
        f=(1-i/10)**3
        size(round(w+(x-w)*f),round(h+(y-h)*f))
        if i<10:root.after(16,frame,i+1)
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
    h=bar.winfo_reqheight()+8
    if opened:
        resize(max(410,panel.winfo_reqwidth()+30),h+panel.winfo_reqheight()+14)
    else:
        resize(max(320,bar.winfo_reqwidth()+22),max(40,h))
def expand(*args):
    global opened
    if not opened:
        opened=True
        panel.pack(fill='both',expand=True,padx=13)
        render()
def pin():
    global pinned
    pinned=not pinned
    expand()
    title.config(fg=blue if pinned else white)
def collapse():
    global opened,pinned
    if dialog: return
    pinned=opened=False
    root.focus_set()
    title.config(fg=white)
    panel.pack_forget()
    render()
def leave():
    x,y=root.winfo_pointerxy()
    if not (dialog or pinned or entry.get() or root.focus_get()==entry or root.winfo_containing(x,y)):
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
    global until
    until=0 if until else time.time()+1500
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
    if schedule:root.after(1000,tick)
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
    notes()
    close(root.grab_current())
    expand()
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
        register()
        threading.Thread(target=keys,daemon=True).start()
        start_tray()
        root.after(1000,reminders)
root.mainloop()
if tray:tray.stop()
