# Flood • Review 1 evidence guide

The five criteria carry two marks each. This guide maps each criterion to something you can demonstrate.

## Lab instruction checklist

The numbered items correspond to the two-page Lab Review 1 instructions. Page numbers below refer to [FloodReview.pdf](FloodReview.pdf).

| Item | Evidence | Show during review |
| --- | --- | --- |
| 1. Puzzle | Page 1 | Replay RBRY and explain the change from one to five flooded cells. |
| 2. Representation | Page 1, `parse` in flood.py | Both the terminal and app use the same tuple of row strings. |
| 3. Specification | Page 1 | Enter a grid, choose an optional cap and show the result. |
| 4. Backtracking | Page 2, `backtracking` | Small tree → Backtracking → Full tree. Explain the return from GRBG. |
| 5. Dead ends and cuts | Pages 2 and 4 | Compare Tight limit with the first cut in Pruned BT. Cite sources below. |
| 6. DFS performance | Pages 4, 5 and 8 | Open Graphs and discuss generated nodes and elapsed milliseconds. |
| 7. Exhaustive comparison | Page 6, `brute_force` | Compare both plots and the BR/RG counterexample. |
| 8. Optimisation | Page 1 | Minimise the number of moves over feasible colour sequences. |
| 9. Bound | Pages 3 and 4, `lower_bound` | Explain why RB/BR still needs an outside Red move. |
| 10. Branch and bound | Page 3, `branch_and_bound` | Small tree → Branch & bound → Full tree. Explain U and OPEN. |
| 11. Infeasibility and pruning | Page 3 | B and R fail under limit 3. RBY loses against U = 4 without a limit. |
| 12. Heap performance | Pages 4, 5 and 8 | Explain the heap overhead, tree size and time plot. |
| 13. Comparison with DFS | Page 7 | Compare time and generated nodes. Explain easy boards and weak bounds. |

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

### Dead ends and improvement cuts

- Without a user cap an unfinished rectangular board always has a growing neighbour. There are no intrinsically impossible unfinished states.
- On **Tight limit**, plain DFS reaches eight unfinished depth-three paths. BYB, BYR, BRB, BRY, RBY, RBR, RYB and RYR all need another move. The heap proves failure sooner because B and R already have lower bound 4. Infeasible nodes carry a red exclamation mark.
- Without a limit, **Pruned BT** first stops at BRBYR. It needs another move after five, while BYBRY has already solved the board in five. **Branch & bound** cuts RBY, BY, BR and RY because each has bound 5 once U is 4. These amber cuts may have feasible descendants. A discarded node and an impossible puzzle are different concepts.
- A blue live node is waiting in OPEN. The selected node being expanded is the E-node. Expansion or a cut ends its participation in OPEN. Green marks goals or the best path and purple marks the current event.

