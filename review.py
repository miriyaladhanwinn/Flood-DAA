"""Run from this folder with python -m manim -qm review.py FloodReview."""
from manim import Scene, VGroup, Line, RoundedRectangle, Circle, FadeIn, FadeOut, Create, UP, RIGHT
from labels import label
from flood import parse, DEMO, solve, region, NAMES

BG, INK, MUTED, TEAL, RULE, PANEL, ALERT = (
    "#0b1424", "#f6f8ff", "#acbdd5", "#61ecd2", "#344761", "#182841", "#ff9a82")
COLOUR = {"R":"#ff7879", "B":"#67b5ff", "Y":"#ffd565"}
GRID = parse(DEMO)
BT = solve(GRID, "bt", trace=True)
BB = solve(GRID, "bnb", trace=True)
assert BT.path == BB.path == "RBRY" and (BT.expanded, BB.expanded) == (32,5)


def txt(s, x, y, size=.31, c=INK, bold=True, w=13):
    return label(s, x, y, size, c, bold, "left", w)


def box(x, y, w, h, fill, stroke=RULE, sw=1.4):
    return RoundedRectangle(width=w, height=h, corner_radius=.105,
            fill_color=fill, fill_opacity=1, stroke_color=stroke,
            stroke_width=sw).move_to([x,y,0])


def rule(y):
    return Line([-6.52,y,0],[6.52,y,0], color=RULE, stroke_width=1.4)


def board(state):
    group = VGroup()
    cells, _ = region(state)
    for i,row in enumerate(state):
        for j,c in enumerate(row):
            x, y = -6.02+j*1.01, 1.48-i*1.01
            active = (i,j) in cells
            tile = box(x,y,.92,.92,COLOUR[c],INK if active else BG,4 if active else 0)
            group.add(VGroup(tile,label(c,x,y,.38,BG)))
    return group


def pathrow(path, x, y):
    if not path:
        return txt("Start",x,y,.34,MUTED)
    group = VGroup()
    for i,c in enumerate(path):
        u = x+.29+i*.79
        group.add(box(u,y,.6,.52,COLOUR[c],sw=0), label(c,u,y,.32,BG))
    return group


