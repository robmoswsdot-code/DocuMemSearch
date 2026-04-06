import hashlib
import json
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DOCS_ROOT = ROOT / "docs"
SCHEMA_PATH = ROOT / "tools" / "schema.sql"
INDEX_PATH = DOCS_ROOT / "index.json"


def compute_sha256(path: Path) -> str:
    hasher = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(8192), b""):
            hasher.update(chunk)
    return hasher.hexdigest()


def classify_document_type(filename: str, extension: str) -> str:
    name_lower = filename.lower()
    if extension in {".xlsx", ".xlsm"}:
        if "gantt" in name_lower or "schedule" in name_lower:
            return "schedule"
        if "tracker" in name_lower or "work order" in name_lower or "budget" in name_lower:
            return "tracker"
        return "report"
    if extension in {".docx", ".pdf", ".md", ".txt"}:
        if any(keyword in name_lower for keyword in ["report", "risk", "meeting", "site data", "design", "summary", "rfq"]):
            return "report"
        return "plan"
    return "report"


def build_index() -> dict:
    if not DOCS_ROOT.exists():
        raise FileNotFoundError(f"Research folder not found: {DOCS_ROOT}")

    schema_digest = compute_sha256(SCHEMA_PATH) if SCHEMA_PATH.exists() else None
    document_entries = []

    for path in sorted(DOCS_ROOT.rglob("*")):
        if path.is_file():
            relative_path = path.relative_to(DOCS_ROOT)
            if relative_path.name == INDEX_PATH.name:
                continue

            shape = relative_path.parts[0] if len(relative_path.parts) > 1 else relative_path.name
            layer = "/".join(relative_path.parts[1:-1]) if len(relative_path.parts) > 2 else ""
            chapter = path.stem
            extension = path.suffix.lower()
            scope = f"{shape}/{layer}" if layer else shape
            document_entries.append({
                "shape": shape,
                "layer": layer,
                "scope": scope,
                "chapter": chapter,
                "file_name": relative_path.name,
                "relative_path": str(relative_path).replace("\\", "/"),
                "extension": extension,
                "document_type": classify_document_type(relative_path.name, extension),
                "checksum": compute_sha256(path),
                "last_verified": datetime.utcnow().date().isoformat(),
                "generated_at": datetime.utcnow().isoformat() + "Z"
            })

    shapes = {}
    for entry in document_entries:
        shapes.setdefault(entry["shape"], {}).setdefault(entry["layer"], []).append(entry)

    for child in sorted(DOCS_ROOT.iterdir()):
        if child.is_dir() and child.name not in shapes:
            shapes[child.name] = {"": []}

    shape_list = []
    for shape_name in sorted(shapes):
        layer_list = []
        for layer_name in sorted(shapes[shape_name]):
            layer_list.append({
                "layer": layer_name,
                "chapters": shapes[shape_name][layer_name]
            })
        shape_list.append({"shape": shape_name, "layers": layer_list})

    return {
        "generated_at": datetime.utcnow().isoformat() + "Z",
        "source": "docs/",
        "index_format": "shape/layer/chapter",
        "schema_reference": {
            "path": str(SCHEMA_PATH.relative_to(ROOT)).replace("\\", "/"),
            "sha256": schema_digest,
            "description": "Canonical schema guidance for historical agent prompts related to docs research material."
        },
        "shapes": shape_list,
        "summary": {
            "shape_count": len(shape_list),
            "document_count": len(document_entries),
            "empty_shapes": [shape_name for shape_name, layers in shapes.items() if all(len(chapters) == 0 for chapters in layers.values())]
        }
    }


def write_index(index_data: dict) -> None:
    INDEX_PATH.parent.mkdir(parents=True, exist_ok=True)
    with INDEX_PATH.open("w", encoding="utf-8") as output_file:
        json.dump(index_data, output_file, indent=2)


if __name__ == "__main__":
    index = build_index()
    write_index(index)
    print(f"Wrote index to {INDEX_PATH}")
