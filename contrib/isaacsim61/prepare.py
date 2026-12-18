"""Build an environment-local Isaac Lab tree from the pinned submodule."""

from pathlib import Path
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
SOURCE = HERE.parents[1] / "third_party/IsaacLab"
PATCH = HERE / "isaaclab61.patch"


def prepare(prefix: Path) -> Path:
    target = prefix / "opt/isaaclab61"
    target.parent.mkdir(parents=True, exist_ok=True)
    revision = subprocess.check_output(["git", "-C", str(SOURCE), "rev-parse", "HEAD"], text=True).strip()
    if target.exists():
        ready = subprocess.run(["git", "apply", "--no-index", "--reverse", "--check", str(PATCH)], cwd=target)
        if ready.returncode or (target / ".source-revision").read_text().strip() != revision:
            raise RuntimeError(f"Existing Isaac Lab tree differs from the requested version at {target}")
        return target

    with tempfile.TemporaryDirectory(dir=target.parent) as tmp:
        archive = Path(tmp) / "source.tar"
        tree = Path(tmp) / "IsaacLab"
        tree.mkdir()
        subprocess.run(["git", "-C", str(SOURCE), "archive", "-o", str(archive), revision], check=True)
        subprocess.run(["tar", "-xf", str(archive), "-C", str(tree)], check=True)
        subprocess.run(["git", "apply", "--no-index", str(PATCH)], cwd=tree, check=True)
        (tree / ".source-revision").write_text(revision + "\n")
        tree.rename(target)
    return target


if __name__ == "__main__":
    print(prepare(Path(sys.prefix)))
