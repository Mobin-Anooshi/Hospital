# مستندات API دریافت داده از سرور HIS

سرور خارجی HIS می‌تواند داده‌های بیماران را از طریق HTTP POST به این سامانه ارسال کند.

## آدرس پایه

```
http://<domain>/his-sync/api/push/
```

## احراز هویت

هر درخواست **باید** هدر زیر را شامل شود:

```
X-API-Key: 67ab75ff379a5f0fa87b43bfc0dc274c2a4652b8f53a563d3abda410b0066dc6

```

پاسخ در صورت عدم احراز هویت:
- هدر موجود نباشد → `401 {"error": "کلید API نامعتبر است."}`
- کلید اشتباه باشد → `401 {"error": "کلید API نامعتبر است."}`

## قالب درخواست

- متد: `POST`
- Content-Type: `application/json`
- بدنه: آرایه JSON از آبجکت‌ها (ارسال گروهی). ارسال یک آبجکت نیز پشتیبانی می‌شود.

## قالب پاسخ

```json
{
  "created": 2,
  "updated": 0,
  "errors": []
}
```

- `created` — تعداد رکوردهای جدید ثبت‌شده
- `updated` — تعداد رکوردهای موجود که به‌روزرسانی شدند
- `errors` — لیست موارد ناموفق (شامل `index`، `error` و `data`)

## فرمت تاریخ

تمام تاریخ‌ها به **شمسی (جلالی)** به صورت `YYYY/MM/DD` ارسال می‌شوند (مثلاً `"1403/03/15"`).
فیلدهای تاریخ-ساعت به صورت `"1403/03/15 10:30:00"`. سرور آن‌ها را به میلادی تبدیل می‌کند.

---

## اندپوینت‌ها

### ۱. پذیرش (Reception)

**آدرس:** `POST /his-sync/api/push/reception/`

**کلید یکتا:** `reception_id` (در صورت تکرار، رکورد به‌روزرسانی می‌شود)

| فیلد | نوع | اجباری | توضیح |
|------|-----|--------|-------|
| `reception_id` | رشته | ✅ | شناسه یکتای پذیرش |
| `reception_code` | عدد | ❌ | کد پذیرش |
| `reception_date` | رشته (شمسی) | ❌ | تاریخ، مثلاً `"1403/03/15"` |
| `reception_time` | رشته | ❌ | ساعت، مثلاً `"10:30"` |
| `national_no` | رشته | ❌ | کد ملی بیمار |

### ۲. دارو (Drug)

**آدرس:** `POST /his-sync/api/push/drug/`

**کلید یکتا (ترکیبی):** `referral_document_id` + `document_code`

| فیلد | نوع | اجباری | توضیح |
|------|-----|--------|-------|
| `referral_document_id` | رشته | ✅ | شناسه سند معرفی |
| `document_code` | رشته | ✅ | کد سند |
| `document_id` | رشته | ❌ | |
| `root_document_id` | رشته | ❌ | |
| `inventory_id` | رشته | ❌ | |
| `document_answer_date` | رشته (شمسی) | ❌ | |
| `document_answer_time` | رشته | ❌ | |
| `referral_code` | رشته | ❌ | |
| `inquiry_code` | رشته | ❌ | |
| `part_name` | رشته | ❌ | |
| `drug_definition_id` | رشته | ❌ | |
| `insurance_name` | رشته | ❌ | |
| `drug_complete_name` | رشته | ❌ | |
| `standard_code` | رشته | ❌ | |
| `drug_answer_quantity` | عدد | ❌ | |
| `drug_rate` | عدد | ❌ | |
| `drug_total_rate` | عدد | ❌ | |
| `drug_patient_rate` | عدد | ❌ | |
| `sum_insurance_rate` | عدد | ❌ | |
| `sum_patient_rate` | عدد | ❌ | |
| `inventory_name` | رشته | ❌ | |

### ۳. خدمات ارائه‌شده (Given Service)

**آدرس:** `POST /his-sync/api/push/given-service/`

