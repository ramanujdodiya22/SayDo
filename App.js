import React,{useState,useRef,useEffect} from 'react';
import {View,Text,Animated,Pressable,ScrollView,TextInput,Modal,PanResponder,Keyboard,StatusBar,LayoutAnimation,UIManager,KeyboardAvoidingView} from 'react-native';
import Icon from 'react-native-vector-icons/MaterialIcons';
UIManager.setLayoutAnimationEnabledExperimental?.(true);
const ink='#19181c',paper='#faf9f6',lilac='#ebd9ff',violet='#d9bbfa',peach='#ffbe98',sky='#abcfff',yellow='#ffe17a',mint='#a7dfd9',muted='#69676f',white='#fff';
const row={flexDirection:'row',alignItems:'center',gap:10},flex={flex:1},box=(backgroundColor=white,padding=14,borderRadius=18)=>({backgroundColor,padding,borderRadius}),field={...flex,color:ink,fontFamily:'instrument_500',fontSize:16,padding:8};
const t=(s,fontSize=14,color=ink,fontFamily='instrument_500')=><Text style={{fontSize,color,fontFamily,lineHeight:Math.ceil(fontSize*1.2),includeFontPadding:false}}>{s}</Text>;
const b=(s,z=16,c=ink)=>t(s,z,c,'bricolage_700'),mono=s=>t(s,10,muted,'space_mono_400');
const icon=(name,color=ink,size=21)=><Icon {...{name,color,size}}/>,badge=(name,c)=><View style={box(c,9,13)}>{icon(name,ink,19)}</View>;
const spring=(v,toValue)=>Animated.spring(v,{toValue,stiffness:520,damping:24,mass:1,useNativeDriver:true}).start();
function Tap({children,onPress,style}){
 const v=useRef(new Animated.Value(1)).current;
 return <Pressable accessibilityRole="button" style={style} onPressIn={()=>spring(v,.94)} onPressOut={()=>spring(v,1)} onPress={onPress}><Animated.View style={{transform:[{scale:v}]}}>{children}</Animated.View></Pressable>
}
const chip=(s,fn,on=true)=><Tap onPress={fn}><View style={box(on?ink:white,12,30)}>{b(s,13,on?white:ink)}</View></Tap>;
function Progress({p}){
 const v=useRef(new Animated.Value(0)).current;
 useEffect(()=>{Animated.timing(v,{toValue:Math.min(1,Math.max(0,p)),duration:520,useNativeDriver:false}).start()},[p,v]);
 return <View style={{height:6,...box('#0000001f',0,8)}}><Animated.View style={{height:6,...box(ink,0,8),width:v.interpolate({inputRange:[0,1],outputRange:['0%','100%']})}}/></View>
}
const stat=(name,val,desc,c,p)=><View style={{...box(c),...flex,gap:8}}>{mono(name)}{b(val,31)}<Progress p={p}/>{t(desc,12)}</View>;
function Transition({children}){
 const x=useRef(new Animated.Value(38)).current;
 useEffect(()=>{Animated.timing(x,{toValue:0,duration:370,useNativeDriver:true}).start()},[x]);
 return <Animated.View style={{gap:10,transform:[{translateX:x}]}}>{children}</Animated.View>
}
function Sheet({data,close,go,save}){
 const [value,set]=useState('');
 const y=useRef(new Animated.Value(480)).current;
 useEffect(()=>spring(y,0),[y]);
 const dismiss=()=>Animated.timing(y,{toValue:600,duration:190,useNativeDriver:true}).start(close);
 const pan=PanResponder.create({onMoveShouldSetPanResponder:(_,g)=>g.dy>6,onPanResponderMove:(_,g)=>y.setValue(Math.max(0,g.dy)),onPanResponderRelease:(_,g)=>g.dy>90||g.vy>.8?dismiss():spring(y,0),onPanResponderTerminate:()=>spring(y,0)});
 return <Modal transparent onRequestClose={dismiss}><KeyboardAvoidingView style={{...flex,justifyContent:'flex-end',backgroundColor:'#17151a66'}} behavior="height"><Pressable style={flex} onPress={dismiss}/><Animated.View style={{...box(paper,20,28),borderBottomLeftRadius:0,borderBottomRightRadius:0,paddingBottom:34,maxHeight:'85%',gap:12,transform:[{translateY:y}]}}>
 <View {...pan.panHandlers}><View style={{...box('#cdcacf',0,4),alignSelf:'center',height:5,width:40,marginBottom:22}}/>{b(data.title,26)}</View>
 <ScrollView keyboardShouldPersistTaps="handled" contentContainerStyle={{gap:8}}>
 {data.lines?.map((s,i)=><View key={i} style={box()}>{t(s)}</View>)}
 {data.entry&&<><TextInput autoFocus style={{...field,flex:undefined,...box()}} placeholderTextColor={muted} placeholder={data.title==='New task'?'Task name':'Space name'} value={value} onChangeText={set}/>{chip('Save',()=>value.trim()&&save(value.trim()))}</>}
 {data.capture&&['New task','New space','Log expense'].map((s,i)=><Tap key={i} onPress={()=>go(i)}><View style={{...row,...box([lilac,sky,peach][i]),justifyContent:'space-between'}}>{b(s)}{icon('arrow-forward')}</View></Tap>)}
 </ScrollView></Animated.View></KeyboardAvoidingView></Modal>
}
export default function App(){
 const [tab,setTab]=useState(0),[filter,setFilter]=useState(0),[opened,expand]=useState(-1),[query,search]=useState(''),[modal,show]=useState(null),[amount,type]=useState('501 petrol'),[keyboard,kb]=useState(false);
 const [tasks,setTasks]=useState(['Submit tax receipts','Review Q1 roadmap','Call Avinash','Book train tickets','Pack sunscreen','Morning walk']);
 const [done,mark]=useState(['Morning walk']);
 const [places,setPlaces]=useState(['Inbox','Goa trip','Work','Design','Health','Ideas','Personal','Shopping']);
 const [expenses,update]=useState([['Lunch with Aman',900],['Metro pass',500],['Groceries',730]]);
 useEffect(()=>{const a=Keyboard.addListener('keyboardDidShow',()=>kb(true)),d=Keyboard.addListener('keyboardDidHide',()=>kb(false));return ()=>{a.remove();d.remove()}},[]);
 const animate=()=>LayoutAnimation.configureNext({...LayoutAnimation.Presets.easeInEaseOut,duration:320});
 const open=tasks.filter(s=>!done.includes(s)),high=open.filter(s=>tasks.indexOf(s)<2),shown=[tasks,open,high,done][filter];
 const total=expenses.reduce((a,e)=>a+e[1],0);
 function go(i){Keyboard.dismiss();search('');setTab(i)}
 function entry(i){show({title:i===0?'New task':'New space',entry:true})}
 function save(v){if(tab===0){setTasks([v,...tasks]);setFilter(0)}else{expand(places.length);setPlaces([...places,v])}show(null)}
 function add(){const m=amount.trim().match(/^(\d{1,6})\s+(.+)$/);if(!m||!Number(m[1]))return show({title:'Try “501 petrol”',lines:['Enter an amount, then a description.']});animate();update([[m[2],Number(m[1])],...expenses]);type('');Keyboard.dismiss()}
 return <View style={{...flex,backgroundColor:paper}}><StatusBar backgroundColor={paper} barStyle="dark-content" translucent={false}/>
 <View style={{...row,padding:16,paddingBottom:12}}><View style={box(violet,12,30)}>{b('R')}</View><View style={flex}>{mono(['SAT, JAN 2',places.length+' SPACES','DECEMBER'][tab]+' · REACT NATIVE')}{b(['Good morning','Spaces','Money'][tab],22)}</View>
 {tab!==2?chip(tab===0?'+ Task':'+ New',()=>entry(tab)):<Tap onPress={()=>show({title:'History',lines:expenses.map(e=>e[0]+'   ₹'+e[1])})}>{badge('history',white)}</Tap>}</View>
 <ScrollView key={tab} style={flex} keyboardShouldPersistTaps="handled" contentContainerStyle={{padding:16}}><Transition>
 {tab===0&&<>
 <View style={row}>{stat('PROGRESS',Math.round(100*done.length/tasks.length)+'%',done.length+' of '+tasks.length+' tasks done',lilac,done.length/tasks.length)}{stat('PRIORITY',high.length+' high',open.length+' remaining',peach,high.length/tasks.length)}</View>
 <View style={row}>{['Morning plan','Evening review'].map((s,i)=><Tap key={s} style={flex} onPress={()=>show({title:s,lines:i?[done.length+' completed',...open]:open.slice(0,3)})}><View style={box(i?sky:yellow)}>{icon(i?'nights-stay':'wb-sunny')}<View style={{height:8}}/>{b(s,15)}{t(i?'Wrap up at 8 PM':'Pick top 3',12)}</View></Tap>)}</View>
 <View style={{...row,justifyContent:'space-between',marginTop:10}}>{b('Today',21)}{mono(open.length+' OPEN')}</View>
 <ScrollView horizontal contentContainerStyle={{gap:6}}>{['All','Open','Priority','Done'].map((s,i)=><View key={s}>{chip(s,()=>{animate();setFilter(i)},filter===i)}</View>)}</ScrollView>
 {!shown.length&&t('All clear')}
 {shown.map((s,i)=>{const checked=done.includes(s);return <Tap key={s+i} onPress={()=>{animate();mark(checked?done.filter(v=>v!==s):[...done,s])}}><View style={{...row,...box(checked?lilac:white,14,16)}}>{icon(checked?'check-circle':'radio-button-unchecked',ink,24)}<View style={{...flex,gap:4}}>{b(s,15)}{t(checked?'Completed':['Work · 10:00 AM','Work · 1:30 PM','Personal · 6:00 PM','Goa trip','Goa trip','Health'][tasks.indexOf(s)%6],12,muted)}</View>{high.includes(s)&&<View style={box(peach,6)}>{t('High',11)}</View>}</View></Tap>})}
 </>}
 {tab===1&&<>
 <View style={row}>{['All tasks','Notes & links'].map((s,i)=><View key={s} style={{...flex,...box(i?sky:peach),alignItems:'flex-start'}}>{badge(i?'bookmarks':'checklist',white)}<View style={{height:12}}/>{b(s)}{t(i?'18 saved':open.length+' open',12)}</View>)}</View>
 <View style={{...row,...box(white,5,30),paddingLeft:14}}>{icon('search')}<TextInput style={field} placeholderTextColor={muted} placeholder="Search spaces" onChangeText={v=>search(v.toLowerCase())}/></View>
 {places.map((s,i)=>s.toLowerCase().includes(query)&&<React.Fragment key={i}>
 {(i===1||i===4)&&b(i===1?'Pinned':'Active spaces',19)}
 <Tap onPress={()=>{animate();expand(i===opened?-1:i)}}><View style={box(i===0?lilac:white,12)}><View style={row}>{badge(['inbox','flight-takeoff','work-outline','palette','favorite-border','lightbulb-outline','person-outline','shopping-bag'][i%8],[white,peach,sky,violet,mint,yellow][i%6])}<View style={flex}>{b(s)}{t(i>=8?'New space':[2,3,3,1,2,1,1,2][i]+' open',12,muted)}</View>{icon(i===opened?'expand-more':'chevron-right')}</View>
 {opened===i&&<View style={{marginTop:12,gap:12}}><Progress p={i>=8?0:0.6}/>{t(i>=8?'Ready for your first task':['Review saved links','Book train tickets · Pack sunscreen','Submit tax receipts · Review Q1 roadmap','Collect inspiration','Morning walk','Read saved notes','Call Avinash','Restock kitchen'][i])}</View>}</View></Tap></React.Fragment>)}
 </>}
 {tab===2&&<>
 <View style={row}>{stat('DEC SPENT','₹'+total,'of ₹5,000 budget',peach,total/5000)}{stat('REMAINING','₹'+(5000-total),'left this month',mint,1-total/5000)}</View>
 <View style={{marginTop:12}}>{mono('QUICK ADD')}</View><View style={{...row,...box(white,9)}}><TextInput style={field} placeholderTextColor={muted} placeholder="501 petrol" value={amount} onChangeText={type} onSubmitEditing={add}/>{chip('+ Add',add)}</View>
 <View style={row}>{['Today','UPI','No split'].map((s,i)=><View key={s} style={box([sky,lilac,yellow][i],10,24)}>{b(s,13)}</View>)}</View>
 <View style={{marginTop:14}}>{b('Spending breakdown',19)}</View>
 <View style={{flexDirection:'row'}}>{[900,500,total-1400].map((v,i)=><View key={i} style={{flex:v,height:14,...box([peach,sky,yellow][i],1,4)}}/>)}</View>
 {t('Food   ₹900      Travel   ₹500      Other   ₹'+(total-1400),12)}
 <View style={{...row,justifyContent:'space-between',marginTop:14}}>{b('Recent transactions',19)}{expenses.length>3&&chip('Undo',()=>{animate();update(expenses.slice(1))},false)}</View>
 {expenses.map(([s,v],i)=><View style={{...box(),...row}} key={i}>{badge('account-balance-wallet',lilac)}<View style={flex}>{b(s,15)}</View>{b('₹'+v)}</View>)}
 </>}
 </Transition></ScrollView>
 {!keyboard&&<View style={{...row,...box(ink,6,36),marginHorizontal:16,marginBottom:12,marginTop:6,gap:0}}>{['Today','Spaces','','Money'].map((s,i)=>{const n=i===3?2:i,on=n===tab;return <Tap key={s} style={flex} onPress={()=>i===2?show({title:'Quick capture',capture:true}):go(n)}><View style={{alignItems:'center'}}>{i===2?badge('auto-awesome',violet):<View style={{...box(on?lilac:ink,7,20),paddingHorizontal:11,alignItems:'center'}}>{icon(['home','grid-view','','account-balance-wallet'][i],on?ink:white,20)}{t(s,11,on?ink:white)}</View>}</View></Tap>})}</View>}
 {modal&&<Sheet key={modal.title} data={modal} close={()=>show(null)} save={save} go={i=>{go(i);if(i===2)show(null);else entry(i)}}/>}
 </View>
}
