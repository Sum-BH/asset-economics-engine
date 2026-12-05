"""CARE to Compare ingestion.

Dataset: Gueck, Roelofs, Faulstich, "CARE to Compare: A Real-World Benchmark
Dataset for Early Fault Detection in Wind Turbine Data," Data 2024, 9, 138
(arXiv:2404.10320). Zenodo concept DOI 10.5281/zenodo.10958774, CC BY-SA 4.0.
Download URL resolved live via Zenodo's record API (never hardcoded) -- see
docs/DATA.md for the full citation and license wording.

The archive ships as one ~5.5GB zip (confirmed via the Zenodo API, not
guessed), everything nested under one top-level 'CARE_To_Compare/' folder
(confirmed by actually opening the real downloaded archive -- a first draft
of this module missed this wrapper folder, having only read a secondary
description of an already-extracted tree, not the real file), with one
subfolder per farm ('Wind Farm A'/'Wind Farm B'/'Wind Farm C') under that,
each containing event_info.csv, feature_description.csv, and one
datasets/{event_id}.csv per labelled turbine-dataset. event_id is a single
global index (0-94) split disjointly across the three farms, not re-used
per farm. All three CSV kinds use ';' as the field separator -- confirmed
by opening real files of each kind, not inferred from secondary code.

event_info.csv has a literal event_label column ('anomaly'/'normal') plus
event_start/event_end (the labelled window's bounds -- for an anomaly
event, event_end is when the logged fault actually occurred, strictly
before the dataset's full prediction-window end). Confirmed directly from
the real file; an earlier secondhand read of the dataset authors' own
companion code had suggested no such column existed, which real data
corrected.

Reads directly out of the cached zip member-by-member rather than
extracting to disk first -- Farm C alone is 958 columns x tens of
thousands of rows x 58 events, and pre-extracting all three farms would
multiply the already-large archive on disk for no benefit over reading
each member as a file-like object.
"""

from __future__ import annotations

import zipfile
from pathlib import Path

import pandas as pd
import requests

from aee_core.paths import paths

_ZENODO_RECORD_API = "https://zenodo.org/api/records/10958774"
_ARCHIVE_NAME = "CARE_To_Compare.zip"
_ARCHIVE_ROOT = "CARE_To_Compare"
FARMS = ("A", "B", "C")
_FARM_DIRS = {"A": "Wind Farm A", "B": "Wind Farm B", "C": "Wind Farm C"}


def _resolve_archive_url() -> str:
    """Looks up the real download link via Zenodo's record API rather than
    hardcoding one -- the concept DOI record redirects to whichever version
    is current, so the link (and even the record id) can change over time."""
    resp = requests.get(_ZENODO_RECORD_API, timeout=30)
    resp.raise_for_status()
    files = resp.json()["files"]
    for f in files:
        if f["key"] == _ARCHIVE_NAME:
            return f["links"]["self"]
    raise RuntimeError(
        f"Zenodo record no longer lists a file named {_ARCHIVE_NAME!r}; "
        f"found: {[f['key'] for f in files]}"
    )


def download_archive(force: bool = False) -> Path:
    """Downloads the full ~5.5GB archive once, caches it under data/raw/.
    Never re-downloads unless force=True."""
    paths.ensure()
    dest = paths.raw / "care_to_compare" / _ARCHIVE_NAME
    if dest.exists() and not force:
        return dest
    dest.parent.mkdir(parents=True, exist_ok=True)
    url = _resolve_archive_url()
    with requests.get(url, stream=True, timeout=600) as r:
        r.raise_for_status()
        with open(dest, "wb") as f:
            f.writelines(r.iter_content(chunk_size=1 << 20))
    return dest


def _farm_dir(farm: str) -> str:
    if farm not in _FARM_DIRS:
        raise ValueError(f"farm must be one of {sorted(_FARM_DIRS)}, got {farm!r}")
    return _FARM_DIRS[farm]


def _read_member_csv(member_path: str) -> pd.DataFrame:
    archive = download_archive()
    with zipfile.ZipFile(archive) as zf, zf.open(member_path) as f:
        return pd.read_csv(f, sep=";")


def load_event_info(farm: str) -> pd.DataFrame:
    """Raw event_info.csv for one farm: asset/event_id/event_label
    ('anomaly'/'normal')/event_start/event_start_id/event_end/event_end_id/
    event_description, with 'asset' renamed to 'asset_id' (matching the
    per-event dataset's own column name) and a 'wind_farm' column added."""
    member = f"{_ARCHIVE_ROOT}/{_farm_dir(farm)}/event_info.csv"
    df = _read_member_csv(member)
    df["event_start"] = pd.to_datetime(df["event_start"])
    df["event_end"] = pd.to_datetime(df["event_end"])
    df = df.rename(columns={"asset": "asset_id"})
    df["wind_farm"] = farm
    return df


def load_feature_description(farm: str) -> pd.DataFrame:
    """sensor_name/statistics_type/description/unit/is_angle/is_counter.
    The 'description' column has real free-text names (e.g. 'Ambient
    temperature') -- the raw sensor_name key is anonymized, but its meaning
    is not hidden. Descriptions are farm-specific free text, not a
    standardized vocabulary (e.g. Farm A/C both have an 'Ambient
    temperature' sensor; Farm B's nearest equivalent is 'Outside
    temperature') -- there is no single literal string guaranteed to name
    the same sensor identically across all three farms."""
    member = f"{_ARCHIVE_ROOT}/{_farm_dir(farm)}/feature_description.csv"
    return _read_member_csv(member)


def load_event_dataset(farm: str, event_id: int | str) -> pd.DataFrame:
    """One labelled turbine-dataset: time_stamp, asset_id, id, train_test
    ('train'/'prediction'), status_type_id, plus every sensor's
    <name>_avg (and, for some sensors, _min/_max/_std) columns for this
    farm."""
    member = f"{_ARCHIVE_ROOT}/{_farm_dir(farm)}/datasets/{event_id}.csv"
    return _read_member_csv(member)
