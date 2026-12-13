# flutter-hillclimb

تحسين شاشة Flutter واحدة على دورات، بصور شاشة بيراجعها **شات تاني**، وسكربت صغير محلي بيعدّ النتيجة ويقول **keep** أو **revert**.
مفيش delegate، مفيش council، مفيش اشتراكات زيادة، مفيش git fingerprints. سكربت بايثون واحد بـstandard library بس + `adb`.

## الفكرة في 6 خطوات

1. تلتقط الشاشة من المحاكي أو الموبايل (`adb`).
2. تجهّز برومبت جاهز بالسكربت، تنسخه في **شات منفصل** وترفع الصور.
3. الشات يرجّع JSON بالسكورات والملاحظات.
4. تحفظ رده بالسكربت → يتحقق من الـJSON ويحسب النتيجة.
5. تعمل تعديل، تلتقط تاني، وتسأله **مقارنة أعمى A/B** (السكربت بيختار عشوائي مين A ومين B، فالموديل ما يعرفش أنهي أحدث).
6. السكربت يطبع `PASS -> keep` أو `FAIL -> revert`.

**قاعدة الـkeep:** يتقبل الدور فقط لو المُحكِّم اختار النسخة الجديدة **و** مفيش سكور نزل أكتر من الضوضاء. `same` = revert. تعادل = revert.
والضوضاء بتتقاس من تقييم نفس الصور مرتين، بحد أدنى نقطة واحدة (لأن موديل واحد على نفس الصورة عادةً بيوافق نفسه).

## التركيب

```bash
# كمهارة لأي agent بيدعم .agents/skills (Antigravity مثلاً)
mkdir -p .agents/skills && cp -R flutter-hillclimb .agents/skills/

# أو استخدمها من أي مكان، مش لازم تتحط كمهارة
python3 /path/to/flutter-hillclimb/scripts/hillclimb.py --help
```

المتطلبات: Python 3.9+ · `adb` على الـPATH (لو هتلتقط من أندرويد) · Pillow اختياري (لأمر `size` بس).

## الاستخدام: أمر واحد كل مرة

```sh
# مرة واحدة: تحط hc على الـPATH
~/.gemini/config/skills/flutter-hillclimb/hc-install.sh --alias

# أول مرة بس (المعايير بتتفتكر بعد كده)
hc start --screen "Checkout" --criteria "clarity,layout,spacing"

# بعد كل تعديل في التصميم
hc start
```

من غير `hc` (لو مش عايز تحط حاجة على الـPATH):

```sh
H="python3 ~/.gemini/config/skills/flutter-hillclimb/scripts/hillclimb.py"
run=".hillclimb/checkout"
$H start "$run" --screen "Checkout" --criteria "clarity,layout,spacing"
$H start "$run"
```

كل `start` بيطلّع لك **خطوة واحدة** مطلوبة منك:
1. افتح شات جديد (موديل تاني) وارفع الصور اللي مكتوبة.
2. الصق ملف البرومبت المذكور.
3. احفظ الرد في الملف اللي مكتوب، وشغّل سطر `finish` الوحيد المطبوع.

والسكربت بيكمّل نفسه: `finish` بعد السكور بيكتب برومبت المقارنة، `finish --compare` بيطبع **keep** أو **revert**.

```sh
hc finish 0 reply-0.txt        # baseline
hc start --label 0b           # نفس الصور تاني = قياس الضوضاء
hc finish 0b reply-0b.txt      # يحسب noise لوحده
hc start                      # دور جديد بعد تعديل
hc finish 1 reply-1.txt        # سكور -> يطلب المقارنة
hc finish 1 --compare reply-1c.txt   # القرار: keep أو revert
hc next                        # تايه؟ بيقولك الأمر الواحد الجاي
hc logs                        # جدول بكل دور + الملاحظات اللي لسه مفتوحة
hc html                        # صفحة before/after في المتصفح
hc html 1 --embed --open       # ملف واحد قابل للمشاركة + يفتحه
hc html 1 --kept 0             # قارن بدور معيّن
hc status
```

## أوامر السكربت

| الأمر | بيعمل إيه |
|---|---|
| `logs` | جدول: كل دور بحالته وحركة السكورات + كل الملاحظات ومسارها والإصلاح المقترح |
| `compare-html` | صفحة HTML: الصور قبل/بعد جنب بعض + جدول السكورات + الملاحظات |
| `hc` | سكربت wrapper: بيغني عن مسار python واسم الفولدر (`hc-install.sh` بيحطه على الـPATH) |
| `start` | **الأمر الأساسي**: يخطط (أول مرة) + يصوّر + يكتب البرومبت + يطبع الأمر الجاي |
| `finish` | يحفظ رد المُحكِّم ويكمّل الحلقة لوحده (`--compare` للمقارنة الأعمى) |
| `next` | يطبع الأمر الواحد الجاي حسب حالة التشغيل |
| `plan` | يعمل فولدر التشغيل + config بالمعايير (بيتنادى من `start` تلقائياً) |
| `shots` | يلتقط light/dark بـadb ويكتب manifest · `--emu` / `--device` / `--both` |
| `size` | يصغّر الصورة قبل الرفع (1100px) |
| `brief` | يكتب البرومبت جاهز للنسخ (`--compare` للمقارنة الأعمى) |
| `save` | يحفظ الرد، يستخرج الـJSON، يتحقق منه، ويحسب |
| `noise` | الفرق بين تقييمين لنفس الصور + القيمة المستخدمة |
| `diff` | keep/revert حسب المقارنة + نزول السكورات |
| `status` | حالة كل دور في سطر |

`save` بيرجع **exit code 3** لو الرد ناقص/مش صالح → القرار يفضل **pending**، وممنوع الوكيل يخمّن السكور.

## المجلدات

```
.hillclimb/<screen>/
  config.json                    الشاشة + المعايير + الميزانية
  noise.json
  rounds/0/{prompt.md,reply.txt,verdict.json}
  rounds/1/{prompt-compare.md,reply.txt,verdict.json,compare-verdict.json,mapping.json,compare-verdict.json}
  shots/0/{light,dark}/screen.png + manifest.json
  shots/1/...
```
ضيف `.hillclimb/` للـ`.gitignore`.

## المراجع

| ملف | فيه إيه |
|---|---|
| `references/capture.md` | أوامر الالتقاط لكل منصة: adb، iOS simulator، واختبارات Flutter وgolden tests |
| `references/behavior-pass.md` | اللي الصور مش بتوريه: كيبورد، TalkBack، 320dp، text scale، RTL، شيتات مع الكيبورد |
| `references/reporting.md` | شكل التقرير |
| `references/unscored.md` | مسار من غير مُحكِّم: checklist تصميم Flutter عملي |

## ملاحظة مهمة

المُحكِّم موديل واحد → **رأي واحد**. ممكن يكرر نفس العمى في كل دور. عشان كده: `same` = revert، تعادل = revert، ووقفة إجبارية بعد دورتين خسارة ورا بعض. وكل تقرير لازم يذكر اسم المُحكِّم والجهاز.
