# التركيب في Antigravity

## الطريقة الصح: فك الضغط جوه `~/.gemini/config`

الملف المضغوط جواه فولدر اسمه `skills/`، فلما تفكّه في المكان الصح، النتيجة بتبقى:

```
~/.gemini/config/
└── skills/
    └── flutter-hillclimb/
        ├── SKILL.md          ← لازم يكون هنا مباشرةً
        ├── scripts/
        ├── assets/
        └── references/
```

### ماك / لينكس

```bash
mkdir -p ~/.gemini/config
cd ~/.gemini/config
unzip -o ~/Downloads/flutter-hillclimb.zip
ls ~/.gemini/config/skills/flutter-hillclimb/SKILL.md    # لازم يظهر الملف
```

### ويندوز (PowerShell)

```powershell
New-Item -ItemType Directory -Force "$env:USERPROFILE\.gemini\config" | Out-Null
Expand-Archive -Force "$env:USERPROFILE\Downloads\flutter-hillclimb.zip" "$env:USERPROFILE\.gemini\config"
Test-Path "$env:USERPROFILE\.gemini\config\skills\flutter-hillclimb\SKILL.md"   # لازم True
```

### ويندوز (Git Bash)

```bash
mkdir -p ~/.gemini/config && cd ~/.gemini/config
unzip -o ~/Downloads/flutter-hillclimb.zip
```

## بعد فك الضغط

1. **اقفل الـIDE وافتحه تاني** (أو ابدأ session جديد). Antigravity بيقرا الـskills عند بداية الـsession.
2. من **Customizations** في الشريط الجانبي للـagent، لازم تشوف `flutter-hillclimb`.
3. جرب تكتب في الشات: `what skills are installed?` أو `/flutter-hillclimb`

## تحذير: الأخطاء الشائعة

| الغلطة | النتيجة |
|---|---|
| فك الضغط في `~/.gemini/config/skills/` | هتبقى `skills/skills/flutter-hillclimb` ❌ |
| فك الضغط في الـhome وبعدين نسخ الفولدر لوحده | بيفقد `scripts/` و`assets` ❌ |
| فك الضغط بمكان الـskill جوّه فولدر تاني | Antigravity بيدوّر **مستوى واحد** بس جوه `skills/` ❌ |

الفحص السريع: لازم `SKILL.md` يكون **مباشرة** جوه `skills/flutter-hillclimb/`.

## لو عايزها لمشروع واحد بس (بدل الـglobal)

```bash
cd /path/to/your/flutter/project
mkdir -p .agents/skills
unzip -o ~/Downloads/flutter-hillclimb.zip -d /tmp/fh
mv /tmp/fh/skills/flutter-hillclimb .agents/skills/
```

## تشغيل السكربت بعد التركيب

```bash
H="python3 ~/.gemini/config/skills/flutter-hillclimb/scripts/hillclimb.py"
$H --help
```

المتطلبات: Python 3.9+ · `adb` على الـPATH (لو هتلتقط من أندرويد) · Pillow مطلوب للـscroll capture المظبوط (0px overlap + stitch)؛ من غيره الـscroll تقريبي والسكربت بيطبع `APPROXIMATE_SCROLL` وقت التصوير. التركيب: `python3 -m pip install Pillow`.

عايز تحطها في المشروع بدل الـglobal؟ استخدم `.agents/skills/` زي فوق.
