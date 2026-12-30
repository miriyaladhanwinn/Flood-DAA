// All boards and paths below come from validated input or the solver.
const $ = id => document.getElementById(id);
const names = {B:'Blue',G:'Green',Y:'Yellow',R:'Red',P:'Purple',O:'Orange'};
const colors = {B:'#70b5ff',G:'#4bd5a9',Y:'#ffdb5e',R:'#ff797e',P:'#b59afa',O:'#ffa960'};
const methods = {bt:'Backtracking',fast:'Pruned BT',bnb:'Branch & bound'};
const pages = {trace:'Search explorer',game:'Play against the solver',compare:'Search comparison',viva:'Viva practice'};
const presets = {demo:[$('grid').defaultValue,null],islands:['RB/BR',null],
  limit:['YRRR/BRYY/YBRR/RRRY',3],six:['BGY/RPO',null],fork:['BRGY/RRYG/BGBG/YGGB',null],done:['GGG/GGG',0]};
let board,cap,data,winner,mode='bnb',page='trace',step=0,timer=null,zoom=1;
let historyPath='',turn=0,question=0;
const events=()=>data[mode].events;
const label=p=>p||'Start';
const pathName=p=>[...p].map(c=>names[c]).join(' → ')||'Start';
const size=b=>b.length*b[0].length;
const chips=p=>[...p].map(c=>'<span class="move" style="background:'+colors[c]+'">'+names[c]+'</span>').join(' → ');
function after(b,path){
  for(const c of path)b=paint(b,component(b).inside,c);
  return b;
}
function draw(el,b,outline=true,side=270){
  const {inside}=component(b), w=b[0].length;
  el.style.gridTemplateColumns='repeat('+w+',1fr)';
  el.style.width='min(100%, '+Math.floor(side*w/Math.max(w,b.length))+'px)';
  el.setAttribute('aria-label',b.join(' / '));
  el.innerHTML=[...b.join('')].map((c,i)=>
    '<div class="cell'+(outline&&inside.has(i)?' in':'')+'" style="background:'+colors[c]+';font-size:'+
    Math.min(20,Math.floor(side/Math.max(b.length,w)*.43))+'px" title="'+names[c]+'">'+c+'</div>').join('');
}
function stop(){
  clearInterval(timer); timer=null; $('play').textContent='▶ Play';
}
function switchPage(key){
  stop(); page=key;
  for(const id in pages)$(id).hidden=id!==key;
  document.querySelectorAll('[data-page]').forEach(b=>b.setAttribute('aria-pressed',b.dataset.page===key));
  $('heading').textContent=pages[key];
  if(key==='trace')show(step);
  if(key==='game')renderGame();
  if(key==='compare')compare();
  if(key==='viva')quiz();
}
function run(input,limit,preset='custom'){
  const next={};
  for(const key of ['bnb','fast','bt']){
    const start=performance.now();
    next[key]=search(input,key,limit);
    next[key].ms=performance.now()-start;
  }
  const completed=Object.values(next).filter(r=>r.complete);
  if(new Set(completed.map(r=>r.path?.length)).size>1)throw Error('The solvers disagree on this board.');
  board=input; cap=limit; data=next; winner=completed[0];
  selected=preset; $('preset').value=preset;
  $('dims').textContent=board.length+' × '+board[0].length+' board  ·  '+(cap===null?'No move limit':'Move limit '+cap);
  $('source').textContent=board.join('/')+(cap===null?'':' · LIMIT '+cap);
  turn=0; historyPath=''; question=0;
  choose(mode);
  switchPage(page);
}
function loadPreset(key){
  const [input,limit]=presets[key];
  run(readGrid(input),limit,key);
}
function choose(key){
  stop(); mode=key; step=0; zoom=1;
  document.querySelectorAll('[data-mode]').forEach(b=>b.setAttribute('aria-pressed',b.dataset.mode===key));
  const r=data[key], list=events(), p=r.path;
  $('seek').max=list.length-1;
  $('play').disabled=list.length===1;
  $('answer').textContent=!r.complete?'Search incomplete':p===null?'No solution within the limit':
    !p?'Already solved · 0 moves':p.length+' minimum move'+(p.length===1?'':'s');
  $('path').innerHTML=r.complete&&p?chips(p):'';
  $('final').replaceChildren();
  if(r.complete&&p!==null){
    const el=document.createElement('div');el.className='board';$('final').append(el);draw(el,r.final,false,78);
  }
  $('status').textContent=(!r.complete?'60,000 nodes reached. Reduce the board or set a limit.':
    p===null?'Search finished. Increase or clear the move limit.':'Verified by replay. '+
    (Object.values(data).every(x=>x.complete)?'All three runs agree.':'Some other runs were incomplete.'))+
    (r.truncated?' Only the first '+list.length+' steps are displayed.':'');
  $('full').textContent=r.truncated?'Trace end':'Full tree';
  $('jumps').replaceChildren();
  const marks=[['First solution',list.findIndex(e=>e.action==='record')],
    ['First undo',list.findIndex(e=>e.action==='undo')],
    ['Best found',list.findIndex(e=>e.action==='record'&&e.path===p)],
    ['First cut',list.findIndex(e=>e.action==='prune')]];
  const added=new Set();
  for(const [title,i] of marks){
    if(i<0||added.has(i))continue;
    added.add(i);
    const btn=document.createElement('button');
    btn.textContent=title+' · '+(i+1);btn.onclick=()=>jump(i);$('jumps').append(btn);
  }
  if(r.truncated)$('jumps').append('Trace shortened');
  if(page==='trace')show(0);
}

