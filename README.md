# 🌿 Vape Clinic VIP — نظام متجر فيب + لوحة تحكم (Vape Store Platform)

منصة كاملة لمتجر الفيب، مبنية بـ **Flask + SQLite + Waitress**، بتصميم **داكن فاخر (Dark Mode)** و **عربي RTL كامل**، مع دمج **واتساب** ولوحة تحكم آمنة. لا دفع إلكتروني، لا عربة مشتريات، لا إنجليزي.

## 🚀 تشغيل

```powershell
C:\Users\hp\AppData\Local\Programs\Python\Python314\python.exe run.py
```
- الموقع: http://localhost:5000
- الإدارة: http://localhost:5000/admin
- الحساب: `elyaddak` / `elyaddak333` (محفوظ بـ pbkdf2:sha256)
- `GET /health` → `{"status":"ok"}`

## 🎨 التصميم (معايير فاخرة بدون نسخ)

- **Dark Mode افتراضي:** `#0a0a0f` + ذهبي فاخر + أسود، تدرجات خفيفة، إضاءة خفيفة، تباين AA، `:focus-visible`.
- **عربي فقط (RTL):** `lang="ar" dir="rtl"`، خصائص منطقية (`inset-inline-*`، `margin-inline-*`)، لا خيار English.
- **تنظيم:** Hero → Services → Featured → Accessories/Coils → Maintenance → Custom → Used → Branches → **Brands** → Footer، بدون تكرار.
- **أنيميشن خفيفة:** دخول الصفحة، ظهور عند التمرير، hover، **تأثير دخان** من أسفل الشاشة عند الانتقال، `prefers-reduced-motion`، أداء خفيف (`will-change`, بدون تقييد في السكرول).

## 🖼️ معرض المنتج Amazon-style + إصلاح رفع الصور

- صورة رئيسية كبيرة + thumbnails أسفل + نقر لتبديل + transition + responsive.
- **إصلاح مشكلة رفع الصور المُبلغ عنها** (كانت الصور محفوظة في `<root>/static/uploads` خارج المخدومة + backslash `\` → 404):
  1. الحفظ تحت `app/static/uploads/<subdir>/` (مخدومة).
  2. مسارات **POSIX `/`** + اسم فريد `uuid` + إمتداد آمن.
  3. `/static/uploads/...` موحد في كل القوالب + `img_url()`.
  4. `migrate_uploads()` تُنقل/تُطبع الملفات وتُطبّع المسارات (idempotent، لا حذف بيانات).
  5. `onerror` fallback + `loading="lazy"` + `decoding="async"` + لا broken images.
- تم اختباره end-to-end (إنشاء منتج + رفع صورة + DB + disk + served 200 + render + gallery) ✓.

## 📱 واتساب

كل التفاعل عبر `wa.me/<main_whatsapp>?text=...` مشفر بشكل صحيح (عربي/إنجليزي): استفسار منتج (اسم + تصنيف + ID + رابط)، طلب مخصص، صيانة، مستعمل، فرع. `main_whatsapp = +201099613585` (من إعدادات الأدمين).

## 🏷️ الماركات

قسم **"الماركات العالمية المعتمدة"** قبل الفوتر: **Oxva, Uwell, Voopoo, Vaporesso, Geekvape, SMOK** + مساحات جاهزة للشعارات الرسمية في `app/static/assets/brands/<brand>.svg`. **لم أُخترع شعارات**؛ بدون ملفات رسمية تظهر اسم الماركة كـ chip نظيف. (لم أتمكن من تشغيل بحث الويب في هذه البيئة، فطبّقت معايير تصميم عامة بدون نسخ موقع بعينه.)

## 🔐 الأمان

- CSRF لكل النماذج + كل `delete` POST + token. `Secure`, `HttpOnly`, `SameSite=Lax`.
- تسجيل دخول آمن (pbkdf2:sha256) + lockout 5 → 15 دقيقة + `@login_required`.
- بيانات حقيقية فقط (سجلات مبدئية + الفرع + الإعدادات + الحساب؛ **لا منتجات مخترعة**، المنتجات الحقيقية محفوظة).

## 🗂️ هيكل

```
app/  (config, models, public, admin, auth, utils, i18n[ar], seed, extensions, routes_api)
app/static/(css/site.css|admin.css, js/site.js, assets, uploads)
app/templates/(base, pages, sections, macros, admin)
data/vape_store.db   run.py   requirements.txt
```

## ⚙️ إعدادات أدمين مهمة

`main_whatsapp`, `site_name`, `site_url`, `maintenance_form_url` (Google Form، اشر الآن/لاحقاً), `used_pods_form_url`.

## ✅ اختبار منفذ (لم يحذف أي شيء مؤثر على المستخدم)

- جميع الصفحات 200 + RTL + Arabic-only + s-sections + s-brands + smoke.
- Admin auth + CSRF + كل الصفحات.
- Product + upload + image served + gallery + WA + delete + المنتج `sq pro2` (id=1) محفوظ.
