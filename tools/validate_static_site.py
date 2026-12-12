from __future__ import annotations

import json
import shutil
import subprocess
import sys
from html.parser import HTMLParser
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PROJECT_FIELDS = {
    "id",
    "code",
    "name",
    "circuit",
    "district",
    "state",
    "category",
    "budget",
    "released",
    "utilized",
    "planned",
    "progress",
    "slip",
    "ucSubmitted",
    "ucDays",
    "contractor",
    "clearances",
}
FORM_IDS = {
    "projectCode",
    "projectName",
    "projectState",
    "projectDistrict",
    "projectCircuit",
    "projectCategory",
    "projectBudget",
    "projectReleased",
    "projectUtilized",
    "projectPlanned",
    "projectProgress",
    "projectSlip",
    "projectContractor",
    "projectUcDays",
    "projectUcSubmitted",
    "projectPhotoRef",
    "projectClearances",
    "projectMilestones",
    "addClearanceBtn",
    "addMilestoneBtn",
    "projectFormError",
}


class PageParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.ids: set[str] = set()
        self.scripts: list[str] = []
        self._inside_inline_script = False
        self._script_parts: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attributes = dict(attrs)
        element_id = attributes.get("id")
        if element_id:
            self.ids.add(element_id)
        if tag == "script":
            self._inside_inline_script = "src" not in attributes
            self._script_parts = []

    def handle_data(self, data: str) -> None:
        if self._inside_inline_script:
            self._script_parts.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag == "script" and self._inside_inline_script:
            self.scripts.append("".join(self._script_parts))
            self._inside_inline_script = False


def load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def check_asset(path_value: str, source: str) -> None:
    asset = (ROOT / path_value).resolve()
    try:
        asset.relative_to(ROOT)
    except ValueError as exc:
        raise ValueError(f"{source} points outside the project: {path_value}") from exc
    if not asset.is_file():
        raise ValueError(f"{source} references a missing file: {path_value}")


def main() -> int:
    config = load_json(ROOT / "app.json")
    official = load_json(ROOT / "official-projects.json")
    photo_records = load_json(ROOT / "project-images.json")
    vercel = load_json(ROOT / "vercel.json")

    projects = config.get("projects")
    if not isinstance(projects, list) or not projects:
        raise ValueError("app.json must contain a non-empty projects array.")
    project_ids = [project.get("id") for project in projects]
    project_codes = [project.get("code", "").casefold() for project in projects]
    if len(set(project_ids)) != len(project_ids):
        raise ValueError("Demo project ids must be unique.")
    if len(set(project_codes)) != len(project_codes):
        raise ValueError("Demo project codes must be unique.")
    for project in projects:
        missing = PROJECT_FIELDS - project.keys()
        if missing:
            raise ValueError(f"{project.get('id', 'project')} is missing fields: {sorted(missing)}")
        if not isinstance(project["clearances"], list):
            raise ValueError(f"{project['id']} clearances must be a list.")
        if not isinstance(project.get("milestones", []), list):
            raise ValueError(f"{project['id']} milestones must be a list.")
        if not (0 <= project["utilized"] <= project["released"] <= project["budget"]):
            raise ValueError(f"{project['id']} funding must satisfy utilised ≤ released ≤ budget.")
        if not (0 <= project["planned"] <= 100 and 0 <= project["progress"] <= 100):
            raise ValueError(f"{project['id']} progress values must be between 0 and 100.")
        for clearance in project["clearances"]:
            if not all(key in clearance for key in ("type", "status", "days")) or clearance["days"] < 0:
                raise ValueError(f"{project['id']} has an incomplete clearance record.")
        for milestone in project.get("milestones", []):
            if not all(key in milestone for key in ("name", "dueDate", "status")):
                raise ValueError(f"{project['id']} has an incomplete milestone record.")

    photo_ids = [photo.get("projectId") for photo in photo_records]
    if len(set(photo_ids)) != len(photo_ids):
        raise ValueError("Project photo mappings must not contain duplicate project ids.")
    if set(photo_ids) != set(project_ids):
        raise ValueError("Project photo mappings must match the demo project ids exactly.")
    for photo in photo_records:
        for field in ("locationTitle", "image", "alt", "author", "license", "licenseUrl", "commonsUrl", "articleUrl"):
            if not photo.get(field):
                raise ValueError(f"Photo mapping {photo.get('projectId')} is missing {field}.")
        check_asset(photo["image"], f"Photo mapping {photo['projectId']}")

    for project in official.get("projects", []):
        if project.get("image"):
            check_asset(project["image"], f"Official project {project.get('id')}")

    page = PageParser()
    page.feed((ROOT / "index.html").read_text(encoding="utf-8-sig"))
    missing_controls = FORM_IDS - page.ids
    if missing_controls:
        raise ValueError(f"Project form is missing controls: {sorted(missing_controls)}")
    if not vercel.get("headers") or vercel.get("outputDirectory") != ".":
        raise ValueError("Vercel must serve the project root and define response headers.")

    node = shutil.which("node")
    if not node:
        raise ValueError("Node.js is required to syntax-check the inline browser code.")
    for script in page.scripts:
        if script.strip():
            result = subprocess.run(
                [node, "--check", "-"],
                input=script,
                text=True,
                capture_output=True,
                encoding="utf-8",
                cwd=ROOT,
                check=False,
            )
            if result.returncode:
                raise ValueError(f"Inline JavaScript syntax check failed:\n{result.stderr}")

    print(
        f"Static site validation passed: {len(projects)} demo projects, "
        f"{len(photo_records)} attributed project photos, project form, Vercel config, and inline JavaScript."
    )
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, ValueError, json.JSONDecodeError) as error:
        print(f"Static site validation failed: {error}", file=sys.stderr)
        raise SystemExit(1)
