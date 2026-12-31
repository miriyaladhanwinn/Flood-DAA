"""Run python app.py to explore the Python algorithms in flood.py."""
import csv
import random
import sys
from time import perf_counter
from PyQt5.QtCore import Qt, QTimer
from PyQt5.QtGui import QPalette, QColor, QIcon, QPixmap, QKeySequence
from PyQt5.QtWidgets import (
    QApplication, QWidget, QLabel, QHBoxLayout, QVBoxLayout, QComboBox, QTabWidget,
    QPushButton, QLineEdit, QSlider, QTableWidget, QTableWidgetItem, QHeaderView,
    QSpinBox, QShortcut, QListWidget, QStackedWidget, QFileDialog, QAbstractItemView, QScrollArea, QFrame, QSizePolicy)
from flood import solve, parse, DEMO, ORDER, NAMES, region, replay
from visuals import Board, Tree, Plot, INK, MUTED, PAPER, VIOLET, TEAL, ROSE, METHODS, COLORS, face
from viva import QUESTIONS

PRESETS = {
    'Review board': (DEMO,None), 'Small tree': ('BRG/GRB',None),
    'Tight limit': (DEMO,3), 'Diagonal islands': ('RB/BR',None),
    'Six colours': ('BGY/RPO',None), 'Crossroads': ('BRGY/RRYG/BGBG/YGGB',None),
    'Already solved': ('GGG/GGG',0)}
BUDGET = 20000
TRACE = 500


def label(value='', size=14, color=INK, bold=False, wrap=False):
    obj = QLabel(value)
    obj.setTextFormat(Qt.PlainText)
    obj.setFont(face(size,bold))
    pal = obj.palette()
    pal.setColor(QPalette.WindowText,QColor(color))
    obj.setPalette(pal)
    obj.setWordWrap(wrap)
    if wrap:
        obj.setSizePolicy(QSizePolicy.Ignored,QSizePolicy.Preferred)
    return obj


def button(title,fn,primary=False):
    obj = QPushButton(title)
    obj.setCursor(Qt.PointingHandCursor)
    obj.setMinimumHeight(33)
    if primary:
        pal=obj.palette()
        pal.setColor(QPalette.Button,QColor(VIOLET))
        pal.setColor(QPalette.ButtonText,QColor('white'))
        obj.setPalette(pal)
        obj.setFont(face(14,True))
    obj.clicked.connect(lambda checked=False: fn())
    return obj


def layout(parent=None,horizontal=False):
    obj = QHBoxLayout(parent) if horizontal else QVBoxLayout(parent)
    obj.setContentsMargins(*((14,12,14,12) if parent else (0,0,0,0)))
    obj.setSpacing(10)
    return obj


def row(parent,*widgets):
    line=layout(horizontal=True)
    for widget in widgets:
        if widget is None:
            line.addStretch()
        else:
            line.addWidget(widget)
    parent.addLayout(line)
    return line


def combo(items):
    obj=QComboBox()
    obj.addItems(list(items))
    obj.setMinimumHeight(33)
    return obj


def route(path):
    return ' → '.join(NAMES[c] for c in path) or 'Start'


def data_table(columns):
    table=QTableWidget(0,len(columns))
    table.setHorizontalHeaderLabels(columns)
    table.verticalHeader().hide()
    table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
    table.horizontalHeader().setSectionResizeMode(0,QHeaderView.ResizeToContents)
    table.setEditTriggers(QAbstractItemView.NoEditTriggers)
    table.setAlternatingRowColors(True)
    table.setShowGrid(False)
    return table


def populate(table, rows):
    table.setRowCount(len(rows))
    for i,values in enumerate(rows):
        for j,value in enumerate(values):
            item=QTableWidgetItem('  '+str(value)+'  ')
            item.setTextAlignment(Qt.AlignCenter)
            table.setItem(i,j,item)