// Each path identifies a particular occurrence in the tree, even on repeated boards.
function treeModel(last=step){
  const nodes=new Map();
  function add(path,b,i,status){
    const node={path,b,i,status,children:[]};
    nodes.set(path,node);
    if(path)nodes.get(path.slice(0,-1)).children.push(node);
    return node;
  }
  for(let i=0;i<=last;i++){
    const e=events()[i];
    const n=nodes.get(e.path)||add(e.path,e.board,i,e.action);
    if(e.action!=='undo'){
      n.status=e.action; n.i=i;
    }
    for(const p of e.children||[]) add(p,after(e.board,p.at(-1)),i,'pending');
  }
  // Place each parent halfway between the outside children.
  let leaves=0,depth=0;
  function layout(n){
    depth=Math.max(depth,n.path.length);
    n.children.forEach(layout);
    n.x=n.children.length?(n.children[0].x+n.children.at(-1).x)/2:leaves++*106+56;
    n.y=n.path.length*88+43;
  }
  layout(nodes.get(''));
  return {nodes,w:leaves*106+6,h:(depth+1)*88};
}
function tree(fit=false){
  const preview=step===0 && events().length>1 && data[mode].nodes<=50 && !data[mode].truncated;
  const el=$('tree'),e=events()[step],{nodes,w,h}=treeModel(preview?events().length-1:step);
  $('remaining').textContent=(preview?'Faded = preview':'Other nodes')+(mode==='bnb'?' · path / bound':'');
  const scale=Math.min((el.clientWidth-6)/w,(el.clientHeight-6)/h);
  if(fit)zoom=Math.min(1.5,scale);
  const z=zoom===1?Math.max(preview ? .43 : .74,Math.min(scale,1.16)):zoom;
  let lines='',boxes='';
  for(const n of nodes.values()){
    const {path:p,b,x,y,status}=n;
    const active=p===e.path, best=e.best!=null&&e.best.startsWith(p),cut=!preview&&status==='prune';
    const target=preview && active?0:n.i;
    const color=active?'#5142cf':cut?'#df4551':best?'#00866b':'#acb8d0';
    if(p){
      const par=nodes.get(p.slice(0,-1)), mid=y-44;
      lines+='<path d="M'+par.x+' '+(par.y+34)+' V'+mid+' H'+x+' V'+(y-34)+'" stroke="'+(best?'#009577':'#a5b0c7')+'" stroke-width="'+(best?2.7:1.4)+'" fill="none"/>';
    }
    const s=Math.min(46/b[0].length,43/b.length),left=-b[0].length*s/2,top=-10-b.length*s/2;
    const cost=p.length+component(b).h;
    const caption=(p.length>6?'…'+p.slice(-5):label(p))+(mode==='bnb'?' · '+cost:'');
    const title=label(p)+' / '+b.join('/')+' / '+(preview?'preview':status)+(mode==='bnb'?' / f = '+cost:'');
    boxes+='<g role="button" tabindex="0" aria-label="'+title+'" opacity="'+(preview&&!active ? .57 : 1)+'" data-i="'+target+'" transform="translate('+x+','+y+')"><title>'+title+'</title>'+
      '<rect x="-45" y="-36" width="90" height="72" rx="9" fill="'+(active?'#eeedff':best?'#e8faf5':cut?'#fff2f2':'white')+'" stroke="'+color+'" stroke-width="'+(active?3:best||cut?2:1.2)+'"/>';
    [...b.join('')].forEach((c,j)=>{
      boxes+='<rect x="'+(left+(j%b[0].length)*s)+'" y="'+(top+Math.floor(j/b[0].length)*s)+'" width="'+(s-.8)+'" height="'+(s-.8)+'" rx="1" fill="'+colors[c]+'"/>';
    });
    boxes+='<text y="27" text-anchor="middle" font-family="monospace" font-weight="bold" font-size="11" fill="#192541">'+caption+'</text>';
    if(!preview&&(cut||status==='goal'||status==='record'||status==='limit'))
      boxes+='<text x="27" y="-14" font-weight="bold" font-size="14" fill="'+(cut?'#c0283a':'#00795c')+'">'+(cut?'×':status==='limit'?'L':'✓')+'</text>';
    boxes+='</g>';
  }
  el.innerHTML='<svg width="'+w*z+'" height="'+h*z+'" viewBox="0 0 '+w+' '+h+'">'+lines+boxes+'</svg>';
  const n=nodes.get(e.path);
  if(n.x*z-48*z<el.scrollLeft||n.x*z+48*z>el.scrollLeft+el.clientWidth)el.scrollLeft=n.x*z-el.clientWidth/2;
  if(n.y*z-38*z<el.scrollTop||n.y*z+38*z>el.scrollTop+el.clientHeight)el.scrollTop=n.y*z-el.clientHeight/2;
}
function jump(i){stop();show(i)}
function show(i){
  const list=events(),bnb=mode==='bnb';
  step=Math.max(0,Math.min(list.length-1,i));
  const e=list[step],p=e.path,d=p.length,f=d+e.h,u=e.best?.length;
  draw($('board'),e.board);
  $('count').textContent=e.count+' / '+size(board)+' flooded';
  $('depth').textContent='Depth '+d;
  $('metric').textContent=bnb?'BOUND  /  g + h = '+d+' + '+e.h+' = '+f:
    'DEPTH '+d+'  /  BEST '+(u??'—');
  const notes={
    start:['Start at the top left','Each branch chooses one adjacent colour. Press Next to expand the root, or Full tree to see the recorded search.'],
    expand:['Expand '+label(p)+' · E-node','Add '+e.children?.join(', ')+' to OPEN. The smallest bound comes first. Ties favour greater depth, then earlier insertion.'],
    record:['Save '+d+'-move solution',pathName(p)+'. '+(bnb?'Check the remaining bounds.':'Keep looking for a shorter path.')],
    goal:['Another solution',pathName(p)+' takes '+d+' moves. Keep the best length of '+u+'.'],
    visit:[p?'Try '+names[p.at(-1)]:'Start at the top left','Explore '+e.options.map(c=>names[c]).join(', ')+' in that order. Each call keeps its own board.'],
    undo:['Return to '+label(p),'The parent grid is unchanged. Try the next available branch, or return again.'],
    limit:['Move limit reached','This board is unfinished. Backtrack and test another path.'],
    prune:['Prune '+label(p),!bnb?'Already used '+d+' moves on an unfinished board. The best path takes '+u+'.':
      u==null?'The bound '+f+' exceeds the move limit '+cap+'.':d+' used + '+e.h+' colours outside = '+f+'. This cannot beat '+u+' moves.']
  };
  const last=step===list.length-1;
  if(!step && list.length>1 && data[mode].nodes<=50 && !data[mode].truncated)
    notes[e.action][1]='Faded boards preview the search. Select one to jump there, or press Play to follow each choice.';
  $('action').textContent=notes[e.action][0];
  $('explain').textContent=notes[e.action][1]+(last?(data[mode].truncated?' Display limit reached.':' Search complete.'):'');
  $('queueName').textContent=bnb?'OPEN · path / bound':'Call stack · current first';

  const q=bnb?e.queue.map(([s,v])=>label(s)+' / '+v):Array.from({length:d+1},(_,j)=>label(p.slice(0,d-j)));
  $('queue').scrollTop=0;
  $('queue').innerHTML=q.map(s=>'<span class="tag">'+s+'</span>').join('')||'Empty';
  $('totals').textContent=e.nodes+' generated · '+e.expanded+' expanded · '+e.cuts+' cut';
  $('step').textContent=(step+1)+' / '+list.length;
  $('seek').value=step;$('start').disabled=$('prev').disabled=!step;
  $('end').disabled=$('next').disabled=last;
  tree(); if(last)stop();
}

