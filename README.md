<div dir="rtl" lang="fa">

# گودوت فارسی — ۴٫۸ بتا

<p align="center">
  <a href="https://godotengine.org">
    <img src="misc/logo/logo_outlined.svg" width="400" alt="نشان موتور گودوت">
  </a>
</p>

با این نسخه می‌توانید در محیط فارسی گودوت بازی بسازید: مدیر پروژه، منوها،
تنظیمات، نام ویژگی‌ها و راهنمای داخل ویرایشگر فارسی هستند و رابط از راست به چپ
نمایش داده می‌شود. فارسی زبان پیش‌فرض اجرای اول است؛ بعداً می‌توانید آن را از
تنظیمات ویرایشگر تغییر دهید.

این مخزن بر پایهٔ **گودوت ۴٫۸ بتا** ساخته شده و نسخهٔ رسمی یا پایدار پروژهٔ اصلی
گودوت نیست. نام کلاس‌ها و توابع، کدها و فرمت فایل‌های پروژه تغییر نمی‌کنند تا
پروژه‌ها و افزونه‌ها با ساختار اصلی گودوت سازگار بمانند.

## دانلود

<!-- PERSIAN_DOWNLOADS_START -->

بسته‌های این انتشار آمادهٔ دانلود هستند. فایل مناسب سیستم‌عاملتان و فایل
هم‌نام با پسوند `.sha256` را از همین انتشار بگیرید.

