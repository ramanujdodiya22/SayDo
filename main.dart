import 'package:flutter/material.dart';
import 'package:flutter/physics.dart';
const ink=Color(0xff19181c), paper=Color(0xfffaf9f6), lilac=Color(0xffebd9ff), violet=Color(0xffd9bbfa), peach=Color(0xffffbe98), sky=Color(0xffabcfff), yellow=Color(0xffffe17a), mint=Color(0xffa7dfd9), muted=Color(0xff69676f);
void main()=>runApp(MaterialApp(debugShowCheckedModeBanner:false,theme:ThemeData(fontFamily:'instrument_500',scaffoldBackgroundColor:paper,colorScheme:ColorScheme.fromSeed(seedColor:violet)),home:const Demo()));
Widget t(String s,[double z=14,Color c=ink,String f='instrument_500'])=>Text(s,style:TextStyle(fontFamily:f,fontSize:z,height:1.2,color:c));
Widget b(String s,[double z=16,Color c=ink])=>t(s,z,c,'bricolage_700');
Widget mono(String s)=>t(s,10,muted,'space_mono_400');
Widget col(List<Widget> kids)=>Column(crossAxisAlignment:CrossAxisAlignment.start,mainAxisSize:MainAxisSize.min,children:kids);
Widget row(List<Widget> kids)=>Row(children:kids);
Widget gap([double n=12])=>SizedBox(width:n,height:n);
Widget pair(Widget a,Widget b)=>row([Expanded(child:a),gap(8),Expanded(child:b)]);
Widget box(Color c,Widget child,[double pad=14,double r=18])=>Container(padding:EdgeInsets.all(pad),decoration:BoxDecoration(color:c,borderRadius:BorderRadius.circular(r)),child:child);
class Tap extends StatefulWidget{
 final Widget child;final VoidCallback act;
 const Tap(this.child,this.act,{super.key});
 @override State<Tap> createState()=>_Tap();
}
class _Tap extends State<Tap> with SingleTickerProviderStateMixin{
 late final ctrl=AnimationController.unbounded(vsync:this,value:1);
 void spring(double end)=>ctrl.animateWith(SpringSimulation(const SpringDescription(mass:1,stiffness:520,damping:24),ctrl.value,end,ctrl.velocity));
 @override void dispose(){ctrl.dispose();super.dispose();}
 @override Widget build(BuildContext c)=>GestureDetector(behavior:HitTestBehavior.opaque,onTapDown:(_)=>spring(.94),onTapCancel:()=>spring(1),onTapUp:(_)=>spring(1),onTap:widget.act,child:ScaleTransition(scale:ctrl,child:widget.child));
}
Widget chip(String s,VoidCallback action,[bool active=true])=>Tap(box(active?ink:Colors.white,b(s,13,active?Colors.white:ink),12,30),action);
Widget badge(IconData i,Color c)=>box(c,Icon(i,size:19,color:ink),9,13);
class Demo extends StatefulWidget{const Demo({super.key});@override State<Demo> createState()=>_Demo();}
class _Demo extends State<Demo>{
 int tab=0,filter=0,opened=-1;
 String query='';
 final tasks=['Submit tax receipts','Review Q1 roadmap','Call Avinash','Book train tickets','Pack sunscreen','Morning walk'];
 final done=<String>{'Morning walk'};
 final places=['Inbox','Goa trip','Work','Design','Health','Ideas','Personal','Shopping'];
 final expenses=[('Lunch with Aman',900),('Metro pass',500),('Groceries',730)];
 final amount=TextEditingController(text:'501 petrol');
 @override void dispose(){amount.dispose();super.dispose();}
 void change(VoidCallback f)=>setState(f);
 void go(int i){FocusScope.of(context).unfocus();change((){tab=i;query='';});}
 void sheet(String title,List<String> lines,{bool entry=false,bool capture=false}){
 String value='';
 showModalBottomSheet<void>(context:context,backgroundColor:paper,isScrollControlled:true,showDragHandle:true,builder:(ctx)=>Padding(padding:EdgeInsets.fromLTRB(20,0,20,MediaQuery.viewInsetsOf(ctx).bottom+32),child:SingleChildScrollView(child:col([
 b(title,26),gap(),for(final s in lines)...[box(Colors.white,row([Expanded(child:t(s))])),gap(6)],
 if(entry)...[TextField(autofocus:true,onChanged:(s)=>value=s.trim(),onSubmitted:(_){},decoration:InputDecoration(hintText:tab==0?'Task name':'Space name')),gap(),chip('Save',(){if(value.isEmpty)return;change((){if(tab==0){tasks.insert(0,value);filter=0;}else{places.add(value);opened=places.length-1;}});Navigator.pop(ctx);})],
 if(capture)for(int i=0;i<3;i++)... [Tap(box([lilac,sky,peach][i],row([Expanded(child:b(['New task','New space','Log expense'][i])),const Icon(Icons.arrow_forward)])),(){Navigator.pop(ctx);go(i);if(i!=2)sheet(i==0?'New task':'New space',[],entry:true);}),gap(8)]
 ]))));
 }
 Widget progress(double p)=>ClipRRect(borderRadius:BorderRadius.circular(8),child:TweenAnimationBuilder<double>(duration:const Duration(milliseconds:520),curve:Curves.easeOutCubic,tween:Tween(begin:0,end:p),builder:(_,v,__)=>LinearProgressIndicator(value:v,color:ink,backgroundColor:Colors.black12,minHeight:6)));
 Widget stat(String name,String val,String desc,Color c,double p)=>box(c,col([mono(name),gap(),b(val,31),gap(6),progress(p),gap(8),t(desc,12)]));
 Widget today(){
 final open=tasks.where((s)=>!done.contains(s)).toList();
 final high=open.where((s)=>tasks.indexOf(s)<2).toList();
 final shown=[tasks,open,high,done.toList()][filter];
 return col([
 pair(stat('PROGRESS','${(100*done.length/tasks.length).round()}%','${done.length} of ${tasks.length} tasks done',lilac,done.length/tasks.length),stat('PRIORITY','${high.length} high','${open.length} remaining',peach,high.length/tasks.length)),gap(8),
 pair(Tap(box(yellow,col([const Icon(Icons.wb_sunny_outlined,size:20),gap(8),b('Morning plan',15),t('Pick top 3',12)])),()=>sheet('Morning plan',open.take(3).toList())),Tap(box(sky,col([const Icon(Icons.nightlight_outlined,size:20),gap(8),b('Evening review',15),t('Wrap up at 8 PM',12)])),()=>sheet('Evening review',['${done.length} completed',...open]))),
 gap(20),row([b('Today',21),const Spacer(),mono('${open.length} OPEN')]),gap(),
 SingleChildScrollView(scrollDirection:Axis.horizontal,child:row([for(int i=0;i<4;i++)... [chip(['All','Open','Priority','Done'][i],()=>change(()=>filter=i),filter==i),gap(6)]])),gap(),
 if(shown.isEmpty)t('All clear'),
 for(final s in shown)...[Tap(AnimatedContainer(duration:const Duration(milliseconds:260),padding:const EdgeInsets.all(14),decoration:BoxDecoration(color:done.contains(s)?lilac:Colors.white,borderRadius:BorderRadius.circular(16)),child:row([
 AnimatedSwitcher(duration:const Duration(milliseconds:320),transitionBuilder:(w,a)=>ScaleTransition(scale:CurvedAnimation(parent:a,curve:Curves.easeOutBack),child:w),child:Icon(done.contains(s)?Icons.check_circle:Icons.radio_button_unchecked,key:ValueKey(done.contains(s)),color:ink)),gap(),Expanded(child:col([b(s,15),gap(4),t(done.contains(s)?'Completed':['Work · 10:00 AM','Work · 1:30 PM','Personal · 6:00 PM','Goa trip','Goa trip','Health'][tasks.indexOf(s)%6],12,muted)])),if(high.contains(s))box(peach,t('High',11),6)
 ])),()=>change((){if(!done.add(s))done.remove(s);}),key:ValueKey(s)),gap(6)] ]);
 }
 Widget spaces()=>col([
 pair(box(peach,col([badge(Icons.checklist,Colors.white),gap(),b('All tasks'),t('${tasks.length-done.length} open',12)])),box(sky,col([badge(Icons.bookmarks_outlined,Colors.white),gap(),b('Notes & links'),t('18 saved',12)]))),gap(),
 box(Colors.white,TextField(onChanged:(v)=>change(()=>query=v.toLowerCase()),decoration:const InputDecoration(border:InputBorder.none,prefixIcon:Icon(Icons.search),hintText:'Search spaces')),2,30),gap(),
 for(int i=0;i<places.length;i++)if(places[i].toLowerCase().contains(query))...[
 if(i==1||i==4)...[gap(),b(i==1?'Pinned':'Active spaces',19),gap()],
 Tap(box(i==0?lilac:Colors.white,col([row([badge([Icons.inbox_outlined,Icons.flight_takeoff,Icons.work_outline,Icons.palette_outlined,Icons.favorite_border,Icons.lightbulb_outline,Icons.person_outline,Icons.shopping_bag_outlined][i%8],[Colors.white,peach,sky,violet,mint,yellow][i%6]),gap(),Expanded(child:col([b(places[i]),gap(3),t(i>=8?'New space':'${[2,3,3,1,2,1,1,2][i]} open',12,muted)])),AnimatedRotation(turns:opened==i ? 0.25 : 0,duration:const Duration(milliseconds:260),child:const Icon(Icons.chevron_right))]),
 AnimatedSize(duration:const Duration(milliseconds:360),curve:Curves.easeOutCubic,child:opened!=i?const SizedBox(width:double.infinity):col([gap(),progress(i>=8?0:.6),gap(),t(i>=8?'Ready for your first task':['Review saved links','Book train tickets · Pack sunscreen','Submit tax receipts · Review Q1 roadmap','Collect inspiration','Morning walk','Read saved notes','Call Avinash','Restock kitchen'][i])]))]),12),()=>change(()=>opened=i==opened?-1:i)),gap(6)]]);
 void add(){
 final m=RegExp(r'^(\d{1,6})\s+(.+)$').firstMatch(amount.text.trim());
 if(m==null||int.parse(m[1]!)==0){sheet('Try “501 petrol”',['Enter an amount, then a description.']);return;}
 change(()=>expenses.insert(0,(m[2]!,int.parse(m[1]!))));amount.clear();FocusScope.of(context).unfocus();
 }
 Widget money(){
 final total=expenses.fold<int>(0,(a,e)=>a+e.$2);
 return col([pair(stat('DEC SPENT','₹$total','of ₹5,000 budget',peach,(total/5000).clamp(0.0,1.0)),stat('REMAINING','₹${5000-total}','left this month',mint,(1-total/5000).clamp(0.0,1.0))),gap(22),mono('QUICK ADD'),gap(),
 box(Colors.white,row([Expanded(child:TextField(controller:amount,onSubmitted:(_)=>add(),decoration:const InputDecoration(hintText:'501 petrol',border:InputBorder.none))),chip('+ Add',add)]),9),gap(),row([for(final s in ['Today','UPI','No split'])... [box([sky,lilac,yellow][['Today','UPI','No split'].indexOf(s)],b(s,13),10,24),gap(6)]]),gap(24),
 b('Spending breakdown',19),gap(),row([for(int i=0;i<3;i++)Expanded(flex:[900,500,total-1400][i],child:box([peach,sky,yellow][i],const SizedBox(height:12),1,4))]),gap(),t('Food   ₹900      Travel   ₹500      Other   ₹${total-1400}',12),gap(24),
 row([b('Recent transactions',19),const Spacer(),if(expenses.length>3)chip('Undo',()=>change(()=>expenses.removeAt(0)),false)]),gap(),
 for(final e in expenses)...[box(Colors.white,row([badge(Icons.wallet_outlined,lilac),gap(),Expanded(child:b(e.$1,15)),b('₹${e.$2}')])),gap(6)]]);
 }
 @override Widget build(BuildContext context)=>Scaffold(body:SafeArea(child:Column(children:[
 Padding(padding:const EdgeInsets.fromLTRB(16,16,16,12),child:row([box(violet,b('R'),12,30),gap(),Expanded(child:col([mono(['SAT, JAN 2 · FLUTTER','${places.length} SPACES · FLUTTER','DECEMBER · FLUTTER'][tab]),b(['Good morning','Spaces','Money'][tab],22)])),if(tab!=2)chip(tab==0?'+ Task':'+ New',()=>sheet(tab==0?'New task':'New space',[],entry:true))else Tap(badge(Icons.history,Colors.white),()=>sheet('History',expenses.map((e)=>'${e.$1}   ₹${e.$2}').toList()))])),
 Expanded(child:AnimatedSwitcher(duration:const Duration(milliseconds:370),switchInCurve:Curves.easeOutCubic,layoutBuilder:(child,old)=>child!,transitionBuilder:(w,a)=>SlideTransition(position:Tween(begin:const Offset(.10,0),end:Offset.zero).animate(a),child:w),child:SingleChildScrollView(key:ValueKey(tab),padding:const EdgeInsets.all(16),child:[today,spaces,money][tab]()))),
 if(MediaQuery.viewInsetsOf(context).bottom==0)Padding(padding:const EdgeInsets.fromLTRB(16,6,16,12),child:box(ink,row([for(int i=0;i<4;i++)Expanded(child:Tap(Center(child:i==2?badge(Icons.auto_awesome,violet):AnimatedContainer(duration:const Duration(milliseconds:300),curve:Curves.easeOutBack,padding:const EdgeInsets.symmetric(vertical:7,horizontal:11),decoration:BoxDecoration(color:(i==3?2:i)==tab?lilac:ink,borderRadius:BorderRadius.circular(20)),child:Column(mainAxisSize:MainAxisSize.min,children:[Icon([Icons.home_outlined,Icons.grid_view,Icons.star,Icons.wallet_outlined][i],size:20,color:(i==3?2:i)==tab?ink:Colors.white),t(['Today','Spaces','','Money'][i],11,(i==3?2:i)==tab?ink:Colors.white)]))),()=>i==2?sheet('Quick capture',[],capture:true):go(i==3?2:i))) ]),6,36))
 ])));
}
