#![windows_subsystem="windows"]
use tauri::{Manager,Emitter};
use serde_json::{Value,json};
use std::{ptr::null_mut,fs,path::PathBuf,sync::atomic::{AtomicI32,Ordering},time::Duration};
use windows_sys::Win32::{Security::Cryptography::*,UI::{WindowsAndMessaging::*,Input::KeyboardAndMouse::*},Foundation::*,System::{Power::*,Threading::*},Storage::FileSystem::*};
use base64::{Engine,engine::general_purpose::STANDARD};
fn cpu_percent()->Option<u64>{
 static LAST:std::sync::Mutex<Option<(u64,u64)>>=std::sync::Mutex::new(None);
 let mut prev=LAST.lock().ok()?;
 let mut idle=FILETIME{dwHighDateTime:0,dwLowDateTime:0};
 let mut kernel=idle;
 let mut user=idle;
 if unsafe{GetSystemTimes(&mut idle,&mut kernel,&mut user)}==0{return None}
 let ticks=|t:FILETIME|((t.dwHighDateTime as u64)<<32) | t.dwLowDateTime as u64;
 let total=ticks(kernel)+ticks(user);
 let idle=ticks(idle);
 let (old_total,old_idle)=prev.replace((total,idle))?;
 let elapsed=total.checked_sub(old_total)?;
 if elapsed==0{return None}
 Some((100*elapsed.saturating_sub(idle.saturating_sub(old_idle))+elapsed/2)/elapsed)
}
fn test()->bool{std::env::args().any(|s|s=="--smoke-test")}
fn folder()->PathBuf{PathBuf::from(std::env::var_os("LOCALAPPDATA").unwrap()).join(if test(){"SayDoTest"}else{"SayDoDesktop"})}
fn dp(mut data:Vec<u8>,seal:bool)->Result<Vec<u8>,String>{
 unsafe{
 let input=CRYPT_INTEGER_BLOB{cbData:data.len() as u32,pbData:data.as_mut_ptr()};
 let mut out:CRYPT_INTEGER_BLOB=std::mem::zeroed();
 let ok=if seal{CryptProtectData(&input,null_mut(),null_mut(),null_mut(),null_mut(),1,&mut out)}else{CryptUnprotectData(&input,null_mut(),null_mut(),null_mut(),null_mut(),1,&mut out)};
 if ok==0{return Err("Cannot unlock saved data".into())}
 let result=std::slice::from_raw_parts(out.pbData,out.cbData as usize).to_vec();
 LocalFree(out.pbData as _);Ok(result)
 }}
