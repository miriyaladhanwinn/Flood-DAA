"""Build the print report and inline graphs from measurements.csv (ReportLab 4)."""
import csv
import math
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.colors import HexColor
from reportlab.lib.utils import simpleSplit
from benchmark import ROOT, SIZES, METHODS, summary
from flood import solve, parse, region, paint, DEMO

ink, muted, light = '#142946', '#425876', '#eef3fa'
teal, purple, amber, red = '#007963', '#503bbd', '#b35c02', '#b42744'
colors = dict(brute=amber, bt=purple, bnb=teal, fast='#2266a6')
labels = dict(brute='Brute force', bt='Backtracking', bnb='Branch and bound', fast='Pruned BT')
data = summary()
with (ROOT/'measurements.csv').open(encoding='utf-8') as f:
    raw = list(csv.DictReader(f))
runtime = raw[0]['runtime']
W,H=600,820
pdf = Canvas(str(ROOT/'FloodReview.pdf'),pagesize=(W,H),invariant=1,pageCompression=1)
pdf.setTitle('Flood | Lab Review 1')
pdf.setAuthor('Team 10 | 23CSE211')
R,B,M='Helvetica','Helvetica-Bold','Courier'

def txt(x,y,s,sz=11,font=R,color=ink,align='left'):
    pdf.setFillColor(HexColor(color))
    pdf.setFont(font,sz)
    fn={'left':pdf.drawString,'mid':pdf.drawCentredString,'right':pdf.drawRightString}
    fn[align](x,H-y,str(s))

def box(x,y,w,h,fill=light,r=8):
    pdf.setFillColor(HexColor(fill))
    pdf.roundRect(x,H-y-h,w,h,r,fill=1,stroke=0)

def line(x,y,u,v,c='#d3dce7',weight=1):
    pdf.setStrokeColor(HexColor(c))
    pdf.setLineWidth(weight)
    pdf.line(x,H-y,u,H-v)

def para(y,s,width=508,x=44,sz=11,leading=15,color=muted):
    for part in simpleSplit(s,R,sz,width):
        txt(x,y,part,sz,R,color)
        y+=leading
    return y

def page(i,section,title,subtitle):
    pdf.bookmarkPage(str(i))
    pdf.addOutlineEntry(title,str(i))
    box(0,0,600,6,teal,0)
    txt(44,34,'23CSE211    /    FLOOD                                           '+section.upper(),9,B,teal)
    txt(556,34,'TEAM 10    /    CSE-G',9,B,muted,'right')
    txt(44,78,title,25,B)
    assert para(101,subtitle)<=133
    line(44,775,556,775)
    txt(44,793,'DESIGN AND ANALYSIS OF ALGORITHMS     /     LAB REVIEW 1',8,B,muted)
    txt(556,793,f'{i:02d}   /   09',9,B,teal,'right')

def sub(y,title):
    txt(44,y,title,15,B)

def code(y,lines):
    box(44,y,512,len(lines)*15+20,ink)
    for j,s in enumerate(lines):
        txt(58,y+21+15*j,s,10,M,'#f3f6ff')

def table(y,cols,rows,h=24):
    for i,row in enumerate(rows):
        box(44,y,512,h,ink if not i else light if i%2 else '#fafbfe',0)
        for x,v in zip(cols,row):
            txt(x,y+h/2+3.6,v,10,B if not i else R,'#ffffff' if not i else ink)
        y+=h

def grid(x,y,b,side):
    palette=dict(R='#ff8888',B='#78baff',G='#4ad9a2',Y='#ffdc65',P='#bba5ff',O='#ffae74')
    inside=region(b)[0]
    for i,row in enumerate(b):
        for j,c in enumerate(row):
            u,v=x+j*side,y+i*side
            if (i,j) in inside:
                box(u,v,side-1,side-1,ink,2)
                box(u+1.4,v+1.4,side-3.8,side-3.8,palette[c],1)
            else:
                box(u,v,side-1,side-1,palette[c],2)
            txt(u+(side-1)/2,v+side*.68,c,side*.48,B,ink,'mid')

