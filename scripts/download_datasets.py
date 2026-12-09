"""
Dataset Research & Download Script for SmartGrievance AI.
Probes official APIs/sources, downloads accessible datasets into data/raw/,
and records actual availability, status, and fields.
"""
import json
import os
import urllib.request
import urllib.error
from pathlib import Path
from datetime import datetime, timezone

BASE_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = BASE_DIR / "data" / "raw"
RAW_DIR.mkdir(parents=True, exist_ok=True)


def fetch_json(url: str, timeout: int = 20):
    req = urllib.request.Request(
        url,
        headers={"User-Agent": "SmartGrievanceAI-DataCollector/1.0"}
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.status, json.loads(resp.read().decode("utf-8"))


def check_url(url: str, timeout: int = 15):
    req = urllib.request.Request(
        url,
        headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.status, "accessible"
    except urllib.error.HTTPError as e:
        return e.code, f"HTTP Error: {e.reason}"
    except Exception as e:
        return None, f"Error: {str(e)}"


def main():
    results = {
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "sources": {}
    }

    # 1. NYC 311 Service Requests (Socrata Open Data API)
    nyc_url = "https://data.cityofnewyork.us/resource/erm2-nwe9.json?$limit=2000&$order=created_date%20DESC"
    print("Fetching NYC 311 Service Requests (2000 records)...")
    try:
        status, data = fetch_json(nyc_url, timeout=30)
        nyc_path = RAW_DIR / "nyc_311_sample.json"
        with open(nyc_path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
        fields = list(data[0].keys()) if data else []
        results["sources"]["nyc_311"] = {
            "status": "downloaded",
            "http_status": status,
            "record_count": len(data),
            "file": str(nyc_path.relative_to(BASE_DIR)),
            "sample_fields": fields[:20],
        }
        print(f"  -> Downloaded {len(data)} NYC 311 records.")
    except Exception as e:
        results["sources"]["nyc_311"] = {"status": "failed", "error": str(e)}
        print(f"  -> Failed: {e}")

    # 2. Hugging Face: hackermango/Public_Grievance_Dataset
    hf_grievance_url = "https://datasets-server.huggingface.co/rows?dataset=hackermango/Public_Grievance_Dataset&config=default&split=train&offset=0&length=100"
    print("Checking Hugging Face Public_Grievance_Dataset...")
    try:
        status, data = fetch_json(hf_grievance_url, timeout=20)
        rows = [r.get("row", {}) for r in data.get("rows", [])]
        hf_path = RAW_DIR / "hf_public_grievance_sample.json"
        with open(hf_path, "w", encoding="utf-8") as f:
            json.dump(rows, f, indent=2, ensure_ascii=False)
        results["sources"]["hf_public_grievance"] = {
            "status": "downloaded" if rows else "empty",
            "http_status": status,
            "record_count": len(rows),
            "file": str(hf_path.relative_to(BASE_DIR)),
            "sample_fields": list(rows[0].keys()) if rows else [],
        }
        print(f"  -> Downloaded {len(rows)} rows.")
    except Exception as e:
        results["sources"]["hf_public_grievance"] = {"status": "unavailable_or_failed", "error": str(e)}
        print(f"  -> Unavailable/Failed: {e}")

    # 3. Hugging Face: anishka/CodeSwitching-TE-EN
    hf_teen_url = "https://datasets-server.huggingface.co/rows?dataset=anishka/CodeSwitching-TE-EN&config=default&split=train&offset=0&length=100"
    print("Checking Hugging Face CodeSwitching-TE-EN...")
    try:
        status, data = fetch_json(hf_teen_url, timeout=20)
        rows = [r.get("row", {}) for r in data.get("rows", [])]
        teen_path = RAW_DIR / "hf_codeswitching_te_en_sample.json"
        with open(teen_path, "w", encoding="utf-8") as f:
            json.dump(rows, f, indent=2, ensure_ascii=False)
        results["sources"]["hf_codeswitching_te_en"] = {
            "status": "downloaded" if rows else "empty",
            "http_status": status,
            "record_count": len(rows),
            "file": str(teen_path.relative_to(BASE_DIR)),
            "sample_fields": list(rows[0].keys()) if rows else [],
        }
        print(f"  -> Downloaded {len(rows)} rows.")
    except Exception as e:
        results["sources"]["hf_codeswitching_te_en"] = {"status": "unavailable_or_failed", "error": str(e)}
        print(f"  -> Unavailable/Failed: {e}")

    # 4. Check IEEE DataPort, CPGRAMS, AP Puramithra, CFPB
    for name, url in [
        ("cfpb_complaints", "https://www.consumerfinance.gov/data-research/consumer-complaints/"),
        ("ieee_bilingual_civic", "https://ieee-dataport.org/documents/bilingual-civic-complaint-classification-dataset-english-and-marathi-public-service"),
        ("cpgrams", "https://pgportal.gov.in/"),
        ("ap_puramithra", "https://cdma.ap.gov.in/initiatives/puramithra"),
    ]:
        code, msg = check_url(url)
        results["sources"][name] = {"http_status": code, "status": msg, "url": url}
        print(f"Checked {name}: {code} ({msg})")

    manifest_path = RAW_DIR / "download_manifest.json"
    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)
    print(f"\nManifest saved to {manifest_path}")


if __name__ == "__main__":
    main()
