#![windows_subsystem="windows"]
mod scene;
use scene::Scene;
use saydo_core::*;
use saydo_platform::{Command,MEDIA};
use std::{ptr::null_mut as nil,time::Instant};
use windows::{core::{Result,Error},Win32::System::WinRT::*};
use windows_sys::{core::w,Win32::{Foundation::*,Graphics::Gdi::*,System::{LibraryLoader::GetModuleHandleW,SystemInformation::GetLocalTime},UI::{HiDpi::*,Input::KeyboardAndMouse::*,WindowsAndMessaging::*}}};
const NOTICE:&str=include_str!("../../motion/LICENSE-MIT");
const EDGE:usize=11;
const LEAVE:usize=12;
const CLOCK:usize=13;
const PROBE:usize=14;
const RESET:u32=WM_APP+18;
const LOST:u32=0x2a3;
unsafe extern "system" fn proc(hwnd:HWND,m:u32,w:WPARAM,l:LPARAM)->LRESULT{
    match m{
        WM_CLOSE|WM_ENDSESSION=>{PostQuitMessage(0);0}
        WM_DISPLAYCHANGE|WM_DPICHANGED|WM_SETTINGCHANGE=>{PostMessageW(hwnd,RESET,0,0);0}
        WM_MOUSEACTIVATE=>MA_NOACTIVATE as _,
        WM_ERASEBKGND=>1,
        _=>DefWindowProcW(hwnd,m,w,l)
    }
}
fn local_time()->SYSTEMTIME{
    unsafe{let mut t=std::mem::zeroed();GetLocalTime(&mut t);t}
}
fn clock()->String{
    let t=local_time();
    format!("{:02}:{:02} {}",(t.wHour+11)%12+1,t.wMinute,if t.wHour<12{"AM"}else{"PM"})
}
unsafe fn reduced()->bool{
    let mut enabled:i32=1;
    SystemParametersInfoW(SPI_GETCLIENTAREAANIMATION,0,(&mut enabled as *mut i32).cast(),0);
    enabled==0||std::env::args().any(|a|a=="--still")
}
unsafe fn region(input:HWND,s:&Scene)->Result<()>{
    let (w,h,r)=s.bounds();
    let left=((W*s.scale-w)*0.5).round() as i32;
    let right=((W*s.scale+w)*0.5).round() as i32;
    let r=r.round() as i32;
    let area=CreateRoundRectRgn(left,-r,right+1,h.ceil() as i32+1,r*2,r*2);
    if area.is_null()||SetWindowRgn(input,area,0)==0{if !area.is_null(){DeleteObject(area);}return Err(Error::from_thread())}
    Ok(())
}
unsafe fn tick(input:HWND,s:&Scene){
    let t=local_time();
    let ms=if s.expanded&&s.track.playing{1000}else{(60-t.wSecond as u32)*1000-t.wMilliseconds as u32+5};
    SetTimer(input,CLOCK,ms,None);
}
unsafe fn change(input:HWND,s:&mut Scene,open:bool)->Result<()>{
    s.change(open,reduced())?;
    s.paint(&clock(),false)?;
    region(input,s)?;
    if s.moving(){SetTimer(input,EDGE,10,None);}
    tick(input,s);
    Ok(())
}
unsafe fn layout(show:HWND,input:HWND)->f32{
    let width=GetSystemMetrics(SM_CXSCREEN);
    let k=(GetDpiForSystem() as f32/96.).min(width as f32/W);
    let w=(W*k).ceil() as i32;
    for h in [show,input]{
        SetWindowPos(h,HWND_TOPMOST,(width-w)/2,0,w,(H*k).ceil() as i32,SWP_NOACTIVATE);
    }
    k
}
unsafe fn run()->Result<()>{
    SetProcessDpiAwarenessContext(DPI_AWARENESS_CONTEXT_PER_MONITOR_AWARE_V2);
    RoInitialize(RO_INIT_SINGLETHREADED)?;
    // A private session mutex avoids duplicate invisible overlays. No legacy locks.
    let mutex = windows_sys::Win32::System::Threading::CreateMutexW(nil(),0,w!("Local\\SayDoNativePrototype"));
    if mutex.is_null(){return Err(Error::from_thread())}
    if GetLastError()==ERROR_ALREADY_EXISTS{CloseHandle(mutex);return Ok(())}
    let _queue=CreateDispatcherQueueController(DispatcherQueueOptions{
        dwSize:std::mem::size_of::<DispatcherQueueOptions>() as u32,
        threadType:DQTYPE_THREAD_CURRENT,apartmentType:DQTAT_COM_STA})?;
    let module=GetModuleHandleW(nil());
    let name=w!("SayDoNativeProbe");
    let wc=WNDCLASSW{lpfnWndProc:Some(proc),hInstance:module,lpszClassName:name,hCursor:LoadCursorW(nil(),IDC_ARROW),..std::mem::zeroed()};
    if RegisterClassW(&wc)==0{return Err(Error::from_thread())}
    let styles=WS_EX_TOPMOST|WS_EX_NOACTIVATE|WS_EX_TOOLWINDOW|WS_EX_NOREDIRECTIONBITMAP;
    let make=|extra|CreateWindowExW(styles|extra,name,w!("SayDo Native"),WS_POPUP,0,0,1,1,nil(),nil(),module,nil());
    let show=make(WS_EX_TRANSPARENT|WS_EX_LAYERED);
    let input=make(0);
    if show.is_null()||input.is_null(){return Err(Error::from_thread())}
    SetLayeredWindowAttributes(show,0,255,LWA_ALPHA);
    let mut scene=Scene::new(show as usize,layout(show,input))?;
    scene.paint(&clock(),true)?;
    region(input,&scene)?;
    ShowWindow(show,SW_SHOWNOACTIVATE);
    ShowWindow(input,SW_SHOWNOACTIVATE);
    let smoke=std::env::args().any(|a|a=="--smoke-test");
    let probe=std::env::args().any(|a|a=="--exercise");
    if smoke||probe{
        windows::Win32::Graphics::Dwm::DwmFlush()?;
        std::fs::write("ready",b"ok").expect("probe marker");
    }
    let pointer_test=std::env::args().any(|a|a=="--pointer-test")&&std::env::var_os("GITHUB_ACTIONS").is_some();
    if pointer_test{
        let mut origin:POINT=std::mem::zeroed();
        GetCursorPos(&mut origin);
        let dest=input as usize;
        let k=scene.scale;
        let cx=GetSystemMetrics(SM_CXSCREEN)/2;
        std::thread::spawn(move||{
            let wait=|ms|std::thread::sleep(std::time::Duration::from_millis(ms));
            let input=dest as HWND;
            let inside=|x:f32,y:f32|{
                let r=CreateRectRgn(0,0,0,0);
                GetWindowRgn(input,r);
                let result=PtInRegion(r,(x*k) as i32,(y*k) as i32)!=0;
                DeleteObject(r);
                result
            };
            let mut passed=true;
            SetCursorPos(cx,400);wait(800);
            passed &= !inside(298.,190.);
            SetCursorPos(cx,6);wait(600);
            passed &= inside(298.,190.);
            for _ in 0..5{
                SetCursorPos(cx,400);wait(100);
                SetCursorPos(cx,6);wait(50);
                passed &= inside(298.,190.);
            }
            SetCursorPos(cx,400);wait(800);
            passed &= !inside(298.,190.);
            SetCursorPos(cx,6);wait(600);
            let pin=(830.*k) as isize|(((18.*k) as isize)<<16);
            PostMessageW(input,WM_LBUTTONDOWN,0,pin);
            PostMessageW(input,WM_LBUTTONUP,0,pin);
            wait(150);SetCursorPos(cx,400);wait(750);
            passed &= inside(298.,190.);
            SetCursorPos(origin.x,origin.y);
            let _=std::fs::write("pointer.txt",if passed{"passed"}else{"failed"});
            PostMessageW(input,WM_CLOSE,0,0);
        });
    }
    let mut steps=0;
    if probe{
        std::fs::write("panel.bgra",scene.capture()?).expect("D2D capture");
        SetTimer(input,PROBE,75,None);
    }
    let media=saydo_platform::start(input as usize);
    tick(input,&scene);
    let delay=grace(std::env::var("SAYDO_GRACE_MS").ok().and_then(|s|s.parse().ok())) as u32;
    RegisterHotKey(input,1,MOD_CONTROL|MOD_ALT|MOD_SHIFT|MOD_NOREPEAT,0x51);
    let mut inside=false;
    let mut suppress=false;
    let mut pressed=None;
    let mut deadline=None;
    let mut msg:MSG=std::mem::zeroed();
    loop{
        let n=GetMessageW(&mut msg,nil(),0,0);
        if n<0{return Err(Error::from_thread())}
        if n==0{break}
        if msg.message==RESET{
            let k=layout(show,input);
            if k!=scene.scale{
                let mut next=Scene::new(show as usize,k)?;
                next.track=std::mem::take(&mut scene.track);
                next.art=scene.art.take();next.stamp=scene.stamp;next.pinned=scene.pinned;
                next.change(scene.expanded,true)?;
                scene=next;
            }
            scene.paint(&clock(),true)?;region(input,&scene)?;
            continue
        }
        if msg.hwnd!=input{TranslateMessage(&msg);DispatchMessageW(&msg);continue}
        let x=(msg.lParam as i16) as f32/scene.scale;
        let y=((msg.lParam>>16) as i16) as f32/scene.scale;
        match msg.message{
            WM_HOTKEY|WM_RBUTTONUP=>break,
            WM_MOUSEMOVE if !probe=>{
                if !inside{
                    inside=true;deadline=None;KillTimer(input,LEAVE);
                    let mut track=TRACKMOUSEEVENT{cbSize:std::mem::size_of::<TRACKMOUSEEVENT>() as _,dwFlags:TME_LEAVE,hwndTrack:input,dwHoverTime:0};
                    TrackMouseEvent(&mut track);
                    if !suppress&&!scene.expanded{change(input,&mut scene,true)?}
                }
            }
            LOST=>{
                inside=false;suppress=false;pressed=None;
                deadline=Some(Instant::now()+std::time::Duration::from_millis(delay as u64));
                SetTimer(input,LEAVE,delay,None);
            }
            WM_LBUTTONDOWN=>{
                if !scene.expanded{change(input,&mut scene,true)?;}
                else{pressed=hit(x,y,&scene.track).map(|a|(a,scene.track.title.clone()))}
            }
            WM_LBUTTONUP=>{
                if let Some((down,title))=pressed.take(){
                    let Some(a)=hit(x,y,&scene.track) else{continue};
                    if std::mem::discriminant(&a)!=std::mem::discriminant(&down)||title!=scene.track.title{continue}
                    match a{
                        Action::Pin=>{scene.pinned=!scene.pinned;scene.paint(&clock(),false)?}
                        Action::Close=>{suppress=true;scene.pinned=false;change(input,&mut scene,false)?}
                        _=>{let _=media.send.send(Command::Control(a,scene.track.title.clone()));}
                    }
                }
            }
            MEDIA=>{
                if let Some(t)=media.updates.try_iter().last(){
                    scene.update(t);
                    let open=scene.expanded;
                    scene.change(open,reduced())?;
                    scene.paint(&clock(),true)?;
                    tick(input,&scene);
                    if scene.moving(){SetTimer(input,EDGE,10,None);}else{region(input,&scene)?}
                }
            }
            WM_TIMER=>match msg.wParam{
                CLOCK=>{scene.paint(&clock(),false)?;tick(input,&scene);}
                EDGE=>{region(input,&scene)?;if !scene.moving(){KillTimer(input,EDGE);if !scene.expanded{scene.gfx.trim()}}}
                LEAVE=>{
                    if deadline.is_none_or(|d|Instant::now()>=d){
                        KillTimer(input,LEAVE);
                        if !inside&&!scene.pinned&&scene.expanded{change(input,&mut scene,false)?}
                    }
                }
                PROBE=>{
                    if steps==0{
                        let r=CreateRectRgn(0,0,0,0);
                        assert!(GetWindowRgn(input,r)>0);
                        assert_ne!(PtInRegion(r,(470.*scene.scale) as i32,(16.*scene.scale) as i32),0);
                        assert_eq!(PtInRegion(r,(10.*scene.scale) as i32,4),0);
                        DeleteObject(r);
                    }
                    if steps<24{change(input,&mut scene,steps%2==0)?}
                    if steps==31{change(input,&mut scene,true)?}
                    if steps==41{
                        let r=CreateRectRgn(0,0,0,0);
                        assert!(GetWindowRgn(input,r)>0);
                        assert!(PtInRegion(r,(298.*scene.scale) as i32,(190.*scene.scale) as i32)!=0);
                        assert_eq!(PtInRegion(r,0,(237.*scene.scale) as i32),0);
                        DeleteObject(r);
                        std::fs::write("exercised",b"ok").unwrap();
                    }
                    if steps==63{break}
                    steps+=1;
                }
                _=>{}
            },
            _=>{TranslateMessage(&msg);DispatchMessageW(&msg);}
        }
    }
    let _=media.send.send(Command::Exit);
    UnregisterHotKey(input,1);
    drop(scene);
    DestroyWindow(input);DestroyWindow(show);CloseHandle(mutex);
    Ok(())
}
fn main(){
    if std::env::args().any(|a|a=="--license"){
        unsafe{MessageBoxW(nil(),format!("{NOTICE}\0").encode_utf16().collect::<Vec<_>>().as_ptr(),w!("Smooth MIT notice"),MB_OK);}
        return
    }
    if let Err(e)=unsafe{run()}{
        if std::env::args().any(|a|a=="--smoke-test"||a=="--exercise"){let _=std::fs::write("failure.txt",e.to_string());}
        else{unsafe{MessageBoxW(nil(),format!("{e}\0").encode_utf16().collect::<Vec<_>>().as_ptr(),w!("SayDo Native"),MB_OK|MB_ICONERROR);}}
        std::process::exit(1)
    }
}