def tree(y,method):
    # Layout for the complete small example. Labels and costs use real events.
    result=solve(parse('BRG/GRB'),method,trace=True)
    pos={'':300,'G':156,'R':444,'GR':156,'GRB':91,'GRG':221,'GRBG':91,
         'GRGB':221,'RB':379,'RG':509,'RBG':379,'RGB':509}
    events={e['path']:e for e in result.events if e['action'] not in ('start','undo')}
    for p,e in events.items():
        if not p: continue
        x=pos[p]
        v=y+len(p)*38
        line(pos[p[:-1]],v-27,x,v-11,teal if result.path.startswith(p) else '#aebcd1',1.4)
    for p,e in events.items():
        x=pos[p]
        v=y+len(p)*38
        goal=e['action'] in ('record','goal')
        cut=e['action']=='prune'
        col=amber if cut else teal if goal else ink
        box(x-43,v-11,86,22,col,6)
        label=p or 'Start'
        if method=='bnb': label+=' / '+str(len(p)+e['h'])
        if cut: label+=' cut'
        if goal: label+=' goal'
        txt(x,v+3.5,label,9.5,B,'#ffffff','mid')

def chart(y,keys,metric,title):
    # Draw a vector plot. Both axes are linear.
    x0=44
    box(x0,y,512,202,'#f6f8fc')
    def put(x,v,s,size=10,color=ink,align='left',bold=False):
        txt(x+x0,v+y,s,size,B if bold else R,color,align)
    def seg(x,v,u,w,c,l):
        line(x+x0,v+y,u+x0,w+y,c,l)
    put(14,20,title,12,bold=True)
    for j,k in enumerate(keys):
        put(490-126*(len(keys)-j-1),20,labels[k],10,colors[k],'right',True)
    peak=max(data[k][n][metric] for k in keys for n in SIZES)
    unit=10**math.floor(math.log10(peak/4))
    tick=math.ceil(peak/4/unit)*unit
    for j in range(5):
        v=155-29*j
        seg(55,v,481,v,'#ccd7e5',.65)
        put(47,v+3,f'{j*tick:g}',9,muted,'right')
    def point(n,k):
        return (55+(n*n-4)*426/32,155-data[k][n][metric]*29/tick)
    for n in SIZES:
        put(point(n,keys[0])[0],171,n*n,9,muted,'mid')
    put(265,190,'Input size N (cells)',10,muted,'mid',True)
    for j,k in enumerate(keys):
        pts=[point(n,k) for n in SIZES]
        for a,b in zip(pts,pts[1:]):
            seg(*a,*b,colors[k],2)
        for n,(x,v) in zip(SIZES,pts):
            box(x+x0-3,v+y-3,6,6,colors[k],0 if j else 3)

page(1,'A  /  01-03','Flood the board in four moves',
     'Minimise the number of colour changes needed to connect the entire board to its top-left cell. Each move costs one.')
sub(145,'How the region grows')
board=parse(DEMO)
for j,c in enumerate(['','R','B','R','Y']):
    if c: board=paint(board,region(board)[0],c)
    x=48+106*j
    txt(x+40,172,['Start','1   Red','2   Blue','3   Red','4   Yellow'][j],10,B,ink,'mid')
    grid(x,184,board,20)
    txt(x+40,282,f'{len(region(board)[0])} / 16 cells',10,B,teal,'mid')
para(310,'Dark outlines mark the connected region. Recolour only that region. Matching neighbours join across shared sides. Diagonals never connect. Red first absorbs the top row and one cell below it.')
sub(365,'Problem specification')
table(380,[56,174],[
    ['Element','Definition'],
    ['Input','Rectangular grid of B, G, Y, R, P, O and optional integer limit L >= 0.'],
    ['Representation','A tuple of row strings. Slashes separate rows when entering a grid.'],
    ['State','Board and path. The empty path starts at (0, 0).'],
    ['Move','Pick a different colour. An optimal path only needs bordering colours.'],
    ['Feasible solution','A sequence ending in one uniform colour, within L if supplied.'],
    ['Objective','Minimise path length. Each edge adds one to the cost.'],
    ['Output','One minimum path, move count and final grid, or infeasible under the cap.']],25)
