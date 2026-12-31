"""Team 10 | 23CSE211 | Exact searches on a four-neighbour colour grid."""
from dataclasses import dataclass, field
from argparse import ArgumentParser

ORDER = "BGYRPO"
NAMES = dict(zip(ORDER, ("Blue", "Green", "Yellow", "Red", "Purple", "Orange")))
DEMO = "YRRR/BRYY/YBRR/RRRY"


def validate_row(row, number, width):
    if not row:
        raise ValueError(f"Row {number} is empty. Separate rows with one slash.")
    if len(row) != width:
        raise ValueError(f"Row {number} has {len(row)} cells. Expected {width}.")
    for column, colour in enumerate(row, 1):
        if colour not in ORDER:
            raise ValueError(f"Row {number}, column {column} contains {colour!r}. Use B G Y R P O.")


def parse(text):
    rows = tuple(text.strip().upper().split("/"))
    for number, row in enumerate(rows, 1):
        validate_row(row, number, len(rows[0]))
    return rows


def region(board):
    """Return the cells connected to (0,0) and the colours touching them."""
    inside = {(0, 0)}
    stack = [(0, 0)]
    border = set()
    while stack:
        i, j = stack.pop()
        for r, c in ((i-1, j), (i+1, j), (i, j-1), (i, j+1)):
            if not (0 <= r < len(board) and 0 <= c < len(board[0])):
                continue
            if board[r][c] != board[0][0]:
                border.add(board[r][c])
            elif (r, c) not in inside:
                inside.add((r, c))
                stack.append((r, c))
    return inside, [x for x in ORDER if x in border]


def paint(board, cells, colour):
    """New immutable rows keep the parent's grid intact for undo."""
    return tuple("".join(colour if (r, c) in cells else x
                         for c, x in enumerate(row)) for r, row in enumerate(board))


def lower_bound(board, cells):
    # Include islands of the current colour if they are outside the region.
    return len({x for r, row in enumerate(board) for c, x in enumerate(row)
                if (r, c) not in cells})


def strong_bound(board, cells):
    """Count both remaining colours and unavoidable changes on a path to each cell."""
    from collections import deque
    rows, cols = len(board), len(board[0])
    dist = [[rows * cols] * cols for _ in board]
    dist[0][0] = 0
    queue = deque([(0, 0)])
    while queue:
        i, j = queue.popleft()
        for r, c in ((i-1, j), (i+1, j), (i, j-1), (i, j+1)):
            if 0 <= r < rows and 0 <= c < cols:
                change = int(board[r][c] != board[i][j])
                cost = dist[i][j] + change
                if cost < dist[r][c]:
                    dist[r][c] = cost
                    if change:
                        queue.append((r, c))
                    else:
                        queue.appendleft((r, c))
    return max(lower_bound(board, cells), max(map(max, dist)))


def replay(board, path):
    for colour in path:
        cells, options = region(board)
        if colour not in options:
            raise ValueError("This path contains a non-growing move.")
        board = paint(board, cells, colour)
    return board


@dataclass
class Result:
    path: str | None = None
    nodes: int = 0
    expanded: int = 0
    cuts: int = 0
    solutions: int = 0
    peak: int = 0
    events: list = field(default_factory=list)
    shortened: bool = False

    def logging(self, trace, pending=0):
        """True records all events. A positive integer limits GUI snapshots."""
        if not trace or self.shortened:
            return False
        if type(trace) is int and (len(self.events) >= trace or pending > 150):
            self.shortened = True
            return False
        return True


def brute_force(board, cap, result, trace, budget):
    """Enumerate colour strings in FIFO order, including non-growing moves."""
    from collections import deque
    palette = [c for c in ORDER if any(c in row for row in board)]
    queue = deque()

    def generate(state, path):
        if result.nodes >= budget:
            raise RuntimeError("Node budget reached. Reduce the board or move cap.")
        result.nodes += 1
        solved = all(row == state[0][0] * len(row) for row in state)
        if solved:
            result.path = path
            result.solutions = 1
        elif len(path) < cap:
            queue.append((state, path))
            result.peak = max(result.peak, len(queue))
        if trace and result.logging(trace):
            result.events.append(dict(action="record" if solved else "generate",
                                      count=len(region(state)[0]), nodes=result.nodes,
                                      expanded=result.expanded, cuts=0, path=path, board=state, best=result.path))
        return solved

    if generate(board, ""):
        return
    while queue:
        state, path = queue.popleft()
        cells, _ = region(state)
        result.expanded += 1
        for c in palette:
            if c != state[0][0] and generate(paint(state, cells, c), path + c):
                return



def backtracking(board, cap, result, trace, budget, *, prune=False, memo=False):
    """DFS on growing moves. Optionally stop at the shortest known length."""
    depths = {}

    def visit(state, path):
        result.nodes += 1
        if result.nodes > budget:
            raise RuntimeError("Node budget reached. Reduce the board or move cap.")
        cells, options = region(state)
        result.peak = max(result.peak, len(path) + 1)

        def log(action):
            if trace and result.logging(trace):
                result.events.append(dict(action=action, path=path, board=state,
                    count=len(cells), options=options, best=result.path,
                    nodes=result.nodes, expanded=result.expanded, cuts=result.cuts))

        if memo:
            if depths.get(state, cap + 1) <= len(path):
                result.cuts += 1
                log("revisit")
                return
            depths[state] = len(path)

        if not options:
            result.solutions += 1
            if result.path is None or len(path) < len(result.path):
                result.path = path
                log("record")
            else:
                log("goal")
            return
        if prune and result.path is not None and len(path) >= len(result.path):
            # This board is unfinished, so any completion needs another move.
            result.cuts += 1
            log("prune")
            return
        if len(path) == cap:
            log("limit")
            return
        result.expanded += 1
        log("visit")
        for colour in options:
            child = paint(state, cells, colour)
            visit(child, path + colour)
            log("undo")  # immutable state and path restore the parent on return

    visit(board, "")