The general depth-first choice model is described by [NIST, Backtracking](https://xlinux.nist.gov/dads/HTML/backtrack.html). The incumbent rule and the use of either depth-first search or priority queues for pruning are described by [NIST, Branch and bound](https://xlinux.nist.gov/dads/HTML/branchNbound.html). In this project, Pruned BT uses the simplest depth bound while the heap uses the stronger colour bound.

### Brute-force baseline

```text
generate the initial board and test for a goal
while the FIFO queue contains a board
    take the oldest board
    for each initial palette colour except the current one
        generate the recoloured child even if the region did not grow
        return immediately if uniform
        enqueue if below the cap
```

No visited set removes duplicates. The queue processes shorter prefixes before longer ones. Every shorter sequence is tested before the first goal, so it is optimal. Excluding the current colour only removes unchanged moves. Excluding colours absent from the original board is safe because those moves cannot add any outside cells. The same safe depth cap applies to all methods. In the desktop app, a brute-force trace records generation order. The trace can include non-growing moves although the final shortest solution never needs one.

### Cost model

Let N be the cell count, C the number of colours, D the deepest generated path, b the maximum branching factor, T the number of generated nodes for one run and M the maximum OPEN size. The palette is fixed at six colours.

- Every growing step adds at least one cell. This justifies capping all methods, including FIFO with its wasted moves, at D ≤ N − initial region size. Also b ≤ C − 1.
- The number of nodes is bounded by 1 + b + … + bᴰ. This is O(bᴰ) for b ≥ 2, D + 1 for b = 1, and one for b = 0.
- Finding a region, copying a board or counting outside colours takes O(N) time. A path has length at most N. A heap insertion or removal takes O(log(M + 1)) time with numeric keys and a unique insertion ID.

| Method | Time | Working space |
| --- | --- | --- |
| Exhaustive FIFO | O(NT) | O(N(Q + 1)) for peak queue length Q |
| Plain or depth-pruned DFS | O(NT) | O(N(D + 1)) |
| Memoised DFS with S stored grids | O(NT) expected with hash lookup | O(N(D + 1 + S)) |
| Least-cost branch and bound with either bound | O(T(N + log(M + 1))) | O(NM) |

All six modes can take exponential time. DFS keeps a chain of boards. OPEN may retain many pending boards. The table excludes logging, sorting queue snapshots, rendering and output. The viewer orders snapshots for readability. A snapshot of m entries takes O(m log(m + 1)) time to sort and O(m) references to retain. A smaller expansion count alone does not prove lower runtime.

For fixed C >= 3 a loose cell-count upper bound is T = O((C - 1)^(N - S)), where S is the initial flooded size. Thus the DFS and FIFO time bound is O(N (C - 1)^(N - S)). The same loose time bound applies to the heap because log(M + 1) = O(N) for fixed C. DFS working space is O(N²) in the worst case, while the heap and FIFO may retain exponentially many boards. For two colours each node has at most one child. A one-colour board is already solved.

### Two optional refinements

**Memoised backtracking** keeps the smallest depth seen for each grid. When a grid is reached again at equal or greater depth, any legal suffix was available on the earlier visit with at least as much budget. Each growing move strictly increases the flooded area, so a repeated board cannot be an active ancestor. The incumbent can only decrease. A shallower arrival must be explored again. Try **Memoised BT** and inspect a repeated board using **Pseudocode**.

**Distance bound** assigns cost zero to each side edge joining equal colours and one to every other side edge. On the board at this node, use 0–1 BFS from the top left. Push zero-cost improvements to the front of the deque and unit-cost improvements to the back. The grid has O(N) edges, so this costs O(N) time and scratch space.

Initially all flooded cells have distance zero. A newly absorbed patch touches a previously flooded cell across an edge of cost at most one in the grid used for the bound. All edges within the newly absorbed patch have cost zero. By induction every cell absorbed within t moves has distance at most t. The farthest shortest distance is therefore a lower bound. Use the maximum of this and the outside colour count. Adding them would double count moves. For example, on RB/BR both bounds are two and the optimum is two.

On **Tight limit**, the colour count is three and the distance bound is four. The distance mode rejects the root immediately. The original branch and bound generates two children before rejecting them.

### Experimental protocol

Use the six graphs on pages 5–7, the summary on page 8 and [the 210 measurement rows](measurements.csv). For each side from 2 to 6, the seeded generator selects seven different boards containing all three colours. The six runs share both grid and minimum-move objective. Grid size is N = rows × columns. Count one visit per generated node, including the root, duplicates, goals and cuts. Expansions count only nodes that generate children. Verify the path against the board and compare its length with exhaustive search outside the timer.

The timer measures Python solver calls with tracing off. Each batch contains max(1, min(100, floor(500 / generated))) solves. Rotate method order over five batches, divide each elapsed time by the number of solves and use the median per board. The plots use the median of those seven board readings per size and a separate median of the seven counts. No incomplete runs are included. A failed run stops data generation. The live desktop display measures a single untraced run per method. Use the repeated experiment to compare performance across sizes.

The CSV includes the minimum, maximum and sample standard deviation across the five batch averages in milliseconds. For memory, collect garbage and start tracemalloc before a separate untimed call. Report peak tracked Python allocations in KiB. This excludes pre-existing data and native allocations outside the Python allocator. The live Peak column counts queue entries or active recursive frames. The two measures have different units.

**Measured trade-off.** On the seven 36-cell boards, the median colour-bound result was 17 nodes in 0.374 ms. The distance bound reduced the median to 12 nodes but took 0.695 ms. Computing distances cost more than the saved search work on this sample. Memoisation reduced the depth-pruned median from 89 to 73 nodes and increased median peak allocations from 33.30 to 44.51 KiB. See page 9. Regenerating the timings on another machine can change these values.

**Interpretation.** FIFO can terminate on a shallow goal while DFS continues through all growing choices. On BR/RG the boundary contains only Red, so DFS avoids the wasted Green branch and generates 3 nodes versus 7. The heap benefits from a tight lower bound on branching boards. When only one choice grows the region, computing h and maintaining a heap may cost more than they save. The observations describe the tested layouts, not a universal ranking.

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
