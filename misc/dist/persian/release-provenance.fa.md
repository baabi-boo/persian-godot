<div dir="rtl" lang="fa">

# اطلاعات ساخت و بررسی بسته‌های فارسی

برای اینکه بدانید یک بسته دقیقاً از کدام کد ساخته شده، فایل `build-info.json`
داخل آن را باز کنید. فیلد `source_commit` شناسهٔ کامل کد منبع را نشان می‌دهد.
نسخهٔ فایل اجرایی و جمع کنترلی فایل‌های داخل بسته هم در همین فایل ثبت می‌شوند.
جمع کنترلی خود ZIP در فایل جداگانهٔ `.sha256` کنار فایل دانلود قرار دارد.

هر انتشار از یک شناسهٔ مشخص گیت در شاخهٔ `master` ساخته می‌شود. برچسب انتشار
دوازده نویسهٔ اول همان شناسه را دارد تا بتوانید بسته و کد منبع آن را پیدا و
مقایسه کنید.

## وضعیت دانلود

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

## چه بررسی‌هایی پیش از انتشار لازم است؟

برای انتشار تازه، همهٔ بررسی‌های زیر باید روی همان کد منبع موفق باشند:

- اعتبارسنجی ترجمه‌های رابط، نام ویژگی‌ها، پیام‌های مشترک و مرجع کلاس‌ها.
- ساخت و آزمون اجرای بسته‌های ویندوز و لینوکس برای معماری `x86_64`.
- ساخت برنامهٔ universal مک و آزمون اجرای آن روی هر دو معماری Intel و Apple Silicon.
- بررسی اتصال حروف فارسی، چیدمان راست‌به‌چپ و زبان پیش‌فرض اجرای اول.
- بازکردن بسته‌ها و آزمون حالت قابل‌حمل؛ در مک، فایل `_sc_` و پوشهٔ `editor_data`
  باید بیرون از `Godot-Persian.app` و کنار آن باشند.
- ساخت و بررسی فایل‌های SHA-256 پیش از انتشار عمومی.

بستهٔ لینوکس روی Ubuntu 24.04 ساخته می‌شود و به glibc 2.39 یا جدیدتر نیاز دارد.
بستهٔ universal مک برای Intel با macOS 11 یا جدیدتر و Apple Silicon با macOS 13
یا جدیدتر در نظر گرفته شده است. امضای مک از نوع محلی (ad-hoc) است؛ این بسته
امضای Developer ID و تأییدیهٔ notarization اپل را ندارد.

نتیجهٔ بررسی‌ها در
[گردش‌کار ساخت و انتشار فارسی](https://github.com/baabi-boo/godot/actions/workflows/persian_builds.yml)
ثبت می‌شود. موفقیت بررسی خودکار ترجمه‌ها به معنی بررسی انسانی همهٔ جمله‌ها یا
همهٔ حالت‌های رابط نیست. نتیجهٔ هر آزمون فقط به همان کد و بستهٔ آزموده‌شده مربوط است.

## چرا هر ساخت برچسب جداگانه دارد؟

فایل‌های یک انتشار عمومی جایگزین نمی‌شوند. اگر کد تغییر کند، بسته‌ها با شناسه
و برچسب تازه ساخته و منتشر می‌شوند. به این ترتیب، لینک دانلود، جمع کنترلی و
کد منبع هر ساخت قابل پیگیری می‌مانند. همیشه ZIP و فایل `.sha256` را از همان
انتشار بگیرید.

</div>
