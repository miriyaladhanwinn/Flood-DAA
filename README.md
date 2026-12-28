# Flood | Backtracking and least-cost branch and bound

23CSE211 • CSE-G • Team 10  

## Present with no setup

Extract the ZIP first. Open **FloodInputOutput.html** in a browser. It works offline. The browser computes both searches on your own board and displays the verified final grid, path and move count. Play **FloodReview.mp4** for a silent, captioned Manim walkthrough. **FloodReview.pdf** is the four-page explanation and viva guide.

### Give the input and show the output

Enter one row per line, or separate rows with a slash. The browser infers the dimensions. Leave **Move limit** blank, then press **Run both**. The Output panel shows the chosen algorithm’s final answer immediately. The board below shows the current step of the search, so it starts at the input. Press **Play** or **Next** to follow it. Use the two method buttons to compare results.

| Board input | Limit | Expected output |
| --- | --- | --- |
| YRRR/BRYY/YBRR/RRRY | blank | 4 moves, Red → Blue → Red → Yellow, all cells Yellow |
| YRRR/BRYY/YBRR/RRRY | 3 | No solution within the limit |
| RB/BR | 2 | 2 moves, Blue → Red, all cells Red |
| GGG/GGG | 0 | Already solved, 0 moves |

In the terminal, type `python flood.py -i`. Enter 4 for rows, 4 for columns, then YRRR, BRYY, YBRR and RRRY on separate lines. Press Enter to leave the limit blank. The program prints both answers and both final grids. The file `sample_input.txt` supplies those same lines for a repeatable test.

### Walk through the 4 × 4 sample

1. Select **Backtracking**. Step 6 reaches the first solution in five moves. Steps 7–10 return to an earlier board and try another colour. Step 63 finds a four-move solution. Finish checks every other growing path.
2. Select **Branch and bound**. At step 3, the path B has children BY and BR with bound 5. The next live node is R because its bound is only 4.
3. Pause at step 7. The goal RBRY has cost 4. At step 8, RBY has already used 3 moves, with two colours still outside. No completion can use fewer than 5 moves. All four remaining candidates are safely pruned.
4. Open the comparison and correctness sections. The result is specific to the supplied grid. Both methods have exponential worst-case time.

The tree follows the current node. On a narrow display, scroll within a large tree to inspect earlier branches. The comparison always reports the full run. The counters above show progress so far.

## Run both solvers

Use Python 3.10 or newer in this directory. The solver, tests and HTML generator use only the standard library. On Windows you can replace `python` with `py`.

```sh
python flood.py -i
python flood.py
python flood.py YRRR/BRYY/YBRR/RRRY --method bnb --trace
python flood.py YRRR/BRYY/YBRR/RRRY --limit 3
python flood.py RBG/GGY/BBY --method bt
python -m unittest -v
python make_demo.py RBG/GGY/BBY --out MyBoard.html
```

Enter equal-length rows separated by a slash. Use B for blue, G for green, Y for yellow, R for red, P for purple and O for orange. The fixed order B, G, Y, R, P, O makes the trace reproducible. The solver can handle a rectangular board and an optional maximum move count. It searches for one shortest solution. An already uniform board takes zero moves.

Use small boards for live demonstrations. The two methods enumerate paths and can exhaust time or memory on large inputs. The CLI stops after 500,000 generated nodes per method by default. Use `--budget` to change the cap. The browser accepts up to 8 × 8 cells and runs each method with a 60,000-node budget. For larger searches, the interactive trace stops at 700 events or when OPEN exceeds 150 entries. The solver continues to compute the answer within its node budget. A shortened trace is labelled separately from an incomplete search. A budget error means the search is incomplete. A completed “No solution within the move limit” proves infeasibility at that limit. The example video and report are designed specifically for the supplied 4 × 4 board.

## Re-render the video

The MP4 is ready to play. To edit the animation, use Manim Community in an environment with Cairo and Pango. The tested Manim version was 0.19.2. Python 3.12 is a suitable choice. Follow the [Manim installation guide](https://docs.manim.community/en/stable/installation.html) for system dependencies. From this folder run

```sh
python -m pip install -r requirements.txt
python -m manim -qm --fps 20 review.py FloodReview
```

The output is under `media/videos/review/`. The scene uses `labels.py` for vector lettering with Cairo, so it needs no LaTeX. DejaVu Sans is preferred. A substitute font may change spacing. The narration and diagram positions are tailored to this example. Type a different board directly into the HTML page to recalculate the trace.

## How the implementation works

- `flood.py` contains board handling and the two search functions. A stack finds the top-left component. It is a helper for applying a move. Each recursive branch or heap item owns its board, so returning restores the parent automatically.
- `backtracking` visits all growing paths, saving the shortest goal without using it to prune. A move cap, if supplied, stops deeper recursion.
- `branch_and_bound` uses a min-heap for OPEN. Each key starts with the lower bound, then negative depth, then a unique insertion number. The sorted OPEN lists are produced only for display. The selected live node becomes the E-node when expanded. Fully expanded and pruned nodes are dead. Once a goal is removed, remaining entries are checked one by one to illustrate pruning.
- `test_flood.py` checks the example, queue order, restoration, move caps, connected regions, input errors and all 729 three-colour assignments on a 2 × 3 board. Its independent test checks every shorter colour string using a separate implementation of connectivity.
- `make_demo.py` bundles the browser implementation in `solver.js` with `lab.html.in`. Run `python make_demo.py` to regenerate the supplied HTML. All board labels, event counts and queue snapshots are local. The JavaScript and Python solvers were cross-checked on all 729 three-colour 2 × 3 boards with no limit and with limits of 0, 2 and 4.

## Reference analysis

[Simon Tatham’s Flood instructions](https://www.chiark.greenend.org.uk/~sgtatham/puzzles/doc/flood.html) define the four-neighbour fill and the move limit. The [online puzzle](https://www.chiark.greenend.org.uk/~sgtatham/puzzles/js/flood.html) provides the reference behaviour. The review uses an original board, a separate educational viewer and an exact search objective. The online puzzle’s suggested move limit is not assumed optimal.

| Reference inspected | Relevant idea | Use in this project |
| --- | --- | --- |
| [Tents-DAA solver utilities](https://github.com/prudhvimanvith/Tents-DAA/blob/f18e33e6bed215e72c35587f1efabf543d193d0e/solver_utils.py) | A recursive choice is discarded if the remaining cells cannot meet the target. | A safe lower bound rules out colour paths that cannot improve the best length. |
| [Dominosa solver](https://github.com/ojasJO/Dominosa/blob/b8ddee09f51a69eabef85a6743086841acb993d6/solver.py) | The solver applies tentative choices, checks feasibility, undoes changes and counts visited candidates. | Immutable child boards make undo explicit in the trace. Generated and expanded states are counted separately. |

The code here was written for Flood. Only backtracking and least-cost branch and bound are included as solvers.

## Reproducibility and authorship

This initial educational implementation, its documentation and animation were prepared with AI assistance. Review and explain the algorithms independently. Record subsequent changes under the account of the person who actually made them.
