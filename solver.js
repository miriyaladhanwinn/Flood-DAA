// Browser implementation of the two searches in flood.py. No network access.
const order = 'BGYRPO';
function readGrid(text) {
  const board=text.trim().toUpperCase().split(/[\n/]/).map(row=>row.replace(/[\s,]/g,''));
  if(!board[0] || board.some(r=>r.length!==board[0].length))
    throw Error('Enter one nonempty row per line. All rows need the same number of cells.');
  if(board.some(r=>/[^BGYRPO]/.test(r)))throw Error('Use only B, G, Y, R, P and O for colours.');
  if(board.length>8 || board[0].length>8)throw Error('Use up to 8 rows and 8 columns for the browser demo.');
  return board;
}
function component(board) {
  const w=board[0].length, cells=board.join(''), inside=new Set([0]), edge=new Set(), outside=new Set();
  for(const i of inside)for(const j of [i-w,i+w,i-1,i+1]){
    if(j<0||j>=cells.length||Math.abs(i%w-j%w)+Math.abs(Math.floor(i/w)-Math.floor(j/w))!==1) continue;
    if(cells[j]===cells[0])inside.add(j);
    else edge.add(cells[j]);
  }
  for(let j=0;j<cells.length;j++)if(!inside.has(j))outside.add(cells[j]);
  return {inside,options:[...order].filter(c=>edge.has(c)),h:outside.size};
}
function paint(board,inside,colour){
  return board.map((row,i)=>[...row].map((x,j)=>inside.has(i*row.length+j)?colour:x).join(''));
}
function replay(board,path){
  for(const c of path){
    const r=component(board);
    if(!r.options.includes(c))throw Error('Invalid move in result.');
    board=paint(board,r.inside,c);
  }
  if(component(board).options.length)throw Error('The solution failed verification.');
  return board;
}
function priority(a,b){return a.f-b.f || b.path.length-a.path.length || a.id-b.id}
class OpenHeap {
  constructor(){this.a=[]}
  push(n){
    const a=this.a;let i=a.length;a.push(n);
    while(i>0){
      const parent=(i-1)>>1;
      if(priority(a[parent],n)<=0)break;
      a[i]=a[parent];i=parent;
    }
    a[i]=n;
  }
  pop(){
    const a=this.a, first=a[0],last=a.pop();
    if(a.length){
      let i=0;
      while(i*2+1<a.length){
        let j=i*2+1;
        if(j+1<a.length && priority(a[j+1],a[j])<0)j++;
        if(priority(last,a[j])<=0)break;
        a[i]=a[j];i=j;
      }
      a[i]=last;
    }
    return first;
  }
}
function search(board,method,limit=null,budget=60000){
  if (!['bt','fast','bnb'].includes(method)) throw Error('Unknown method');
  if (limit!==null && (!Number.isSafeInteger(limit)||limit<0)) throw Error('Invalid limit');
  const cap=Math.min(limit??Infinity,board.length*board[0].length-component(board).inside.size);
  const result={path:null,nodes:0,expanded:0,cuts:0,solutions:0,peak:0,events:[],complete:true,truncated:false};
  const live=new OpenHeap(), over=Symbol('budget');
  function make(state,path){
    if(result.nodes>=budget)throw over;
    const {inside,options,h}=component(state);
    return {board:state,path,inside,options,h,f:path.length+h,id:++result.nodes};
  }
  function emit(action,n,children=[]){
    if(result.events.length>=700 || live.a.length>150){result.truncated=true;return}
    if(result.truncated)return;
    const e={action,path:n.path,board:n.board,options:n.options,count:n.inside.size,best:result.path,
             cuts:result.cuts,nodes:result.nodes,expanded:result.expanded};
    if(method==='bnb')Object.assign(e,{h:n.h,cuts:result.cuts,children,
       queue:live.a.slice().sort(priority).map(v=>[v.path,v.f])});
    result.events.push(e);
  }
  function goal(n){
    result.solutions++;
    if(result.path===null || n.path.length<result.path.length){result.path=n.path;emit('record',n)}
    else emit('goal',n);
  }
  function bt(n){
    result.peak=Math.max(result.peak,n.path.length+1);
    if(!n.options.length)return goal(n);
    if(method==='fast' && result.path!==null && n.path.length>=result.path.length){
      result.cuts++;return emit('prune',n);
    }
    if(n.path.length===cap)return emit('limit',n);
    result.expanded++;emit('visit',n);
    for(const colour of n.options){
      bt(make(paint(n.board,n.inside,colour),n.path+colour));
      emit('undo',n);
    }
  }
  function bnb(root){
    live.push(root);result.peak=1;emit('start',root);
    while(live.a.length){
      const n=live.pop(),upper=result.path===null?cap+1:result.path.length;
      if(n.f>=upper){result.cuts++;emit('prune',n);continue}
      if(!n.options.length){goal(n);continue}
      result.expanded++;
      const children=[];
      for(const colour of n.options){
        const child=make(paint(n.board,n.inside,colour),n.path+colour);
        live.push(child);children.push(child.path);
      }
      result.peak=Math.max(result.peak,live.a.length);
      emit('expand',n,children);
    }
  }
  try{const root=make(board,'');if(method==='bnb')bnb(root);else bt(root)}
  catch(e){if(e!==over)throw e;result.complete=false;result.truncated=true}
  if(result.path!==null)result.final=replay(board,result.path);
  return result;
}
