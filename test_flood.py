"""Run with python -m unittest -v. Only the standard library is needed."""
import unittest
from itertools import product
from flood import parse, region, paint, solve, replay, DEMO, lower_bound


class TestFlood(unittest.TestCase):
    def test_demo(self):
        board = parse(DEMO)
        a, b = [solve(board,k,trace=True) for k in ("bt","bnb")]
        self.assertEqual((a.path,b.path), ("RBRY","RBRY"))
        self.assertEqual((a.nodes,a.expanded,a.solutions), (46,32,14))
        self.assertEqual((b.nodes,b.expanded,b.cuts,b.peak), (10,5,4,5))
        self.assertEqual(a.events[6]["board"],a.events[4]["board"])
        self.assertEqual(b.events[1]["queue"], [("B",4),("R",4)])
        for before, after in zip(b.events,b.events[1:]):
            self.assertEqual(before["queue"][0],(after["path"],len(after["path"])+after["h"]))
        self.assertEqual(b.events[-1]["queue"],[])
        self.assertEqual(replay(board,a.path), ("YYYY",)*4)

    def test_exhaustive_includes_non_growing_moves(self):
        board = parse("BR/RG")
        brute = solve(board, "brute", trace=True)
        self.assertEqual(brute.path, "RG")
        self.assertEqual(brute.nodes, 7)
        self.assertIn("G", [e["path"] for e in brute.events])
        self.assertNotIn("G", region(board)[1])
        self.assertEqual(solve(board, "bt").nodes, 3)

    def test_bound_vs_infeasibility(self):
        board = parse(DEMO)
        restricted = solve(board, "bnb", limit=3, trace=True)
        cuts = [e for e in restricted.events if e["action"] == "infeasible"]
        self.assertEqual([e["path"] for e in cuts], ["B", "R"])
        self.assertTrue(all(len(e["path"]) + e["h"] > 3 for e in cuts))
        free = solve(board, "bnb", trace=True)
        self.assertEqual([e["path"] for e in free.events if e["action"] == "prune"],
                         ["RBY", "BY", "BR", "RY"])

    def test_display_limit_does_not_change_the_search(self):
        grid = parse(DEMO)
        for method in ("brute", "bt", "fast", "bnb"):
            short = solve(grid, method, trace=2)
            full = solve(grid, method, trace=True)
            self.assertTrue(short.shortened)
            self.assertEqual(short.events, full.events[:2])
            self.assertEqual((short.path, short.nodes), (full.path, full.nodes))

    def test_review_trees(self):
        board = parse("BRG/GRB")
        for key, target in [("bt", (12, 8, 0)), ("bnb", (6, 3, 2))]:
            result = solve(board, key)
            self.assertEqual((result.nodes, result.expanded, result.cuts), target)
            self.assertEqual(result.path, "RBG")

    def test_islands_and_diagonals(self):
        grid=parse("RB/BR")
        cells, options=region(grid)
        self.assertEqual(cells,{(0,0)})
        self.assertEqual(options,["B"])
        self.assertEqual(lower_bound(grid,cells),2)
        self.assertEqual(paint(grid,cells,"B"),("BB","BR"))
        self.assertEqual(grid,("RB","BR"))
        self.assertEqual(solve(grid).path,"BR")

    def test_already_solved(self):
        for method in ("bt","fast","bnb","brute"):
            self.assertEqual(solve(parse("GGG/GGG"),method,0).path,"")

    def test_move_limit(self):
        for method in ("bt","fast","bnb","brute"):
            self.assertIsNone(solve(parse(DEMO),method,3).path)
            self.assertEqual(solve(parse(DEMO),method,4).path,"RBRY")

    def test_validation_and_budget(self):
        for s in ("","RR/B","A","/","RB/"):
            with self.assertRaises(ValueError):
                parse(s)
        for method in ("bt","fast","bnb","brute"):
            with self.assertRaises(RuntimeError):
                solve(parse(DEMO),method,budget=2)
        with self.assertRaises(ValueError):
            solve(parse(DEMO),limit=-1)

    def test_depth_pruning(self):
        board = parse(DEMO)
        run = solve(board, "fast", trace=True)
        self.assertEqual((run.path, run.nodes, run.expanded, run.cuts), ("RBRY", 37, 23, 8))
        for event in run.events:
            if event["action"] == "prune":
                self.assertTrue(event["options"])
                self.assertGreaterEqual(len(event["path"]), len(event["best"]))

    def test_limit_and_budget_differ(self):
        for method in ("bt", "fast", "bnb", "brute"):
            with self.assertRaises(RuntimeError):
                solve(parse(DEMO), method, limit=3, budget=1)
            self.assertIsNone(solve(parse(DEMO), method, limit=3).path)

    def test_all_729_small_grids(self):
        # An independent oracle attempts every colour string, even non-growing ones.
        # It finds connected cells by repeated whole-grid scans.
        def step(s,new):
            marked={0}
            for _ in range(6):
                for j in range(6):
                    if s[j]==s[0] and any(abs(j//3-k//3)+abs(j%3-k%3)==1 for k in marked):
                        marked.add(j)
            return "".join(new if i in marked else x for i,x in enumerate(s))

        def works(s,path):
            for c in path:
                s=step(s,c)
            return len(set(s))==1

        for letters in product("RBG",repeat=6):
            s="".join(letters)
            grid=parse(s[:3]+"/"+s[3:])
            a=solve(grid,"bt")
            b=solve(grid,"bnb")
            brute=solve(grid,"brute")
            self.assertTrue(works(s, brute.path))
            self.assertEqual(len(brute.path),len(a.path))
            fast=solve(grid,"fast")
            self.assertEqual(a.path, fast.path)
            self.assertLessEqual(fast.nodes, a.nodes)
            for limit in (0, 2, 4):
                for key in ("bt", "fast", "bnb", "brute"):
                    path = solve(grid, key, limit).path
                    if len(a.path) > limit:
                        self.assertIsNone(path)
                    else:
                        self.assertEqual(len(path), len(a.path))
                        self.assertTrue(works(s, path))
            self.assertTrue(works(s,a.path) and works(s,b.path))
            self.assertEqual(len(a.path),len(b.path))
            self.assertLessEqual(lower_bound(grid,region(grid)[0]),len(a.path))
            for d in range(len(a.path)):
                self.assertFalse(any(works(s,p) for p in product("RBG",repeat=d)))


if __name__=="__main__":
    unittest.main()
