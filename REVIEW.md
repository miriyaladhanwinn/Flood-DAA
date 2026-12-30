# Flood • Review 1 evidence guide

The five criteria carry two marks each. This guide maps each criterion to something you can demonstrate.

## 1. Mapping

| Puzzle concept | Representation |
| --- | --- |
| Input | Nonempty rectangular grid and optional integer limit L ≥ 0 |
| State | Board after a sequence of choices. The top-left cell determines the current colour. |
| Flooded region | Cells reachable from (0, 0) along same-colour edges, moving up, down, left or right |
| Root | Original board, empty path and zero moves |
| Edge | Recolour the flooded region to one of its distinct bordering colours. The next component includes every newly connected cell. |
| Cost | Each edge costs one. The depth g is the number of moves taken. |
| Goal | The region fills the board. All cells now share one colour. |
| Output | One shortest path, its move count and the final grid, or an infeasibility result for a completed limited search |

The Python function `region` uses a stack to find one connected component. It does not search possible move sequences. That second task belongs to the recursive calls in `backtracking` or the live nodes in `branch_and_bound`. Each board is an immutable tuple of strings. Two paths that reach the same grid are counted separately.

### Worked first move

```text
YRRR      RRRR
BRYY      BRYY
YBRR      YBRR
RRRY      RRRY
```

Red changes the top-left Y. It connects the three other cells on the top row and the R below column two. The region now has five cells. The lower red cells are still separate.

## 2. Correctness and complexity

### Search rules in pseudocode

```text
visit(board, path)
    if uniform, save path if shorter and return
    if depth pruning enabled and depth >= best length, return
    if at the move cap, return
    for each bordering colour in B G Y R P O order
        visit(a newly painted board, path extended by that colour)
        resume with the original board and path
```

```text
push the root into OPEN with key (g + h, -g, insertion number)
set U to the move cap plus one
while OPEN is nonempty
    remove the smallest key
    if g + h >= U, discard this node
    otherwise, if solved, save its path and set U to g
    otherwise, push each growing child
```

**Why growing moves suffice.** Recolouring to an absent boundary colour leaves region membership and every outside cell unchanged. The next growing colour was already available. Removing the wasted recolour gives the same region and board after that next move. Thus an optimum exists using only growing moves. Each such move adds at least one cell, so the tree is finite.

**Why backtracking is exact.** At a node, every growing first choice is considered. The recursive call applies the same rule to the smaller set of outside cells. A solved state takes zero more moves. By induction on the number of outside cells, exploring all allowed children and keeping the shortest solved path gives a minimum. A cap stops only unfinished paths with no moves left. The optional depth cut skips unfinished paths already as long as a known solution, which cannot improve it.

**Why the lower bound works.** Let h count distinct colours among outside cells, including separate islands of the current colour. Outside cells retain their colours until absorbed. A single move can absorb only one such colour, although it may absorb multiple disconnected groups. Every completion therefore needs at least h further moves.

**Why OPEN pruning is safe.** A prefix with g moves has total completion cost at least g + h. Initially the cap is the smaller of the requested limit and the number of outside cells, or just the latter if no limit is supplied. With U = cap + 1, every feasible path has cost below U. Once a solution exists, U is its length. Pruning at equality is safe because one optimum suffices. Any strictly better path would have a prefix below U until expanded. Empty OPEN rules that out. With no goal and a completed search, no solution fits the cap.

### Cost model

Let N be the cell count, C the number of colours, D the deepest generated path, b the maximum branching factor, T the number of generated nodes for one run and M the maximum OPEN size. The palette is fixed at six colours.

- Each step adds a cell or more, so D ≤ N − initial region size and b ≤ C − 1.
- The number of nodes is bounded by 1 + b + … + bᴰ. This is O(bᴰ) for b ≥ 2, D + 1 for b = 1, and one for b = 0.
- Finding a region, copying a board or counting outside colours takes O(N) time. A path has length at most N. A heap insertion or removal takes O(log(M + 1)) time with numeric keys and a unique insertion ID.

| Method | Time | Working space |
| --- | --- | --- |
| Either depth-first version | O(NT) | O(N(D + 1)) |
| Least-cost branch and bound | O(T(N + log(M + 1))) | O(NM) |

Both methods can take exponential time. DFS keeps a chain of boards. OPEN may retain many pending boards. The table excludes logging, sorting queue snapshots, rendering and output. The viewer orders snapshots for readability. A snapshot of m entries takes O(m log(m + 1)) time to sort and O(m) references to retain. A smaller expansion count alone does not prove lower runtime.

## 3. Demo and checks

| Input | Limit | Expected result | Why show it |
| --- | --- | --- | --- |
| YRRR/BRYY/YBRR/RRRY | None | RBRY, 4 moves | First DFS solution BYBRY is longer |
| Same review board | 3 | Infeasible | A completed proof under a cap |
| Same review board | 4 | RBRY | A solution exactly on the boundary is accepted |
| RB/BR | 2 | BR | Diagonal red must be counted in h |
| GGG/GGG | 0 | Empty path | Goal test precedes the depth cut |
| BGY/RPO | None | 5 moves | Five distinct outside colours and a rectangular grid |
| RR/B | None | Input error | Ragged rows are rejected |

On the review board, the first live nodes after expanding B are R(4), BY(5), BR(5). R wins because its bound is smallest. After RBRY solves the board, RBY has g = 3 and h = 2. Since 5 ≥ 4, its descendants cannot improve the answer. BY, BR and RY are also cut.

Run `python flood.py --method bt --budget 2` to demonstrate a resource stop. Contrast that with `python flood.py --limit 3`, which completes and proves infeasibility. A solution replay proves validity. The independent short-sequence tests check minimality on all 729 small boards.

## 4. Viva rehearsal

Use the Viva view for interactive questions. Be ready to demonstrate these code decisions without reading the answer.

| Prompt | What to point to |
| --- | --- |
| Where is undo? | The child receives new rows in `paint`. Returning reveals the unchanged parent in `visit`. |
| Does pruned DFS become least-cost search? | It still takes the next recursive colour. Only the heap method selects globally among live nodes. |
| What is an E-node? | The live node selected for expansion. Its generated children enter OPEN. Expanded or discarded nodes no longer compete for selection. |
| Why count colours instead of groups? | One move may absorb several groups of the same colour. Counting groups can overestimate. |
| How are ties broken? | Greater depth first for equal bounds, then earlier insertion. This gives a repeatable trace. |
| How would you return every optimum? | Retain equal-length goals and avoid eliminating equal-bound alternatives. The current program needs one route. |

## 5. Individual GitHub contribution

[Project](https://github.com/miriyaladhanwinn/Flood-DAA) · [History](https://github.com/miriyaladhanwinn/Flood-DAA/commits/main/)

For each real contribution, open its dated commit or pull request. Show the problem, explain a changed line and run a test that demonstrates the effect. Each student should identify their own work and distinguish it from AI-assisted or shared work. The rubric asks for regular, meaningful, verifiable contributions across the review period. A single upload cannot establish that history.