class FloodLab(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle('Flood   /   23CSE211     •     Review 1')
        self.resize(1140,720)
        self.timer=QTimer(self)
        self.timer.timeout.connect(lambda:self.show_step(self.index+1))
        self.tabs=QTabWidget()
        root=layout(self)
        self.presets=combo([*PRESETS,'Custom board'])
        self.grid=QLineEdit()
        self.limit=QLineEdit()
        self.limit.setPlaceholderText('No limit')
        self.limit.setMaximumWidth(95)
        for field in (self.grid,self.limit):
            field.setMinimumHeight(31)
            field.returnPressed.connect(self.submit)
            field.textEdited.connect(self.dirty)
        self.dimensions=[]
        for name,maximum in [('Rows',8),('Columns',8),('Colours',6)]:
            field=QSpinBox()
            field.setRange(1,maximum)
            field.setValue(4)
            field.setAccessibleName('Random board '+name.lower())
            field.setMinimumHeight(31)
            self.dimensions.append(field)
        row(root,label('Flood',27,INK,True),label('23CSE211   /   TEAM 10',12,TEAL,True),
            None,self.presets,label('Rows'),self.dimensions[0],label('Cols'),self.dimensions[1],
            label('Colours'),self.dimensions[2],button('Generate',self.randomize))
        row(root,label('Board',14,INK,True),self.grid,label('Moves'),self.limit,
            button('Run searches',self.submit,True))
        self.notice=label('',13,MUTED)
        root.addWidget(self.notice)
        root.addWidget(self.tabs,1)
        self.explorer()
        self.game()
        self.comparison()
        self.graphs()
        self.practice()
        self.tabs.currentChanged.connect(self.stop)
        self.presets.activated[str].connect(self.load)
        self.load('Review board')
        for obj,name in [(self.grid,'Board rows separated by slash'),(self.limit,'Move limit'),
                         (self.presets,'Board preset'),(self.mode,'Search method'),
                         (self.speed,'Playback speed'),(self.slider,'Trace step'),
                         (self.pair,'Graph selection'),(self.table,'Search comparison')]:
            obj.setAccessibleName(name)
        QShortcut(QKeySequence('Ctrl+Return'),self,activated=self.submit)
        for i in range(self.tabs.count()):
            QShortcut(QKeySequence(f'Alt+{i+1}'),self,
                      activated=lambda i=i:self.tabs.setCurrentIndex(i) if self.tabs.isEnabled() else None)
        for key,fn in [('Alt+Right',lambda:self.show_step(self.index+1)),
                       ('Alt+Left',lambda:self.show_step(self.index-1)),
                       ('Ctrl+Space',self.toggle),('Ctrl+S',self.export_tree),
                       ('Ctrl+P',self.flip)]:
            QShortcut(QKeySequence(key),self,activated=lambda fn=fn: self.explore_key(fn))

    def explore_key(self,fn):
        if self.tabs.isEnabled() and self.tabs.currentIndex()==0 and self.events:
            fn()

    def tab(self,title):
        panel=QWidget()
        self.tabs.addTab(panel,'  '+title+'  ')
        return layout(panel)

    def dirty(self):
        self.stop()
        self.tabs.setEnabled(False)
        self.presets.setCurrentText('Custom board')
        self.notice.setText('Input changed. Press Run searches to apply the new board.')

    def randomize(self):
        rows,cols,count=(s.value() for s in self.dimensions)
        if count>rows*cols:
            self.notice.setText('Choose at most one colour per cell for the random board.')
            return
        letters=list(ORDER[:count])+random.choices(ORDER[:count],k=rows*cols-count)
        random.shuffle(letters)
        self.grid.setText('/'.join(''.join(letters[i:i+cols]) for i in range(0,len(letters),cols)))
        self.limit.clear()
        self.dirty()
        self.submit()

    def load(self,title):
        if title=='Custom board':
            self.grid.selectAll()
            self.grid.setFocus()
            return
        grid,limit=PRESETS[title]
        self.presets.setCurrentText(title)
        self.grid.setText(grid)
        self.limit.setText('' if limit is None else str(limit))
        self.submit()

    def submit(self):
        self.stop()
        try:
            grid=parse(''.join(self.grid.text().split()))
            if max(len(grid),len(grid[0]))>8:
                raise ValueError('Use at most eight rows and eight columns.')
            value=self.limit.text().strip()
            if value and (not value.isdecimal() or len(value)>8):
                raise ValueError('Use a non-negative whole move limit or leave it blank.')
        except ValueError as error:
            self.notice.setText('Input error   /   '+str(error))
            self.tabs.setEnabled(False)
            return
        self.board=grid
        self.cap=int(value) if value else None
        self.safe_cap=min(len(grid)*len(grid[0])-len(region(grid)[0]),
                          self.cap if self.cap is not None else 64)
        self.tabs.setEnabled(True)
        self.notice.setText('Separate rows with /     •     B Blue     G Green     Y Yellow     R Red     P Purple     O Orange     •     Outlines mark flooded cells')
        self.results={}
        self.times={}
        for key in ('bnb','strong','memo','fast','bt','brute'):
            start=perf_counter()
            try:
                r=solve(grid,key,self.cap,budget=BUDGET)
            except RuntimeError:
                r=None
            self.times[key]=(perf_counter()-start)*1000
            self.results[key]=r
            if r is not None and r.path is not None:
                assert not region(replay(grid,r.path))[1]
        valid=[r for r in self.results.values() if r is not None]
        assert len({None if r.path is None else len(r.path) for r in valid})<=1
        self.best=valid[0].path if valid else None
        self.trace_cache={}
        self.choose()
        self.restart()
        self.fill_results()

    def explorer(self):
        panel=self.tab('Explore')
        self.mode=combo(METHODS.values())
        self.mode.setCurrentIndex(3)
        self.mode.currentIndexChanged.connect(self.choose)
        self.out=label('',15,TEAL,True,True)
        self.switch=button('Pseudocode',self.flip)
        self.switch.setMinimumWidth(120)
        row(panel,self.mode,self.out,self.switch).setStretch(1,1)
        middle=layout(horizontal=True)
        panel.addLayout(middle,1)
        left,right=layout(),layout()
        middle.addLayout(left,34)
        middle.addLayout(right,66)
        self.count=label('',15,INK,True)
        self.current=Board()
        self.metric=label('',14,VIOLET,True,True)
        self.explain=label('',14,INK,False,True)
        self.explain.setMinimumHeight(64)
        left.addWidget(self.count)
        self.stack=QStackedWidget()
        self.stack.addWidget(self.current)
        self.code=QListWidget()
        self.code.setAccessibleName('Pseudocode with active instruction')
        self.code.setFocusPolicy(Qt.NoFocus)
        self.code.setAttribute(Qt.WA_TransparentForMouseEvents)
        self.code.setWordWrap(True)
        self.stack.addWidget(self.code)
        left.addWidget(self.stack,1)
        left.addWidget(self.metric)
        left.addWidget(self.explain)
        self.tree=Tree()
        self.tree.jump.connect(self.show_step)
        row(right,label('State-space tree',17,INK,True),None,
            button('−',lambda:self.tree.magnify(.76)),button('+',lambda:self.tree.magnify(1.3)),
            button('Fit',lambda:self.tree.magnify(0)),button('Full tree',self.finish),button('Save PNG',self.export_tree))
        right.addWidget(self.tree,1)
        right.addWidget(label('Purple current   •   Blue live   •   Green goal / best   •   ! infeasible   •   × cut',12,MUTED,True,True))
        self.pending=label('',13,INK,True,True)
        self.pending.setMinimumHeight(42)
        right.addWidget(self.pending)
        self.play=button('Play',self.toggle,True)
        self.slider=QSlider(Qt.Horizontal)
        self.slider.sliderMoved.connect(lambda i:self.show_step(i))
        self.slider.valueChanged.connect(self.show_step)
        self.counter=label()
        self.speed=combo(['0.5×','1×','2×','4×'])
        self.speed.setCurrentIndex(1)
        self.speed.currentIndexChanged.connect(self.set_speed)
        row(panel,button('Start',lambda:self.show_step(0)),button('Back',lambda:self.show_step(self.index-1)),
            self.play,button('Next',lambda:self.show_step(self.index+1)),self.slider,self.counter,self.speed)
        self.shortcuts={}
        self.stats=label('',13,MUTED)
        for key in ['First solution','First undo','Best found','First cut','Infeasible']:
            self.shortcuts[key]=button(key,lambda k=key:self.show_step(self.marks[k]))
        row(panel,*self.shortcuts.values(),None,self.stats)

    def flip(self):
        self.stack.setCurrentIndex(1-self.stack.currentIndex())
        self.switch.setText('Board' if self.stack.currentIndex() else 'Pseudocode')

    def export_tree(self):
        if not self.events:
            return
        self.stop()
        short=self.trace_cache[self.key].shortened
        name='Flood-'+self.key+('-partial' if short else '')+'.png'
        filename,_=QFileDialog.getSaveFileName(self,'Export recorded tree',name,'PNG (*.png)')
        if filename:
            self.finish()
            if not self.tree.save_png(filename):
                self.notice.setText('PNG export failed. Check available space and the destination.')
            else:
                self.notice.setText('Saved partial tree from shortened trace.' if short else 'Saved complete tree.')

    def instructions(self):
        if self.key in ('bnb','strong'):
            h='max(colours, distance)' if self.key=='strong' else 'outside colours'
            lines=[('start','Push root. Set U = cap + 1'),
                   ('','Pop minimum g + h, h = '+h),
                   ('infeasible','If g + h > cap, discard'),
                   ('prune','If g + h ≥ U, discard'),
                   ('record','If solved, save path and set U = g'),
                   ('expand','Else push each growing child'),
                   ('','Repeat until OPEN is empty')]
        elif self.key=='brute':
            lines=[('','Start with the empty sequence'),
                   ('generate','Test next sequence in FIFO order'),
                   ('record','If solved, return this sequence'),
                   ('','Below cap, queue all colour changes'),
                   ('','Repeat until FIFO is empty')]
        else:
            lines=[]
            if self.key=='memo':
                lines.extend([('revisit','If seen at depth ≤ g, return'),
                              ('','Remember this board at depth g')])
            lines.extend([('record','If better goal, save and return'),
                          ('goal','If other goal, return')])
            if self.key!='bt':
                lines.append(('prune','If g ≥ best length, return'))
            lines.extend([('limit','If g = cap, return'),
                          ('visit','For each border colour, visit child'),
                          ('undo','Restore parent and continue')])
        self.code.clear()
        self.actions=[]
        for i,(action,line) in enumerate(lines,1):
            self.actions.append(action)
            self.code.addItem(f'{i}.  {line}')

    def choose(self):
        self.stop()
        self.key=list(METHODS)[self.mode.currentIndex()]
        self.tree.auto_fit=True
        self.instructions()
        result=self.results[self.key]
        if self.key not in self.trace_cache:
            if result is None:
                self.trace_cache[self.key]=None
            else:
                self.trace_cache[self.key]=solve(self.board,self.key,self.cap,trace=TRACE,budget=BUDGET)
        r=self.trace_cache[self.key]
        self.events=r.events if r else []
        self.index=0
        self.marks={}
        for i,e in enumerate(self.events):
            action=e['action']
            for name,kind in [('First solution','record'),('First undo','undo'),
                              ('First cut','prune'),('First cut','revisit'),('Infeasible','limit'),('Infeasible','infeasible')]:
                if action==kind:
                    self.marks.setdefault(name,i)
            if action=='record':
                self.marks['Best found']=i
        for name,btn in self.shortcuts.items():
            btn.setEnabled(name in self.marks)
        self.slider.blockSignals(True)
        self.slider.setRange(0,max(0,len(self.events)-1))
        self.slider.blockSignals(False)
        self.play.setEnabled(len(self.events)>1)
        if not r:
            self.out.setText('Incomplete at 20,000 nodes. Try a smaller board or a move cap.')
            self.current.display(self.board)
            self.tree.scene().clear()
            self.tree.setAccessibleName('No recorded tree')
            self.pending.setToolTip('')
            for item in [self.metric,self.pending,self.explain,self.count,self.stats,self.counter]:
                item.clear()
            return
        answer='No solution within the move limit' if r.path is None else (
            f'Minimum {len(r.path)}   /   {route(r.path)}   /   Verified')
        self.out.setText(answer+('   •   Shortened trace' if r.shortened else ''))
        self.show_step(0)

    def finish(self):
        self.tree.auto_fit=True
        self.show_step(len(self.events)-1)

    def set_speed(self):
        self.timer.setInterval([1800,900,450,225][self.speed.currentIndex()])

    def toggle(self):
        if self.timer.isActive():
            return self.stop()
        if self.index==len(self.events)-1:
            self.show_step(0)
        self.set_speed()
        self.timer.start()
        self.play.setText('Pause')

    def stop(self,*args):
        self.timer.stop()
        self.play.setText('Play')

    def show_step(self,index):
        if not self.events:
            return
        self.index=max(0,min(index,len(self.events)-1))
        i=self.index
        e=self.events[i]
        path,action=e['path'],e['action']
        g=len(path)
        best=len(e['best']) if e['best'] is not None else None
        self.slider.blockSignals(True)
        self.slider.setValue(i)
        self.slider.blockSignals(False)
        self.counter.setText(f'{i+1} / {len(self.events)}')
        self.current.display(e['board'])
        self.count.setText(f"{e['count']} / {len(self.board)*len(self.board[0])} flooded    •    Depth {g}")
        self.stats.setText(f"{e['nodes']} generated   /   {e['expanded']} expanded   /   {e['cuts']} cuts")
        trace=self.trace_cache[self.key]
        preview=i==0 and 1<len(self.events) and trace.nodes<=50 and not trace.shortened
        self.tree.display(self.events,i,self.key,preview)
        h=e.get('h',0)
        self.code.setCurrentRow(self.actions.index(action))
        if self.key in ('bnb','strong'):
            u=best if best is not None else self.safe_cap+1
            self.metric.setText(f'g + h = {g} + {h} = {g+h}     /     U = {u}')
            q=[f'{p or "Start"} ({f})' for p,f in e['queue']]
            desc='OPEN   /   path (bound)     '+('    '.join(q) or 'Empty')
        elif self.key=='brute':
            self.metric.setText('FIFO    /    shortest length first')
            desc='Generated colour sequence     '+route(path)
        else:
            self.metric.setText('Best length    /    '+(str(best) if best is not None else '—'))
            desc='Call stack    /    '+'    '.join(path[:j] or 'Start' for j in range(g,-1,-1))
        self.pending.setText(desc if len(desc)<135 else desc[:130]+'…')
        self.pending.setToolTip(desc)
        messages={
            'start':'Start with the original board in OPEN.',
            'expand':f"E-node {path or 'Start'}. Add {', '.join(e.get('children',[]))} to OPEN. Choose the smallest bound next.",
            'visit':'Try the boundary colours in order. Each recursive call receives its own board.',
            'record':f'Save a solution in {g} moves. The new best length is {g}.',
            'goal':'This solution cannot improve the best length. Return to the parent.',
            'prune':f'Cut {path}. The bound {g+h} cannot improve the best length of {best}.',
            'infeasible':f'Infeasible. Even the lower bound {g+h} exceeds the move limit of {self.cap}.',
            'limit':'Dead end. The board still has outside cells and no moves remain.',
            'generate':'Test the next colour string, even if this move adds no cells.',
            'revisit':'This exact board was reached at equal or smaller depth. Repeating it cannot improve the route.',
            'undo':f'Return to {path or "Start"}. The parent board is unchanged.'}
        note=messages[action]
        if preview:
            note+=' Faded boards preview upcoming steps.'
        if i==len(self.events)-1:
            self.stop()
            note+=' Trace shortened.' if trace.shortened else ' Search complete.'
        self.explain.setText(note)

    def game(self):
        panel=self.tab('Play')
        panel.addWidget(label('Choose a colour touching the outlined region across a shared side. The solver plays one move for each of yours.',15,MUTED,False,True))
        self.human,self.cpu=Board(),Board()
        self.human_title=label('Your board',17,INK,True)
        self.cpu_title=label('Solver',17,INK,True)
        row(panel,self.human_title,self.cpu_title)
        line=row(panel,self.human,self.cpu)
        panel.setStretchFactor(line,1)
        self.colour_buttons={}
        for c in ORDER:
            key=button(NAMES[c],lambda colour=c:self.move(colour))
            swatch=QPixmap(18,18)
            swatch.fill(QColor(COLORS[c]))
            key.setIcon(QIcon(swatch))
            self.colour_buttons[c]=key
        row(panel,*self.colour_buttons.values())
        self.message=label('',15,TEAL,True,True)
        panel.addWidget(self.message)
        self.undo=button('Undo',lambda:self.turn(-1))
        self.redo=button('Redo',lambda:self.turn(1))
        self.hint_button=button('Hint',self.hint,True)
        row(panel,self.undo,self.redo,self.hint_button,button('Restart',self.restart),None,
            button('Explore this position',self.inspect_position))

    def restart(self):
        self.path=''
        self.cursor=0
        self.turn(0)

    def move(self,c):
        if self.colour_buttons[c].isEnabled():
            self.path=self.path[:self.cursor]+c
            self.turn(1)

    def turn(self,delta):
        self.cursor=max(0,min(len(self.path),self.cursor+delta))
        i=self.cursor
        self.position=replay(self.board,self.path[:i])
        cells,choices=region(self.position)
        self.human.display(self.position)
        bot=(self.best or '')[:i]
        self.cpu.display(replay(self.board,bot))
        self.human_title.setText(f'You    /    {i} moves    /    {len(cells)} cells')
        self.cpu_title.setText('Solver    /    '+(f'{len(bot)} moves' if self.best is not None else 'No certified path'))
        self.undo.setEnabled(i>0)
        self.redo.setEnabled(i<len(self.path))
        locked=self.cap is not None and i>=self.cap
        for c,b in self.colour_buttons.items():
            b.setEnabled(c in choices and not locked)
        self.hint_button.setEnabled(bool(choices) and not locked)
        if not choices:
            msg='Solved in '+str(i)+' moves.'
            if self.best is not None:
                msg+=' Matched the minimum!' if i==len(self.best) else f' Minimum is {len(self.best)}.'
        elif locked:
            msg='Move limit reached. Undo or restart.'
        else:
            msg='Your path    /    '+route(self.path[:i])
        self.message.setText(msg)

    def remaining(self):
        return self.cap-self.cursor if self.cap is not None else None

    def hint(self):
        try:
            r=solve(self.position,'bnb',self.remaining(),budget=BUDGET)
            msg='No solution within the remaining moves.' if r.path is None else (
                f'Try {NAMES[r.path[0]]}. The shortest finish takes {len(r.path)} moves.' if r.path else 'Already solved.')
        except RuntimeError:
            msg='Hint budget reached. Try a smaller board.'
        self.message.setText(msg)

    def inspect_position(self):
        self.grid.setText('/'.join(self.position))
        self.limit.setText('' if self.cap is None else str(self.remaining()))
        self.presets.setCurrentText('Custom board')
        self.submit()
        self.tabs.setCurrentIndex(0)

    def comparison(self):
        panel=self.tab('Compare')
        self.columns=['Search','Generated','Expanded','Cuts','Peak','ms','Minimum']
        self.table=data_table(self.columns)
        self.table.verticalHeader().setDefaultSectionSize(24)
        row(panel,label('Same input, same objective',19,INK,True),None,
            button('Time again',self.submit),button('Export CSV',self.export))
        panel.addWidget(self.table,1)
        panel.addWidget(label('Peak counts FIFO entries, recursive frames or OPEN entries. Live timings exclude tracing. See Graphs for repeated measurements.',14,MUTED,False,True))
        self.movie=QScrollArea()
        self.movie.setFrameShape(QFrame.NoFrame)
        self.movie.setMinimumHeight(180)
        self.movie.setMaximumHeight(200)
        self.movie.setWidgetResizable(True)
        panel.addWidget(label('Shortest solution replay',17,INK,True))
        panel.addWidget(self.movie)

    def fill_results(self):
        self.rows=[]
        for k,name in METHODS.items():
            r=self.results[k]
            rowdata=['—']*5+['Incomplete'] if r is None else [
                r.nodes,r.expanded,r.cuts,r.peak,f'{self.times[k]:.4f}',
                len(r.path) if r.path is not None else 'Infeasible']
            self.rows.append([name]+rowdata)
        populate(self.table,self.rows)
        strip=QWidget()
        line=layout(strip,True)
        if self.best is None:
            line.addWidget(label('No certified route for this input and limit.'))
        else:
            for i in range(len(self.best)+1):
                frame=layout()
                frame.addWidget(label(f'{i}   '+(NAMES[self.best[i-1]] if i else 'Start'),14,INK,True))
                tile=Board()
                tile.setMinimumSize(105,105)
                tile.display(replay(self.board,self.best[:i]))
                frame.addWidget(tile)
                line.addLayout(frame)
        self.movie.setWidget(strip)

    def export(self):
        filename,_=QFileDialog.getSaveFileName(self,'Export comparison','Flood-runs.csv','CSV (*.csv)')
        if filename:
            try:
                with open(filename,'w',newline='',encoding='utf-8') as f:
                    writer=csv.writer(f)
                    writer.writerow(['Grid','Limit']+self.columns)
                    for values in self.rows:
                        writer.writerow(['/'.join(self.board),self.cap]+values)
            except OSError as error:
                self.notice.setText(str(error))

    def graphs(self):
        panel=self.tab('Graphs')
        self.pair=combo(['Time against size','Brute force vs backtracking','Backtracking vs branch and bound',
                         'Memoisation vs depth pruning','Distance vs colour bound','Peak Python memory'])
        row(panel,label('35 boards    /    5 sizes    /    3 colours',18,INK,True),None,self.pair)
        self.plots=[Plot(),Plot()]
        line=row(panel,*self.plots)
        panel.setStretchFactor(line,1)
        self.analysis=label('',15,INK,False,True)
        panel.addWidget(self.analysis)
        panel.addWidget(label('Select a legend name to toggle it. Hover over points for exact values. Each point shows a median of seven boards. Times use five batches per board.',13,MUTED,False,True))
        self.pair.currentIndexChanged.connect(self.change_graph)
        self.change_graph(0)

    def change_graph(self,index):
        pairs=[(('bt',),('bnb',)),(('brute','bt'),)*2,(('bt','bnb'),)*2,(('fast','memo'),)*2,
               (('bnb','strong'),)*2,(('fast','memo'),('bnb','strong'))]
        for j,plot in enumerate(self.plots):
            plot.draw(pairs[index][j],2 if index==5 else (j if index else 0))
        self.analysis.setText([
            'Read the vertical scales separately. Larger boards take more work to scan, and the number of branches depends on the colour layout.',
            'FIFO stops at the first shortest goal. DFS can visit longer solutions first, but it skips wasted recolours. On BR/RG this reduces seven nodes to three.',
            'A tight bound eliminates many branches. On a forced path the heap can cost more than it saves. Fewer nodes alone do not guarantee a faster run.',
            'Remembering the shallowest visit to each board can avoid repeat work. The table uses additional memory.',
            'Counting unavoidable colour changes can reduce the tree. Computing those distances takes extra time at each node.',
            'Each peak measures allocations tracked by tracemalloc during a separate solve. It excludes the desktop and timing batches.'
        ][index])

    def practice(self):
        panel=self.tab('Viva')
        self.number=label('',14,TEAL,True)
        self.question=label('',23,INK,True,True)
        self.answer=label('',17,MUTED,False,True)
        panel.addStretch()
        for item in [self.number,self.question,self.answer]:
            panel.addWidget(item)
        row(panel,button('Reveal answer',self.reveal,True),button('Next question',self.next_question),None)
        panel.addStretch()
        panel.addWidget(label('For the individual contribution criterion, open a dated change you made, explain the decision and run its test.',14,MUTED,False,True))
        self.q=-1
        self.next_question()

    def next_question(self):
        self.q=(self.q+1)%len(QUESTIONS)
        self.number.setText(f'QUESTION   {self.q+1:02d} / {len(QUESTIONS)}')
        self.question.setText(QUESTIONS[self.q][0])
        self.answer.setText('Explain it aloud before checking the answer.')

    def reveal(self):
        self.answer.setText(QUESTIONS[self.q][1])


def application():
    app=QApplication(sys.argv)
    app.setStyle('Fusion')
    app.setFont(face())
    pal=app.palette()
    for role,col in [(QPalette.Window,PAPER),(QPalette.WindowText,INK),(QPalette.Base,'white'),
                     (QPalette.AlternateBase,'#e8effa'),(QPalette.Text,INK),(QPalette.Button,'#ffffff'),
                     (QPalette.ButtonText,INK),(QPalette.Highlight,VIOLET),(QPalette.HighlightedText,'white')]:
        pal.setColor(role,QColor(col))
    pal.setColor(QPalette.Disabled,QPalette.ButtonText,QColor('#9faabc'))
    app.setPalette(pal)
    return app


if __name__=='__main__':
    qt=application()
    lab=FloodLab()
    lab.show()
    sys.exit(qt.exec_())