sub(617,'Try it at the terminal')
code(632,['python flood.py YRRR/BRYY/YBRR/RRRY --method all',
          'python flood.py YRRR/BRYY/YBRR/RRRY --limit 3'])
para(709,'All six runs find RBRY on the first input. The second has no solution within three moves. A separate resource budget can stop a search early. That outcome proves nothing about feasibility.')
pdf.showPage()

page(2,'B  /  04-05','Backtracking follows one path',
     'Every call owns its board. Returning to the parent restores the earlier colours and the earlier path. The optional depth cut uses the best solution so far.')
code(136,['visit(board, path)',
          '    if uniform: keep path if shorter and return',
          '    if depth cut enabled and length(path) >= best length: return',
          '    if length(path) == cap: return',
          '    for colour in distinct border colours, ordered B G Y R P O',
          '        visit(paint a new board with colour, path + colour)',
          '        resume with the unchanged parent'])
sub(294,'Complete DFS tree for BRG / GRB')
tree(331,'bt')
para(523,'Each edge appends one colour. The left branch first solves GRBG in four moves. Returning to the root and trying Red leads to RBG in three. RGB is equally short. The tree has 12 generated nodes and eight expansions.')
sub(596,'Which paths stop?')
para(619,'A real dead end needs a constraint here. With no limit, any unfinished region has a neighbour and can grow. Under a limit of three, GRB is unfinished and cannot spend the fourth move it needs.')
para(675,'An improvement cut is different. On the 4 x 4 review board the first goal BYBRY sets the best length to five. BRBYR is unfinished after five moves. Its descendants cannot improve that record.')
txt(44,746,'Implementation    flood.py / backtracking, region, paint                  Sources [1] and [2] on page 8',10,B,teal)
pdf.showPage()

page(3,'C  /  08-11','Branch and bound chooses by cost',
     'Let g be moves used and h the number of distinct colours outside the flooded region. The minimum possible total is bounded below by f = g + h.')
code(135,['U = cap + 1                     # no feasible incumbent yet',
          'push root into OPEN, ordered by (g + h, -g, insertion number)',
          'while OPEN is nonempty:',
          '    remove the node with the smallest key',
          '    if f > cap: mark infeasible and continue',
          '    if f >= U: discard this branch and continue',
          '    if uniform: save this path, set U = g and continue',
          '    insert one child per distinct border colour'])
sub(305,'Complete best-first tree for BRG / GRB')
tree(339,'bnb')
para(491,'Labels show path / bound. R has bound 3 and G has bound 4. After the RBG goal sets U to 3, both RG and G are cut. RG could finish in three moves, but a tie cannot improve U.')
sub(556,'OPEN on the 4 x 4 review board')
table(571,[56,195],[
    ['Action','Live entries after the action, smallest bound first'],
    ['Expand B','R (4), BY (5), BR (5)'],
    ['Save RBRY, U = 4','RBY (5), BY (5), BR (5), RY (5)'],
    ['Cut RBY','3 moves used + 2 outside colours = 5. The other three also lose.']],23)
para(691,'With limit 3 on this board, B and R both have bound 4 and are infeasible. This differs from the four cuts above, which discard alternatives to an existing solution. See source [2] on page 8.')
pdf.showPage()
page(4,'B + C  /  05-13','Why the algorithms are correct',
     'The search objective is the same in every run. Find one minimum-length solution, with the same optional move limit.')
