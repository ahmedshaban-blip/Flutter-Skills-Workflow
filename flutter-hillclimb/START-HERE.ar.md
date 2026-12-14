# ابدأ من هنا

## التركيب (مرة واحدة)

الـzip جواه `skills/flutter-hillclimb/`، ففكّه **جوه** `~/.gemini/config`:

```bash
mkdir -p ~/.gemini/config && cd ~/.gemini/config
unzip -o ~/Downloads/flutter-hillclimb.zip
```

بعدها اقفل الـIDE وافتحه، واسأل: `what skills are installed?` → لازم تشوف `flutter-hillclimb`.

## الاستخدام: أمر واحد

```bash
# مرة واحدة بس
~/.gemini/config/skills/flutter-hillclimb/hc-install.sh --alias
```

**أول مرة بس** (المعايير بتتفتكر بعد كده):

```bash
hc start --screen "Checkout" --criteria "clarity,layout,spacing"
```

**بعد كده، كل مرة تعدّل التصميم:**

```bash
hc start
```

## اللي هيحصل

`start` بيصوّر الشاشة لوحده، وبيجهّز البرومبت، وبعدين بيطبع لك **خطوة واحدة** بس:

```
--- ACTION REQUIRED from you (one step) ---
 1. Open a NEW chat in another model window.
 2. Attach the images listed above, and paste the prompt file named above.
 3. Save its whole reply to a file, then run:

    hc finish 1 reply-1.txt
```

تنسخ السطر الأخير وتشغّله بعد ما تحفظ الرد. خلاص — والسكربت بيكمّل لوحده:

- البيزلاين (دور 0) بياخد **سكور** مرة واحدة، وكل دور بعده **مقارنة أعمى A/B** واحدة بس — والسكربت بيكتب البرومبت ويطبع سطر واحد.
- `finish 1 --compare reply-1c.txt` → بيطبع **PASS (keep)** أو **FAIL (revert)**.
- في الآخر (اختياري): `hc start --label final` ثم `hc finish final reply-f.txt` لتقييم نهائي بالسكور على آخر نسخة محفوظة.

## تايه؟

```bash
hc next             # الأمر الواحد الجاي
hc status           # أنا فين
hc logs             # كل الأدوار والملاحظات المفتوحة
hc html --open      # شوف قبل/بعد في المتصفح
```

## اللي إنت بتعمله بإيدك (حاجة واحدة بس)

تحمل الرد من الشات وتحفظه في ملف. كل الباقي — التصوير، البرومبت، التحقق، الحساب، القرار — السكربت بيعمله.

## 3 قواعد

1. **ممنوع تدّي سكور** بنفسك. لو الرد ناقص → `PENDING`، تعيد السؤال وتشغّل نفس الأمر.
2. **نفس الجهاز في كل دور** (محاكي مع محاكي، موبايل مع موبايل).
3. **`same` أو تعادل = revert.** لازم يبان فرق حقيقي.

## أول مرة: هل المستخدم عنده شات تاني؟

لو مفيش، فيه `references/unscored.md` — checklist تصميم Flutter بدون أي تقييم.
