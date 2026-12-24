"""Automated catalogue & image integrity validator.

Detects:
- Repeated image URLs or local image paths (normalized)
- Duplicate image file contents via SHA-256 fingerprints
- Missing or non-existent image references
- Invalid image paths (e.g. Vite `/@fs/` or machine-specific Windows drive letters)
- Unmapped image keys not declared in `frontend/src/imageAssets.ts`
- Incorrect file extensions or corrupt non-image bytes
- Generic placeholder or unverified external image URLs
- Suspected incorrect dish-to-cuisine image mappings
- Duplicate normalized descriptions and duplicate dish names
- Indian vs International cuisine balance
"""

from __future__ import annotations

import hashlib
import json
import re
import sqlite3
from collections import defaultdict
from pathlib import Path
from typing import Iterable

BACKEND_DIR = Path(__file__).resolve().parents[2]
FRONTEND_DIR = BACKEND_DIR.parent / "frontend"
ASSETS_IMG_DIR = FRONTEND_DIR / "src" / "assets" / "images"
PUBLIC_IMG_DIR = FRONTEND_DIR / "public"
PUBLIC_STUDIO_DIR = PUBLIC_IMG_DIR / "images" / "studio"
IMAGE_ASSETS_TS = FRONTEND_DIR / "src" / "imageAssets.ts"

PLACEHOLDER_PATTERNS = (
    "placeholder",
    "via.placeholder",
    "picsum.photos",
    "images.unsplash.com",
    "hero_indian_spread",
    "hero_artisan_table",
)

ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}
WINDOWS_DRIVE_RE = re.compile(r"^[a-zA-Z]:[\\/]")

# Image keys known to depict a specific cuisine or dish family
MISMATCH_RULES: list[tuple[str, set[str]]] = [
    ("margherita_pizza", {"indian", "north indian", "south indian", "east indian", "west indian", "korean", "japanese", "chinese", "mexican"}),
    ("mezze_platter", {"indian", "north indian", "south indian", "east indian", "west indian", "mexican", "italian", "japanese", "korean", "chinese"}),
    ("salmon_bowl", {"indian", "north indian", "south indian", "east indian", "west indian", "italian", "mexican"}),
    ("punjabi_thali", {"korean", "japanese", "chinese", "italian", "mexican", "south indian", "east indian", "west indian"}),
    ("masala_dosa", {"korean", "japanese", "chinese", "italian", "mexican", "north indian", "east indian", "west indian"}),
    ("pav_bhaji", {"korean", "japanese", "chinese", "italian", "mexican", "south indian", "east indian"}),
    ("bengali_fish_curry", {"korean", "japanese", "chinese", "italian", "mexican", "north indian"}),
    ("korean_fried_chicken", {"indian", "north indian", "south indian", "east indian", "west indian", "italian", "mexican"}),
    ("hyderabadi_biryani", {"korean", "japanese", "chinese", "italian", "mexican", "west indian"}),
]


def _normalize_ref(ref: str) -> str:
    return re.sub(r"\?.*$", "", (ref or "").strip()).lower()


def _normalize_text(value: str) -> str:
    return re.sub(r"\s+", " ", (value or "").strip().lower())


def _load_registered_image_keys() -> dict[str, str]:
    """Parse IMAGE_BY_KEY mappings from frontend/src/imageAssets.ts when present."""
    if not IMAGE_ASSETS_TS.exists():
        return {}
    text = IMAGE_ASSETS_TS.read_text(encoding="utf-8")
    pattern = re.compile(r"^\s*([a-z0-9_]+)\s*:\s*studioImageUrl\(['\"]([^'\"]+)['\"]\)", re.MULTILINE)
    return {m.group(1): m.group(2) for m in pattern.finditer(text)}


def _has_valid_image_magic(path: Path) -> bool:
    try:
        head = path.read_bytes()[:12]
    except OSError:
        return False
    if head[:3] == b"\xff\xd8\xff":
        return True  # JPEG
    if head[:8] == b"\x89PNG\r\n\x1a\n":
        return True  # PNG
    if head[:4] == b"RIFF" and head[8:12] == b"WEBP":
        return True  # WebP
    return False


