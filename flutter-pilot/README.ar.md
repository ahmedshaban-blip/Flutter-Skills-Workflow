# flutter-pilot

سكيل بيخلي أي agent يشغّل تطبيق Flutter شغّال (debug) من التيرمنال: يشوف
الشاشة، يضغط، يكتب في الحقول، يسحب، يرجع، ويدوس مفاتيح — بأقل تكلفة توكنز.
الأمر كله `fp`، وبيطبع الشاشة سطور مرقّمة وبعد كل حركة اللي اتغيّر بس.

## التنصيب

تلات طرق. الأولى هي اللي تستخدمها.

**١. السكربت، من جوه الريبو بعد الـclone (المفضّلة).**

```bash
git clone https://github.com/ahmedshaban-blip/flutter-pilot
cd flutter-pilot
./fp-install.sh --antigravity      # أو --claude، أو --project ~/code/my_app
./fp-install.sh --check
```

بينقل السكيل كله **ومعاه `packages/pilot_flutter`**، وده اللي `fp setup-app`
محتاجه، وبيحط `fp` على الـPATH.

**٢. `gh skill install` (الطريقة العامة).**

```bash
gh skill install ahmedshaban-blip/flutter-pilot SKILL.md --agent antigravity
```

يتطلب GitHub CLI 2.90.0 أو أحدث؛ و`gh skill` ما زال في المعاينة العامة.

`SKILL.md` في الريبو ده في الروت مش جوه `skills/`، فالوسيط `SKILL.md` هو اللي
بيوجّه الـCLI ليه. لكن مش مضمون إنه ينقل `packages/` معاه: لو نقل فولدر
السكيل بس، `fp setup-app` مش هيلاقي الباكدج. `./fp-install.sh --check`
بيقولك على طول: `pilot_flutter: MISSING`. لو حصل كده استخدم الطريقة الأولى.

**٣. يدوي.** انقل الفولدر اللي فيه `SKILL.md` لمكان السكيلز
(`~/.gemini/config/skills/flutter-pilot/` لـAntigravity، `~/.claude/skills/`
لـClaude Code، أو `.agents/skills/` جوه المشروع)، واتأكد إن `packages/`
موجود جواه.

## تجهيز التطبيق مرة واحدة

```bash
cd ~/code/my_app
fp setup-app .
```

بيضيف `pilot_flutter` كـpath dependency ويظبّط `main()` جوه `kDebugMode`،
وبيطبع كل تغيير عمله، وبيقول `ok` لأي حاجة موجودة صح. بعدها `flutter pub get`.

## كل جلسة

```bash
flutter run                        # خد الـVM service URI اللي بيطبعه
fp use http://127.0.0.1:8181/AbC=/
fp snap
```

وبعدها `fp tap #3`، `fp type #4 "a@b.io"`، `fp run "tap #3; type #4 hi"`.
الصفحة اللي الـagent بيقراها هي `SKILL.md` (١٢٤ سطر).

## الاختبارات، لما يطلبها بس

```bash
fp test init . --patrol-source pub   # مرة لكل تطبيق، ويسأل fork ولا pub
fp test record login                 # بعدها التدفق، حركة واحدة في كل أمر
fp test stop && fp test gen login && fp test run login
```

التفاصيل كلها في `references/patrol.md`: قواعد التسجيل، جدول تحويل الـselector
لفايندر، شكل الملف اللي بيتولّد، والأخطاء.

## التكلفة

على شاشة حقيقية فيها ٤٦ عنصر: `marionette` الافتراضي ٨١١٣ حرف،
`--compaction=compact` ٣٧٥١، `fp snap` ٧٨٠، وكل حركة بعده ~١٠٧. الطريقة
والأرقام كلها في `references/token-budget.md`.

## الملفات

- `SKILL.md` اللي الـagent بيقراه، و`START-HERE.ar.md` أول تشغيل،
  و`INSTALL-ANTIGRAVITY.ar.md` التركيب.
- `scripts/flutter_pilot.py` الأمر `fp` كله، Python 3 stdlib بس، ومعاه
  `fp` و`fp.cmd` و`fp-install.sh`.
- `references/` تجهيز التطبيق، كل flag، تدفق الاختبار، الأخطاء، والأرقام
  المقاسة. و`assets/session-prompt.md` برومبت جاهز للـagent.
- `test/` ٧٨ تست، مفيش تطبيق ولا جهاز مطلوب.
- `packages/pilot_flutter/` باكدج التطبيق: فورك معاد التسمية من
  `marionette_flutter` 1.1.0 بتاع LeanCode (Apache-2.0، شوف `NOTICE`)،
  بنفس أسماء الـVM extensions ونفس الـwire format، فـ`marionette_cli`
  بيشتغل معاه زي الأصل. ومعاه `test/` و`example/` بتوعه.

## الحدود

- debug أو profile بس. الـrelease مفيهوش VM service.
- widgets بتاعة Flutter بس. النوافذ النظامية والكيبورد والإشعارات وwebview
  برّه الشجرة: استخدم الـnative lane بتاع marionette.
- `pilot_flutter` مش منشور على pub.dev؛ التطبيق بيشاور عليه بـpath.

السكيل ده بتاعك. الكود المنسوخ من LeanCode تحت Apache-2.0.