| سیستم‌عامل | دانلود | بررسی فایل |
| --- | --- | --- |
| ویندوز، `x86_64` | [دانلود ZIP](https://github.com/baabi-boo/godot/releases/download/persian-4.8-beta-d70466715fae/godot-persian-4.8-beta-windows-x86_64.zip) | [SHA-256](https://github.com/baabi-boo/godot/releases/download/persian-4.8-beta-d70466715fae/godot-persian-4.8-beta-windows-x86_64.zip.sha256) |
| لینوکس، `x86_64` | [دانلود ZIP](https://github.com/baabi-boo/godot/releases/download/persian-4.8-beta-d70466715fae/godot-persian-4.8-beta-linux-x86_64.zip) | [SHA-256](https://github.com/baabi-boo/godot/releases/download/persian-4.8-beta-d70466715fae/godot-persian-4.8-beta-linux-x86_64.zip.sha256) |
| macOS، Intel و Apple Silicon | [دانلود ZIP](https://github.com/baabi-boo/godot/releases/download/persian-4.8-beta-d70466715fae/godot-persian-4.8-beta-macos-universal.zip) | [SHA-256](https://github.com/baabi-boo/godot/releases/download/persian-4.8-beta-d70466715fae/godot-persian-4.8-beta-macos-universal.zip.sha256) |

[صفحهٔ انتشار](https://github.com/baabi-boo/godot/releases/tag/persian-4.8-beta-d70466715fae) · [کد منبع این بسته‌ها](https://github.com/baabi-boo/godot/commit/d70466715fae73861c8a1efe6ec50ff89a57af7c)

شناسهٔ کد منبع: `d70466715fae73861c8a1efe6ec50ff89a57af7c`. هر سه بسته از همین کد ساخته شده‌اند.
مقدار `source_commit` در فایل `build-info.json` داخل بسته هم همین شناسه است.

<!-- PERSIAN_DOWNLOADS_END -->

همهٔ انتشارها را می‌توانید در
[صفحهٔ انتشارهای گودوت فارسی](https://github.com/baabi-boo/godot/releases) ببینید.
فایل ZIP و فایل هم‌نام آن با پسوند `.sha256` را همیشه از **همان انتشار** بگیرید.

## شروع کار

1. بستهٔ مناسب سیستم‌عامل خود را دانلود کنید و با کمک
   [راهنمای راه‌اندازی](misc/dist/persian/README.fa.md) جمع کنترلی آن را بررسی کنید.
2. همهٔ محتویات ZIP را در پوشه‌ای باز کنید که اجازهٔ نوشتن در آن دارید.
3. برنامه را اجرا کنید. در ویندوز، فایل
   `godot.windows.editor.x86_64.persian.exe` و در لینوکس، فایل
   `godot.linuxbsd.editor.x86_64.persian` را باز کنید. نام برنامه در بستهٔ مک
   `Godot-Persian.app` است.
4. در مدیر پروژه، پروژهٔ تازه‌ای بسازید یا پروژهٔ موجود خود را وارد کنید.

فایل `_sc_` را کنار برنامه نگه دارید. این فایل باعث می‌شود تنظیمات و کش در
پوشهٔ `editor_data` کنار برنامه ذخیره شوند. در مک، `_sc_` باید **بیرون از
`Godot-Persian.app` و کنار آن** باشد؛ `editor_data` هم در همین محل ساخته می‌شود.
برای جابه‌جایی برنامه همراه با تنظیماتتان، کل پوشه را منتقل کنید.

### سیستم‌های پشتیبانی‌شده

| سیستم‌عامل | معماری و نیازمندی | نام بسته |
| --- | --- | --- |
| ویندوز | `x86_64` | `godot-persian-4.8-beta-windows-x86_64.zip` |
| لینوکس | `x86_64`، با `glibc 2.39` یا جدیدتر | `godot-persian-4.8-beta-linux-x86_64.zip` |
| macOS | بستهٔ universal؛ مک Intel با macOS 11 یا جدیدتر، مک Apple Silicon با macOS 13 یا جدیدتر | `godot-persian-4.8-beta-macos-universal.zip` |

بستهٔ لینوکس روی **Ubuntu 24.04** ساخته می‌شود. اگر توزیع شما glibc قدیمی‌تری
دارد، این فایل اجرایی روی آن اجرا نمی‌شود. بستهٔ ویندوز شامل برنامهٔ اصلی،
نسخهٔ کنسولی و کتابخانه‌های DLL موردنیاز است؛ فایل‌های همراه را در جای خود
نگه دارید. برای دیدن پیام‌های فنی در ویندوز،
`godot.windows.editor.x86_64.persian.console.exe` را اجرا کنید.

بستهٔ مک امضای محلی (ad-hoc) دارد، اما با Developer ID امضا نشده و تأیید اپل
(notarization) را ندارد. اگر macOS جلوی بازشدن برنامه را گرفت، پس از تلاش برای اجرا، در
تنظیمات امنیتی سیستم به **Privacy & Security → Open Anyway** بروید.
[راهنمای راه‌اندازی](misc/dist/persian/README.fa.md) مراحل اجرا و بررسی فایل‌ها
را توضیح می‌دهد.

این بسته‌ها فقط **ویرایشگر** هستند. برای خروجی گرفتن از بازی، قالب‌های خروجی
سازگار با همین نسخه و ساخت را جداگانه نصب کنید. قالب‌های نسخه‌های رسمی دیگر
لزوماً با این ساخت اختصاصی سازگار نیستند.

## نگاهی به ویرایشگر فارسی

![ویرایشگر فارسی گودوت ۴٫۸ بتا با چیدمان راست‌به‌چپ و مرجع فارسی کلاس Node2D](misc/dist/persian/screenshots/editor-reference.fa.png)

این تصویر از اجرای یک ساخت فارسی گودوت ۴٫۸ گرفته شده و رابط ویرایشگر، بازرس
ویژگی‌ها و راهنمای فارسی کلاس `Node2D` را نشان می‌دهد.

## چه بخش‌هایی فارسی شده‌اند؟

ترجمه‌ها مدیر پروژه، منوها و پنجره‌های ویرایشگر، تنظیمات، بازرس ویژگی‌ها،
پیام‌های راهنما و مرجع کلاس‌های داخل برنامه را پوشش می‌دهند. شمار پیام‌های لازم
در فهرست‌های فعلی این شاخه چنین است:

| بخش | تعداد پیام |
| --- | ---: |
| رابط ویرایشگر | ۸٬۸۶۸ |
| نام ویژگی‌ها | ۵٬۵۳۴ |
| پیام‌های مشترک قابل استخراج | ۱۶۰ |
| مرجع کلاس‌های داخل برنامه | ۲۴٬۶۹۵ |
| مجموع | ۳۹٬۲۵۷ |

ترجمه‌های این مجموعه برای جمله‌های روشن‌تر و واژه‌های آشناتر بازبینی می‌شوند.
کدها، شناسه‌های API، نمونه‌کدهای قابل اجرا،
نشانی‌ها و متن اصلی مجوزها حفظ می‌شوند. متن‌ها و نام‌هایی که خودتان در پروژه
می‌نویسید، افزونه‌های دیگر و وب‌سایت‌های بیرونی هم ترجمهٔ جداگانهٔ خود را دارند.

در جست‌وجوی گره‌های شیدر دیداری می‌توانید نام فارسی یا نام اصلی را بنویسید.
نام‌هایی که خودتان انتخاب کرده‌اید و کد تولیدشده تغییر نمی‌کنند. پیام‌هایی که
بازی یا افزونه‌های دیگر تولید می‌کنند ممکن است به زبان دیگری باشند.

شناسهٔ کد منبع هر بسته در فیلد `source_commit` فایل `build-info.json` آمده است.
برای مقایسه با کد فعلی،
[آخرین تغییرات شاخهٔ `master`](https://github.com/baabi-boo/godot/commits/master/)
را ببینید. ممکن است بستهٔ منتشرشده از آخرین کد منبع قدیمی‌تر باشد.
نتیجهٔ ساخت و آزمون‌ها در
[گردش‌کار انتشار فارسی](https://github.com/baabi-boo/godot/actions/workflows/persian_builds.yml)
و گزارش ترجمه‌ها در
[گزارش اعتبارسنجی](misc/dist/persian/validation-report.json) قرار می‌گیرد.
این بررسی‌ها جای دیدن و آزمودن همهٔ پنجره‌ها و حالت‌های رابط را نمی‌گیرند.

## دربارهٔ گودوت و مجوز آن

**[گودوت](https://godotengine.org)** موتور رایگان و متن‌باز ساخت بازی‌های دوبعدی
و سه‌بعدی است. [ابزارهای آن](https://godotengine.org/features) برای ساخت صحنه،
نوشتن کد، کار با انیمیشن و صدا و خروجی گرفتن برای سیستم‌های مختلف در یک محیط
قرار دارند. برای پلتفرم‌هایی مانند ویندوز، لینوکس، macOS، اندروید، iOS و وب
می‌توانید خروجی بگیرید؛ اطلاعات پشتیبانی از کنسول‌ها در
[صفحهٔ کنسول‌ها](https://godotengine.org/consoles) آمده است.

گودوت با [مجوز MIT](https://godotengine.org/license) منتشر می‌شود و سهمی از
درآمد بازی شما نمی‌گیرد. بازی‌هایی که می‌سازید متعلق به خودتان هستند. متن مجوز
در `LICENSE.txt` و اطلاعات حقوق مؤلفان و کتابخانه‌های همراه در `COPYRIGHT.txt`
آمده است. اعلان‌های حقوقی داده‌های ترجمه نیز در پوشهٔ `licenses` بسته قرار دارند.

توسعهٔ گودوت با مشارکت جامعهٔ کاربران و پشتیبانی
[بنیاد گودوت](https://godot.foundation/) انجام می‌شود. پیش از متن‌بازشدن پروژه
در [فوریهٔ ۲۰۱۴](https://github.com/godotengine/godot/commit/0b806ee0fc9097fa7bda7ac0109191c9c5e0a1ac)،
[خوان لینیتسکی](https://github.com/reduz) و [آریل مانزور](https://github.com/punto-)
چندین سال از آن برای ساخت بازی استفاده کرده بودند.

## ساخت از کد منبع

برای ساخت این نسخهٔ فارسی، از کد همین مخزن و
[راهنمای رسمی ساخت گودوت](https://docs.godotengine.org/en/latest/engine_details/development/compiling)
استفاده کنید. پشتیبانی پیشرفتهٔ متن را فعال نگه دارید؛ اتصال درست حروف فارسی
و نمایش متن راست‌به‌چپ به آن نیاز دارند.

نسخه‌های رسمی ویرایشگر و قالب‌های خروجی را می‌توانید از
[وب‌سایت گودوت](https://godotengine.org/download) بگیرید. آن بسته‌ها تغییرات
اختصاصی این شاخه را ندارند.

## راهنما و مشارکت

- [راهنمای راه‌اندازی فارسی](misc/dist/persian/README.fa.md): دانلود، اجرا، تنظیمات و بررسی فایل‌ها.
- [راهنمای ترجمهٔ فارسی](misc/dist/persian/TRANSLATION_GUIDE.md): واژه‌نامه، شیوهٔ نوشتن و بررسی ترجمه‌ها.
- [مستندات رسمی](https://docs.godotengine.org) و [مرجع کلاس‌ها](https://docs.godotengine.org/en/latest/classes/).
- [نمونه‌پروژه‌های رسمی](https://github.com/godotengine/godot-demo-projects)، [فروشگاه دارایی‌ها](https://store.godotengine.org/) و [منابع آموزشی](https://docs.godotengine.org/en/latest/community/tutorials.html).
- [جامعهٔ گودوت](https://godotengine.org/community) و [گفت‌وگوی مشارکت‌کنندگان](https://chat.godotengine.org).

برای مشارکت در پروژهٔ اصلی، [راهنمای مشارکت](CONTRIBUTING.md) را بخوانید.
مستندات رسمی در
[مخزن جداگانهٔ مستندات](https://github.com/godotengine/godot-docs) نگهداری می‌شوند.

[![نشان مشارکت در بررسی گزارش‌ها](https://www.codetriage.com/godotengine/godot/badges/users.svg)](https://www.codetriage.com/godotengine/godot)
[![مشارکت در ترجمه با وب‌لیت](https://hosted.weblate.org/widgets/godot-engine/-/godot/svg-badge.svg)](https://hosted.weblate.org/engage/godot-engine/?utm_source=widget)

</div>
