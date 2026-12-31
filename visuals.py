"""Native widgets for the Flood board, state-space tree and benchmark plots."""
from math import ceil, floor, log10
from PyQt5.QtCore import Qt, QRectF, QPointF, pyqtSignal
from PyQt5.QtGui import QPainter, QColor, QPen, QFont, QBrush, QPixmap
from PyQt5.QtWidgets import QWidget, QGraphicsScene, QGraphicsView, QGraphicsPixmapItem
from flood import region, paint, lower_bound
from benchmark import summary, SIZES

INK, MUTED, PAPER = '#152b48', '#4b6078', '#f3f6fb'
VIOLET, TEAL, GOLD, ROSE, BLUE = '#5941c9', '#007760', '#b75b08', '#bf2647', '#1d6ac2'
COLORS = dict(R='#ff8587', G='#47d6a1', B='#71baff', Y='#ffdb61', O='#ffab64', P='#c1a5ff')
METHODS = dict(brute='Brute force', bt='Backtracking', fast='Pruned BT', bnb='Branch & bound')


def face(px=14, bold=False):
    f = QFont("Segoe UI")
    f.setPixelSize(px)
    f.setBold(bold)
    return f


def square(p, x, y, w, h, color, radius=7, edge=None, weight=1):
    p.setPen(QPen(QColor(edge), weight) if edge else Qt.NoPen)
    p.setBrush(QColor(color))
    p.drawRoundedRect(QRectF(x, y, w, h), radius, radius)


def text(p, rect, value, size=13, color=INK, bold=False, align=Qt.AlignCenter):
    p.setFont(face(size, bold))
    p.setPen(QColor(color))
    p.drawText(QRectF(*rect), align, str(value))


def board_image(p, grid, x, y, width, height, mini=False):
    nr, nc = len(grid), len(grid[0])
    side = min(width/nc, height/nr)
    x += (width - nc*side)/2
    y += (height - nr*side)/2
    cells = region(grid)[0]
    pad = min(3, side*.04)
    for i, row in enumerate(grid):
        for j, letter in enumerate(row):
            a, b, s = x+j*side+pad, y+i*side+pad, side-2*pad
            flooded = (i, j) in cells
            square(p,a,b,s,s,COLORS[letter],min(11,s*.15),INK if flooded else None,
                   1 if mini else 2.5)
            if not mini and side >= 15:
                text(p,(a,b,s,s),letter,min(24,int(side*.44)),INK,True)


class Board(QWidget):
    def __init__(self):
        super().__init__()
        self.grid = ('B',)
        self.setMinimumSize(135, 135)

    def display(self, grid):
        self.grid = grid
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        board_image(p,self.grid,4,4,self.width()-8,self.height()-8)
        p.end()


def tree_nodes(events, last):
    nodes = {}
    for i, e in enumerate(events[:last+1]):
        path = e['path']
        if e['action'] != 'undo':
            nodes[path] = (e['board'], e['action'], i)
        for child in e.get('children', []):
            grid = paint(e['board'], region(e['board'])[0], child[-1])
            nodes[child] = (grid, 'live', i)
    children = {path: [] for path in nodes}
    for path in nodes:
        if path:
            children[path[:-1]].append(path)
    pos = {}
    leaves = 0

    def place(path):
        nonlocal leaves
        if children[path]:
            xs = [place(c) for c in children[path]]
            x = (xs[0]+xs[-1])/2
        else:
            x = leaves*118
            leaves += 1
        pos[path] = (x,len(path)*101)
        return x
    place('')
    return nodes, pos


