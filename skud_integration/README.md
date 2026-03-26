# SKUD DRF Integration Reference

Bu papka sizning birinchi vazifangizni toza oqim bilan yig'ish uchun reference skelet.
Kod project-agnostic yozilgan, lekin quyidagi mapping siz yuborgan `backup.sql` ga mos:

- `classRoomId` -> `schedule.auditorium_id`
- `pinfl` -> `student.student_id_number`
- `eventTimeUtc` -> AI aniqlagan vaqt, UTC formatda
- `facePhotoBase64` -> `ai_attendance_final.image` yoki boshqa storage ichidagi rasmni base64 qilib yuborish

Muhim xulosa:
`classRoomId = 18` bo'lishi ehtimoli juda yuqori, chunki dump ichida `schedule.auditorium_id = 18` bor va sample request ham `classRoomId: 18` yuboryapti.

## Vazifa ichidagi real biznes oqim

1. Local tizim studentni tanib oladi.
2. Student qaysi darsda ekanini topasiz.
3. O'sha dars uchun `classRoomId`, `pinfl`, `eventTimeUtc`, `facePhotoBase64` tayyorlaysiz.
4. Identity servisidan JWT token olasiz.
5. Evidence endpointga payload yuborasiz.
6. Bitta student uchun bitta dars ichida atigi 2 marta yuborasiz.
7. `500` bo'lsa retry, `400` bo'lsa permanent failure, `401/403` bo'lsa tokenni yangilab yana urinib ko'rasiz.

## "2 marta yuborish" qoidasi qanday yechildi

Spec da aynan qaysi 2 nuqtada yuborish yozilmagan.
Shu sabab reference yechim quyidagi xavfsiz qoidani ishlatadi:

- lesson birinchi yarmi -> `delivery_slot = 1`
- lesson ikkinchi yarmi -> `delivery_slot = 2`

Bu juda foydali, chunki student birinchi 3 minut ichida 10 marta tanilsa ham, tashqi servisga faqat 1 marta yuboriladi.
Keyin lesson ikkinchi yarmida yana tanilsa, 2-slot yuboriladi.

Agar biznes taraf "2 marta istalgan vaqtda yuborilsin" desa, faqat `compute_delivery_slot()` funksiyasini almashtirasiz.

## Sizning dump bo'yicha mapping

`backup.sql` dan ko'rinib turgan eng muhim joylar:

- `public.schedule.lessonPair` ichida `start_time` va `end_time` bor
- `public.schedule.lesson_date` lesson sanasini beradi
- `public.schedule.auditorium_id` classRoomId uchun mos keladi
- `public.student.student_id_number` PINFL sifatida ishlatilmoqda
- `public.ai_attendance_final` yoki `public.ai_attendance` local attendance trigger bo'la oladi
- `public.face_data.image` va attendance image path lar storage ichidagi faylga yo'l bo'lishi mumkin

## Tavsiya etilgan implementatsiya

### 1. Local source ni tanlang

Eng yaxshi variant:

- AI natija `ai_attendance_final` ga tushadi
- shu paytda service yoki signal `SkudEvidenceDispatch` yaratadi
- Celery task tashqi servisga yuboradi

### 2. Dars vaqtini aniq toping

Sizda `schedule.lessonPair.start_time` va `schedule.lessonPair.end_time` bor.
Shulardan `lesson_start` va `lesson_end` yasaysiz.

Muhim:
`eventTimeUtc` tashqi servisga UTC da ketishi kerak.
Lekin darsning o'zi local timezone bo'yicha hisoblanadi.

### 3. Idempotency

Reference model ichida unique constraint bor:

- `schedule_id`
- `student_id`
- `delivery_slot`

Demak bir student bir lessonning bir xil slotida qayta-qayta yuborilmaydi.

### 4. Retry qoidasi

- `200` -> sent
- `400` -> failed
- `401/403` -> token refresh qilib yana 1 marta yuborish
- `500` yoki network timeout -> exponential backoff bilan retry

