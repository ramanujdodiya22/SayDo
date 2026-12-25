// Arithmetic only. No script execution or network access.
export function calculate(input){
 const s=input.replace(/[×÷−]/g,c=>({'×':'*','÷':'/','−':'-'})[c]).trim()
 const tokens=s.match(/(?:\d+\.?\d*|\.\d+)(?:e[+-]?\d+)?|[()+*/%\-]/gi)||[]
 const fail=()=>{throw Error('Check expression')}
 if(s.length>200||tokens.join('')!==s.replace(/\s/g,''))fail()
 let i=0
 function atom(){
  const t=tokens[i++]
  if(t==='-'||t==='+')return (t==='-'?-1:1)*atom()
  let n
  if(t==='('){n=sum();if(tokens[i++]!==')')fail()}
  else n=Number(t)
  if(tokens[i]==='%'){i++;n/=100}
  return n
 }
 function product(){
  let n=atom()
  while(['*','/'].includes(tokens[i]))n=tokens[i++]==='*'?n*atom():n/atom()
  return n
 }
 function sum(){
  let n=product()
  while(['+','-'].includes(tokens[i]))n+=tokens[i++]==='+'?product():-product()
  return n
 }
 const n=sum()
 if(i!==tokens.length||!Number.isFinite(n))fail()
 return String(+n.toPrecision(14))
}
export function capture(text,now=new Date()){
 const m=text.trim().match(/^(.+?)\s+(today|tomorrow)(?:\s+(?:at\s+)?(\d{1,2})(?::(\d\d))?\s*(am|pm)?)?$|^(.+?)\s+at\s+(\d{1,2})(?::(\d\d))?\s*(am|pm)$/i)
 if(!m)return null
 let h=Number(m[3]??m[7]??9),min=Number(m[4]??m[8]??0),ap=(m[5]||m[9])?.toLowerCase()
 if(h>23||min>59||ap&&(h<1||h>12))return null
 if(ap)h=h%12+(ap==='pm'?12:0)
 const d=new Date(now)
 d.setHours(h,min,0,0)
 if(m[2]?.toLowerCase()==='tomorrow'||!m[2]&&d<=now)d.setDate(d.getDate()+1)
 return {title:(m[1]||m[6]).trim(),dueAt:+d}
}
