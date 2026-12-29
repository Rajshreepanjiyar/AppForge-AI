
import pathlib
import subprocess
import shutil
from typing import Tuple

from langchain_core.tools import tool


PROJECT_ROOT = pathlib.Path.cwd() / "generated_project"


def safe_path_for_project(path: str) -> pathlib.Path:
    """Ensures that file operations stay inside the project root."""

    root = PROJECT_ROOT.resolve() # We are obtaining the absolute path of our main project directory.
    p = (root / path.lstrip("/")).resolve()

    if root not in p.parents and root != p:
        raise ValueError("Attempt to access outside project root!")
    # It checks whether the resulting path stays inside the project folder.
    return p


def init_project_root(clear: bool = False):
    """
    Creates the generated project directory.

    If clear=True, removes the previous generated files
    before starting a new application.
    """

    PROJECT_ROOT.mkdir(parents=True, exist_ok=True)

    if clear:
        for item in PROJECT_ROOT.iterdir():

            if item.is_dir() and not item.is_symlink():
                shutil.rmtree(item)

            else:
                item.unlink()

    return str(PROJECT_ROOT)


@tool(return_direct=True)
def write_file(path: str, content: str) -> str:
    """Creates or overwrites a file inside the project root."""

    p = safe_path_for_project(path)

    p.parent.mkdir(parents=True, exist_ok=True)

    with open(p, "w", encoding="utf-8") as f:
        f.write(content)

    return f"WROTE:{p}"


@tool
def read_file(path: str) -> str:
    """Reads a file from the project root."""

    p = safe_path_for_project(path)

    if not p.exists():
        return ""

    if not p.is_file():
        return f"ERROR: {path} is not a file"

    with open(p, "r", encoding="utf-8") as f:
        return f.read()


@tool
def get_current_directory() -> str:
    """Returns the generated project directory."""

    return str(PROJECT_ROOT)


@tool
def list_files(directory: str = ".") -> str:
    """Lists all files inside the specified project directory."""

    if not directory:
        directory = "."

    p = safe_path_for_project(directory)

    if not p.is_dir():
        return f"ERROR: {directory} is not a directory"

    files = [
        str(f.relative_to(PROJECT_ROOT))
        for f in p.glob("**/*")
        if f.is_file()
    ]

    return "\n".join(files) if files else "No files found."


@tool
def run_cmd(
    cmd: str,
    cwd: str = None,
    timeout: int = 30
) -> Tuple[int, str, str]:
    """Runs a shell command inside the generated project directory."""

    cwd_dir = safe_path_for_project(cwd) if cwd else PROJECT_ROOT

    if not cwd_dir.is_dir():
        return 1, "", f"Directory does not exist: {cwd_dir}"

    res = subprocess.run(
        cmd,
        shell=True,
        cwd=str(cwd_dir),
        capture_output=True,
        text=True,
        timeout=timeout
    )

    return res.returncode, res.stdout, res.stderr
