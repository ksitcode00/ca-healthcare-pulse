#!/usr/bin/env python3
"""Download official, public, de-identified California & federal healthcare datasets.

Sources:
  1. CA HCAI (CHHS Open Data): Preventable Hospitalizations (PQI) by County (2005-2024)
  2. CA HCAI (CHHS Open Data): Hospital ED Encounters by Facility (2012-2025)
  3. CA HCAI (CHHS Open Data): 4Q Hospital Discharges by Payer Source
  4. CA HCAI (CHHS Open Data): 4Q Hospital Net Patient Revenue by Payer Source
  5. CMS Provider Data Catalog: FY 2026 Hospital Readmissions Reduction Program (HRRP)
  6. CMS Provider Data Catalog: Hospital General Information (Oct 2026)
  7. CMS Data API: Medicare Inpatient Hospitals by Provider & Service (CA MS-DRG)
  8. CDC PLACES (Socrata API): California County Health, Chronic Burden & SDOH
  9. Code for America: California 58-County GeoJSON boundary file
"""

from __future__ import annotations

import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = ROOT / "data" / "raw"
RAW_DIR.mkdir(parents=True, exist_ok=True)

HEADERS = {"User-Agent": "ca-healthcare-pulse/1.0 (+https://github.com/ksitcode00/ca-healthcare-pulse)"}

DIRECT_FILES = [
    {
        "id": "hcai_pqi_county",
        "filename": "hcai_pqi_county.csv",
        "source": "CA HCAI / CHHS Open Data",
        "url": "https://data.chhs.ca.gov/dataset/f2b33545-db0a-4a53-a611-41de322e7c53/resource/7c7aed93-3643-43b8-92fc-324bf8fc13f2/download/ca-hcai-preventablehospitalizations-county_2005-2024.csv",
    },
    {
        "id": "hcai_ed_facility",
        "filename": "hcai_ed_facility.csv",
        "source": "CA HCAI / CHHS Open Data",
        "url": "https://data.chhs.ca.gov/dataset/5b5ec987-692c-4b63-a6cb-ef97db518ee7/resource/eb592e95-d6bd-4ec7-9493-840978188c88/download/encounters-by-facility_2012-2025_20260902.csv",
    },
    {
        "id": "hcai_payer_county_2012_2023",
        "filename": "hcai_payer_county.csv",
        "source": "CA HCAI / CHHS Open Data (Inpatient Expected Payer by County)",
        "url": "https://data.chhs.ca.gov/dataset/44f54d54-e12c-4c06-b32e-924ecf4410d5/resource/6365cd77-61c5-4cda-a6cb-4f052fcf3949/download/expectedpayerpddmasked_.csv",
    },
    {
        "id": "hcai_payer_discharges",
        "filename": "hcai_payer_discharges.csv",
        "source": "CA HCAI / CHHS Open Data",
        "url": "https://data.chhs.ca.gov/dataset/6a85824f-628b-404c-b787-5c2f80d4103a/resource/6e84913b-78bc-4065-a2b9-44f2bb31ab56/download/fourth-quarter-summary-hospital-utilization-discharges-by-payer-source.csv",
    },
    {
        "id": "hcai_payer_revenue",
        "filename": "hcai_payer_revenue.csv",
        "source": "CA HCAI / CHHS Open Data",
        "url": "https://data.chhs.ca.gov/dataset/3f96ed40-2238-4127-940f-b33e65e81083/resource/a86015a1-6994-433e-9fc5-9470f2116854/download/fourth-quarter-summary-hospital-utilization-net-patient-revenue-by-payer-source.csv",
    },
    {
        "id": "cms_hrrp",
        "filename": "cms_hrrp.csv",
        "source": "CMS Provider Data Catalog (FY 2026)",
        "url": "https://data.cms.gov/provider-data/sites/default/files/resources/a171bc36c488d3e0dc33ec63abb469a6_1770163617/FY_2026_Hospital_Readmissions_Reduction_Program_Hospital.csv",
    },
    {
        "id": "cms_hospital_info",
        "filename": "cms_hospital_info.csv",
        "source": "CMS Provider Data Catalog (Oct 2026)",
        "url": "https://data.cms.gov/provider-data/sites/default/files/resources/d3bf87c5505155f549d603688414f3c6_1793059553/Hospital_General_Information_2.csv",
    },
    {
        "id": "cdc_places_ca",
        "filename": "cdc_places_ca.json",
        "source": "CDC PLACES County Data (Socrata API)",
        "url": "https://data.cdc.gov/resource/swc5-untb.json?stateabbr=CA&$limit=50000",
    },
    {
        "id": "ca_counties_geojson",
        "filename": "ca_counties.geojson",
        "source": "Code for America (click_that_hood)",
        "url": "https://raw.githubusercontent.com/codeforamerica/click_that_hood/master/public/data/california-counties.geojson",
    },
]

