"""Secure Adobe Animate FLA/XFL reference analyzer and structure profiler."""
import argparse
import hashlib
import json
import tempfile
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

BODY_PART_KEYWORDS = {
    "head": ("head", "sir", "face_base", "skull"),
    "hair": ("hair", "bal", "braid", "choti", "juda"),
    "face": ("eye", "brow", "eyelid", "pupil", "nose", "mouth", "lip", "jaw", "ear", "beard", "moustache", "tilak", "bindi"),
    "torso": ("torso", "chest", "body", "waist", "pelvis", "hip", "shoulder", "neck"),
    "arm": ("arm", "bicep", "forearm", "elbow", "sleeve"),
    "hand": ("hand", "palm", "finger", "fist", "wrist"),
    "leg": ("leg", "thigh", "calf", "shin", "knee"),
    "foot": ("foot", "feet", "shoe", "sandal", "chappal", "ankle"),
    "clothing": ("dhoti", "sari", "saree", "kurta", "shirt", "pant", "skirt", "dupatta", "turban", "pagdi", "crown", "mukut", "jewel"),
    "prop": ("prop", "stick", "staff", "weapon", "bow", "arrow", "trishul", "lamp", "diya", "pot", "book", "phone"),
}


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        while chunk := fh.read(65536):
            h.update(chunk)
    return h.hexdigest()


def _local_tag(tag: str) -> str:
    return tag.split("}", 1)[-1] if "}" in tag else tag


def _classify_part(name: str) -> str:
    low = name.lower()
    for category, words in BODY_PART_KEYWORDS.items():
        if any(w in low for w in words):
            return category
    return "other"


def _parse_matrix(elem: ET.Element | None) -> dict[str, float]:
    if elem is None:
        return {"a": 1.0, "b": 0.0, "c": 0.0, "d": 1.0, "tx": 0.0, "ty": 0.0}
    return {
        "a": float(elem.attrib.get("a", 1.0)),
        "b": float(elem.attrib.get("b", 0.0)),
        "c": float(elem.attrib.get("c", 0.0)),
        "d": float(elem.attrib.get("d", 1.0)),
        "tx": float(elem.attrib.get("tx", 0.0)),
        "ty": float(elem.attrib.get("ty", 0.0)),
    }


def _parse_point(elem: ET.Element | None) -> dict[str, float] | None:
    if elem is None:
        return None
    return {"x": float(elem.attrib.get("x", 0.0)), "y": float(elem.attrib.get("y", 0.0))}


def _extract_layers(timeline_el: ET.Element | None) -> list[dict]:
    if timeline_el is None:
        return []
    layers_out: list[dict] = []
    for layer_idx, layer_el in enumerate(timeline_el.iter()):
        if _local_tag(layer_el.tag) != "DOMLayer":
            continue
        frames_out: list[dict] = []
        for frame_el in layer_el.iter():
            if _local_tag(frame_el.tag) != "DOMFrame":
                continue
            instances: list[dict] = []
            shape_count = 0
            bitmap_count = 0
            for child in frame_el.iter():
                ctag = _local_tag(child.tag)
                if ctag == "DOMSymbolInstance":
                    mat_el = next((m for m in child.iter() if _local_tag(m.tag) == "Matrix"), None)
                    tp_el = next((p for p in child.iter() if _local_tag(p.tag) == "Point"), None)
                    instances.append({
                        "libraryItemName": child.attrib.get("libraryItemName", ""),
                        "symbolType": child.attrib.get("symbolType", "graphic"),
                        "loop": child.attrib.get("loop"),
                        "matrix": _parse_matrix(mat_el),
                        "transformationPoint": _parse_point(tp_el),
                    })
                elif ctag == "DOMShape":
                    shape_count += 1
                elif ctag == "DOMBitmapInstance":
                    bitmap_count += 1
            frames_out.append({
                "index": int(frame_el.attrib.get("index", 0)),
                "duration": int(frame_el.attrib.get("duration", 1)),
                "name": frame_el.attrib.get("name"),
                "keyMode": frame_el.attrib.get("keyMode"),
                "symbolInstances": instances,
                "shapeCount": shape_count,
                "bitmapCount": bitmap_count,
            })
        layers_out.append({
            "layerIndex": layer_idx,
            "name": layer_el.attrib.get("name", f"Layer_{layer_idx + 1}"),
            "layerType": layer_el.attrib.get("layerType", "normal"),
            "parentLayerIndex": int(layer_el.attrib["parentLayerIndex"]) if "parentLayerIndex" in layer_el.attrib else None,
            "visible": layer_el.attrib.get("visible", "true").lower() != "false",
            "frameCount": len(frames_out),
            "frames": frames_out,
        })
    return layers_out