class Tree(QGraphicsView):
    jump = pyqtSignal(int)

    def __init__(self):
        super().__init__()
        self.setScene(QGraphicsScene(self))
        self.scene().setItemIndexMethod(QGraphicsScene.NoIndex)
        self.setBackgroundBrush(QColor(PAPER))
        self.setFrameShape(0)
        self.setDragMode(QGraphicsView.ScrollHandDrag)
        self.setRenderHint(QPainter.Antialiasing)
        self.setRenderHint(QPainter.SmoothPixmapTransform)
        self.setMinimumSize(340,220)
        self.zoom = 1
        self.auto_fit = True

    def fit(self):
        if not self.scene().items():
            return
        self.resetTransform()
        if self.auto_fit:
            self.fitInView(self.sceneRect(), Qt.KeepAspectRatio)
            self.zoom = min(1.3, self.transform().m11())
            self.resetTransform()
        self.scale(self.zoom,self.zoom)

    def resizeEvent(self,event):
        super().resizeEvent(event)
        if hasattr(self,'auto_fit'):
            self.fit()

    def magnify(self,factor):
        self.auto_fit = not factor
        if factor:
            self.zoom = max(.06,min(3,self.zoom*factor))
        self.fit()

    def mousePressEvent(self,event):
        item = self.itemAt(event.pos())
        if isinstance(item,QGraphicsPixmapItem):
            self.jump.emit(item.data(0))
        else:
            super().mousePressEvent(event)

    def display(self,events,index,method,preview=False):
        scene = self.scene()
        scene.clear()
        self.items_drawn = []
        current = events[index]
        best = current['best']
        nodes, pos = tree_nodes(events, len(events)-1 if preview else index)
        for path,(x,y) in pos.items():
            if path:
                a,b = pos[path[:-1]]
                chosen = best is not None and best.startswith(path)
                edge=scene.addLine(a+51,b+78,x+51,y+3,QPen(QColor(TEAL if chosen else '#91a4be'),2))
                self.items_drawn.append(edge)
        for path,(grid,action,i) in nodes.items():
            active = path == current['path']
            tone, symbol = MUTED,''
            if action in ('limit','infeasible'):
                tone, symbol = ROSE,'!'
            elif action == 'prune':
                tone, symbol = GOLD,'×'
            elif action in ('goal','record'):
                tone, symbol = TEAL,'✓'
            elif best is not None and best.startswith(path):
                tone = TEAL
            elif action == 'live':
                tone = BLUE
            if preview:
                tone,symbol = MUTED,''
            pix = QPixmap(204,164)
            pix.fill(Qt.transparent)
            p = QPainter(pix)
            p.scale(2,2)
            p.setRenderHint(QPainter.Antialiasing)
            square(p,2,2,98,78,'#f0eeff' if active else '#ffffff',9,
                   VIOLET if active else tone,3 if active else 1.5)
            board_image(p,grid,26,7,50,48,True)
            label = (path or 'Start') if len(path)<7 else '…'+path[-5:]
            if method=='bnb':
                label += ' / '+str(len(path)+lower_bound(grid,region(grid)[0]))
            text(p,(3,55,96,22),label,11,tone,True)
            text(p,(78,4,19,24),symbol,17,tone,True)
            p.end()
            item = scene.addPixmap(pix)
            self.items_drawn.append(item)
            item.setScale(.5)
            item.setPos(*pos[path])
            item.setOpacity(.47 if preview and path else 1)
            item.setData(0,0 if preview and not path else i)
            item.setCursor(Qt.PointingHandCursor)
            item.setToolTip(f"{path or 'Start'}  /  {action}  /  {'/'.join(grid)}")
        scene.setSceneRect(scene.itemsBoundingRect().adjusted(-10,-10,10,10))
        self.fit()
        if not self.auto_fit:
            x,y = pos[current['path']]
            self.centerOn(x+51,y+41)


class Plot(QWidget):
    def __init__(self):
        super().__init__()
        self.data = summary()
        self.keys, self.metric = ('bt',), 0
        self.setMinimumSize(340,220)

    def draw(self,keys,metric):
        self.keys, self.metric = keys,metric
        self.update()

    def paintEvent(self,event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        w,h = self.width(),self.height()
        square(p,0,0,w,h,'#ffffff',12)
        title = ['Execution time (ms)','Generated nodes'][self.metric]
        text(p,(0,9,w,24),title,16,INK,True)
        values = self.data
        peak = max(values[k][n][self.metric] for n in SIZES for k in self.keys)
        base = 10**floor(log10(peak/4))
        unit = ceil(peak/4/base)*base
        def point(n,k):
            return QPointF(57+(n*n-4)*(w-84)/32,h-53-values[k][n][self.metric]*(h-126)/(4*unit))
        for j in range(5):
            y = h-53-j*(h-126)/4
            p.setPen(QPen(QColor('#dbe3f0'),1))
            p.drawLine(QPointF(53,y),QPointF(w-23,y))
            text(p,(0,y-10,49,20),f'{j*unit:g}',12,MUTED)
        for n in SIZES:
            text(p,(point(n,self.keys[0]).x()-18,h-49,36,20),n*n,12,MUTED)
        text(p,(0,h-28,w,21),'Input size N (cells)',12,INK,True)
        for i,k in enumerate(self.keys):
            color = dict(bt=VIOLET,bnb=TEAL,brute=GOLD)[k]
            slot = w/len(self.keys)
            text(p,(slot*i,36,slot,23),METHODS[k],13,color,True)
            pts = [point(n,k) for n in SIZES]
            p.setPen(QPen(QColor(color),2.7))
            for a,b in zip(pts,pts[1:]):
                p.drawLine(a,b)
            for a in pts:
                square(p,a.x()-4,a.y()-4,8,8,color,4 if i==0 else 0)
        p.end()
