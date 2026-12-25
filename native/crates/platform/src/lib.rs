//! Media sessions live entirely on an MTA worker. Notifications carry no UI pointers.
use saydo_core::{Track,Action};
use std::sync::mpsc::{self,Sender,Receiver};
use windows::{core::Result, Foundation::TypedEventHandler,Graphics::Imaging::*,
    Media::Control::{GlobalSystemMediaTransportControlsSession as Session,
    GlobalSystemMediaTransportControlsSessionManager as Manager,
    GlobalSystemMediaTransportControlsSessionMediaProperties as Properties},
    Win32::System::WinRT::{RoInitialize,RO_INIT_MULTITHREADED}};
use windows_sys::Win32::UI::WindowsAndMessaging::{PostMessageW,WM_APP};
pub const MEDIA:u32=WM_APP+7;

pub enum Command{Refresh,Rebind,Control(Action,String),Exit}
pub struct Media{pub send:Sender<Command>,pub updates:Receiver<Track>}
fn art(p:&Properties)->Result<(u32,u32,Vec<u8>)>{
    let stream=p.Thumbnail()?.OpenReadAsync()?.join()?;
    if stream.Size()?>4_000_000{return Err(windows::core::Error::empty())}
    let decoder=BitmapDecoder::CreateAsync(&stream)?.join()?;
    let transform=BitmapTransform::new()?;
    let (w,h)=(decoder.PixelWidth()?.max(1),decoder.PixelHeight()?.max(1));
    let k=(192.0/(w.max(h) as f64)).min(1.);
    let (w,h)=(((w as f64*k) as u32).max(1),((h as f64*k) as u32).max(1));
    transform.SetScaledWidth(w)?;transform.SetScaledHeight(h)?;
    let pixels=decoder.GetPixelDataTransformedAsync(BitmapPixelFormat::Bgra8,BitmapAlphaMode::Premultiplied,&transform,ExifOrientationMode::IgnoreExifOrientation,ColorManagementMode::DoNotColorManage)?.join()?.DetachPixelData()?;
    if pixels.len()!=w as usize*h as usize*4{return Err(windows::core::Error::empty())}
    Ok((w,h,pixels.to_vec()))
}
fn read(s:&Session)->Result<Track>{
    let p=s.TryGetMediaPropertiesAsync()?.join()?;
    let info=s.GetPlaybackInfo()?;
    let c=info.Controls()?;
    let mut t=Track{title:p.Title()?.to_string(),artist:p.Artist()?.to_string(),playing:info.PlaybackStatus()?.0==4,
        toggle:c.IsPlayPauseToggleEnabled()?,prev:c.IsPreviousEnabled()?,next:c.IsNextEnabled()?,
        seek:c.IsPlaybackPositionEnabled()?,art:art(&p).ok(),..Default::default()};
    if let Ok(tl)=s.GetTimelineProperties(){
        t.length=tl.EndTime()?.Duration as f64/1e7;
        t.seconds=tl.Position()?.Duration as f64/1e7;
        let age=std::time::SystemTime::now().duration_since(std::time::UNIX_EPOCH).unwrap_or_default().as_secs_f64()+11644473600.-tl.LastUpdatedTime()?.UniversalTime as f64/1e7;
        if t.playing&&age>0.&&t.seconds+age<=t.length{t.seconds+=age}
    }
    Ok(t)
}
fn act(s:&Session,a:Action,title:&str)->Result<bool>{
    if s.TryGetMediaPropertiesAsync()?.join()?.Title()?.to_string()!=title{return Ok(false)}
    match a{
        Action::Prev=>s.TrySkipPreviousAsync()?.join(),
        Action::Next=>s.TrySkipNextAsync()?.join(),
        Action::Toggle=>s.TryTogglePlayPauseAsync()?.join(),
        Action::Seek(k)=>s.TryChangePlaybackPositionAsync((s.GetTimelineProperties()?.EndTime()?.Duration as f64*k) as i64)?.join(),
        _=>Ok(false)
    }
}
pub fn start(hwnd:usize)->Media{
    let (send,rx)=mpsc::channel();
    let (publish,updates)=mpsc::channel();
    let wake=send.clone();
    std::thread::spawn(move||->Result<()>{
        unsafe{RoInitialize(RO_INIT_MULTITHREADED)?};
        let manager=Manager::RequestAsync()?.join()?;
        let w=wake.clone();
        let token=manager.CurrentSessionChanged(&TypedEventHandler::new(move|_,_|{let _=w.send(Command::Rebind);Ok(())}))?;
        'sessions:loop{
            let session=manager.GetCurrentSession().ok();
            macro_rules! listen{($event:ident)=>{session.as_ref().and_then(|s|{
                let w=wake.clone();
                s.$event(&TypedEventHandler::new(move|_,_|{let _=w.send(Command::Refresh);Ok(())})).ok()
            })}}
            let a=listen!(MediaPropertiesChanged);
            let b=listen!(PlaybackInfoChanged);
            let d=listen!(TimelinePropertiesChanged);
            let exit=loop{
                let snapshot=session.as_ref().and_then(|s|read(s).ok()).unwrap_or_default();
                if publish.send(snapshot).is_err(){break true}
                unsafe{PostMessageW(hwnd as _,MEDIA,0,0);}
                match rx.recv(){
                    Ok(Command::Refresh)=>{},
                    Ok(Command::Rebind)=>break false,
                    Ok(Command::Control(action,title))=>if let Some(s)=&session{let _=act(s,action,&title);},
                    _=>break true
                }
            };
            if let Some(s)=session{
                if let Some(t)=a{let _=s.RemoveMediaPropertiesChanged(t);}
                if let Some(t)=b{let _=s.RemovePlaybackInfoChanged(t);}
                if let Some(t)=d{let _=s.RemoveTimelinePropertiesChanged(t);}
            }
            if exit{break 'sessions}
        }
        manager.RemoveCurrentSessionChanged(token)
    });
    Media{send,updates}
}