CMS_DRG_BASE = (
    "https://data.cms.gov/data-api/v1/dataset/"
    "690ddc6c-2767-4618-b277-420ffb2bf27c/data"
)


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def count_csv_rows(path: Path) -> int:
    # Fast CSV logical line count using Python csv module to respect embedded newlines
    import csv
    with path.open("r", encoding="utf-8-sig", newline="", errors="replace") as f:
        reader = csv.reader(f)
        rows = sum(1 for _ in reader)
    return max(0, rows - 1)


def download_direct(item: dict) -> dict:
    dest = RAW_DIR / item["filename"]
    print(f"[download] {item['id']} -> {dest.name} ...", flush=True)
    with requests.get(item["url"], headers=HEADERS, timeout=90, stream=True) as r:
        r.raise_for_status()
        with dest.open("wb") as f:
            for chunk in r.iter_content(chunk_size=65536):
                if chunk:
                    f.write(chunk)
    size = dest.stat().st_size
    if size < 1000:
        raise RuntimeError(f"Downloaded file {dest.name} is unexpectedly small ({size} bytes)")

    row_count = None
    if dest.suffix == ".csv":
        row_count = count_csv_rows(dest)
    elif dest.suffix == ".json":
        data = json.loads(dest.read_text(encoding="utf-8"))
        row_count = len(data)
    elif dest.suffix == ".geojson":
        data = json.loads(dest.read_text(encoding="utf-8"))
        row_count = len(data.get("features", []))

    print(f"  OK  {size:,} bytes | {row_count:,} records", flush=True)
    return {
        "id": item["id"],
        "filename": item["filename"],
        "source": item["source"],
        "url": item["url"],
        "bytes": size,
        "records": row_count,
        "sha256": sha256_file(dest),
    }


def download_cms_drg_ca() -> dict:
    dest = RAW_DIR / "cms_medicare_drg_ca.json"
    print(f"[download] cms_medicare_drg_ca -> {dest.name} (paginated) ...", flush=True)
    all_rows: list[dict] = []
    offset = 0
    page_size = 5000
    while True:
        params = {
            "filter[Rndrng_Prvdr_State_Abrvtn]": "CA",
            "size": page_size,
            "offset": offset,
        }
        r = requests.get(CMS_DRG_BASE, headers=HEADERS, params=params, timeout=90)
        r.raise_for_status()
        batch = r.json()
        if not batch:
            break
        all_rows.extend(batch)
        print(f"  page offset={offset:,} fetched={len(batch):,} total={len(all_rows):,}", flush=True)
        if len(batch) < page_size:
            break
        offset += page_size

    if len(all_rows) < 5000:
        raise RuntimeError(f"Expected >5,000 CA MS-DRG rows, got {len(all_rows)}")
    dest.write_text(json.dumps(all_rows), encoding="utf-8")
    size = dest.stat().st_size
    print(f"  OK  {size:,} bytes | {len(all_rows):,} records", flush=True)
    return {
        "id": "cms_medicare_drg_ca",
        "filename": dest.name,
        "source": "CMS Medicare Inpatient Hospitals by Provider & Service (CA)",
        "url": f"{CMS_DRG_BASE}?filter[Rndrng_Prvdr_State_Abrvtn]=CA",
        "bytes": size,
        "records": len(all_rows),
        "sha256": sha256_file(dest),
    }


def main() -> int:
    entries = []
    for item in DIRECT_FILES:
        entries.append(download_direct(item))
    entries.append(download_cms_drg_ca())

    manifest = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "total_datasets": len(entries),
        "total_records": sum(e["records"] or 0 for e in entries),
        "total_bytes": sum(e["bytes"] for e in entries),
        "datasets": entries,
    }
    manifest_path = RAW_DIR / "manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"\nSaved manifest -> {manifest_path} ({manifest['total_records']:,} total records, {manifest['total_bytes']/1e6:.2f} MB)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
