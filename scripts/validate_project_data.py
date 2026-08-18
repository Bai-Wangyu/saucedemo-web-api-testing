from __future__ import annotations

import argparse
import json
from pathlib import Path

from scripts.models import ProjectData


def validate_file(path: Path) -> ProjectData:
    return ProjectData.model_validate_json(path.read_text(encoding="utf-8"))


def main() -> None:
    parser = argparse.ArgumentParser(description="校验软件测试项目数据")
    parser.add_argument("path", type=Path)
    args = parser.parse_args()

    data = validate_file(args.path)
    print(
        json.dumps(
            {"validation_passed": True, **data.summary()},
            ensure_ascii=False,
            separators=(",", ":"),
        )
    )


if __name__ == "__main__":
    main()