def _parse_symbol_xml(xml_path: Path, rel_name: str) -> dict:
    tree = ET.parse(xml_path)
    root = tree.getroot()
    symbol_name = root.attrib.get("name", rel_name.removesuffix(".xml"))
    symbol_type = root.attrib.get("symbolType", "graphic")
    timeline_el = next((el for el in root.iter() if _local_tag(el.tag) == "DOMTimeline"), None)
    layers = _extract_layers(timeline_el)

    nested_refs: set[str] = set()
    registration_points: list[dict] = []
    total_shapes = 0
    total_bitmaps = 0
    for layer in layers:
        for frame in layer["frames"]:
            total_shapes += frame["shapeCount"]
            total_bitmaps += frame["bitmapCount"]
            for inst in frame["symbolInstances"]:
                if inst["libraryItemName"]:
                    nested_refs.add(inst["libraryItemName"])
                if inst["transformationPoint"] is not None:
                    registration_points.append({
                        "layer": layer["name"],
                        "target": inst["libraryItemName"],
                        "point": inst["transformationPoint"],
                    })

    return {
        "name": symbol_name,
        "xmlPath": rel_name,
        "symbolType": symbol_type,
        "partCategory": _classify_part(symbol_name),
        "layerCount": len(layers),
        "layers": layers,
        "nestedSymbols": sorted(nested_refs),
        "registrationPoints": registration_points,
        "vectorShapeCount": total_shapes,
        "bitmapCount": total_bitmaps,
    }


def analyze_xfl_dir(xfl_dir: Path, source_path: Path | None = None) -> dict:
    """Inspect an extracted XFL directory containing DOMDocument.xml without modifying it."""
    dom_path = xfl_dir / "DOMDocument.xml"
    if not dom_path.is_file():
        raise ValueError(f"Invalid FLA/XFL structure: DOMDocument.xml not found in {xfl_dir}")

    try:
        dom_root = ET.parse(dom_path).getroot()
    except ET.ParseError as exc:
        raise ValueError(f"Malformed DOMDocument.xml in {xfl_dir}: {exc}") from exc

    doc_meta = {
        "width": int(float(dom_root.attrib.get("width", 1920))),
        "height": int(float(dom_root.attrib.get("height", 1080))),
        "frameRate": float(dom_root.attrib.get("frameRate", 24)),
        "backgroundColor": dom_root.attrib.get("backgroundColor", "#FFFFFF"),
    }

    main_timelines = []
    for tl in dom_root.iter():
        if _local_tag(tl.tag) == "DOMTimeline":
            main_timelines.append({
                "name": tl.attrib.get("name", "Scene 1"),
                "layers": _extract_layers(tl),
            })

    library_dir = xfl_dir / "LIBRARY"
    symbols: list[dict] = []
    bitmaps: list[str] = []
    if library_dir.is_dir():
        for item in sorted(library_dir.rglob("*")):
            if not item.is_file():
                continue
            rel = item.relative_to(library_dir).as_posix()
            if item.suffix.lower() == ".xml":
                symbols.append(_parse_symbol_xml(item, rel))
            elif item.suffix.lower() in {".png", ".jpg", ".jpeg", ".gif", ".bmp"}:
                bitmaps.append(rel)

    bin_dir = xfl_dir / "bin"
    if bin_dir.is_dir():
        for item in sorted(bin_dir.rglob("*.dat")):
            bitmaps.append(f"bin/{item.relative_to(bin_dir).as_posix()}")

    category_map: dict[str, list[str]] = {}
    for sym in symbols:
        category_map.setdefault(sym["partCategory"], []).append(sym["name"])

    missing = []
    if not symbols:
        missing.append("library_symbols")
    if not any(s["registrationPoints"] for s in symbols):
        missing.append("symbol_registration_points")
    if not main_timelines:
        missing.append("main_timelines")

    source_info = {
        "path": str(source_path or xfl_dir),
        "format": "fla_zip" if source_path and source_path.is_file() else "xfl_dir",
        "sha256": _sha256_file(source_path) if source_path and source_path.is_file() else None,
    }

    return {
        "schemaVersion": "1.0",
        "observedOnly": True,
        "source": source_info,
        "document": doc_meta,
        "mainTimelines": main_timelines,
        "symbolCount": len(symbols),
        "symbols": symbols,
        "bodyPartOrganization": category_map,
        "bitmapAssets": bitmaps,
        "missingObservedData": missing,
    }


