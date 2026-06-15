# HIS Push API Documentation

External HIS server pushes patient records to this endpoint via HTTP POST.

## Base URL

```
http://<your-domain>/his-sync/api/push/
```

## Authentication

Every request **must** include the `X-API-Key` header:

```
X-API-Key: 67ab75ff379a5f0fa87b43bfc0dc274c2a4652b8f53a563d3abda410b0066dc6
```

Responses when auth fails:
- Missing header → `401 {"error": "کلید API نامعتبر است."}`
- Wrong key → `401 {"error": "کلید API نامعتبر است."}`

## Request Format

- Method: `POST`
- Content-Type: `application/json`
- Body: JSON array of objects (bulk). A single object is also accepted and wrapped automatically.

## Response Format

```json
{
  "created": 2,
  "updated": 0,
  "errors": []
}
```

- `created` — number of new rows inserted
- `updated` — number of existing rows matched by unique key and updated
- `errors` — list of items that failed (each has `index`, `error`, `data`)

## Date Format

All dates are **Shamsi (Jalali)** as `YYYY/MM/DD` strings (e.g. `"1403/03/15"`).
Date-time fields use `"YYYY/MM/DD HH:MM:SS"`. The server converts them to Gregorian before saving.

---

## Endpoints

### 1. Reception

**URL:** `POST /his-sync/api/push/reception/`

**Unique key:** `reception_id` (updates existing row on duplicate)

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `reception_id` | string | Yes | Unique reception identifier |
| `reception_code` | int | No | Reception code |
| `reception_date` | string (Shamsi) | No | Date, e.g. `"1403/03/15"` |
| `reception_time` | string | No | Time, e.g. `"10:30"` |
| `national_no` | string | No | Patient national number |

### 2. Drug

**URL:** `POST /his-sync/api/push/drug/`

**Unique key (composite):** `referral_document_id` + `document_code`

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `referral_document_id` | string | Yes | Referral document ID |
| `document_code` | string | Yes | Document code |
| `document_id` | string | No | |
| `root_document_id` | string | No | |
| `inventory_id` | string | No | |
| `document_answer_date` | string (Shamsi) | No | |
| `document_answer_time` | string | No | |
| `referral_code` | string | No | |
| `inquiry_code` | string | No | |
| `part_name` | string | No | |
| `drug_definition_id` | string | No | |
| `insurance_name` | string | No | |
| `drug_complete_name` | string | No | |
| `standard_code` | string | No | |
| `drug_answer_quantity` | int | No | |
| `drug_rate` | int | No | |
| `drug_total_rate` | int | No | |
| `drug_patient_rate` | int | No | |
| `sum_insurance_rate` | int | No | |
| `sum_patient_rate` | int | No | |
| `inventory_name` | string | No | |

### 3. Given Service

**URL:** `POST /his-sync/api/push/given-service/`

**Unique key (composite):** `reception_id` + `service_id`

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `reception_id` | string | Yes | |
| `service_id` | string | Yes | |
| `global_reception_id` | int | No | |
| `service_name` | string | No | |
| `service_parent_id` | string | No | |
| `section_id` | string | No | |
| `answer` | string | No | |
| `answer_date` | string (Shamsi) | No | |
| `range_id` | string | No | |
| `normal_range` | string | No | |
| `unit_name` | string | No | |
| `calculated_free_rate` | int | No | |
| `calculated_insurance_rate` | int | No | |
| `calculated_service_rate` | int | No | |
| `insurance_name` | string | No | |
| `insurance_supplementary_name` | string | No | |
| `pacs_code` | string | No | |

### 4. MarcoPacs

**URL:** `POST /his-sync/api/push/marcopacs/`

**Unique key:** `reception_code`

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `reception_code` | string | Yes | |
| `pacs_code` | string | No | |
| `reception_id` | int | No | |
| `national_no` | string | No | |
| `first_name` | string | No | |
| `last_name` | string | No | |
| `full_name` | string | No | |
| `sex` | string | No | |
| `birth_date` | string (Shamsi) | No | |
| `mobile_number` | string | No | |
| `reception_date` | string (Shamsi) | No | |
| `reception_time` | string | No | |
| `patient_type` | string | No | |
| `referral_code` | string | No | |
| `pacs_url` | string | No | |

### 5. Bedridden

**URL:** `POST /his-sync/api/push/bedridden/`

**Unique key:** `his_id`

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `his_id` | string | Yes | |
| `national_number` | string | No | |
| `code` | string | No | |
| `document_code` | string | No | |
| `bed_code` | string | No | |
| `referral_date` | string (Shamsi) | No | |
| `referral_code` | string | No | |
| `referral_time` | string | No | |
| `disease_code` | string | No | |
| `release_date` | string (Shamsi) | No | |
| `must_pay` | int | No | |
| `insurance_share_rate` | int | No | |
| `patient_share_rate` | int | No | |

### 6. Service Types

**URL:** `POST /his-sync/api/push/service-types/`

**Unique key:** `service_id`

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `service_id` | int | Yes | |
| `service_code` | int | No | |
| `title` | string | No | |
| `service_parent` | string | No | |

---

## Example

```bash
curl -X POST http://localhost/his-sync/api/push/reception/ \
  -H "Content-Type: application/json" \
  -H "X-API-Key: 67ab75ff379a5f0fa87b43bfc0dc274c2a4652b8f53a563d3abda410b0066dc6" \
  -d '[
    {"reception_id": "REC-001", "reception_code": 1001, "reception_date": "1403/03/15", "reception_time": "10:30", "national_no": "0012345678"}
  ]'
```

Response:
```json
{"created": 1, "updated": 0, "errors": []}
```

Sending the same payload again updates the existing row:
```json
{"created": 0, "updated": 1, "errors": []}
```