## Qanday endpoint qo'shilgan

Internal DRF endpoint:

`POST /skud/evidence/`

Misol request:

```json
{
  "schedule_id": 1,
  "student_id": 3,
  "class_room_id": 18,
  "pinfl": "61810096710050",
  "event_time": "2026-03-17T09:02:31+05:00",
  "lesson_start": "2026-03-17T08:50:00+05:00",
  "lesson_end": "2026-03-17T09:35:00+05:00",
  "face_photo_path": "import_9/11 B/50310086570034/photo_2026-02-05_20-57-49.jpg"
}
```

Bu endpoint:

- slotni hisoblaydi
- duplicate bo'lsa yangisini yaratmaydi
- Celery taskga navbatga qo'yadi

Misol `curl`:

```bash
curl -X POST http://127.0.0.1:8000/api/skud/evidence/ \
  -H "Content-Type: application/json" \
  -H "X-Internal-API-Key: change-this-internal-key" \
  -d '{
    "schedule_id": 1,
    "student_id": 3,
    "class_room_id": 18,
    "pinfl": "61810096710050",
    "event_time": "2026-03-17T09:02:31+05:00",
    "lesson_start": "2026-03-17T08:50:00+05:00",
    "lesson_end": "2026-03-17T09:35:00+05:00",
    "face_photo_base64": "ZmFrZQ=="
  }'
```

## Settings

Quyidagi settinglarni loyihaga qo'shing:

```python
SKUD_BASE_URL = "https://edu.devel.uz"
SKUD_CLIENT_ID = "faceid"
SKUD_CLIENT_SECRET = os.getenv("SKUD_CLIENT_SECRET")
SKUD_REQUEST_TIMEOUT = 20
```

Secretni kod ichiga yozmang. `.env` da saqlang.

## Loyihaga ulash

1. `INSTALLED_APPS` ga `skud_integration` ni qo'shing.
2. Root `urls.py` ichida `include("skud_integration.urls")` ni ulang.
3. `python manage.py makemigrations skud_integration` va `python manage.py migrate` qiling.
4. Celery worker ishga tushiring. Agar Celery hali yo'q bo'lsa, birinchi bosqichda `queue_dispatch()` o'rniga sync call bilan ham test qilib ko'rishingiz mumkin.

Minimal ulash ko'rinishi:

```python
INSTALLED_APPS += ["skud_integration"]
```

```python
from django.urls import include, path

urlpatterns = [
    path("api/", include("skud_integration.urls")),
]
```

Dependencylar:

- `djangorestframework`
- `celery`
- `requests`

## Siz aynan nimani lokal DB dan olasiz

Minimal kerak bo'ladigan fieldlar:

- schedule id
- student id
- `schedule.auditorium_id`
- `student.student_id_number`
- aniqlangan vaqt
- rasm path yoki tayyor base64
- lesson start/end

## Ishga tushirishdan oldingi checklist

1. `student.student_id_number` haqiqatan ham PINFL ekanini product egasidan tasdiqlang.
2. `classRoomId` haqiqatan ham `auditorium_id` ekanini tasdiqlang.
3. `eventTimeUtc` formatini backend bilan birga test qiling.
4. `facePhotoBase64` ga `data:image/...;base64,` prefiksi kerakligini test qiling.
5. Dars ichida 2-slot qoidasi biznesga mosligini tasdiqlang.
6. `401/403` kelganda token refresh ishlashini stagingda sinang.
7. `500` va timeout da retry ishlashini sinang.

## Amaliy maslahat

Siz bu vazifani DRF da qilsangiz, eng toza variant:

- DRF faqat ingest/retry endpoint beradi
- asosiy yuborish logikasi `services.py` ichida bo'ladi
- tashqi servisga call `tasks.py` orqali backgroundda ketadi
- har bir urinish DB ga log bo'ladi

Shunda kod boshqarilishi oson, debug qilish oson va duplicate yuborishlar kamayadi.
