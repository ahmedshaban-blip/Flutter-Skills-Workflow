# ابدأ من هنا

## 1. نزّل الـCLI

```bash
dart pub global activate marionette_cli
marionette --help        # لو ظهر، تمام
```

لو `marionette` مش موجود بعد التنصيب، ضيف `~/.pub-cache/bin` للـPATH.

## 2. جهّز التطبيق بأمر واحد

```bash
cd ~/code/my_app
fp setup-app .           # أو: fp setup-app ~/code/my_app
```

هيطبع سطر لكل حاجة:

```
pubspec.yaml: added (pilot_flutter -> ../../flutter-pilot/packages/pilot_flutter)
lib/main.dart: added (added the kDebugMode PilotBinding block at the top of main(); added the pilot_flutter import)
setup-app: 2 files changed
next: flutter pub get
```

- `ok` معناها موجود صح ومتلمسش.
- `added` معناها كانت ناقصة واتضافت، وفوقها الـdiff.
- `warn` معناها موجودة بشكل تاني (مثلاً `main()` فيه binding تاني) ومحتاجة
  إيدك، والملف اتساب زي ما هو.

عايز تشوف قبل ما تتغيّر أي حاجة؟ `fp setup-app . --dry-run`.

بعدها `flutter pub get`، وبعد أي تغيير في `main()` اعمل **hot restart** مش
hot reload (الـ`main()` مش بيتررّج بالـreload).

## 3. شغّل التطبيق ووصّل الـfp

```bash
flutter run
# بيطبع حاجة زي: http://127.0.0.1:8181/AbC=/
fp use http://127.0.0.1:8181/AbC=/
fp snap
```

شوفت سطور مرقّمة؟ خلصت. لو الشاشة فاضية أو ناقصة عناصر كتير، التطبيق فيه
design system محتاج `PilotConfiguration` — `references/setup.md` خطوة 3.

## 4. أول حركة

```bash
fp tap #3
```

بيطبع:

```
ok #3
- #8 Text "Static tile"
+ #22 Text "Primary tapped"
~ #1 Text key=last_action "Last action: Primary"
```

`-` اختفى، `+` ظهر، `~` اتغيّر، و`=` معناها مفيش حاجة اتغيرت. لو الشاشة
اتغيّرت كلها بيطبع `full N` وبعدها الشاشة الجديدة.

عايز تشوف رسالة marionette الأصلية؟ `fp tap #3 --verbose`.

## 5. خطوات كتير مرة واحدة

```bash
fp run "tap #3; type #4 ahmed@x.io; key enter"
```

بيطبع `ok` لكل خطوة وبعدهم diff واحد للشاشة اللي بدأت منها. ولو محتاج
تقرا الشاشة الجديدة في النص: `fp run "tap #3; snap; tap #12"`.

## 6. القواعد اللي بتخلّيه رخيص

1. حركة واحدة في كل أمر، وبعدها متعملش `snap` تاني — الأمر رجّع التغيير.
2. عارف تسلسل الخطوات؟ `fp run`.
3. `snap` في الأول، وبعد كده بس لو شفت `full` أو رفض ref.
4. متستخدمش `--raw` غير لو في سطر غريب.
5. متطبعش الشاشة للـuser؛ قول عملت إيه في سطر.

## 7. لو طلب منك test

```bash
fp test init .            # مرة واحدة لكل تطبيق
fp test record login      # ابدأ التسجيل
fp snap                   # اعمل التدفق الحقيقي، حركة واحدة في كل أمر
fp tap #4
fp type #5 "ahmed@x.io"
fp test stop
fp test gen login
fp test run login         # pass login (37s)  أو  fail login (41s): <السبب>
```

`fp test init` بيقولك `ok` لكل حاجة موجودة صح، و`added` لكل حاجة ضافها،
و`warn` لأي حاجة محتاجة إيدك — ومبيغيّرش أي حاجة شغالة. ولو `patrol` مش
منصّب، بيقولك الأمر الواحد اللي تنصّبه بيه.

متشغّلش أي حاجة من دي من نفسك: هو بس اللي بيطلب الـtest.

## 8. للـagent

افتح `assets/session-prompt.md` وخد البرومبت الجاهز، غيّر فيه الـURI والهدف،
وابعته في أول الجلسة.
