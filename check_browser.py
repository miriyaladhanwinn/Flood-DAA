"""Cross-check the bundled JavaScript solver with Python. Requires Node.js."""
from itertools import product
from pathlib import Path
import json
import subprocess

from flood import parse, solve, DEMO


def main():
    root = Path(__file__).resolve().parent
    source = (root / "solver.js").read_text(encoding="utf-8")
    html = (root / "FloodInputOutput.html").read_text(encoding="utf-8")
    for name in ("solver.js", "viewer.js", "lab.css"):
        if (root / name).read_text(encoding="utf-8") not in html:
            raise AssertionError(f"Rebuild HTML after changing {name}")
    cases = []
    for letters in product("RBG", repeat=6):
        grid = "".join(letters)
        cases.append(grid[:3] + "/" + grid[3:])
    cases.extend([DEMO, "BGY/RPO", "BRGY/RRYG/BGBG/YGGB", "B", "RB/BR"])
    jobs = [(grid, key, limit) for grid in cases
            for limit in (None, 0, 2, 4) for key in ("bt", "fast", "bnb")]
    runner = """
const jobs = JSON.parse(require('fs').readFileSync(0, 'utf8'));
for (const [grid,key,limit] of jobs) {
  const r=search(readGrid(grid),key,limit);
  if (!r.complete || r.truncated) throw Error('Expected a complete short run');
  console.log(JSON.stringify([r.path,r.nodes,r.expanded,r.cuts,r.solutions,r.peak,
    r.events.map(e=>[e.action,e.path,e.best,e.count,e.queue||[]])]));
}
for(const key of ['bt','fast','bnb']){
  const r=search(readGrid('YRRR/BRYY/YBRR/RRRY'),key,null,2);
  if(r.complete||!r.truncated)throw Error('Budget handling failed');
}
"""
    lines = subprocess.check_output(["node", "-e", source + runner],
                                    input=json.dumps(jobs), text=True).splitlines()
    for job, line in zip(jobs, lines, strict=True):
        grid, key, limit = job
        r = solve(parse(grid), key, limit, trace=True)
        events = [[e["action"], e["path"], e["best"], e["count"],
                   [list(item) for item in e.get("queue", [])]] for e in r.events]
        expected = [r.path, r.nodes, r.expanded, r.cuts, r.solutions, r.peak, events]
        if json.loads(line) != expected:
            raise AssertionError(job)
    print(f"Verified {len(jobs):,} runs including event order and OPEN snapshots.")


if __name__ == "__main__":
    main()