def _resolve_local_file(image_ref: str, registered_keys: dict[str, str]) -> Path | None:
    ref = (image_ref or "").strip()
    if not ref:
        return None
    if ref.startswith("/images/"):
        candidate = PUBLIC_IMG_DIR / ref.lstrip("/")
        return candidate if candidate.exists() else None
    if ref.startswith("http://") or ref.startswith("https://"):
        return None
    # Key lookup: prefer portable public/images/studio/<filename>
    if ref in registered_keys:
        studio_candidate = PUBLIC_STUDIO_DIR / registered_keys[ref]
        if studio_candidate.exists():
            return studio_candidate
    if PUBLIC_STUDIO_DIR.exists():
        matches = sorted(PUBLIC_STUDIO_DIR.glob(f"{ref}_*.jpg")) + sorted(PUBLIC_STUDIO_DIR.glob(f"{ref}.jpg"))
        if matches:
            return matches[0]
    if ASSETS_IMG_DIR.exists():
        matches = sorted(ASSETS_IMG_DIR.glob(f"{ref}_*.jpg")) + sorted(ASSETS_IMG_DIR.glob(f"{ref}.jpg"))
        if matches:
            return matches[0]
    return None


def _file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def validate_catalog(items: Iterable[dict], restaurants: Iterable[dict] | None = None) -> dict:
    """Validate an iterable of menu item dicts (and optional restaurant dicts)."""
    records = list(items)
    registered_keys = _load_registered_image_keys()

    ref_to_items: dict[str, list[dict]] = defaultdict(list)
    hash_to_items: dict[str, list[dict]] = defaultdict(list)
    desc_to_items: dict[str, list[dict]] = defaultdict(list)
    name_to_items: dict[str, list[dict]] = defaultdict(list)

    missing_images: list[dict] = []
    invalid_paths: list[dict] = []
    unmapped_keys: list[dict] = []
    bad_extensions: list[dict] = []
    corrupt_images: list[dict] = []
    placeholder_images: list[dict] = []
    suspected_mismatches: list[dict] = []
    restaurant_issues: list[dict] = []
    indian_count = 0
    intl_count = 0
    photo_count = 0
    illustration_count = 0

    for item in records:
        item_id = item.get("id")
        name = str(item.get("name", "")).strip()
        cuisine = str(item.get("cuisine", "")).strip()
        region = str(item.get("region", "")).strip()
        origin = str(item.get("cuisineOrigin") or item.get("cuisine_origin") or "INDIAN").strip().upper()
        raw_img = str(item.get("imageUrl") or item.get("image_url") or "").strip()
        desc = str(item.get("description") or "").strip()

        if origin == "INTERNATIONAL":
            intl_count += 1
        else:
            indian_count += 1

        if raw_img.lower().endswith(".svg"):
            illustration_count += 1
        elif raw_img:
            photo_count += 1

        norm_name = _normalize_text(name)
        if norm_name:
            name_to_items[norm_name].append({"id": item_id, "name": name, "region": region})

        norm_desc = _normalize_text(desc)
        if norm_desc:
            desc_to_items[norm_desc].append({"id": item_id, "name": name, "description": desc})

        norm_img = _normalize_ref(raw_img)
        if not norm_img:
            missing_images.append({"id": item_id, "name": name, "reason": "Empty image reference"})
            continue

        if "/@fs/" in raw_img or WINDOWS_DRIVE_RE.match(raw_img):
            invalid_paths.append({"id": item_id, "name": name, "imageUrl": raw_img, "reason": "Machine-specific path or Vite /@fs/ URL"})
            continue

        for pat in PLACEHOLDER_PATTERNS:
            if pat in norm_img:
                placeholder_images.append({"id": item_id, "name": name, "imageUrl": raw_img, "pattern": pat})

        if norm_img.startswith("http://") or norm_img.startswith("https://"):
            ref_to_items[norm_img].append({"id": item_id, "name": name, "imageUrl": raw_img})
        else:
            is_key_ref = not raw_img.startswith("/")
            if is_key_ref and registered_keys and raw_img not in registered_keys:
                unmapped_keys.append({"id": item_id, "name": name, "imageUrl": raw_img, "reason": "Key not mapped in imageAssets.ts"})

            local_file = _resolve_local_file(raw_img, registered_keys)
            if not local_file:
                missing_images.append({"id": item_id, "name": name, "imageUrl": raw_img, "reason": "Referenced local asset file not found"})
            else:
                if local_file.suffix.lower() not in ALLOWED_EXTENSIONS:
                    bad_extensions.append({"id": item_id, "name": name, "imageUrl": raw_img, "file": local_file.name})
                elif not _has_valid_image_magic(local_file):
                    corrupt_images.append({"id": item_id, "name": name, "imageUrl": raw_img, "file": local_file.name})
                ref_to_items[norm_img].append({"id": item_id, "name": name, "imageUrl": raw_img})
                digest = _file_sha256(local_file)
                hash_to_items[digest].append({"id": item_id, "name": name, "imageUrl": raw_img, "file": local_file.name})

        region_lower = region.lower()
        cuisine_lower = cuisine.lower()
        for key_token, forbidden_regions in MISMATCH_RULES:
            if key_token in norm_img and (region_lower in forbidden_regions or cuisine_lower in forbidden_regions):
                suspected_mismatches.append({
                    "id": item_id,
                    "name": name,
                    "region": region,
                    "imageUrl": raw_img,
                    "reason": f"Image asset '{key_token}' does not match region '{region}'",
                })
        if "sushi" in norm_name and "salmon_bowl" in norm_img:
            suspected_mismatches.append({
                "id": item_id,
                "name": name,
                "region": region,
                "imageUrl": raw_img,
                "reason": "Salmon rice bowl photograph used for Sushi Platter",
            })

    if restaurants is not None:
        for rest in restaurants:
            rid = rest.get("id")
            rname = str(rest.get("name", "")).strip()
            rimg = str(rest.get("imageUrl") or rest.get("image_url") or "").strip()
            if not rimg:
                restaurant_issues.append({"id": rid, "name": rname, "reason": "Missing restaurant image"})
                continue
            if "/@fs/" in rimg or WINDOWS_DRIVE_RE.match(rimg):
                restaurant_issues.append({"id": rid, "name": rname, "imageUrl": rimg, "reason": "Invalid machine-specific path"})
                continue
            if not rimg.startswith("http"):
                resolved = _resolve_local_file(rimg, registered_keys)
                if not resolved or not _has_valid_image_magic(resolved):
                    restaurant_issues.append({"id": rid, "name": rname, "imageUrl": rimg, "reason": "Restaurant image missing or corrupt"})

    duplicate_image_refs = [
        {"imageUrl": ref, "count": len(entries), "items": entries}
        for ref, entries in ref_to_items.items()
        if len(entries) > 1
    ]
    duplicate_image_hashes = [
        {"sha256": digest, "count": len(entries), "items": entries}
        for digest, entries in hash_to_items.items()
        if len(entries) > 1
    ]
    repeated_descriptions = [
        {"description": entries[0]["description"], "count": len(entries), "items": entries}
        for entries in desc_to_items.values()
        if len(entries) > 1
    ]
    duplicate_names = [
        {"name": name, "count": len(entries), "items": entries}
        for name, entries in name_to_items.items()
        if len(entries) > 1
    ]

    total = len(records)
    return {
        "totalDishes": total,
        "indianDishes": indian_count,
        "internationalDishes": intl_count,
        "indianPercentage": round((indian_count / total) * 100, 1) if total else 0,
        "internationalPercentage": round((intl_count / total) * 100, 1) if total else 0,
        "registeredStudioKeys": len(registered_keys),
        "uniqueImageReferences": len(ref_to_items),
        "uniqueImageHashes": len(hash_to_items),
        "photoBackedDishes": photo_count,
        "illustratedDishes": illustration_count,
        "uniqueDescriptions": len(desc_to_items),
        "duplicateImageReferences": duplicate_image_refs,
        "duplicateImageHashes": duplicate_image_hashes,
        "missingImages": missing_images,
        "invalidPaths": invalid_paths,
        "unmappedKeys": unmapped_keys,
        "badExtensions": bad_extensions,
        "corruptImages": corrupt_images,
        "placeholderImages": placeholder_images,
        "suspectedMismatches": suspected_mismatches,
        "restaurantIssues": restaurant_issues,
        "repeatedDescriptions": repeated_descriptions,
        "duplicateNames": duplicate_names,
        "isClean": (
            len(duplicate_image_refs) == 0
            and len(duplicate_image_hashes) == 0
            and len(missing_images) == 0
            and len(invalid_paths) == 0
            and len(unmapped_keys) == 0
            and len(bad_extensions) == 0
            and len(corrupt_images) == 0
            and len(placeholder_images) == 0
            and len(suspected_mismatches) == 0
            and len(restaurant_issues) == 0
            and len(repeated_descriptions) == 0
            and len(duplicate_names) == 0
        ),
    }


def _validate_sqlite_db(db_path: Path) -> dict:
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    try:
        item_rows = conn.execute("SELECT * FROM menu_items ORDER BY id ASC").fetchall()
        rest_rows = conn.execute("SELECT * FROM restaurants ORDER BY id ASC").fetchall()
        return validate_catalog([dict(r) for r in item_rows], [dict(r) for r in rest_rows])
    finally:
        conn.close()


if __name__ == "__main__":
    candidate_db = BACKEND_DIR / "instance" / "preview_nextgen_food.db"
    if not candidate_db.exists():
        candidate_db = BACKEND_DIR / "instance" / "nextgen_food.db"
    if not candidate_db.exists():
        raise SystemExit(f"No SQLite database found at {candidate_db}")
    report = _validate_sqlite_db(candidate_db)
    print(json.dumps(report, indent=2))