// Both players start from the same input and advance one move per turn.
function renderGame(){
  const path=historyPath.slice(0,turn),current=after(board,path),r=component(current);
  const solved=!r.options.length,locked=solved||(cap!==null&&turn>=cap);
  const route=winner?.path;
  draw($('yourBoard'),current);
  $('yourScore').textContent=turn+(turn===1?' move · ':' moves · ')+r.inside.size+'/'+size(board);
  $('yourPath').innerHTML=chips(path);
  $('palette').replaceChildren();
  for(const c of order){
    if(!board.join('').includes(c))continue;
    const btn=document.createElement('button');
    btn.textContent=names[c];btn.style.background=colors[c];
    btn.disabled=locked||!r.options.includes(c);
    btn.onclick=()=>{historyPath=path+c;turn++;renderGame()};
    $('palette').append(btn);
  }
  $('undo').disabled=!turn;$('redo').disabled=turn===historyPath.length;
  $('hint').disabled=locked;
  $('message').textContent=solved?'Solved in '+turn+' moves. '+(route==null?'':turn===route.length?'You matched the minimum!':(turn-route.length)+' above the minimum.'):
    locked?'Move limit reached. Undo or restart.':'Choose a highlighted colour.'+(cap===null?'':' '+(cap-turn)+' moves left.');
  const botPath=route?.slice(0,turn)??'';
  $('botScore').textContent=botPath.length+(botPath.length===1?' move':' moves');
  draw($('botBoard'),after(board,botPath),true,180);
  $('botInfo').textContent=!winner?'No certified route within budget. Play solo.':route===null?'No route within this move limit.':
    (route.length===botPath.length?'Finished · ':'')+(botPath?pathName(botPath):route?'The solver moves when you do.':'Already solved.');
}
$('hint').onclick=()=>{
  const b=after(board,historyPath.slice(0,turn));
  const r=search(b,'bnb',cap===null?null:cap-turn);
  $('message').textContent=!r.complete?'Hint budget exhausted.':r.path===null?'No solution in the remaining moves. Undo a move.':
    'Try '+names[r.path[0]]+'. A shortest finish from here takes '+r.path.length+' moves.';
};
$('undo').onclick=()=>{turn--;renderGame()};
$('redo').onclick=()=>{turn++;renderGame()};
$('restart').onclick=()=>{turn=0;historyPath='';renderGame()};
$('reviewPlay').onclick=()=>{
  run(after(board,historyPath.slice(0,turn)),cap===null?null:cap-turn);
  switchPage('trace');
};
function rows(){
  return Object.keys(methods).map(k=>{
    const r=data[k];
    return [methods[k],r.nodes,r.expanded,r.cuts,r.peak,r.ms.toFixed(2),
      !r.complete?'Incomplete':r.path===null?'Infeasible':r.path.length];
  });
}
function compare(){
  $('rows').innerHTML=rows().map(values=>'<tr>'+values.map(v=>'<td>'+v+'</td>').join('')+'</tr>').join('');
  const a=data.bt,b=data.bnb;
  $('summary').textContent=Object.values(data).some(r=>!r.complete)?'Incomplete runs show partial counts. Only completed searches can certify results.':
    !a.expanded?'The original board needs no expansion.':
    'Backtracking expanded '+a.expanded+' nodes. Branch and bound expanded '+b.expanded+
    '. The difference is '+Math.abs(a.expanded-b.expanded)+' on this board.';
  const largest=Math.max(1,...Object.values(data).map(r=>r.expanded));
  $('bars').innerHTML=Object.keys(methods).map(k=>'<div class="row small"><b>'+methods[k]+'</b>'+data[k].expanded+
    ' expanded</div><div class="track"><div style="width:'+100*data[k].expanded/largest+'%;background:'+
    ({bt:'#6984b9',fast:'#5846cb',bnb:'#009577'})[k]+'"></div></div>').join('');
  $('film').replaceChildren();
  if(winner?.path==null){
    $('film').textContent=winner?'No solution within the limit.':'No verified result within budget.';return;
  }
  let b0=board;
  for(const [i,c] of [' ',...winner.path].entries()){
    if(i)b0=after(b0,c);
    const box=document.createElement('div');box.className='frame';
    box.textContent=i?i+' · '+names[c]:'Start';
    const el=document.createElement('div');el.className='board';box.append(el);draw(el,b0,true,120);
    box.append(component(b0).inside.size+' / '+size(b0));$('film').append(box);
  }
}
$('csv').onclick=()=>{
  const header=['Grid','Limit','Method','Generated','Expanded','Cuts','Peak','Milliseconds','Minimum'];
  const csv=[header,...rows().map(r=>[board.join('/'),cap??'None',...r])].map(r=>r.join(',')).join('\r\n');
  const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([csv],{type:'text/csv'}));
  a.download='Flood-runs.csv';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1000);
};
$('rerun').onclick=()=>{
  const saved=[turn,historyPath];run(board,cap,$('preset').value);[turn,historyPath]=saved;
};

