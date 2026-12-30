# Flood | Review 1

**23CSE211 · Design and Analysis of Algorithms · CSE-G · Team 10**

How many moves does it take to turn the whole board one colour? This project solves the puzzle using backtracking and least-cost branch and bound. A switch lets you measure how much work a simple depth cut saves in backtracking.

## Start the offline demo

Extract the ZIP and open **[FloodInputOutput.html](FloodInputOutput.html)** in a browser. The HTML file works on its own. It needs no server, packages or internet connection.

| View | What to try |
| --- | --- |
| Explore | Select an algorithm, step through the tree or use the event shortcuts. Select a visited miniature board to return to its step. Pending nodes point to the step that created them. |
| Play | Race the solver on identical boards. Choose a bordering colour, request a hint, undo or redo, and send your current position to Explore. |
| Compare | Inspect the three runs, replay one shortest route, and export the measurements as CSV. |
| Viva | Answer 12 questions before revealing the explanations. The starting choices, depth limit and lower bound reflect the current input. |

**Edit board** accepts one row per line or rows separated by a slash. Use B for blue, G for green, Y for yellow, R for red, P for purple and O for orange. Leave the move limit empty for unrestricted play. All three runs use the same starting board and limit.

## Two-minute demonstration

1. Choose **Review board** and **Backtracking**. Jump to **First solution** at step 6. The path BYBRY uses five moves. **First undo** restores the parent. **Best found** at step 63 reaches RBRY in four. Use **Full tree** to inspect every explored branch.
2. Switch to **Pruned BT**. The colour order stays the same. Each unfinished path that has already used the best known length can stop.
3. Select **Branch & bound**. At step 3, OPEN contains R with bound 4 and BY and BR with bound 5. At step 7, RBRY sets the best length to four. **First cut** shows why RBY cannot improve it.
4. In **Compare**, replay Red → Blue → Red → Yellow. The flooded region grows from 1 to 5, 7, 12 and finally 16 cells. In **Play**, try starting with Blue.
5. Choose **Tight limit** to prove that three moves are insufficient. Then try a new grid from the audience.

| Search on YRRR/BRYY/YBRR/RRRY | Generated | Expanded | Bound cuts | Peak frames or OPEN entries | Minimum |
| --- | ---: | ---: | ---: | ---: | ---: |
| Backtracking | 46 | 32 | 0 | 7 | 4 |
| Backtracking with depth pruning | 37 | 23 | 8 | 6 | 4 |
| Least-cost branch and bound | 10 | 5 | 4 | 5 | 4 |

These are counts for one board. Timing depends on the machine, browser and trace recording. The [review guide](REVIEW.md) gives the state mapping, proofs, pseudocode, complexity, test cases and individual evidence checklist.

## Python terminal

Python 3.10 or later is sufficient for the solver and unit tests. On Windows, use `py` in place of `python` if needed.

```sh
python flood.py -i
python flood.py YRRR/BRYY/YBRR/RRRY --method all
python flood.py YRRR/BRYY/YBRR/RRRY --method bnb --trace
python flood.py YRRR/BRYY/YBRR/RRRY --limit 3
python flood.py RB/BR --method fast
python -m unittest -v
```

The default command runs plain backtracking and branch and bound. The method names are `bt`, `fast` (depth-pruned backtracking), `bnb`, `both` and `all`. See [sample input](sample_input.txt) and [expected output](sample_output.txt).

## Verification and limits

- [Python tests](test_flood.py) check all 729 three-colour 2 × 3 grids against a separate connectivity routine and every shorter colour sequence. They also check limits, pruning, restoration and OPEN order.
- Run `python check_browser.py` with Node.js 18+ installed to compare Python and JavaScript on 8,808 runs, including event order and queue snapshots.
- Browser boards are limited to 8 × 8, with 60,000 generated nodes per run. The trace stops after 700 events or if OPEN exceeds 150 entries. Search continues within the node budget. **Trace end** indicates a partial visualization. **Search incomplete** means the solver cannot certify the answer within its budget.
- The terminal defaults to 500,000 generated nodes per run. Adjust with `--budget`. Use small boards for a live presentation. Python recursion depth and available memory also limit large searches.

## Files and reproduction

| File | Purpose |
| --- | --- |
| [flood.py](flood.py) | Python search, puzzle rules, replay and CLI |
| [solver.js](solver.js) · [viewer.js](viewer.js) | Browser search and interactive controls |
| [lab.html.in](lab.html.in) · [lab.css](lab.css) | Interface and layout |
| [make_demo.py](make_demo.py) | Run `python make_demo.py` after editing the web sources to rebuild the single-file demo |
| [FloodReview.pdf](FloodReview.pdf) · [FloodReview.mp4](FloodReview.mp4) | Four-page explanation and captioned Manim walkthrough of the two original searches on the review board |

To render the optional video again, install Manim Community with Cairo and Pango using the version in [requirements.txt](requirements.txt). Run `python -m manim -qm --fps 20 review.py FloodReview`. The animation uses [labels.py](labels.py) for lettering. The narration and layout are specific to the review board.

## Authorship

The implementation, documentation and animation were prepared with AI assistance. Each team member should identify and explain their own changes using the [repository history](https://github.com/miriyaladhanwinn/Flood-DAA/commits/main/).
