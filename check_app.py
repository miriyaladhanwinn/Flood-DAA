"""Offscreen integration checks for the actual PyQt5 widgets, no desktop needed."""
import os
from tempfile import TemporaryDirectory
from unittest.mock import patch
from pathlib import Path
from PyQt5.QtGui import QImage
os.environ["QT_QPA_PLATFORM"]="offscreen"
from PyQt5.QtCore import Qt
from PyQt5.QtTest import QTest
from PyQt5.QtWidgets import QGraphicsPixmapItem
from app import application, FloodLab, PRESETS, METHODS, QUESTIONS


def main():
    qt=application()
    lab=FloodLab()
    lab.show()
    qt.processEvents()
    for title in PRESETS:
        lab.load(title)
        for index,k in enumerate(METHODS):
            lab.mode.setCurrentIndex(index)
            assert lab.key==k
            r=lab.trace_cache[k]
            assert r and r.path==lab.results[k].path
            lab.finish()
            tiles=[t for t in lab.tree.scene().items() if isinstance(t,QGraphicsPixmapItem)]
            if not r.shortened:
                assert len(tiles)==r.nodes,(title,k,len(tiles),r.nodes,len(r.events),lab.index)
            assert lab.current.grid==r.events[-1]["board"]
            assert not lab.grab().isNull()
        for page in range(lab.tabs.count()):
            lab.tabs.setCurrentIndex(page)
            qt.processEvents()
            assert not lab.grab().isNull()
        lab.tabs.setCurrentIndex(0)
    lab.load("Small tree")
    lab.mode.setCurrentIndex(1)
    lab.finish()
    assert lab.results["bt"].nodes==12
    lab.mode.setCurrentIndex(3)
    lab.finish()
    assert lab.results["bnb"].nodes==6
    node=next(t for t in lab.tree.scene().items()
              if isinstance(t,QGraphicsPixmapItem) and t.data(0)==2)
    QTest.mouseClick(lab.tree.viewport(),Qt.LeftButton,
                     pos=lab.tree.mapFromScene(node.sceneBoundingRect().center()))
    assert lab.index==2
    lab.load("Tight limit")
    lab.shortcuts['Infeasible'].click()
    assert 'Infeasible' in lab.explain.text()
    lab.mode.setCurrentIndex(1)
    lab.shortcuts['Infeasible'].click()
    assert 'Dead end' in lab.explain.text()
    lab.load('Review board')
    lab.shortcuts['Best found'].click()
    assert lab.index==62
    lab.mode.setCurrentIndex(3)
    lab.shortcuts['First cut'].click()
    assert lab.index==7
    lab.tabs.setCurrentIndex(1)
    lab.hint_button.click()
    assert 'Red' in lab.message.text()
    lab.colour_buttons['R'].click()
    lab.undo.click()
    assert lab.cursor==0
    lab.redo.click()
    assert lab.cursor==1
    for c in 'BRY':
        lab.colour_buttons[c].click()
    assert 'Matched' in lab.message.text()
    lab.undo.click()
    lab.inspect_position()
    assert lab.best=='Y'
    for grid,cap in [('RR/B',''),('A',''),('RB/BR','-1'),('B'*9,'')]:
        lab.grid.setText(grid)
        lab.limit.setText(cap)
        lab.submit()
        assert not lab.tabs.isEnabled()
    lab.grid.setText('rb/br')
    lab.limit.setText('2')
    lab.submit()
    assert lab.best=='BR' and lab.tabs.isEnabled()
    lab.tabs.setCurrentIndex(3)
    for pair in range(lab.pair.count()):
        lab.pair.setCurrentIndex(pair)
        qt.processEvents()
        assert not lab.grab().isNull()
    plot=lab.plots[0]
    assert len(plot.points)==10
    key=plot.keys[0]
    QTest.mouseClick(plot,Qt.LeftButton,pos=plot.legend[key].center().toPoint())
    qt.processEvents()
    assert key in plot.hidden and len(plot.points)==5
    QTest.keyClick(plot, Qt.Key_1)
    assert not plot.hidden
    QTest.keyClick(lab,Qt.Key_1,Qt.AltModifier)
    assert lab.tabs.currentIndex()==0
    lab.load('Review board')
    lab.mode.setCurrentIndex(list(METHODS).index('memo'))
    QTest.keyClick(lab,Qt.Key_P,Qt.ControlModifier)
    assert lab.stack.currentIndex()==1
    QTest.keyClick(lab,Qt.Key_Right,Qt.AltModifier)
    assert lab.index==1
    i=next(i for i,e in enumerate(lab.events) if e['action']=='revisit')
    lab.show_step(i)
    assert lab.actions[lab.code.currentRow()]=='revisit'
    lab.flip()
    with TemporaryDirectory() as folder:
        path=str(Path(folder)/'tree.png')
        with patch('app.QFileDialog.getSaveFileName',return_value=(path,'PNG')):
            lab.export_tree()
        assert not QImage(path).isNull()
        assert lab.index==len(lab.events)-1
        assert any(t.text()=='Depth 0' for t in lab.tree.scene().items() if hasattr(t,'text'))
        lab.mode.setCurrentIndex(1)
        with patch('app.TRACE',2):
            lab.load('Review board')
        with patch('app.QFileDialog.getSaveFileName',return_value=(path,'PNG')):
            lab.export_tree()
        assert 'partial' in lab.notice.text() and not QImage(path).isNull()
    for spin,v in zip(lab.dimensions,(2,3,6)):
        spin.setValue(v)
    lab.randomize()
    assert len(lab.board)==2 and len(lab.board[0])==3 and len(set(''.join(lab.board)))==6
    lab.dimensions[0].setValue(1)
    lab.randomize()
    assert 'one colour per cell' in lab.notice.text()
    for _ in QUESTIONS:
        lab.reveal()
        assert lab.answer.text()==QUESTIONS[lab.q][1]
        lab.next_question()
    lab.close()
    print('Passed all seven presets, six search modes, five tabs, replay, tree navigation, game, input, shortcuts, pseudocode, graph legends, PNG export and viva checks.')


if __name__=='__main__':
    main()
