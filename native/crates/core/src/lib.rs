use serde::{Deserialize, Serialize};
use smooth_motion::Spring;

pub const W:f32=940.;
pub const H:f32=238.;
pub const SPRING:Spring=Spring::new(29.,0.96);
#[derive(Debug,Clone,Default,Serialize,Deserialize)]
pub struct Track {
    pub title:String, pub artist:String, pub playing:bool,
    pub seconds:f64,pub length:f64,
    pub prev:bool,pub next:bool,pub toggle:bool,pub seek:bool,
    #[serde(skip)] pub art:Option<(u32,u32,Vec<u8>)>,
}
#[derive(Clone,Copy,PartialEq,Debug)]
pub enum Action { Prev,Toggle,Next,Seek(f64),Pin,Close }
pub fn grace(value:Option<u64>)->u64 { value.unwrap_or(250).clamp(200,300) }
pub fn hit(x:f32,y:f32,t:&Track)->Option<Action>{
    use Action::*;
    match (x,y){
        (812.0..=848.0,0.0..=37.0)=>Some(Pin),
        (891.0..=932.0,0.0..=37.0)=>Some(Close),
        (210.0..=255.0,168.0..=214.0) if t.prev=>Some(Prev),
        (273.0..=323.0,168.0..=214.0) if t.toggle=>Some(Toggle),
        (340.0..=387.0,168.0..=214.0) if t.next=>Some(Next),
        (64.0..=543.0,138.0..=163.0) if t.seek&&t.length>0.=>Some(Seek(((x-64.)/479.) as f64)),
        _=>None
    }
}
pub fn fmt(seconds:f64)->String{let s=seconds.max(0.) as u64;format!("{}:{:02}",s/60,s%60)}
#[cfg(test)]
mod tests{
 use super::*;
 use smooth_motion::Animated;
 use std::time::{Instant,Duration};
 #[test] fn reverse_without_jumps(){
  let mut motion=Animated::new(0.);
  let mut now=Instant::now();
  for i in 0..500{
   now+=Duration::from_millis(13+(i%79));
   let before=motion.at(now);
   motion.go(now,if i%2==0{1.}else{0.},Some(SPRING));
   let after=motion.at(now);
   assert!((before.0-after.0).abs()<0.0001&&(before.1-after.1).abs()<0.001);
  }
  assert_eq!(motion.value(now+Duration::from_secs(1)),0.);
 }
 #[test] fn controls(){
   let mut t=Track::default(); assert_eq!(hit(298.,190.,&t),None);
   t.toggle=true;t.seek=true;t.length=190.;
   for k in [1.,1.25,1.5,2.]{
    assert_eq!(hit(298.*k/k,190.*k/k,&t),Some(Action::Toggle));
    assert_eq!(hit(543.,150.,&t),Some(Action::Seek(1.)));
    assert_eq!(hit(909.,20.,&t),Some(Action::Close));
    assert_eq!(hit(850.,20.,&t),None);
   }
   assert_eq!([grace(None),grace(Some(0)),grace(Some(400))],[250,200,300]);
 }
}
