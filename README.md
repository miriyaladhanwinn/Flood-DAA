# Flood | Review 1

**23CSE211 · Design and Analysis of Algorithms · CSE-G · Team 10**

How many moves does it take to turn the whole board one colour? This project solves the puzzle using backtracking and least-cost branch and bound. Compare both methods with exhaustive FIFO, depth pruning, memoisation and a distance bound.

**[Nine-page review report](FloodReview.pdf)** · [All 13 instructions](REVIEW.md) · [Raw timings and paths](measurements.csv)

## Start the Python desktop demo

Extract the entire ZIP. Open a terminal in the folder containing [app.py](app.py). On Windows with Python 3.10 or later, run the first command once to create a local environment and test it. Use the second command for each presentation.

```powershell
py setup_lab.py
.\.venv\Scripts\python.exe app.py
```

On Linux or macOS run `python3 setup_lab.py` followed by `.venv/bin/python app.py`. For later commands, use the same environment’s Python. In an IDE, select that interpreter to avoid missing PyQt5 imports. The app uses PyQt5 and the included measurements.csv. Once dependencies are installed, the demo runs offline. If package installation is unavailable, use `py flood.py --method all` with standard Python and present the included PDF and MP4.

| View | What to try |
| --- | --- |
| Explore | Select an algorithm, step through the tree or use the event shortcuts. Select a visited miniature board to return to its step. Pending nodes point to the step that created them. |
| Play | Race the solver on identical boards. Choose a bordering colour, request a hint, undo or redo, and send your current position to Explore. |
| Compare | Inspect the six runs, replay one shortest route, and export the measurements as CSV. |
| Graphs | Six pairs of plots show time, generated nodes and peak Python memory. Hover for exact readings. Click a legend to toggle a series, or focus a plot and press 1 or 2. |
| Viva | Answer 16 questions before revealing the explanations. Practise the examples aloud, then demonstrate them in Explore. |

The **Board** field accepts rows separated by a slash. Use B for blue, G for green, Y for yellow, R for red, P for purple and O for orange. Leave the move limit empty for unrestricted play. All six runs use the same starting board and limit.

To generate a new board, choose 1–8 rows and columns and 1–6 colours, then select **Generate**. Each chosen colour occurs at least once, so the colour count cannot exceed the cell count. Hand-entered boards use the Board field directly.

**Keyboard controls**  Use Alt+1 through Alt+5 to change tabs. Press Ctrl+Enter to run. In Explore, use Alt+Left or Alt+Right to step, Ctrl+Space to pause or play, Ctrl+P to switch between the grid and highlighted pseudocode, and Ctrl+S to save the recorded tree as PNG. The export includes every recorded depth, even outside the window. A shortened trace produces a partial export.

## Demonstration order

Use **Small tree** first. Select **Backtracking → Full tree**, then **Branch & bound → Full tree**. These are the two trees on pages 2 and 3 of the report. Switch to **Brute force** to see the extra colour strings explored in increasing length order. Return to the 4 × 4 board for the steps below.

1. Choose **Review board** and **Backtracking**. Jump to **First solution** at step 6. The path BYBRY uses five moves. **First undo** restores the parent. **Best found** at step 63 reaches RBRY in four. Use **Full tree** to inspect every explored branch.
2. Switch to **Pruned BT**. The colour order stays the same. Each unfinished path that has already used the best known length can stop.
3. Select **Branch & bound**. At step 3, OPEN contains R with bound 4 and BY and BR with bound 5. At step 7, RBRY sets the best length to four. **First cut** shows why RBY cannot improve it.
4. In **Compare**, replay Red → Blue → Red → Yellow. The flooded region grows from 1 to 5, 7, 12 and finally 16 cells. In **Play**, try starting with Blue.
5. Choose **Tight limit** to prove that three moves are insufficient. Then try a new grid from the audience.
6. Open **Graphs** for the measured comparisons. Explain why counting generated nodes differs from counting expansions. The live **Compare** view times one solve per method without tracing on the current board.

| Search on YRRR/BRYY/YBRR/RRRY | Generated | Expanded | Cuts | Peak frames or queue entries | Minimum |
| --- | ---: | ---: | ---: | ---: | ---: |
| Brute force | 27 | 13 | 0 | 13 | 4 |
| Backtracking | 46 | 32 | 0 | 7 | 4 |
| Backtracking with depth pruning | 37 | 23 | 8 | 6 | 4 |
| Least-cost branch and bound | 10 | 5 | 4 | 5 | 4 |
| Memoised backtracking | 37 | 23 | 11 | 6 | 4 |
| Distance bound | 10 | 5 | 4 | 5 | 4 |