#[tauri::command]
fn storage(key:String,data:Option<String>)->Result<String,String>{
 if !["state","desktop"].contains(&key.as_str()){return Err("key".into())}
 let path=folder().join(format!("{key}.dat"));
 if let Some(text)=data{
 let tmp=path.with_extension("new");
 fs::write(&tmp,dp(text.into_bytes(),true)?).map_err(|e|e.to_string())?;
 use std::os::windows::ffi::OsStrExt;
 let wide=|p:&PathBuf|p.as_os_str().encode_wide().chain(Some(0)).collect::<Vec<_>>();
 if unsafe{MoveFileExW(wide(&tmp).as_ptr(),wide(&path).as_ptr(),9)}==0{return Err("Save failed".into())}
 Ok(String::new())
 }else if path.exists(){String::from_utf8(dp(fs::read(path).map_err(|e|e.to_string())?,false)?).map_err(|e|e.to_string())}else{Ok("{}".into())}
}
#[tauri::command]
async fn http(url:String,body:Option<String>)->Result<String,String>{
 if !["https://ntfy.sh/","https://lrclib.net/api/search?","https://api.mymemory.translated.net/get?"].iter().any(|p|url.starts_with(*p)){return Err("host".into())}
 tauri::async_runtime::spawn_blocking(move||{
 use std::io::Read;
 let a=ureq::AgentBuilder::new().redirects(0).timeout(Duration::from_secs(15)).build();
 let response=if let Some(s)=body{let mut r=a.post(&url).set("Content-Type","text/plain");if s.len()>3800{r=r.set("Filename","saydo.txt")}r.send_string(&s)}else{a.get(&url).call()};
 let mut data=String::new();
 response.map_err(|_|"Service unavailable".to_string())?.into_reader().take(8388609).read_to_string(&mut data).map_err(|e|e.to_string())?;
 Ok(data)
 }).await.map_err(|e|e.to_string())?
}
#[tauri::command]
async fn updates()->Result<Value,String>{
 tauri::async_runtime::spawn_blocking(||{
  use std::io::Read;
  let get=|path:&str|->Result<Value,String>{
   let mut text=String::new();
   ureq::get(&format!("https://api.github.com/repos/ramanujdodiya22/SayDo/actions/{path}"))
    .set("User-Agent","SayDo-Windows").timeout(Duration::from_secs(12))
    .call().map_err(|_|"GitHub unavailable".to_string())?.into_reader().take(1048576)
    .read_to_string(&mut text).map_err(|e|e.to_string())?;
   serde_json::from_str(&text).map_err(|e|e.to_string())
  };
  let response=get("workflows/windows.yml/runs?branch=windows-preview&event=push&status=success&per_page=1")?;
  let run=&response["workflow_runs"][0];
  let number=run["run_number"].as_u64().ok_or("No build")?;
  let current=option_env!("GITHUB_RUN_NUMBER").unwrap_or("0").parse::<u64>().unwrap_or(0);
  if number<=current{return Ok(json!({"current":current}))}
  let id=run["id"].as_u64().ok_or("Missing run")?;
  let files=get(&format!("runs/{id}/artifacts"))?;
  let artifact=files["artifacts"].as_array().and_then(|a|a.iter().find(|x|x["name"]=="SayDo-Tauri" && x["expired"]==false)).and_then(|x|x["id"].as_u64()).ok_or("Build expired")?;
  Ok(json!({"current":current,"number":number,"run":id,"artifact":artifact}))
 }).await.map_err(|e|e.to_string())?
}
fn startup(action:Option<bool>)->Result<bool,String>{
 use std::os::windows::process::CommandExt;
 let mut cmd=std::process::Command::new("reg.exe");
 cmd.creation_flags(0x08000000);
 let key=r"HKCU\Software\Microsoft\Windows\CurrentVersion\Run";
 if let Some(enabled)=action{
   if enabled{
     let exe=std::env::current_exe().map_err(|e|e.to_string())?;
     let out=cmd.args(["add",key,"/v","SayDoIsland","/t","REG_SZ","/d"]).arg(format!("\"{}\"",exe.display())).arg("/f").output().map_err(|e|e.to_string())?;
     if !out.status.success(){return Err("Could not enable Windows startup".into())}
   }else{
     let exists=startup(None)?;
     if exists && !cmd.args(["delete",key,"/v","SayDoIsland","/f"]).output().map_err(|e|e.to_string())?.status.success(){return Err("Could not disable Windows startup".into())}
   }
 }
 Ok(std::process::Command::new("reg.exe").creation_flags(0x08000000).args(["query",key,"/v","SayDoIsland"]).output().map_err(|e|e.to_string())?.status.success())
}
#[tauri::command]
fn system(op:String,value:Option<String>)->Result<String,String>{
 match op.as_str(){
 "download"=>{let ids=value.unwrap_or_default();let (run,file)=ids.split_once('/').ok_or("Invalid build")?;
  let run=run.parse::<u64>().map_err(|_|"Invalid run")?;
  let file=file.parse::<u64>().map_err(|_|"Invalid artifact")?;
  std::process::Command::new("explorer.exe").arg(format!("https://github.com/ramanujdodiya22/SayDo/actions/runs/{run}/artifacts/{file}")).spawn().map_err(|e|e.to_string())?;
 },
 "startup-status"|"startup-on"|"startup-off"=>{let action=match op.as_str(){"startup-on"=>Some(true),"startup-off"=>Some(false),_=>None};return startup(action).map(|v|v.to_string())},
 "stats"=>unsafe{use windows_sys::Win32::System::SystemInformation::*;let mut m:MEMORYSTATUSEX=std::mem::zeroed();m.dwLength=std::mem::size_of::<MEMORYSTATUSEX>() as u32;let _=GlobalMemoryStatusEx(&mut m);return Ok(json!({"cpu":cpu_percent(),"ram":m.dwMemoryLoad}).to_string())},
 "read"|"copy"=>{let mut c=arboard::Clipboard::new().map_err(|e|e.to_string())?;if op=="read"{return Ok(c.get_text().unwrap_or_default())}c.set_text(value.unwrap_or_default()).map_err(|e|e.to_string())?},
 "play"|"prev"|"next"|"notifications"=>unsafe{let k=match op.as_str(){"play"=>179,"prev"=>177,"next"=>176,_=>78};if k==78{keybd_event(91,0,0,0)}keybd_event(k,0,0,0);keybd_event(k,0,2,0);if k==78{keybd_event(91,0,2,0)}},
 "quit"=>std::process::exit(0),
 "bell"=>{},
 _=>{}
 }Ok(String::new())
}
#[tauri::command]
async fn seek(seconds:f64,id:String)->Result<(),String>{
 if !seconds.is_finite()||seconds<0.{return Err("Invalid position".into())}
 tauri::async_runtime::spawn_blocking(move||{
  use windows::Media::Control::GlobalSystemMediaTransportControlsSessionManager as Sessions;
  let apply=||->Option<bool>{
   let session=Sessions::RequestAsync().ok()?.get().ok()?.GetCurrentSession().ok()?;
   let p=session.TryGetMediaPropertiesAsync().ok()?.get().ok()?;
   if format!("{}\n{}",p.Title().ok()?,p.Artist().ok()?)!=id{return None}
   session.TryChangePlaybackPositionAsync((seconds*1e7) as i64).ok()?.get().ok()
  };
  if apply()==Some(true){Ok(())}else{Err("Seeking is unavailable for this player".to_string())}
 }).await.map_err(|e|e.to_string())?
}
#[tauri::command]
async fn media(known:Option<String>)->Option<Value>{
 tauri::async_runtime::spawn_blocking(move||{
 use windows::{Media::Control::GlobalSystemMediaTransportControlsSessionManager as Sessions,Storage::Streams::DataReader};
 let s=Sessions::RequestAsync().ok()?.get().ok()?.GetCurrentSession().ok()?;
 let p=s.TryGetMediaPropertiesAsync().ok()?.get().ok()?;
 let t=s.GetTimelineProperties().ok()?;
 let title=p.Title().ok()?.to_string();
 let artist=p.Artist().ok()?.to_string();
 let id=format!("{title}\n{artist}");
 let image=if known.as_deref()==Some(id.as_str()){None}else{(||{let r=p.Thumbnail().ok()?.OpenReadAsync().ok()?.get().ok()?;let n=r.Size().ok()?;if n>1500000{return None}
 let stream=r.GetInputStreamAt(0).ok()?;let reader=DataReader::CreateDataReader(&stream).ok()?;
 let mut bytes=vec![0;reader.LoadAsync(n as u32).ok()?.get().ok()? as usize];reader.ReadBytes(&mut bytes).ok()?;Some(STANDARD.encode(bytes))})()};
 let playing=s.GetPlaybackInfo().ok()?.PlaybackStatus().ok()?.0==4;
 let updated=t.LastUpdatedTime().ok()?.UniversalTime;
 let now=std::time::SystemTime::now().duration_since(std::time::UNIX_EPOCH).ok()?.as_secs_f64();
 let age=(now-(updated as f64/1e7-11644473600.)).max(0.);
 let duration=t.EndTime().ok()?.Duration as f64/1e7;
 let base=t.Position().ok()?.Duration as f64/1e7;
 let position=base+if playing && updated>0 && base+age<=duration+1.{age}else{0.};
 Some(json!({"id":id,"title":title,"artist":artist,"art":image,"pos":position,"end":duration,"playing":playing}))
 }).await.ok().flatten()
}
static WIDTH:AtomicI32=AtomicI32::new(240);
static HEIGHT:AtomicI32=AtomicI32::new(36);
#[tauri::command]
fn bounds(w:i32,h:i32){WIDTH.store(w,Ordering::Relaxed);HEIGHT.store(h,Ordering::Relaxed)}
#[tauri::command]
fn ready(){if test(){assert!(cpu_percent().is_some_and(|v|v<=100));let _=fs::write(folder().join("passed"),"ok");}}
fn main(){
 unsafe{let key:Vec<u16>="Local\\SayDoDesktopPrototype".encode_utf16().chain(Some(0)).collect();let _handle=CreateMutexW(null_mut(),0,key.as_ptr());if GetLastError()==183{return}}
 fs::create_dir_all(folder()).unwrap();
 if !test(){let marker=folder().join("startup-initialized");if !marker.exists(){if startup(Some(true)).is_ok(){let _=fs::write(marker,"enabled");}}}
 tauri::Builder::default().invoke_handler(tauri::generate_handler![storage,http,system,media,bounds,ready,updates,seek]).setup(|app|{
 let _=cpu_percent();
 let w=app.get_webview_window("main").unwrap();
 let m=w.primary_monitor()?.unwrap();let dpi=m.scale_factor();
 let width=(1130f64.min(m.size().width as f64/dpi)).floor();
 w.set_size(tauri::LogicalSize::new(width,520.))?;
 w.set_position(tauri::PhysicalPosition::new((m.size().width as i32-(width*dpi) as i32)/2,0))?;
 let tray=tauri::menu::MenuBuilder::new(app).text("show","Open SayDo").text("settings","Settings").text("quit","Quit").build()?;
 tauri::tray::TrayIconBuilder::new().icon(app.default_window_icon().unwrap().clone()).menu(&tray).on_menu_event(|app,e|{if e.id.as_ref()=="quit"{app.exit(0)}else if let Some(win)=app.get_webview_window("main"){let _=win.set_focus();let _=win.emit("shortcut",e.id.as_ref());}}).build(app)?;
 let hot=w.clone();
 std::thread::spawn(move||unsafe{
 for (i,key) in [32,78,84].iter().enumerate(){RegisterHotKey(null_mut(),i as i32+1,0x4003,*key);}
 let mut msg:MSG=std::mem::zeroed();
 while GetMessageW(&mut msg,null_mut(),0,0)>0{if msg.message==WM_HOTKEY{let _=hot.emit("shortcut",match msg.wParam{1=>"add",2=>"next",_=>"timer"});}}
 });
 let center=m.size().width as i32/2;
 std::thread::spawn(move||unsafe{
 let mut active=true;
 let mut left_at:Option<std::time::Instant>=None;
 const LEAVE_GRACE:Duration=Duration::from_millis(250);
 loop{
   let mut pt:POINT=std::mem::zeroed();
   if GetCursorPos(&mut pt)!=0{
     let half=(WIDTH.load(Ordering::Relaxed).max(1) as f64*dpi/2.).ceil() as i32;
     let bottom=(HEIGHT.load(Ordering::Relaxed).max(1) as f64*dpi).ceil() as i32;
     let inside=pt.x>=center-half && pt.x<center+half && pt.y>=0 && pt.y<bottom;
     if inside{
       left_at=None;
       if !active{let _=w.set_ignore_cursor_events(false);let _=w.emit("inside",true);active=true}
     }else if active{
       let since=left_at.get_or_insert_with(std::time::Instant::now);
       if since.elapsed()>=LEAVE_GRACE{
         let _=w.set_ignore_cursor_events(true);let _=w.emit("inside",false);
         active=false;left_at=None;
       }
     }
   }
   std::thread::sleep(Duration::from_millis(if active{16}else{36}));
 }
 });
 Ok(())
 }).run(tauri::generate_context!()).expect("SayDo");
}