class FloodReview(Scene):
    def construct(self):
        self.camera.background_color = BG
        self.add(txt("23CSE211    /    TEAM 10    /    REVIEW 01", -6.5,3.57,.22,TEAL),
                 txt("F L O O D",5.15,3.57,.23,INK),rule(3.22),rule(-2.78))
        self.title = self.note = self.info = self.tiles = None

        def replace(attr, obj, t=.3):
            old = getattr(self, attr)
            actions = [FadeIn(obj,shift=UP*.055)]
            if old is not None:
                actions.append(FadeOut(old))
            self.play(*actions,run_time=t)
            setattr(self,attr,obj)

        def title(s):
            replace("title",txt(s,-6.5,2.69,.51))

        def note(a,b,hold=3.0):
            replace("note",VGroup(txt(a,-6.5,-3.15,.315,TEAL),
                                  txt(b,-6.5,-3.62,.273,INK,False)))
            self.wait(hold)
            self.play(FadeOut(self.note),run_time=.15)
            self.note = None

        def change(state):
            replace("tiles",board(state),.38)

        def clear_part():
            self.play(*[FadeOut(a) for a in (self.info,self.note,self.tiles)
                        if a is not None],run_time=.32)
            self.info = self.note = self.tiles = None

        title("How few moves can cover the grid?")
        change(GRID)
        replace("info", VGroup(txt("START AT THE TOP LEFT", -1.6,1.56,.26,TEAL),
            txt("The white borders mark the flood.",-1.6,.94,.41,w=8.0),
            txt("Choose a colour to recolour the whole region.",-1.6,.25,.31,INK,False),
            txt("Matching neighbours join through shared sides.",-1.6,-.24,.31,INK,False),
            *[VGroup(box(x,-1.2,.48,.48,COLOUR[c],sw=0),label(c,x,-1.2,.28,BG),
                     txt(NAMES[c],x+.39,-1.2,.29)) for x,c in zip((-1.34,1.03,3.37),"BRY")]))
        note("A move can join several cells at once.",
             "Only colours touching the region can make it grow. Diagonal contact does not count.",4)
        title("01    Backtracking")
        captions = [
            ("Start with two choices, Blue or Red.", "Try Blue first. We will return here to try Red."),
            ("Choose Blue. The cell below joins.", "The search continues from the new board."),
            ("Choose Yellow. The region grows to three cells.", "Each recursive call saves its own board."),
            ("Choose Blue again.", "The second blue cell is now connected."),
            ("Choose Red. Both red groups join.", "Three yellow cells remain outside the region."),
            ("The first solution takes five moves.", "Save it, then undo moves to explore the other branches."),
            ("Undo Yellow. The old board is restored.", "Return to the most recent choice with an untried alternative."),
            ("Back up one more level.", "Undo Blue to return to the last choice between Blue and Red."),
            ("Return to the path Blue, Yellow.", "Blue is finished at this level. Red is still available."),
            ("Now choose Red instead of Blue.", "Continue until every growing path has been checked.")]
        for i,(a,b) in enumerate(captions):
            e=BT.events[i]
            if i:
                change(e["board"])
            p=e["path"]
            replace("info",VGroup(txt("CURRENT PATH",-1.55,1.63,.245,TEAL),
                pathrow(p,-1.55,.98),txt("Moves used",-1.55,.14,.29,MUTED),
                txt(str(len(p)),2.3,.14,.36),txt("Flooded cells",-1.55,-.48,.29,MUTED),
                txt(f'{e["count"]} / 16',2.3,-.48,.36),
                txt("Best so far",-1.55,-1.1,.29,MUTED),
                txt("5 moves" if e["best"] else "No solution yet",2.3,-1.1,.34),
                txt("RETURN" if e["action"]=="undo" else "RECURSIVE CALL",
                    -1.55,-1.95,.24,ALERT if e["action"]=="undo" else TEAL)))
            note(a,b,2.2 if i in (0,5,6,8,9) else 1.45)
        change(BT.events[0]["board"])
        replace("info",VGroup(txt("AFTER ALL 46 STATES",-1.55,1.6,.26,TEAL),
           txt("14 complete paths",-1.55,.92,.45),
           txt("32 states expanded",-1.55,.23,.38,MUTED),
           txt("Shortest path",-1.55,-.65,.28,TEAL),pathrow(BT.path,-1.55,-1.39)))
        note("The shortest path takes four moves.", "Can we prove the same result without expanding all 32 non-goal states?",3)
        title("02    Least-cost branch and bound")
        replace("info",VGroup(txt("LOWER BOUND",-1.55,1.65,.26,TEAL),
            txt("f  =  g  +  h",-1.55,.94,.57),
            txt("g    Moves already used",-1.55,.12,.34),
            txt("h    Distinct colours outside the flood",-1.55,-.53,.34),
            txt("At the start, red, blue and yellow remain.",-1.55,-1.25,.30,MUTED,False),
            txt("f  =  0  +  3  =  3",-1.55,-1.98,.36,TEAL)))
        note("One move can absorb only one colour.", "Even a separate yellow island needs a future yellow move. So h never overestimates.",5)
        clear_part()
        pos={"":(1.9,1.81),"B":(-.47,.89),"R":(4.17,.89),"BY":(-1.54,-.04),
             "BR":(.55,-.04),"RB":(3.08,-.04),"RY":(5.34,-.04),
             "RBY":(2.0,-.97),"RBR":(4.27,-.97),"RBRY":(4.27,-1.91)}
        seen = {e['path']:e['h']+len(e['path']) for e in BB.events}
        dead=set()
        expanded=set()
        def tree(e):
            group=VGroup()
            pending = dict(e['queue'])
            nodes = set(pending)|expanded|dead
            if e["best"] is not None:
                nodes.add(e["best"])
            for p in sorted(nodes):
                if p:
                    group.add(Line([*pos[p[:-1]],0],[*pos[p],0],stroke_width=3,
                                   color=TEAL if e['best'] and e['best'].startswith(p) else RULE))
            for p in sorted(nodes):
                x,y=pos[p]
                c=ALERT if p in dead else TEAL if p in pending else MUTED
                if e['best'] is not None and e['best'].startswith(p):
                    c=TEAL
                if e['path']==p and p not in dead:
                    c=INK
                group.add(box(x,y,1.85 if len(p)>3 else 1.7,.55,PANEL,c,2.4),
                          label(f"{p or 'Start'}   {seen[p]}",x,y,.267,c))
                if p in dead:
                    group.add(Line([x-.75,y+.19,0],[x+.75,y-.19,0],color=ALERT,stroke_width=3))
            return group

        explanations=[
          ("OPEN holds live nodes waiting for their turn.", "Each node shows the move path and its lower bound f. The smallest f comes first."),
          ("Expand Start. Blue and Red both cost at least four.", "Break ties by greater depth, then earlier insertion. Blue was inserted first."),
          ("Expand B. Both children have a lower bound of five.", "R still has bound four, so it moves to the front of OPEN."),
          ("Expand R. The next live node is RB.", "Red followed by Blue costs two moves. Two outside colours remain."),
          ("Expand RB. Compare its two children.", "RBR needs at least four moves in total. RBY needs at least five."),
          ("Expand RBR. A final Yellow move covers the grid.", "RBRY enters OPEN with four moves used and zero colours left."),
          ("Remove RBRY from OPEN. Set the upper bound to four.", "The remaining nodes all need at least five moves. None can improve this solution."),
          ("Prune RBY. It already used three moves.", "Two colours remain outside. Since 3 + 2 ≥ 4, skip all descendants."),
          ("Prune BY. Its bound is also five.", "Two moves used plus three remaining colours cannot beat four."),
          ("Prune BR for the same reason.", "The crossed nodes are dead. Their children are never generated."),
          ("Prune RY. OPEN is now empty.", "Every alternative was explored or ruled out. Four moves is optimal.")]
        for i,e in enumerate(BB.events):
            if e['action']=='expand': expanded.add(e['path'])
            if e['action']=='prune': dead.add(e['path'])
            p=e["path"]
            panel=VGroup(txt("OPEN    /    LOWEST FIRST",-6.5,1.98,.22,TEAL),
                txt("Current", -6.5,-1.12,.24,MUTED),txt(p or "Start",-4.63,-1.12,.26),
                txt("g + h", -6.5,-1.60,.24,MUTED),txt(f"{len(p)} + {e['h']} = {seen[p]}",-4.63,-1.60,.26),
                txt("Best", -6.5,-2.08,.24,MUTED),txt("4 moves" if e['best'] else "None",-4.63,-2.08,.26,TEAL))
            for j,(path,f) in enumerate(e["queue"]):
                y=1.48-.49*j
                panel.add(box(-4.91,y,3.17,.435,PANEL,TEAL if j==0 else RULE),
                          txt(path or "Start",-6.30,y,.25),txt(f"f = {f}",-4.33,y,.235,TEAL))
            if not e["queue"]: panel.add(txt("Empty",-6.5,1.37,.31,MUTED))
            replace("info",VGroup(panel,tree(e)))
            note(*explanations[i],3.55 if i<8 else 2.3)
        clear_part()
        title("03    Why four moves is optimal")
        for i,p in enumerate(["","R","RB","RBR","RBRY"]):
            e=next(e for e in BB.events if e['path']==p)
            change(e['board'])
            replace("info",VGroup(txt("OPTIMAL PATH",-1.55,1.61,.25,TEAL),
              pathrow(p,-1.55,.86),txt(f"{e['count']} of 16 cells",-1.55,-.06,.45),
              txt("Backtracking",-1.55,-1,.29,MUTED),txt("32 expansions",2.52,-1,.29),
              txt("Branch and bound",-1.55,-1.59,.29,MUTED),txt("5 expansions",2.52,-1.59,.29,TEAL)))
            if not i: note("Every shortest path can use only growing moves.", "A move that adds no cells can be skipped. The next colour can be applied directly.",3.6)
            else:
                note(f"Move {i}    /    {NAMES[p[-1]]}", "Red, Blue, Red, Yellow covers the whole board in four moves.",1.15)
        note("Branch and bound expanded 27 fewer states on this grid.",
             "Pruning is safe because every completion needs at least g + h moves.",3.5)
        clear_part()
        title("04    Time and space complexity")
        replace("info",VGroup(txt("SEARCH ONLY",-6.5,1.93,.245,TEAL),
          txt("Time",-.6,1.93,.27,TEAL),txt("Space",3.89,1.93,.27,TEAL),
          txt("Backtracking",-6.5,1.24,.35),txt("O(N T)",-.6,1.24,.35),txt("O(N (D + 1))",3.89,1.24,.35),
          txt("Branch and bound",-6.5,.49,.35),txt("O(T (N + log(M + 1)))",-.6,.49,.32),txt("O(N M)",3.89,.49,.35),
          rule(-.02),txt("N = cells     •     D = maximum depth     •     M = peak OPEN size",-6.5,-.56,.298,MUTED),
          txt("T counts generated nodes for each method. Here T falls from 46 to 10.",-6.5,-1.17,.3,INK,False),
          txt("With at most b children, T ≤ 1 + b + … + bᴰ.",-6.5,-1.86,.36,TEAL)))
        note("Both searches can still take exponential time.",
             "The heap costs extra work per node. The saving comes from skipping whole subtrees.",7)


class Comparison(Scene):
    """Optional second chapter. Render with python -m manim -qm review.py Comparison."""
    def construct(self):
        import numpy as np
        from manim import ImageMobject, config
        from comparison import panel
        self.camera.background_color = BG
        for i in range(4):
            for frame in (range(1, 11) if i < 3 else (10,)):
                image = ImageMobject(np.asarray(panel(i, 1-(1-frame/10)**3)))
                image.scale_to_fit_width(config.frame_width)
                self.add(image)
                self.wait(1 / 12 if frame < 10 else (4.25 if i < 3 else 5))
                self.remove(image)
