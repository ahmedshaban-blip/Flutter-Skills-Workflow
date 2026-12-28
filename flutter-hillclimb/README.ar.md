# flutter-hillclimb

تحسين شاشة Flutter واحدة على دورات، بصور شاشة بيراجعها **شات تاني**، وسكربت صغير محلي بيعدّ النتيجة ويقول **keep** أو **revert**.
مفيش delegate، مفيش council، مفيش اشتراكات زيادة، مفيش git fingerprints. سكربت بايثون واحد بـstandard library بس + `adb`.

## الفكرة في 7 خطوات

1. تلتقط الشاشة (مع أي `BottomSheet` أو `Dialog` أو عنصر تفاعلي مسجّل جواها) من المحاكي أو الموبايل (`adb`).
2. تجهّز برومبت جاهز بالسكربت، تنسخه في **شات منفصل** وترفع الصور المتغيرة فقط (لتوفير التوكنز).
3. الشات يرجّع JSON: **سكور كامل** في البيزلاين، أو **اختيار A/B أعمى** في كل دور بعده.
4. تحفظ رده بالسكربت → يتحقق من الـJSON ويقرر keep أو revert.
5. تعمل تعديل، تلتقط تاني، وتسأله **مقارنة أعمى A/B** (السكربت بيحدّد مين A ومين B حسب رقم الدور — مش عشوائي — فالموديل ما يعرفش أنهي أحدث).
6. السكربت يطبع `PASS -> keep` أو `FAIL -> revert`.
7. في الآخر (اختياري): تقييم نهائي بالسكور على آخر نسخة محفوظة، وملف تقرير `review-summary.html` يقارن البداية بالنهاية مع خط سير الجولات.

**قاعدة الـkeep:** يتقبل الدور فقط لو المُحكِّم اختار النسخة الجديدة في المقارنة الأعمى. `same` = revert. تعادل = revert.
والحد الأدنى للنزول نقطة واحدة (لأن موديل واحد على نفس الصورة عادةً بيوافق نفسه) — وده بيخص تقييم البيزلاين والتقييم النهائي بس.

المقارنة الأعمى بتتبدّل جهاتها كل دور: الأدوار الفردية بتحطّ النسخة الجديدة في `A` والنسخة المحفوظة في `B`، والأدوار الزوجية بالعكس — والمُحكِّم ما بيعرفش أنهي أحدث. ولو آخر 3 أدوار قرّرت اختارت نفس الفولدر، `hc logs` بيطبع تحذير **position bias** ويقترح جلسة مُراجع جديدة.

الدور المتنازع (الاختيار `same`، أو اختيار النسخة الجديدة مع **regression واحد بالاسم**) بياخد pass واحد **skeptic** على نفس الصور؛ والـskeptic بس بيأكّد أو يسحب الـbreakage — مش بيختار فايز. `same` من غير حاجة مؤكّدة = revert (قاعدة التعادل).

## التركيب

```bash
# كمهارة لأي agent بيدعم .agents/skills (Antigravity مثلاً)
mkdir -p .agents/skills && cp -R flutter-hillclimb .agents/skills/

# أو استخدمها من أي مكان، مش لازم تتحط كمهارة
python3 /path/to/flutter-hillclimb/scripts/hillclimb.py --help
```

المتطلبات: Python 3.9+ · `adb` على الـPATH (لو هتلتقط من أندرويد) · **Pillow مطلوب للـscroll capture المظبوط**: هو اللي بيعمل الصفحات بـ0px overlap بالظبط والـstitch. من غيره كل حاجة تانية شغالة عادي، بس الـscroll بيبقا تقريبي (الصفحات بتتقطع على مسافات ثابتة، فممكن تتراكب أو يبقا بينها فراغ) والسكربت بيطبع `APPROXIMATE_SCROLL` وقت التصوير. التركيب: `python3 -m pip install Pillow`.

## الاستخدام: أمر واحد كل مرة