**کلید یکتا (ترکیبی):** `reception_id` + `service_id`

| فیلد | نوع | اجباری | توضیح |
|------|-----|--------|-------|
| `reception_id` | رشته | ✅ | |
| `service_id` | رشته | ✅ | |
| `global_reception_id` | عدد | ❌ | |
| `service_name` | رشته | ❌ | |
| `service_parent_id` | رشته | ❌ | |
| `section_id` | رشته | ❌ | |
| `answer` | رشته | ❌ | |
| `answer_date` | رشته (شمسی) | ❌ | |
| `range_id` | رشته | ❌ | |
| `normal_range` | رشته | ❌ | |
| `unit_name` | رشته | ❌ | |
| `calculated_free_rate` | عدد | ❌ | |
| `calculated_insurance_rate` | عدد | ❌ | |
| `calculated_service_rate` | عدد | ❌ | |
| `insurance_name` | رشته | ❌ | |
| `insurance_supplementary_name` | رشته | ❌ | |
| `pacs_code` | رشته | ❌ | |

### ۴. مارکوپکس (MarcoPacs)

**آدرس:** `POST /his-sync/api/push/marcopacs/`

**کلید یکتا:** `reception_code`

| فیلد | نوع | اجباری | توضیح |
|------|-----|--------|-------|
| `reception_code` | رشته | ✅ | |
| `pacs_code` | رشته | ❌ | |
| `reception_id` | عدد | ❌ | |
| `national_no` | رشته | ❌ | |
| `first_name` | رشته | ❌ | |
| `last_name` | رشته | ❌ | |
| `full_name` | رشته | ❌ | |
| `sex` | رشته | ❌ | |
| `birth_date` | رشته (شمسی) | ❌ | |
| `mobile_number` | رشته | ❌ | |
| `reception_date` | رشته (شمسی) | ❌ | |
| `reception_time` | رشته | ❌ | |
| `patient_type` | رشته | ❌ | |
| `referral_code` | رشته | ❌ | |
| `pacs_url` | رشته | ❌ | |

### ۵. بستری (Bedridden)

**آدرس:** `POST /his-sync/api/push/bedridden/`

**کلید یکتا:** `his_id`

| فیلد | نوع | اجباری | توضیح |
|------|-----|--------|-------|
| `his_id` | رشته | ✅ | |
| `national_number` | رشته | ❌ | |
| `code` | رشته | ❌ | |
| `document_code` | رشته | ❌ | |
| `bed_code` | رشته | ❌ | |
| `referral_date` | رشته (شمسی) | ❌ | |
| `referral_code` | رشته | ❌ | |
| `referral_time` | رشته | ❌ | |
| `disease_code` | رشته | ❌ | |
| `release_date` | رشته (شمسی) | ❌ | |
| `must_pay` | عدد | ❌ | |
| `insurance_share_rate` | عدد | ❌ | |
| `patient_share_rate` | عدد | ❌ | |

### ۶. انواع خدمات (Service Types)

**آدرس:** `POST /his-sync/api/push/service-types/`

**کلید یکتا:** `service_id`

| فیلد | نوع | اجباری | توضیح |
|------|-----|--------|-------|
| `service_id` | عدد | ✅ | |
| `service_code` | عدد | ❌ | |
| `title` | رشته | ❌ | |
| `service_parent` | رشته | ❌ | |

---

## مثال

```bash
curl -X POST http://localhost/his-sync/api/push/reception/ \
  -H "Content-Type: application/json" \
  -H "X-API-Key: 67ab75ff379a5f0fa87b43bfc0dc274c2a4652b8f53a563d3abda410b0066dc6" \
  -d '[
    {"reception_id": "REC-001", "reception_code": 1001, "reception_date": "1403/03/15", "reception_time": "10:30", "national_no": "0012345678"}
  ]'
```

پاسخ:
```json
{"created": 1, "updated": 0, "errors": []}
```

ارسال مجدد همان داده، رکورد موجود را به‌روزرسانی می‌کند:
```json
{"created": 0, "updated": 1, "errors": []}
```
