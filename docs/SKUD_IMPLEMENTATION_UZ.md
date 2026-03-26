# SKUD Integratsiya To'liq Tushuntirish

## 1. Tashqi servis bilan kontrakt

### Token olish

`POST https://edu.devel.uz/api/SkudAuth/Login`

Request:

```json
{
  "client_id": "faceid",
  "client_secret": "<secret>"
}
```

Response:

```json
{
  "access_token": "<jwt>",
  "token_type": "Bearer",
  "expires_in": 3600
}
```

### Attendance evidence yuborish

`POST https://edu.devel.uz/api/skud-box/v1/attendance/evidence`

Header:

```text
Authorization: Bearer <jwt>
```

Request:

```json
{
  "classRoomId": 18,
  "pinfl": "61810096710050",
  "eventTimeUtc": "2026-03-17 04:02:31.0000000",
  "facePhotoBase64": "data:image/png;base64,..."
}
```

## 2. Local tizimdan nima olinadi

- student kimligi
- studentning PINFLi
- qaysi schedule ichida tanilgani
- schedule boshlanish va tugash vaqti
- classroom id
- tanilgan paytdagi rasm
- tanilgan aniq vaqt

## 3. Nega alohida dispatch jadvali kerak

Tashqi servislarga yuborishda eng katta xatarlar:

- duplicate yuborish
- timeout
- token eskirib qolishi
- request yuborildi-yu, keyin local tizim bilmay qolishi

Shu sabab `SkudEvidenceDispatch` alohida jadvali saqlanadi.
Bu jadval yuborish holatini audit qilish, retry qilish va duplicate yuborishni bloklash uchun kerak.

## 4. 2 marta yuborish qoidasi

Topsiriqda "har bir dars davomida bitta o'quvchi ma'lumotini 2 marta yuborish kerak" deyiladi.
Lekin qaysi vaqtda yuborish kerakligi aniq aytilmagan.

Starter yechimdagi qoida:

- darsning birinchi yarmi: `delivery_slot = 1`
- darsning ikkinchi yarmi: `delivery_slot = 2`

Natija:

- student birinchi yarmida necha marta tanilsa ham, tashqariga bir marta ketadi
- ikkinchi yarmida yana tanilsa, ikkinchi slot ketadi

## 5. Siz yuborgan SQL dump bo'yicha mapping

Topilgan mappinglar:

- `schedule.auditorium_id` -> `classRoomId`
- `student.student_id_number` -> `pinfl`
- `schedule.lessonPair.start_time` va `schedule.lessonPair.end_time` -> lesson interval
- `schedule.lesson_date` -> lesson day

Kuchli taxmin:

- sample requestdagi `classRoomId = 18` sizdagi `auditorium.id = 18` bilan mos

Tasdiqlab olish kerak:

1. `student.student_id_number` PINFL sifatida ishlatiladimi
2. `auditorium_id` tashqi servis kutayotgan `classRoomId` bilan bir xilmi
3. `eventTimeUtc` formati aynan 7 xonali mikrosekund kutadimi

## 6. Internal API oqimi

Internal endpoint:

`POST /api/skud/evidence/`

Bu endpointga AI yoki local service quyidagilarni yuboradi:

```json
{
  "schedule_id": 1,
  "student_id": 3,
  "class_room_id": 18,
  "pinfl": "61810096710050",
  "event_time": "2026-03-17T09:02:31+05:00",
  "lesson_start": "2026-03-17T08:50:00+05:00",
  "lesson_end": "2026-03-17T09:35:00+05:00",
  "face_photo_path": "path/to/image.jpg"
}
```

Endpoint quyidagilarni qiladi:

1. requestni validate qiladi
2. slotni hisoblaydi
3. shu `schedule_id + student_id + delivery_slot` kombinatsiyasi bo'yicha duplicate yo'qligini tekshiradi
4. dispatch yozuvini yaratadi
5. Celery taskga yuboradi

## 7. Xatolarni boshqarish

- `200`: success
- `400`: payload xato, retry qilinmaydi
- `401/403`: token yangilanib, yana 1 marta yuboriladi
- `500`, timeout, connection error: retry

## 8. Security

Internal endpoint `X-Internal-API-Key` header bilan himoyalangan.
Bu header qiymati `.env` ichidagi `SKUD_INTERNAL_API_KEY` bilan teng bo'lishi kerak.

Misol:

```text
X-Internal-API-Key: my-super-secret-key
```

## 9. Production tavsiyalar

- secretlarni faqat environment variable ichida saqlang
- Celery broker uchun Redis ishlating
- SKUD dispatch jadvalini admin va monitoringga ulang
- failed holatdagi yozuvlar uchun alohida alert qo'ying
- request va response loglarini maxfiy ma'lumotlarni yashirgan holda saqlang

## 10. Ishga tushirish tartibi

1. dependencylarni o'rnating
2. migratsiyani ishga tushiring
3. serverni ko'taring
4. Celery workerni ko'taring
5. internal endpointga test request yuboring
6. admin ichida dispatch holatini tekshiring

## 11. Test qilish ssenariylari

1. valid request -> `sent`
2. xuddi shu slot uchun qayta request -> yangi yozuv yaratilmasligi kerak
3. 401 qaytargan holat -> token refresh ishlashi kerak
4. 500 qaytargan holat -> retry belgilanishi kerak
5. lesson ikkinchi yarmida request -> `delivery_slot = 2`