```sh
# مرة واحدة: تحط hc على الـPATH
~/.gemini/config/skills/flutter-hillclimb/hc-install.sh --alias

# أول مرة بس (المعايير بتتفتكر بعد كده)
hc start --screen "Checkout" --criteria "clarity,layout,spacing"

# اكتشاف وتسجيل العناصر التفاعلية (BottomSheet / Dialog / كارت داخلي) بـ 0 توكن
hc discover
hc state add "filter-sheet" --pick 2 --reset back

# فحص تصميم مجاني (0 توكن) قبل أي تصوير
hc lint --path lib [--strict]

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

والسكربت بيكمّل نفسه: `start` بيكتب برومبت الدور الواحد (سكور للبيزلاين، مقارنة أعمى لغيره)، و`finish --compare` بيطبع **keep** أو **revert**.

```sh
hc finish 0 reply-0.txt        # تقييم البيزلاين (السكور الوحيد)
hc start                      # دور جديد بعد تعديل (مقارنة أعمى للصور المتغيرة فقط)
hc finish 1 --compare reply-1c.txt   # القرار: keep أو revert
hc start --label final        # تقييم نهائي اختياري، بيعيد استخدام آخر نسخة محفوظة
hc finish final reply-f.txt   # يخزّن التقييم النهائي
hc next                        # تايه؟ بيقولك الأمر الواحد الجاي
hc logs                        # جدول بكل دور + الاختيار الأعمى + الملاحظات المفتوحة
hc html --open                 # ملخص البداية بالنهاية + خط سير الجولات في المتصفح (بعد انتهاء الجولات)
hc html 1 --embed --open       # ملف واحد قابل للمشاركة لدور معيّن
hc status
```

## أوامر السكربت

| الأمر | بيعمل إيه |
|---|---|
| `discover` | يقرأ شجرة `uiautomator` XML بـ 0 توكن ويطلع قائمة بكل الأزرار والـWidgets التفاعلية في الشاشة |
| `state` | إدارة الحالات التفاعلية (`add` / `list` / `remove` / `clear`) عشان تتصور وتتراجع تلقائيًا في كل دور |
| `logs` | جدول: كل دور بحالته + الاختيار الأعمى + كل الملاحظات ومسارها والإصلاح المقترح |
| `compare-html` | صفحة HTML: تقارن البداية بالنهاية تلقائيًا عند انتهاء الجولات مع خط سير الجولات، أو تقارن دور معيّن |
| `hc` | سكربت wrapper: بيغني عن مسار python واسم الفولدر (`hc-install.sh` بيحطه على الـPATH) |
| `start` | **الأمر الأساسي**: يخطط + يصوّر الشاشة والحالات التفاعلية + يكتب البرومبت + يطبع الأمر الجاي |
| `finish` | يحفظ رد المُحكِّم ويكمّل الحلقة لوحده (`--compare` للمقارنة الأعمى) |
| `next` | يطبع الأمر الواحد الجاي حسب حالة التشغيل |
| `plan` | يعمل فولدر التشغيل + config بالمعايير (بيتنادى من `start` تلقائياً) |
| `shots` | يلتقط light/dark والحالات التفاعلية بـadb ويكتب manifest · `--emu` / `--device` / `--both` |
| `size` | يصغّر الصورة قبل الرفع (1100px) |
| `lint` | فحص مجاني (0 توكن) لملفات `.dart`: `fontSize` خام، ألوان ثابتة، أهداف لمس < 48dp، غياب دعم text scale · بيكتب `lint.json` |
| `brief` | يكتب البرومبت جاهز للنسخ (`--compare` للمقارنة الأعمى، ويفلتر الحالات غير المتغيرة لتوفير التوكنز) |
| `save` | يحفظ الرد، يستخرج الـJSON، يتحقق منه، ويحسب |
| `diff` | keep/revert حسب نتيجة المقارنة الأعمى |
| `finish --skeptic` | متابعة skeptic للدور المتنازع: يأكّد أو يسحب الـregression، وبعدها keep أو revert |
| `status` | حالة كل دور في سطر |

`save` بيرجع **exit code 3** لو الرد ناقص/مش صالح → القرار يفضل **pending**، وممنوع الوكيل يخمّن السكور.

## المجلدات

```
.hillclimb/<screen>/
  config.json                    الشاشة + المعايير + الحالات التفاعلية + الميزانية
  discovered.json                العناصر التفاعلية المكتشفة من uiautomator
  picks.json                     اختيار المُحكِّم (A/B) لكل دور
  lint.json                      نتائج الفحص المجاني (suspects/info)
  review-summary.html            تقرير المقارنة الكاملة (Baseline 0 vs Final + Timeline)
  rounds/0/{prompt.md,reply.txt,verdict.json}
  rounds/1/{prompt-compare.md,reply.txt,compare-verdict.json,mapping.json}
  rounds/final/{prompt.md,reply.txt,verdict.json}
  shots/0/{light,dark}/{screen.png,state-*.png} + manifest.json
  shots/1/...
```
ضيف `.hillclimb/` للـ`.gitignore`.

## المراجع

| ملف | فيه إيه |
|---|---|
| `references/capture.md` | أوامر الالتقاط لكل منصة: adb، iOS simulator، واختبارات Flutter وgolden tests، ومسار تجهيز صور الـgolden بالظبط |
| `references/behavior-pass.md` | اللي الصور مش بتوريه: كيبورد، TalkBack، 320dp، text scale، RTL، شيتات مع الكيبورد |
| `references/reporting.md` | شكل التقرير |
| `references/unscored.md` | مسار من غير مُحكِّم: checklist تصميم Flutter عملي |

## ملاحظة مهمة

المُحكِّم موديل واحد → **رأي واحد**. ممكن يكرر نفس العمى في كل دور. عشان كده: `same` = revert، تعادل = revert، ووقفة إجبارية بعد دورتين خسارة ورا بعض. وكل تقرير لازم يذكر اسم المُحكِّم والجهاز.
