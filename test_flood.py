"""Run with python -m unittest -v. Only the standard library is needed."""
import unittest
from itertools import product
from flood import parse, region, paint, solve, replay, DEMO, lower_bound, strong_bound

METHODS = ("brute", "bt", "fast", "bnb", "memo", "strong")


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
        for method in METHODS:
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
        for method in METHODS:
            self.assertEqual(solve(parse("GGG/GGG"),method,0).path,"")

    def test_move_limit(self):
        for method in METHODS:
            self.assertIsNone(solve(parse(DEMO),method,3).path)
            self.assertEqual(solve(parse(DEMO),method,4).path,"RBRY")

    def test_validation_and_budget(self):
        for s in ("","RR/B","A","/","RB/"):
            with self.assertRaises(ValueError):
                parse(s)
        for method in METHODS:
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
        for method in METHODS:
            with self.assertRaises(RuntimeError):
                solve(parse(DEMO), method, limit=4, budget=1)
            self.assertIsNone(solve(parse(DEMO), method, limit=3).path)

        certificate = solve(parse(DEMO), "strong", limit=3, budget=1, trace=True)
        self.assertEqual(certificate.events[0]["h"], 4)
        self.assertEqual(certificate.events[-1]["action"], "infeasible")

    def test_specific_errors(self):
        for raw, message in [("BR//GR", "Row 2 is empty"), ("BR/GR/G", "Row 3 has 1"),
                             ("BR/G?", "Row 2, column 2"), ("", "Row 1 is empty")]:
            with self.assertRaisesRegex(ValueError, message):
                parse(raw)
        for value in (-1, True, 1.5, "2"):
            with self.assertRaises(ValueError):
                solve(("B",), limit=value)
            with self.assertRaises(ValueError):
                solve(("B",), budget=value)
        with self.assertRaises(ValueError):
            solve(("B",), budget=0)
        with self.assertRaises(ValueError):
            replay(("BG",), "R")
        for method in METHODS:
            self.assertEqual(solve(("B",), method, 0, budget=1).path, "")
            self.assertIsNone(solve(("BG",), method, 0).path)
            self.assertEqual(solve(("B", "G"), method, 1).path, "G")

    def test_repeated_states(self):
        result = solve(parse(DEMO), "memo", trace=True)
        seen = {}
        for e in result.events:
            grid, depth = e["board"], len(e["path"])
            if e["action"] == "revisit":
                self.assertLessEqual(seen[grid], depth)
            else:
                seen[grid] = min(depth, seen.get(grid, depth))
        self.assertTrue(any(e["action"] == "revisit" for e in result.events))

    def test_random_bounds_and_caps(self):
        import random
        rng = random.Random(211)
        for _ in range(100):
            grid = tuple("".join(rng.choices("BGYR", k=3)) for _ in range(3))
            optimum = len(solve(grid, "brute").path)
            cells = region(grid)[0]
            self.assertLessEqual(lower_bound(grid, cells), strong_bound(grid, cells))
            self.assertLessEqual(strong_bound(grid, cells), optimum)
            for key in ("memo", "strong"):
                result = solve(grid, key, optimum)
                self.assertEqual(len(result.path), optimum)
                self.assertFalse(region(replay(grid, result.path))[1])
                if optimum:
                    self.assertIsNone(solve(grid, key, optimum - 1).path)

    def test_larger_grids(self):
        for n in (5, 6, 8):
            grid = tuple(
                "".join("BG"[(i+j) % 2] for j in range(n)) for i in range(n))
            distance = 2 * (n - 1)
            self.assertEqual(strong_bound(grid, {(0, 0)}), distance)
            for key in METHODS:
                path = solve(grid, key).path
                self.assertEqual(len(path), distance)
                self.assertFalse(region(replay(grid, path))[1])
            self.assertEqual(solve(grid, "strong", distance - 1).nodes, 1)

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
            for key in ("memo", "strong"):
                path = solve(grid, key).path
                self.assertTrue(works(s, path))
                self.assertEqual(len(path), len(a.path))
            self.assertLessEqual(strong_bound(grid, region(grid)[0]), len(a.path))
            for limit in (0, 2, 4):
                for key in METHODS:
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
