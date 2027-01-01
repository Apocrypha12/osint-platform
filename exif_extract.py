"""EXIF extraction: GPS and metadata from photos.

Photos embed location data, camera info, timestamps, and more.
This is free location intel from downloaded media.
"""
from __future__ import annotations
from pathlib import Path
from datetime import datetime

from PIL import Image
from PIL.ExifTags import TAGS, GPSTAGS


def extract_exif(path: Path | str) -> dict:
    """Extract all EXIF metadata from an image.

    Returns dict with all EXIF fields, including GPS if present.
    """
    try:
        img = Image.open(path)
        exif_data = img.getexif()
    except Exception:
        return {}

    out = {}

    # Standard EXIF tags
    for tag_id, value in exif_data.items():
        tag_name = TAGS.get(tag_id, tag_id)
        try:
            out[tag_name] = str(value)
        except Exception:
            out[tag_name] = "<error>"

    # GPS data (IFD 0x8825)
    try:
        gps_ifd = exif_data.get_ifd(0x8825)
        if gps_ifd:
            gps_data = {}
            for tag_id, value in gps_ifd.items():
                tag_name = GPSTAGS.get(tag_id, tag_id)
                try:
                    gps_data[tag_name] = str(value)
                except Exception:
                    gps_data[tag_name] = "<error>"
            out["gps"] = gps_data
    except Exception:
        pass

    return out


def parse_gps(exif: dict) -> dict | None:
    """Parse GPS coordinates from EXIF data.

    Returns: {"latitude": float, "longitude": float} or None if not found.
    """
    gps = exif.get("gps")
    if not gps:
        return None

    try:
        # GPS IFD is complex; parse GPSLatitude, GPSLongitude
        lat_data = gps.get("GPSLatitude")
        lon_data = gps.get("GPSLongitude")
        lat_ref = gps.get("GPSLatitudeRef", "N")
        lon_ref = gps.get("GPSLongitudeRef", "E")

        if not lat_data or not lon_data:
            return None

        # Convert rational format (typical EXIF)
        def parse_coord(coord_str):
            # Format: "(deg, min, sec)" or tuple-like
            # PIL returns stringified tuples
            import re
            matches = re.findall(r"(\d+(?:\.\d+)?)", coord_str)
            if len(matches) >= 2:
                deg = float(matches[0])
                min_val = float(matches[1])
                sec = float(matches[2]) if len(matches) > 2 else 0
                decimal = deg + min_val / 60 + sec / 3600
                return decimal
            return None

        lat = parse_coord(lat_data)
        lon = parse_coord(lon_data)

        if lat is None or lon is None:
            return None

        # Apply reference (N/S, E/W)
        if lat_ref == "S":
            lat = -lat
        if lon_ref == "W":
            lon = -lon

        return {"latitude": lat, "longitude": lon}
    except Exception:
        return None


def extract_datetime(exif: dict) -> str | None:
    """Extract photo timestamp from EXIF.

    Returns ISO 8601 datetime string or None.
    """
    for tag in ["DateTime", "DateTimeOriginal", "DateTimeDigitized"]:
        dt_str = exif.get(tag)
        if dt_str:
            try:
                # EXIF format: "YYYY:MM:DD HH:MM:SS"
                dt = datetime.strptime(dt_str, "%Y:%m:%d %H:%M:%S")
                return dt.isoformat()
            except Exception:
                pass
    return None


def extract_camera(exif: dict) -> dict | None:
    """Extract camera make/model from EXIF.

    Returns: {"make": str, "model": str} or None.
    """
    make = exif.get("Make", "").strip()
    model = exif.get("Model", "").strip()

    if not make and not model:
        return None

    return {"make": make or "Unknown", "model": model or "Unknown"}
