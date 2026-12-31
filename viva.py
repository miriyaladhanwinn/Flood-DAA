"""Individual viva practice. Each answer connects a definition to an example."""
QUESTIONS = [
    ("What exactly are we minimising?", "The number of unit-cost recolourings of the top-left component needed for a uniform grid. If a limit is supplied, stay within it."),
    ("How is a board stored?", "Each row is a string in an immutable tuple. The slash separates input rows. A path is a string of colour letters."),
    ("How does region differ from backtracking?", "region uses a stack to find connected cells on one board. Backtracking recursively searches through different boards."),
    ("Which moves can DFS skip?", "A colour absent from the boundary cannot grow the region. Skip it and apply the next growing colour directly."),
    ("Why does RB/BR take two moves?", "Diagonal reds are disconnected. Blue first joins both blue cells. Red must still absorb the bottom-right island."),
    ("Where does undo happen?", "paint returns new rows. After the child returns, the parent still holds its original board and path."),
    ("Why continue after the first DFS goal?", "The review board yields BYBRY first, then RBRY. DFS does not guarantee shortest-first order."),
    ("Why does brute force stop at its first goal?", "The FIFO queue generates paths in increasing length. It includes non-growing changes and tests every shorter sequence first."),
    ("Why does h give a lower bound?", "Every outside colour must be absorbed. Each move can absorb several groups but only one colour."),
    ("What is the priority key?", "Use the smallest g + h, then greater depth, then earlier insertion. At step 3 on the review board, R beats BY and BR."),
    ("What is an E-node?", "It is the selected node being expanded. Its children enter OPEN and the parent no longer competes for selection."),
    ("Why can we cut a tie?", "We need one optimum. For every optimal path we would have to keep equal bounds and collect all tied goals."),
    ("What distinguishes a dead end from a bound cut?", "With limit 3, B and R need at least 4. Without a cap, RBY can still finish but cannot improve the incumbent of 4."),
    ("When is DFS cheaper?", "With few useful choices, heap work may exceed its savings. On BR/RG only Red helps. Both DFS and the heap generate three nodes."),
    ("What is one point on a timing graph?", "The median of seven board times for one size. Each board time is the median of five batches per solve with recording off."),
    ("How do you check correctness independently?", "Replay confirms a path works. On all 729 small grids, a separate connectivity routine tests every shorter colour sequence."),
]
