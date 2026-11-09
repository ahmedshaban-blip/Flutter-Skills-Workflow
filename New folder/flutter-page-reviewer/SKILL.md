---
name: flutter-page-reviewer
description: >
  مراجعة شاملة لصفحة Flutter بدءاً من Widget محدد. استخدم هذه السكيل عندما يطلب المستخدم مراجعة
  صفحة Flutter أو Widget معين، أو عندما يذكر اسم Widget ويريد تحليل الأداء أو اكتشاف المشاكل.
  تشمل المراجعة: تتبع كل الملفات والـ Widgets المرتبطة، تحليل الـ state والـ data flow،
  اكتشاف مشاكل الأداء (unnecessary rebuilds, missing const, memory leaks...)،
  مشاكل الـ architecture وclean code، ومشاكل الـ Design Layout (responsiveness, overflow,
  hardcoded sizes, spacing consistency, missing MediaQuery/LayoutBuilder, font scaling,
  RTL support, accessibility). استخدمها دائماً عند أي ذكر لـ Flutter widget review,
  performance analysis, design review, layout issues, code review لكود Flutter،
  أو عند مشاركة كود Flutter وطلب تحسينه.
---

# Flutter Page Reviewer Skill

## الهدف
مراجعة صفحة Flutter كاملة بدءاً من Widget محدد، مع تتبع كل الـ imports والملفات المرتبطة،
وإخراج تقرير شامل مرتب حسب الأولوية.

---

## الخطوة 1 — تحديد نقطة البداية

عندما يعطيك المستخدم اسم الـ Widget أو الصفحة:

1. **ابحث عن ملف الـ Widget** في الكود المتاح أو اطلب من المستخدم مشاركته
2. **سجّل اسم الملف** (عادةً `snake_case.dart` مطابق لـ `PascalCase` Widget)
3. إذا لم يكن الكود متاحاً، اطلب من المستخدم مشاركة:
   - ملف الـ Widget الرئيسي
   - أي ملفات imports ظاهرة في أعلى الملف
   - ملفات الـ state/provider/bloc إن وُجدت

---

## الخطوة 2 — تتبع الـ Dependency Graph

بمجرد رؤية الكود، تتبع بشكل متسلسل:

```text
Widget الرئيسي
  └── imports → أي ملفات خارجية؟
  └── child widgets → هل هي custom widgets؟ ابحث عنها
  └── state management → Provider / BLoC / Riverpod / GetX / setState؟
  └── controllers → TextEditingController, ScrollController, AnimationController...
  └── async calls → Future, Stream, FutureBuilder, StreamBuilder
  └── data models → ما الـ models المستخدمة؟
```

**اطلب الملفات الناقصة** بشكل صريح قبل إكمال المراجعة إذا كانت مؤثرة.

---

## الخطوة 3 — قائمة المشاكل التي تبحث عنها

### 🔴 Critical — Performance Killers
- [ ] **Unnecessary rebuilds**: setState يعيد بناء widget كبير بدون سبب
- [ ] **Missing `const`**: widgets ثابتة بدون `const` keyword
- [ ] **Heavy logic in `build()`**: حسابات، sorting، filtering داخل build مباشرة
- [ ] **Memory leaks**: controllers غير مُغلقة في `dispose()`
- [ ] **Async/context issues**: استخدام `context` بعد `await` بدون `mounted` check

### 🟠 High — Architecture & State
- [ ] **Bad state placement**: state في مكان أعلى أو أسفل من اللازم
- [ ] **Misuse of builders**: FutureBuilder يعيد الـ Future في كل build
- [ ] **StatefulWidget بدون ضرورة**: يمكن أن يكون StatelessWidget
- [ ] **Business logic داخل UI**: API calls أو data transformations في الـ widget مباشرة

### 🟡 Medium — Rendering & Lists
- [ ] **Inefficient ListView**: استخدام `ListView` بدل `ListView.builder` للقوائم الكبيرة
- [ ] **Missing keys**: في dynamic lists بدون keys
- [ ] **Nested scroll issues**: SingleChildScrollView داخل Column داخل SingleChildScrollView
- [ ] **Expanded/Flexible misuse**: استخدامها خارج Row/Column

### 🟣 High — Design Layout Issues
- [ ] **Hardcoded sizes**: استخدام `width: 375` أو `height: 812` بدل `MediaQuery` أو `LayoutBuilder`
- [ ] **Overflow errors**: نصوص أو Rows بتتجاوز حدود الشاشة بدون `Flexible`/`Expanded`/`Overflow`
- [ ] **Non-responsive layout**: تصميم شغال على شاشة واحدة فقط، بيتكسر على أحجام تانية
- [ ] **Hardcoded font sizes**: استخدام `fontSize: 16` بدل scale-aware values أو `TextScaler`
- [ ] **Inconsistent spacing**: مسافات مختلفة بدون نظام ثابت (spacing tokens/constants)
- [ ] **Missing SafeArea**: محتوى بيتداخل مع status bar أو bottom navigation bar
- [ ] **Column/Row overflow**: Column داخل SingleChildScrollView بدون shrinkWrap أو العكس
- [ ] **RTL issues**: اتجاهات hardcoded بـ `left`/`right` بدل `start`/`end` (خصوصاً للعربية)
- [ ] **Image sizing problems**: صور بدون `fit` parameter أو بدون تحديد أبعاد واضحة
- [ ] **Missing constraints**: Container بدون constraints داخل Flex widget
- [ ] **Accessibility issues**: غياب `Semantics`، صور بدون `semanticLabel`، contrast منخفض
- [ ] **IntrinsicHeight/Width misuse**: استخدامها بشكل مبالغ فيه (أداؤها سيء جداً)
- [ ] **Nested Column/Row بدون ضرورة**: تداخل زائد في الـ layout يصعّب الصيانة

