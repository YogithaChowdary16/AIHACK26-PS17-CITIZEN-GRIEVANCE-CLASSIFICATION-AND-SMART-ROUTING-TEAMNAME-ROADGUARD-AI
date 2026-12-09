# SmartGrievance AI — Dataset Documentation

This document records the research, availability, licensing, download status, and usage of all datasets evaluated for **SmartGrievance AI**.

## 1. Public Dataset Sources Evaluated

| Source | URL | Status | License / Terms | Usage in SmartGrievance AI |
| :--- | :--- | :--- | :--- | :--- |
| **NYC 311 Service Requests** | https://data.cityofnewyork.us/d/erm2-nwe9 | API returned HTTP 503 during collection | NYC Open Data (Public Domain) | Used as reference for civic department taxonomy (Municipal, Water, Electricity, Health, Police) and time/location analytics schema. |
| **CFPB Consumer Complaint Database** | https://www.consumerfinance.gov/data-research/consumer-complaints/ | Excluded (HTTP 403 / Financial domain) | Public Domain (US Gov) | **Not used** for civic grievance training data, per project rules (financial complaints ≠ municipal/civic grievances). |
| **Hugging Face Public Grievance Dataset** | https://huggingface.co/datasets/hackermango/Public_Grievance_Dataset | **Downloaded** (`data/raw/hf_public_grievance_sample.json`, 100 rows) | Hugging Face Community | Inspected for English grievance phrasing and structure. |
| **Telugu-English Code Switching Dataset** | https://huggingface.co/datasets/anishka/CodeSwitching-TE-EN | API returned HTTP 503 during collection | Hugging Face Community | Referenced for Romanized Telugu-English code-switching patterns; supplemented by our Unicode + Romanized Telugu detector. |
| **IEEE Bilingual Civic Complaint Dataset** | https://ieee-dataport.org/documents/bilingual-civic-complaint-classification-dataset-english-and-marathi-public-service | Web page accessible (HTTP 200); bulk download requires IEEE DataPort login | IEEE DataPort | Not bulk-downloaded (requires authenticated portal access). |
| **CPGRAMS** | https://pgportal.gov.in/ | Portal accessible (HTTP 200); no public bulk dataset API | Government of India | Referenced for Indian public grievance workflow & status lifecycle. |
| **Andhra Pradesh Puramithra** | https://cdma.ap.gov.in/initiatives/puramithra | Portal accessible (HTTP 200); no public bulk dataset API | Government of Andhra Pradesh | Referenced for municipal grievance categories in Andhra Pradesh. |

## 2. Synthetic Telugu-English Civic Grievance Dataset

Because real, labelled, public Telugu + Romanized Telugu-English civic grievance datasets with department/subcategory/urgency/duplicate-group annotations are not available via open bulk APIs, we generated a clearly labelled synthetic dataset:

- **Location**: `data/synthetic/synthetic_grievances.csv` and `data/processed/grievances_clean.csv`
- **Synthetic Flag**: Every generated record is explicitly marked with `is_synthetic = 1`.
- **Never Represented as Real**: All dashboards, reports, and APIs clearly distinguish synthetic/demo records from real citizen submissions.
- **Languages Covered**:
  - English (`en`)
  - Telugu Unicode script (`te`)
  - Romanized Telugu / Tenglish (`te-en`)
  - Telugu-English code-mixed (`mixed`)
- **Features**:
  - 2,000+ records across 6 departments (`Municipal`, `Water`, `Electricity`, `Health`, `Police`, `Other`) and 15+ subcategories.
  - Realistic spelling variations, short SMS-style messages, and code-mixed sentences.
  - Explicit `template_group_id` for group-held-out train/validation/test splitting (prevents template leakage).
  - Explicit `duplicate_cluster_id` for duplicate and near-duplicate evaluation.
  - Synthetic district/area coordinates in Andhra Pradesh & Telangana for Leaflet hotspot map visualization.
