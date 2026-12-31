"""Install into a project-local environment and verify the selected features."""
import argparse
from pathlib import Path
import subprocess
import sys
import venv

ROOT = Path(__file__).resolve().parent
ENV = ROOT / ".venv"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--animation", action="store_true", help="also install and verify Manim")
    parser.add_argument("--check", action="store_true", help="check the current Python without installing")
    args = parser.parse_args()
    if sys.version_info < (3, 10):
        raise SystemExit("Use Python 3.10 or newer.")
    python = Path(sys.executable) if args.check else ENV / (
        "Scripts/python.exe" if sys.platform == "win32" else "bin/python")

    def run(*command):
        subprocess.run([str(python), *command], cwd=ROOT, check=True)

    if not args.check:
        if not python.exists():
            venv.create(ENV, with_pip=True)
        run("-m", "pip", "install", "-r", "requirements.txt")
    print(f"Testing {python}", flush=True)
    run("-m", "unittest", "-q")
    run("check_app.py")
    run("-c", "import reportlab")
    print(f'Launch the desktop with "{python}" app.py', flush=True)
    if args.animation:
        try:
            if not args.check:
                run("-m", "pip", "install", "-r", "requirements-animation.txt")
            run("-m", "manim", "--version")
            run("-c", "from review import FloodReview, Comparison")
        except subprocess.CalledProcessError:
            raise SystemExit("Optional rendering check failed. See the package error above. "
                             "The desktop checks passed. Open the supplied MP4 files directly.")


if __name__ == "__main__":
    try:
        main()
    except (OSError, subprocess.CalledProcessError) as error:
        raise SystemExit(f"Setup failed. See the error above. {error}")
