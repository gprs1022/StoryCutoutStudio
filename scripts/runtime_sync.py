"""Install bundled knowledge defaults without replacing a user's production library."""
import shutil
import sys
from pathlib import Path


def seed_knowledge(source: Path, destination: Path) -> None:
    """Copy missing defaults only. Existing indexes, references and custom files win."""
    if not source.is_dir():
        return
    for item in source.rglob('*'):
        if '__pycache__' in item.parts or item.is_symlink():
            continue
        target = destination / item.relative_to(source)
        if item.is_dir():
            target.mkdir(parents=True, exist_ok=True)
        elif not target.exists():
            target.parent.mkdir(parents=True, exist_ok=True)
            # Exclusive creation also protects edits made during an install/update.
            try:
                with target.open('xb') as out, item.open('rb') as src:
                    shutil.copyfileobj(src, out)
            except FileExistsError:
                pass


if __name__ == '__main__':
    seed_knowledge(Path(sys.argv[1]), Path(sys.argv[2]))
