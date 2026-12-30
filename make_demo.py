"""Bundle the browser solver, viewer and initial input in one offline HTML file."""
from pathlib import Path
from argparse import ArgumentParser
from flood import DEMO, parse

if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("grid", nargs="?", default=DEMO)
    parser.add_argument("--out", default="FloodInputOutput.html")
    args = parser.parse_args()
    try:
        board = parse(args.grid)
        if max(len(board), len(board[0])) > 8:
            raise ValueError("The browser demo accepts at most 8 rows and 8 columns.")
    except ValueError as err:
        parser.error(str(err))
    source = Path(__file__).parent
    html = (source/"lab.html.in").read_text(encoding="utf-8")
    js = (source/"solver.js").read_text(encoding="utf-8")
    html = html.replace("/*SOLVER*/", js).replace("INITIAL_GRID","\n".join(board))
    for marker, filename in [("/*STYLE*/", "lab.css"), ("/*VIEW*/", "viewer.js")]:
        html = html.replace(marker, (source / filename).read_text(encoding="utf-8"))
    Path(args.out).write_text(html,encoding="utf-8")
    print("Open",args.out,"in a browser.")
