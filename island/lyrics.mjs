export function parseLyrics(text){
 const lines=[]
 for(const line of text.split(/\r?\n/)){
  const value=line.replace(/\[\d+:\d+(?:[.:]\d+)?\]/g,'').trim()
  if(!value)continue
  for(const [,min,sec,frac] of line.matchAll(/\[(\d+):(\d+)(?:[.:](\d+))?\]/g))
   lines.push([Number(min)*60+Number(sec)+Number('0.'+(frac||0)),value])
 }
 return lines.sort((a,b)=>a[0]-b[0])
}
const clean=t=>String(t||'').replace(/\s*[(\[][^)\]]*(?:official|video|lyrics?|audio|visuali[sz]er|4k|hd)[^)\]]*[)\]]/gi,'').replace(/\s*[-–]\s*Topic$/i,'').trim()
const norm=t=>clean(t).toLowerCase().replace(/[^\p{L}\p{N}]/gu,'')
export function metadata(song){
 let title=clean(song.title), artist=clean(song.artist)
 const split=title.match(/^(.+?)\s+[-–—]\s+(.+)$/)
 if(split){artist=split[1].trim();title=split[2].trim()}
 return {title,artist}
}
export async function findLyrics(song,request){
 const {title,artist}=metadata(song)
 if(!title)return []
 const queries=[{track_name:title,...(artist?{artist_name:artist}:{})}]
 if(artist)queries.push({track_name:title})
 for(const query of queries){
  const rows=JSON.parse(await request('https://lrclib.net/api/search?'+new URLSearchParams(query)))
  const matches=rows.filter(r=>r.syncedLyrics&&norm(r.trackName||r.name)===norm(title))
  const score=r=>(artist&&norm(r.artistName).includes(norm(artist))?0:15)+(r.duration&&song.end?Math.abs(r.duration-song.end):0)
  for(const r of matches.sort((a,b)=>score(a)-score(b))){
   if(artist&&!norm(r.artistName).includes(norm(artist))&&!(song.end&&r.duration&&Math.abs(song.end-r.duration)<4))continue
   const lines=parseLyrics(r.syncedLyrics)
   if(lines.length)return lines
  }
 }
 return []
}
export function position(song,now){
 const sec=(song.pos||0)+(song.playing&&song.sample!=null?Math.max(0,now-song.sample)/1000:0)
 return Math.min(sec,song.end>0?song.end:Infinity)
}
