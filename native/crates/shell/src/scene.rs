use std::{rc::Rc,time::Instant};
use windows::{core::*,Win32::{Foundation::HWND,System::WinRT::Composition::ICompositorDesktopInterop},UI::Composition::{*,Desktop::DesktopWindowTarget}};
use windows_numerics::Vector2;
use smooth_compose::{Gfx,Layer,Align,Painter,Bitmap,TextStyle,glass::drive};
use smooth_motion::Animated;
use smooth_shapes::{rect,color::{rgb,Color}};
use saydo_core::*;

fn label(p:&Painter,s:&str,x:f32,y:f32,w:f32,h:f32,size:f32,bold:bool,center:bool,col:Color){
    p.text(s,rect(x,y,w,h),TextStyle{size,weight:if bold{600}else{400},color:col,
        align:if center{Align::Center}else{Align::Left},wrap:false});
}
fn panel(p:&mut Painter,t:&Track,art:Option<&Bitmap>,pin:bool,clock:&str){
    let white=Color::WHITE;
    let muted=rgb(0x94b5c0);
    p.fill_gradient(rect(0.,0.,W,H),0.,&[(0.,rgb(0x020203)),(0.55,rgb(0x020203)),(1.,rgb(0x07101f))],false);
    p.fill(rect(14.,4.,31.,30.),14.,rgb(0x29292b));
    p.icon('\u{e80f}',rect(14.,4.,31.,30.),15.,white);
    p.icon(if pin{'\u{e77a}'}else{'\u{e718}'},rect(813.,1.,34.,36.),16.,if pin{white}else{rgb(0xbcbcc1)});
    p.icon('\u{e711}',rect(893.,1.,34.,36.),13.,rgb(0xbcbcc1));
    let cover=rect(26.,45.,81.,81.);
    if let Some(b)=art{p.image(b,cover,16.,1.);p.image(b,rect(597.,45.,343.,173.),12.,0.12)}
    else{p.fill(cover,16.,rgb(0x252528));p.icon('\u{e8d6}',cover,16.,white)}
    let empty=t.title.is_empty();
    p.shared().set_family("Georgia");
    p.condensed(if empty{"No media playing"}else{&t.title},
        rect(121.,if empty{60.}else{46.},424.,45.),
        TextStyle{size:30.,weight:600,align:Align::Left,color:white,wrap:false},0.735);
    p.shared().set_family("Segoe UI");
    label(p,&t.artist,122.,90.,420.,28.,18.,false,false,rgb(0xb9b9bf));
    for i in 0..5{
        let height=if t.playing{[9.,17.,12.,21.,7.][i]}else{3.};
        p.fill(rect(554.+i as f32*6.,86.-height/2.,3.,height),1.5,rgb(0x848697));
    }
    p.fill(rect(596.,45.,1.,174.),0.,rgb(0x19191c));
    label(p,&fmt(t.seconds),18.,135.,44.,30.,13.,false,true,muted);
    label(p,&fmt(t.length),545.,135.,48.,30.,13.,false,true,muted);
    p.fill(rect(64.,147.,479.,7.),3.5,rgb(0x202124));
    if t.length>0.{p.fill(rect(64.,147.,479.*(t.seconds/t.length).clamp(0.,1.) as f32,7.),3.5,white)}
    for (x,glyph,enabled) in [(233.,'\u{e892}',t.prev),(298.,if t.playing{'\u{e769}'}else{'\u{e768}'},t.toggle),(363.,'\u{e893}',t.next)]{
        p.icon(glyph,rect(x-21.,169.,42.,42.),if x==298.{23.}else{18.},if enabled{white}else{rgb(0x62646c)});
    }
    label(p,if empty{"Play a song"}else{clock},616.,100.,302.,30.,15.,true,false,white);
    label(p,if empty{"Open Spotify or YouTube"}else if t.playing{"Now playing"}else{"Paused"},616.,127.,302.,28.,14.,false,false,rgb(0xc8d2df));
}
fn idle(p:&mut Painter,t:&Track,art:Option<&Bitmap>,clock:&str){
    if t.title.is_empty(){label(p,clock,420.,0.,100.,30.,13.,true,true,Color::WHITE)}
    else{
        if let Some(b)=art{p.image(b,rect(337.,6.,32.,32.),7.,1.)}
        else{p.icon('\u{e8d6}',rect(337.,6.,32.,32.),15.,Color::WHITE)}
        label(p,&t.title,379.,0.,192.,44.,14.,true,false,Color::WHITE);
        p.icon(if t.playing{'\u{e767}'}else{'\u{e769}'},rect(576.,6.,28.,32.),14.,Color::WHITE);
    }
}
pub struct Scene{
    pub gfx:Rc<Gfx>, _target:DesktopWindowTarget,props:CompositionPropertySet,
    panel:Layer,small:Layer,shoulders:Layer, pub scale:f32,
    values:[Animated;4],pub expanded:bool,pub pinned:bool,pub track:Track,
    pub art:Option<Rc<Bitmap>>,pub stamp:Instant,
}
impl Scene{
    pub fn new(hwnd:usize,scale:f32)->Result<Self>{
        let gfx=Gfx::new()?;
        let c=&gfx.compositor;
        let target=unsafe{c.cast::<ICompositorDesktopInterop>()?.CreateDesktopWindowTarget(HWND(hwnd as _),false)?};
        let root=c.CreateContainerVisual()?;
        target.SetRoot(&root)?;
        let body=c.CreateContainerVisual()?;
        body.SetSize(Vector2{X:W*scale,Y:H*scale})?;
        root.Children()?.InsertAtTop(&body)?;
        let props=c.CreatePropertySet()?;
        for (name,v) in [("k",scale),("width",100.),("height",30.),("radius",13.),("open",0.)]{props.InsertScalar(&HSTRING::from(name),v)?}
        let expr=|s:&str|->Result<ExpressionAnimation>{
            let e=c.CreateExpressionAnimationWithExpression(&HSTRING::from(s))?;
            e.SetReferenceParameter(h!("g"),&props)?;Ok(e)
        };
        let geo=c.CreateRoundedRectangleGeometry()?;
        geo.StartAnimation(h!("Offset"),&expr("Vector2((940-g.width)*0.5*g.k,-g.radius*g.k)")?)?;
        geo.StartAnimation(h!("Size"),&expr("Vector2(g.width*g.k,(g.height+g.radius)*g.k)")?)?;
        geo.StartAnimation(h!("CornerRadius"),&expr("Vector2(g.radius*g.k,g.radius*g.k)")?)?;
        body.SetClip(&c.CreateGeometricClipWithGeometry(&geo)?)?;
        let bg=c.CreateSpriteVisual()?;
        bg.SetBrush(&c.CreateColorBrushWithColor(windows::UI::Color{A:255,R:2,G:2,B:3})?)?;
        bg.SetSize(Vector2{X:W*scale,Y:H*scale})?;
        body.Children()?.InsertAtTop(&bg)?;
        let panel=gfx.layer()?;let small=gfx.layer()?;let shoulders=gfx.layer()?;
        body.Children()?.InsertAtTop(&panel.visual)?;
        body.Children()?.InsertAtTop(&small.visual)?;
        root.Children()?.InsertAtTop(&shoulders.visual)?;
        panel.visual.StartAnimation(h!("Opacity"),&expr("Clamp((g.open-0.28)*1.5,0,1)")?)?;
        for l in [&small,&shoulders]{l.visual.StartAnimation(h!("Opacity"),&expr("Clamp(1-g.open*4,0,1)")?)?;}
        Ok(Self{gfx,_target:target,props,panel,small,shoulders,scale,
            values:[100.,30.,13.,0.].map(Animated::new),expanded:false,pinned:false,
            track:Track::default(),art:None,stamp:Instant::now()})
    }
    pub fn bounds(&self)->(f32,f32,f32){
        let now=Instant::now();
        let [w,h,r,_]=self.values.each_ref().map(|a|a.value(now)*self.scale);
        (w,h,r)
    }
    pub fn moving(&self)->bool{let now=Instant::now();self.values.iter().any(|v|!v.settled(now))}
    pub fn change(&mut self,open:bool,reduced:bool)->Result<()>{
        self.expanded=open;
        let goal=if open{[W,H,36.,1.]}else if self.track.title.is_empty(){[100.,30.,13.,0.]}else{[292.,44.,13.,0.]};
        let now=Instant::now();
        for (i,name) in ["width","height","radius","open"].iter().enumerate(){
            let a=&mut self.values[i];
            if goal[i]!=a.target()||reduced&&!a.settled(now){
                drive(&self.gfx.compositor,&self.props,&HSTRING::from(*name),a,goal[i],(!reduced).then_some(SPRING),now)?;
            }
        }
        Ok(())
    }
    pub fn update(&mut self,mut t:Track){
        self.art=t.art.take().map(|(w,h,b)|Bitmap::new(w,h,b));
        self.track=t;self.stamp=Instant::now();
    }
    pub fn paint(&self,clock:&str,all:bool)->Result<()>{
        let k=self.scale;
        let mut t=self.track.clone();
        if t.playing&&t.length>0.{t.seconds=(t.seconds+self.stamp.elapsed().as_secs_f64()).min(t.length)}
        if all||!self.expanded{
            self.small.paint(W,44.,k,|p|idle(p,&t,self.art.as_deref(),clock))?;
            let half=if t.title.is_empty(){50.}else{146.};
            self.shoulders.paint(W,13.,k,|p|{
                for i in 0..(13.*k).ceil() as i32{
                    let y=i as f32/k;
                    let w=13.-(169.-(13.-y).powi(2)).max(0.).sqrt();
                    for x in [470.-half-w,470.+half]{p.fill(rect(x,y,w,1./k),0.,rgb(0x020203))}
                }
            })?;
        }
        if all||self.expanded{self.panel.paint(W,H,k,|p|panel(p,&t,self.art.as_deref(),self.pinned,clock))?}
        Ok(())
    }
    pub fn capture(&self)->Result<Vec<u8>>{
        self.gfx.offscreen(W as u32,H as u32,1.,|p|panel(p,&self.track,None,false,"12:00 PM"))
    }
}