def import_fla_reference(source: Path, ref_root: Path, extract_assets: bool = True) -> Path:
    """Analyze a .fla archive or XFL folder read-only and write reference_profile.json."""
    source = source.resolve()
    ref_root = ref_root.resolve()
    extracted_dir = ref_root / "extracted"
    symbols_dir = ref_root / "symbols"
    ref_root.mkdir(parents=True, exist_ok=True)

    if source.is_dir():
        profile = analyze_xfl_dir(source, source_path=source)
    elif source.is_file():
        if not zipfile.is_zipfile(source):
            raise ValueError(
                f"'{source.name}' is not a valid ZIP-packaged XFL/FLA archive. "
                "Legacy binary-only .fla files require exporting to XFL via Adobe Animate (scripts/jsfl/extract_fla.jsfl)."
            )
        with tempfile.TemporaryDirectory() as td:
            target = extracted_dir if extract_assets else Path(td)
            target.mkdir(parents=True, exist_ok=True)
            with zipfile.ZipFile(source, "r") as zf:
                for member in zf.infolist():
                    dest = (target / member.filename).resolve()
                    if not dest.is_relative_to(target.resolve()):
                        raise ValueError(f"Blocked unsafe zip path entry: {member.filename}")
                zf.extractall(target)
            profile = analyze_xfl_dir(target, source_path=source)
            if extract_assets and (target / "LIBRARY").is_dir():
                symbols_dir.mkdir(parents=True, exist_ok=True)
                for xml_file in (target / "LIBRARY").rglob("*.xml"):
                    out_xml = symbols_dir / xml_file.relative_to(target / "LIBRARY")
                    out_xml.parent.mkdir(parents=True, exist_ok=True)
                    out_xml.write_bytes(xml_file.read_bytes())
    else:
        raise FileNotFoundError(f"FLA/XFL source not found: {source}")

    profile_path = ref_root / "reference_profile.json"
    with tempfile.NamedTemporaryFile(mode="w", dir=ref_root, delete=False, encoding="utf-8") as fh:
        json.dump(profile, fh, ensure_ascii=False, indent=2)
        tmp_name = fh.name
    Path(tmp_name).replace(profile_path)
    return profile_path


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Analyze Adobe Animate FLA/XFL character reference")
    parser.add_argument("source", type=Path, help="Path to .fla file or extracted XFL directory")
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=Path(__file__).resolve().parents[1] / "knowledge" / "character_references" / "arjun",
    )
    parser.add_argument("--no-extract", action="store_true")
    args = parser.parse_args()
    out_profile = import_fla_reference(args.source, args.out_dir, extract_assets=not args.no_extract)
    print(f"Wrote reference profile: {out_profile}")