sub(143,'1   Removing wasted moves preserves an optimum')
para(166,'A recolour with no matching boundary leaves the region membership and outside cells unchanged. Skip it and use the next growing colour immediately. The resulting board is identical. If no growing move follows, an unfinished board cannot be solved by that suffix.')
para(227,'Every useful move adds at least one cell. If the initial region contains S of N cells, the natural depth cap is N - S. Use the smaller of that cap and L when a limit is given.')
sub(281,'2   Exhaustive search and backtracking')
para(304,'The brute-force FIFO queue generates every change to a different initial palette colour, including wasted ones. It keeps duplicate boards. All shorter strings precede a goal of length d, so the first goal has minimum length. The natural cap is sufficient by step 1.')
para(371,'DFS considers every growing first choice. Each child has fewer outside cells. A uniform board needs zero further moves. By induction, choosing the shortest feasible completion over these children gives an optimum. At the limit, only a uniform board succeeds.')
sub(437,'3   Why the bound never overestimates')
para(460,'An outside cell keeps its colour until absorbed. One move can absorb cells of only one colour. Therefore each distinct outside colour requires at least one further move. Count even disconnected islands of the current colour. On RB/BR, h = 2 despite the red starting cell.')
para(524,'Any path better than the incumbent has f below U at every prefix. No such prefix is cut. Once OPEN is empty, no better solution remains. Without a goal, a completed search proves infeasibility within the cap.')
sub(588,'4   Growth in the number of cells')
code(602,['D <= N - S,   b <= C - 1,   T <= 1 + b + ... + b^D',
          'DFS       time O(N T)                    space O(N (D + 1))',
          'Heap      time O(T (N + log(M + 1)))     space O(N M)',
          'FIFO      time O(N T)                    space O(N (Q + 1))'])
para(700,'C counts colours, b choices, D depth, T generated nodes, M peak OPEN and Q peak FIFO. For b >= 2, T is O(b^D). For b = 1, T <= D + 1. A board costs O(N). Bounds exclude trace, display and output. All three searches can take exponential time.',sz=10.5)
pdf.showPage()

def count(k,n=6):
    return data[k][n][1]

def ms(k,n=6):
    return f'{data[k][n][0]:.3f}'

def example(grid,k):
    return next(row for row in raw if row['grid']==grid and row['method']==k)

intro='Each point summarises seven different three-colour boards. All methods use identical inputs, no user cap and the shortest-path objective. N is the number of cells.'
captions=[
    (f'At 36 cells, DFS generated a median of {count("bt")} nodes and took {ms("bt")} ms. The heap search generated {count("bnb")} and took {ms("bnb")} ms. Both the cost of scanning each board and the size of the search tree affect time.',
     'Each point uses the median across boards of five-batch median times per solve. Tracing, rendering, file I/O and verification are excluded. Board shape and colour layout can change the result even when N stays fixed.'),
    (f'At 36 cells, FIFO took {ms("brute")} ms and DFS took {ms("bt")} ms. FIFO can stop as soon as it generates a shortest goal. DFS may explore long growing paths before proving a shorter answer. FIFO can retain many more boards in memory.',
     f'On BR/RG the only growing first move is Red. DFS generates {example("BR/RG","bt")["generated"]} nodes. FIFO also tries Green and generates {example("BR/RG","brute")["generated"]}. The gap is small on this board, but excluding wasted moves helps when choices are narrow.'),
    (f'At 36 cells the heap search generated {count("bnb")} nodes versus {count("bt")} for plain DFS. The bound can save work when many prefixes cannot beat the first good solution. A weak bound or many ties can leave a large OPEN queue.',
     f'On BR/RG both methods generate three nodes. DFS took {float(example("BR/RG","bt")["median_ms"])*1000:.1f} microseconds and heap search took {float(example("BR/RG","bnb")["median_ms"])*1000:.1f}. Heap and bound overhead matter on easy inputs. Small timing differences are sensitive to noise.')]
groups=[
 ('B6 + C12','Time versus input size', [('bt',),('bnb',)]),
 ('B7','Brute force versus backtracking',[('brute','bt')]*2),
 ('C13','Backtracking versus branch and bound',[('bt','bnb')]*2)]
for i,(tag,title,series) in enumerate(groups):
    page(i+5,tag,title,intro)
    for j,keys in enumerate(series):
        metric=0 if i==0 else j
        heading='Execution time (ms)' if metric==0 else 'Generated nodes (including root)'
        chart(139+j*216,keys,metric,heading)
    sub(591,'What the measurements show')
    for j,text in enumerate(captions[i]):
        assert para(615+71*j,text)<=768
    pdf.showPage()