Memoised cuts include repeated states. Try **Distance bound** on **Tight limit** to see the root alone prove infeasibility. These are counts for one board. Timing depends on the machine, Python version and workload. The [review guide](REVIEW.md) gives the state mapping, proofs, pseudocode, complexity, test cases and individual evidence checklist.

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

The default command runs plain backtracking and branch and bound. The method names are `brute` (exhaustive FIFO), `bt`, `fast` (depth-pruned backtracking), `bnb`, `memo` (depth and repeat pruning), `strong` (distance and colour bound), `both` and `all`. See [sample input](sample_input.txt) and [expected output](sample_output.txt).

## Verification and limits

- [Python tests](test_flood.py) check all 729 three-colour 2 × 3 grids against a separate connectivity routine and every shorter colour sequence. They also check 100 seeded 3 × 3 boards, larger grids through 8 × 8, limits, pruning, restoration and OPEN order.
- Run `python check_app.py` to exercise the actual PyQt5 controls offscreen on all seven presets, six search modes and five tabs. Use `python -m unittest -v` for the standard-library tests.
- Desktop boards are limited to 8 × 8. A run stops at 20,000 generated nodes. A shortened trace contains at most 500 events and stops recording when OPEN exceeds 150 entries. The solver continues within its budget. **Incomplete** means a result could not be certified. Use a smaller board or supply a move cap.
- The terminal defaults to 500,000 generated nodes per run. Adjust with `--budget`. Use small boards for a live presentation. Python recursion depth and available memory also limit large searches.

## Reproduce the graphs

For a fresh run, install ReportLab 4 with `python -m pip install "reportlab>=4,<5"`. The included PDF and MP4 can be opened without Python. Install PyQt5 for the desktop checks. Run the following commands from the project folder. The first replaces the saved measurements. Skip it to rebuild from the original samples.

```sh
python benchmark.py
python make_report.py
python check_app.py
```

[benchmark.py](benchmark.py) generates 35 seeded boards, runs six exact searches on each, verifies every result and records five batches per method. Each of 210 rows contains the minimum, median, maximum and sample standard deviation of per-solve batch averages. A separate call measures peak Python allocations in KiB. [make_report.py](make_report.py) turns those readings into the PDF. The desktop graphs read the same CSV on startup. Timings vary between machines.

## Files and reproduction

| File | Purpose |
| --- | --- |
| [flood.py](flood.py) | Python search, puzzle rules, replay and CLI |
| [app.py](app.py) · [visuals.py](visuals.py) | PyQt5 controls, interactive search trees, gameplay and graphs |
| [viva.py](viva.py) · [check_app.py](check_app.py) | Rehearsal questions and interface checks |
| [FloodReview.pdf](FloodReview.pdf) · [FloodReview.mp4](FloodReview.mp4) | Nine-page report with plots, plus the captioned Manim walkthrough of the two core searches on the 4 × 4 board |
| [Comparison.mp4](Comparison.mp4) · [comparison.py](comparison.py) | 20-second comparison of brute force, pruning, expansion counts and a three-move cap |
| [setup_lab.py](setup_lab.py) | Install dependencies and run the tests in a local Python environment |

## Optional animation setup

Both videos play directly. To edit the scenes with Manim, use these Windows commands. The first command also verifies the imports in [review.py](review.py). If Manim needs native Cairo and Pango development packages on your system, the desktop still works independently.

```powershell
py setup_lab.py --animation
.\.venv\Scripts\python.exe -m manim -qm --fps 20 review.py FloodReview
.\.venv\Scripts\python.exe -m manim -qm --fps 24 review.py Comparison
```

The original walkthrough uses [labels.py](labels.py) for lettering. The second scene shares the panels in [comparison.py](comparison.py). The supplied comparison was rendered with Pillow and FFmpeg. To repeat that render without Manim, install Pillow 10.1 or newer, make FFmpeg available on PATH, then run `python comparison.py`.

## Authorship

The implementation, documentation and animation were prepared with AI assistance. Each team member should identify and explain their own changes using the [repository history](https://github.com/miriyaladhanwinn/Flood-DAA/commits/main/).