### 🔵 Low — Clean Code & Maintainability
- [ ] **Widget كبير جداً**: build method أكثر من 80-100 سطر → يحتاج تقسيم
- [ ] **Magic numbers**: أرقام hardcoded بدون constants
- [ ] **Naming conventions**: لا تتبع Flutter style guide
- [ ] **Dead code**: imports أو متغيرات غير مستخدمة

---

## الخطوة 4 — تنسيق الإخراج

أخرج النتيجة **دائماً** بالتنسيق التالي:

---

### 📋 1. Summary
وصف مختصر للصفحة (2-3 أسطر): ما الغرض منها، كيف تعمل، وما الانطباع العام عن جودة الكود.

**Overall Score**: X/10
**أكبر مشكلة**: [اسم المشكلة]

---

### 🗂️ 2. الملفات والـ Widgets المرتبطة

| الملف/Widget | الدور | مرتبط بـ |
|---|---|---|
| `main_widget.dart` | الـ Widget الرئيسي | — |
| `sub_widget.dart` | عرض البيانات | `main_widget.dart` |
| `provider.dart` | إدارة الـ state | كل الـ widgets |

---

### 🚨 3. المشاكل مرتبة حسب الخطورة

لكل مشكلة اذكر:
```text
[🔴/🟠/🟡/🔵] اسم المشكلة
الملف: `filename.dart` — السطر: X (أو المنطقة: build method / initState / ...)
المشكلة: وصف دقيق لما يحدث
التأثير: كيف يضر الأداء أو الكود
```

---

### ⚡ 4. Performance Findings

قسم مخصص للأداء فقط:

```text
Widget Tree Analysis:
- عدد الـ rebuilds المتوقعة عند كل setState: X widgets
- أكبر widget يُعاد بناؤه بدون ضرورة: [اسمه]

Memory:
- Controllers بدون dispose: [قائمة]
- Streams مفتوحة: [قائمة]

Build Method:
- سطور الـ build method: X سطر (الموصى به: < 80)
- عمليات ثقيلة داخل build: [قائمة]
```

---

### 🎨 5. Design Layout Findings

قسم مخصص لمشاكل الـ UI/Layout:

```text
Responsiveness:
- هل الـ layout يتعامل مع أحجام شاشات مختلفة؟ [نعم / لا / جزئياً]
- Hardcoded sizes موجودة في: [قائمة بالأماكن]
- بيستخدم MediaQuery/LayoutBuilder في: [قائمة] — ناقص في: [قائمة]

Overflow Risks:
- أماكن محتملة لـ overflow: [قائمة بالملف والسطر]
- Widgets بدون Flexible/Expanded في Rows ضيقة: [قائمة]

Spacing & Consistency:
- نظام spacing مستخدم؟ [constants / hardcoded / مختلط]
- inconsistencies لاحظتها: [قائمة]

RTL & Localization:
- استخدام left/right hardcoded: [نعم — الأماكن / لا]
- SafeArea موجودة؟ [نعم / لا / جزئياً]

Accessibility:
- Semantics labels: [موجودة / ناقصة في ...]
- صور بدون semanticLabel: [قائمة]
```

---

### 🏗️ 6. Refactoring Plan

خطة مرتبة بالأولوية:

```text
المرحلة 1 (فوري — أقل من ساعة):
  - الإصلاح 1
  - الإصلاح 2

المرحلة 2 (هذا الأسبوع):
  - الإصلاح 3
  - الإصلاح 4

المرحلة 3 (مستقبلاً):
  - تحسين architecture
  - إعادة هيكلة الـ state management
  - تطبيق نظام spacing/theming موحد
```

---

### 🎯 7. أهم 3 إصلاحات فورية

لكل إصلاح أعطِ **الكود قبل وبعد**:

**الإصلاح 1: [اسمه]**
```dart
// ❌ قبل
...

// ✅ بعد
...
```
**السبب**: لماذا هذا أهم إصلاح.

---

## قواعد مهمة

1. **لا تعطِ ملاحظات عامة** — كل ملاحظة يجب أن ترتبط بمكان محدد في الكود
2. **اذكر اسم الملف والسطر** أو المنطقة دائماً
3. **إذا الكود غير مكتمل** → اطلب الملفات الناقصة قبل إصدار الحكم النهائي
4. **قدّم الكود الصحيح** مع كل إصلاح مقترح، لا تكتفِ بالوصف
5. **الأولوية دائماً للأداء** ثم الـ Design Layout ثم الـ architecture ثم الـ clean code
6. **لمشاكل الـ layout**: وضّح هل المشكلة بتظهر على شاشات صغيرة فقط أم كل الأحجام

---

## مثال على طلب ناقص

إذا قال المستخدم: "راجع `HomeScreen`" بدون كود:

```text
عشان أقدر أراجع HomeScreen بشكل كامل، محتاج منك:

1. محتوى ملف `home_screen.dart`
2. أي ملفات ظاهرة في الـ imports (خصوصاً state management أو custom widgets)
3. لو في BLoC/Provider/Controller مرتبط، شاركه برضو

شاركهم وهبدأ المراجعة فوراً.
```