const notes=[
 ['Mapping · 2 marks','The input is a rectangular colour grid with an optional non-negative move limit. A node stores the board and the path taken. Each edge recolours the top-left connected component using one bordering colour. Only the four side neighbours count. Return one shortest route to a uniform board, or report infeasibility within the limit.'],
 ['Correctness and complexity · 2 marks','Every chosen colour adds a cell or more. A non-growing recolour can be skipped because it leaves the same region and outside cells. DFS checks all growing routes. Depth pruning stops unfinished routes at the best length. For branch and bound, g moves used plus h distinct outside colours cannot exceed the length of a completion. Discard a bound at least as large as the best length. With N cells, T generated nodes, maximum depth D and peak queue M, DFS takes O(NT) time and O(N(D+1)) working space. Heap search takes O(T(N + log(M+1))) time and O(NM) working space. Both can take exponential time. These costs exclude trace and display.'],
 ['Demo · 2 marks','Load Review board. Show the first solution and best solution under Backtracking. Switch to Branch & bound, inspect the first cut and open Compare. Try Tight limit, Diagonal islands and a custom board.'],
 ['Viva · 2 marks','Answer the question above before revealing the explanation. Point to region, paint, backtracking and branch_and_bound in flood.py. Predict the next OPEN entry before pressing Next.'],
 ['Individual GitHub contribution · 2 marks','Open your own commit history for the review period. Explain a genuine change, its diff and its test. Each contributor needs their own verifiable work over time.']
];
$('notes').innerHTML=notes.map(([name,s])=>'<details><summary>'+name+'</summary><p>'+s+'</p></details>').join('');
function questions(){
  const r=component(board);
  return [
    ['Which colours can grow the root?',r.options.length?r.options.map(c=>names[c]).join(', ')+'. Only cells sharing an edge with the flooded region qualify.':'None. The board is uniform.'],
    ['What is the root lower bound?', 'g = 0 and h = '+r.h+'. Count each colour outside the '+r.inside.size+' flooded cells once, including disconnected islands of the starting colour.'],
    ['Why is a diagonal cell excluded?','The move rule connects cells by shared sides only. On RB/BR, two diagonal red cells start disconnected. Blue then Red finishes it.'],
    ['Why is the first DFS solution insufficient?', 'DFS follows colour order, so a deeper solution may appear first. On the review board BYBRY takes five moves and RBRY takes four.'],
    ['Where does backtracking undo the move?', 'paint creates new rows. Returning from the recursive call exposes the unchanged parent and its shorter path.'],
    ['How deep can this tree grow?', 'At most '+Math.min(cap??Infinity,size(board)-r.inside.size)+' moves. Each move adds at least one cell and a supplied cap may stop the search earlier.'],
    ['Why is the bound safe?', 'Outside cells retain their colour until absorbed. A move absorbs only one colour, so each distinct outside colour costs at least one future move.'],
    ['Why prune when the bound equals the best?', 'The goal asks for one shortest solution. An equal-cost alternative cannot improve it. To enumerate every optimum, keep ties.'],
    ['What is the OPEN tie rule?', 'Smaller g + h first, then greater g, then earlier insertion. A min-heap implements this order.'],
    ['Which result proves infeasibility?', 'A completed search with no solution inside the move limit. Running out of nodes leaves the question open.'],
    ['What changes in pruned backtracking?', 'The traversal stays depth first. An unfinished branch at or beyond the best known length cannot improve it. No priority queue is needed.'],
    ['How do you verify minimality?', 'Replay checks validity. For small inputs the independent tests also enumerate every shorter colour sequence and verify that none solves the board.']
  ];
}
function quiz(){
  const list=questions(),[q,a]=list[question];
  $('qnum').textContent='QUESTION '+(question+1)+' / '+list.length;
  $('question').textContent=q;$('response').textContent=a;$('response').hidden=true;$('reveal').textContent='Show answer';
}
$('shuffle').onclick=()=>{question=(question+1)%questions().length;quiz()};
$('reveal').onclick=()=>{$('response').hidden=!$('response').hidden;$('reveal').textContent=$('response').hidden?'Show answer':'Hide answer'};
document.querySelectorAll('[data-page]').forEach(b=>b.onclick=()=>switchPage(b.dataset.page));
document.querySelectorAll('[data-mode]').forEach(b=>b.onclick=()=>choose(b.dataset.mode));
$('tree').onclick=e=>{
  const n=e.target.closest('[data-i]');if(n)jump(Number(n.dataset.i));
};
$('tree').onkeydown=e=>{if(e.key==='Enter'&&e.target.hasAttribute('data-i'))jump(Number(e.target.dataset.i))};
$('full').onclick=()=>{jump(events().length-1);tree(true)};
$('fit').onclick=()=>tree(true);
function scaleBy(k){
  const svg=$('tree').firstChild;
  zoom=Math.min(3,Math.max(.025,svg.width.baseVal.value/svg.viewBox.baseVal.width*k));tree();
}
$('plus').onclick=()=>scaleBy(1.3);$('minus').onclick=()=>scaleBy(1/1.3);
$('next').onclick=()=>jump(step+1);$('prev').onclick=()=>jump(step-1);
$('start').onclick=()=>{zoom=1;jump(0)};$('end').onclick=()=>jump(events().length-1);
$('seek').oninput=e=>jump(Number(e.target.value));
$('play').onclick=()=>{
  if(timer){stop();return}
  if(step===events().length-1)show(0);
  $('play').textContent='Ⅱ Pause';timer=setInterval(()=>show(step+1),Number($('speed').value));
};
$('speed').onchange=()=>{if(timer){stop();$('play').click()}};
window.addEventListener('resize',()=>{if(page==='trace')tree()});
$('swatches').innerHTML=[...order].map(c=>'<span class="move" style="background:'+colors[c]+'">'+c+' '+names[c]+'</span>').join('');
$('edit').onclick=()=>{
  stop();$('grid').value=board.join('\n');$('limit').value=cap??'';$('error').textContent='';$('editor').showModal();
};
$('close').onclick=()=>$('editor').close();
$('random').onclick=()=>{
  $('grid').value=Array.from({length:4},()=>Array.from({length:4},()=>order[Math.floor(Math.random()*4)]).join('')).join('\n');
  $('limit').value='';
};
$('preset').onchange=e=>{
  if(e.target.value==='custom'){e.target.value=selected;$('edit').click()}
  else loadPreset(e.target.value);
};
$('form').onsubmit=e=>{
  e.preventDefault();
  try{
    const v=$('limit').value;
    if(v&&!Number.isSafeInteger(Number(v)))throw Error('Use a non-negative whole number.');
    run(readGrid($('grid').value),v===''?null:Number(v));
    $('editor').close();
  }catch(err){$('error').textContent=err.message}
};
let selected='demo';
loadPreset('demo');