page(8,'REVIEW  /  EVIDENCE','Reproduce and defend the results',
     'All timings are measurements of these implementations on one machine. Medians describe this sample. They cannot establish a worst-case time bound.')
sub(141,'Median milliseconds / generated nodes')
records=[['Cells','Brute force','DFS','Pruned DFS','Heap']]
for n in SIZES:
    records.append([str(n*n)]+[f'{ms(k,n)} / {count(k,n)}' for k in METHODS[:4]])
table(156,[56,118,230,330,460],records,23)
para(317,'Seed 211. Each side length from 2 through 6 has seven different uniform-random layouts conditioned on all three colours appearing. Record the root and every generated child, including duplicates and cut nodes. Expanded counts only nodes that produce children.')
para(380,runtime+'. Warm up each method. Rotate the order across five batches. Divide elapsed time by the batch size, take the median per board, then the median across boards. See measurements.csv for all inputs, paths, batch sizes, timings and counts.')
code(435,['python -m unittest -v           # independent small-board checks',
          'python benchmark.py            # replaces measurements.csv',
          'python make_report.py          # requires ReportLab 4',
          'python app.py                  # launch the PyQt5 desktop viewer',
          'python check_app.py            # run desktop interface checks'])
sub(566,'Live demonstration')
para(590,'Run python app.py. Use the Small tree preset and choose Full tree for both searches. On Review board, jump to First solution and Best found under Backtracking. Show the first cut under Branch and bound. Switch to Tight limit, then Compare and Graphs.')
para(650,'Each member should open a change they actually made, explain one design choice and run a relevant test. Use Viva for practice and REVIEW.md for the checklist.')
for j,(name,path) in enumerate([('Backtracking','backtrack'),('Branch and bound','branchNbound')]):
    url=f'https://xlinux.nist.gov/dads/HTML/{path}.html'
    txt(44,712+j*21,f'[{j+1}]  NIST Dictionary of Algorithms and Data Structures    /    {name}',10,B,teal)
    pdf.linkURL(url,(44,H-717-j*21,540,H-701-j*21),relative=0)
pdf.showPage()
page(9,'EXTENSION  /  PRUNING','When does extra pruning pay off?',
     'Compare the two refinements on the same seven 6 by 6 boards. Each column gives a median. Time and memory come from separate calls to the solver.')
sub(148,'Search cost at 36 cells')
rows=[['Method','Nodes','Time (ms)','Peak (KiB)']]
for key,name in zip(METHODS,('Brute force','Backtracking','Depth pruning','Colour bound','Memoised backtracking','Distance bound')):
    rows.append([name,count(key),ms(key),f'{data[key][6][2]:.2f}'])
table(164,[56,266,358,465],rows,23)
assert para(350,'The CSV also reports the minimum, maximum and sample standard deviation of the five batch averages. Peak KiB measures Python allocations tracked by tracemalloc during one additional solve per input. It excludes the desktop, trace and existing interpreter memory.') <= 410
sub(434,'Backtracking with a table of visited boards')
assert para(460,'Store the smallest depth for each immutable grid. If the same grid returns at equal or greater depth, its legal suffixes are identical and it has no more moves available. Cut that visit. A shallower return must still be explored. With S distinct states, the table costs O(N S) extra space.') <= 528
para(535,f'Here the median falls from {count("fast")} to {count("memo")} nodes. Compare the two peak memory readings above.')
sub(586,'A second lower bound for branch and bound')
assert para(610,'Give a side edge cost zero for equal colours and one for different colours. Use 0-1 BFS from the top left. Initially, every flooded cell has distance zero. In one move each newly joined patch touches the old region across one edge and has zero cost inside. By induction, a cell reached after t moves has distance at most t. So the greatest shortest distance is a lower bound.') <= 693
assert para(704,f'Take the maximum of that distance and the colour count. Computing both costs O(N) per board. At 36 cells the distance bound generated {count("strong")} nodes versus {count("bnb")} for the colour bound. Compare the times to see the cost of computing the extra bound.') <= 765
pdf.showPage()
pdf.save()