def branch_and_bound(board, cap, result, trace, budget, bound=lower_bound):
    """Least-cost search. OPEN entries are ordered by (g+h, -g, creation ID)."""
    from heapq import heappush, heappop
    live = []

    def upper():
        return cap + 1 if result.path is None else len(result.path)

    def insert(state, path):
        result.nodes += 1
        if result.nodes > budget:
            raise RuntimeError("Node budget reached. Reduce the board or move cap.")
        cells, options = region(state)
        g = len(path)
        h = bound(state, cells)
        heappush(live, (g+h, -g, result.nodes, path, state, cells, options))
        result.peak = max(result.peak, len(live))

    def log(action, node, children):
        if trace and result.logging(trace, len(live)):
            f, _, _, path, state, cells, options = node
            result.events.append(dict(action=action, path=path, board=state,
                count=len(cells), options=options, h=f-len(path), best=result.path,
                nodes=result.nodes, cuts=result.cuts, expanded=result.expanded,
                children=children, queue=[(x[3], x[0]) for x in sorted(live)]))

    insert(board, "")
    if trace and result.logging(trace):
        log("start", live[0], [])
    while live:
        # Pop one at a time so the review can show each dead node.
        node = heappop(live)
        f, _, _, path, state, cells, options = node
        if f >= upper():
            result.cuts += 1
            log("infeasible" if f > cap else "prune", node, [])
        elif not options:
            result.path = path
            result.solutions += 1
            log("record", node, [])
        else:
            result.expanded += 1
            children = []
            for colour in options:
                insert(paint(state, cells, colour), path + colour)
                children.append(path + colour)
            log("expand", node, children)


def solve(board, method="bnb", limit=None, *, trace=False, budget=500000):
    """Find one shortest path, optionally within a move cap. No partial answers."""
    if type(budget) is not int or budget < 1:
        raise ValueError("The node budget must be a positive integer.")
    if method not in ("bt", "fast", "bnb", "brute", "memo", "strong") or (limit is not None and (type(limit) is not int or limit < 0)):
        raise ValueError("Use brute, bt, fast, memo, bnb or strong and a non-negative move limit.")
    result = Result()
    n = len(board) * len(board[0])
    cap = n - len(region(board)[0])
    if limit is not None:
        cap = min(cap, limit)
    if method == "brute":
        brute_force(board, cap, result, trace, budget)
    elif method in ("bnb", "strong"):
        bound = strong_bound if method == "strong" else lower_bound
        branch_and_bound(board, cap, result, trace, budget, bound)
    else:
        backtracking(board, cap, result, trace, budget, prune=method in ("fast", "memo"), memo=method == "memo")
    return result


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("grid", nargs="?", default=DEMO, help="rows separated by /")
    cli.add_argument("--limit", type=int, help="optional puzzle move cap")
    cli.add_argument("--method", choices=["bt", "fast", "bnb", "brute", "memo", "strong", "both", "all"], default="both")
    cli.add_argument("--budget", type=int, default=500000, help="max calls per method")
    cli.add_argument("--trace", action="store_true")
    cli.add_argument("--interactive", "-i", action="store_true", help="enter rows at the keyboard")
    args = cli.parse_args()
    try:
        if args.interactive:
            print("Use B Blue, G Green, Y Yellow, R Red, P Purple, O Orange.")
            rows = int(input("Number of rows: "))
            cols = int(input("Number of columns: "))
            if rows < 1 or cols < 1:
                raise ValueError("Rows and columns must be positive.")
            lines = []
            for i in range(rows):
                row = "".join(input(f"Row {i+1}: ").upper().split())
                validate_row(row, i+1, cols)
                lines.append(row)
            args.grid = "/".join(lines)
            cap = input("Move limit (Enter for no limit): ").strip()
            if cap:
                args.limit = int(cap)
        grid = parse(args.grid)
        print("Input board")
        print(*grid, sep="\n")
        titles = {"brute": "Brute force", "bt": "Backtracking", "fast": "Backtracking with depth pruning",
                  "bnb": "Branch and bound", "memo": "Memoised backtracking",
                  "strong": "Branch and bound with distance"}
        methods = {"both": ["bt", "bnb"], "all": list(titles)}
        for key in methods.get(args.method, [args.method]):
            title = titles[key]
            ans = solve(grid, key, args.limit, trace=args.trace, budget=args.budget)
            cut_label = "depth and repeat cuts" if key == "memo" else "bound cuts"
            print(f"\n{title} | {ans.nodes} generated | {ans.expanded} expanded | {ans.cuts} {cut_label}")
            if args.trace:
                for event in ans.events:
                    print(event["action"].ljust(8), event["path"] or "start",
                          " best", event["best"], " OPEN", event.get("queue","-"))
            if ans.path is None:
                print("No solution within the move limit.")
            else:
                print("Minimum moves", len(ans.path), " | ", " -> ".join(NAMES[c] for c in ans.path))
                final = replay(grid, ans.path)
                assert not region(final)[1]
                print("Final board", *final, sep="\n")
    except EOFError:
        cli.error('Input ended before the board and move limit were complete.')
    except (ValueError, RuntimeError) as err:
        cli.error(str(err))
