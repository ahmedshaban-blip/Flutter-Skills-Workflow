# تركيب السكيل في الـagents

السكيل عبارة عن فولدر فيه `SKILL.md`. أي agent بيقرا سكيلز بالشكل ده هيلاقيه
لما تحطه في مكانه الصح. والأهم إن `fp` يكون على الـPATH.

## Antigravity

```bash
cd flutter-pilot
./fp-install.sh --antigravity
```

بيحط الفولدر في:

```
~/.gemini/config/skills/flutter-pilot/
├── SKILL.md
├── references/
├── scripts/
├── packages/pilot_flutter/    ← الباكدج اللي setup-app بيستخدمه
└── ...
```

وبيعمل symlink لـ`fp` في `~/.local/bin/fp`. بعدها اعمل restart للـIDE أو
افتح session جديدة، واكتب للـagent: «استخدم skill اسمه flutter-pilot».

## Claude Code

```bash
./fp-install.sh --claude
```

المكان: `~/.claude/skills/flutter-pilot/`.

## جوه مشروع معيّن بس

```bash
./fp-install.sh --project ~/code/my_app
```

المكان: `~/code/my_app/.agents/skills/flutter-pilot/` — أحسن اختيار لو عايز
السكيل يمشي مع الريبو.

## أي agent تاني

الفولدر هو السكيل: حطّه في المكان اللي الـagent بيقرا منه سكيلز، أو الصق
`SKILL.md` في الـsystem prompt. وبس.

## fp على الـPATH

```bash
./fp-install.sh              # ~/.local/bin/fp -> الفولدر ده
export PATH="$HOME/.local/bin:$PATH"   # لو مش على الـPATH
fp --help
```

على ويندوز: استخدم `fp.cmd` من نفس الفولدر (بيجرّب `py -3` وبعده `python`)،
أو ضيف الفولدر للـPATH.

## تأكد إن كل حاجة تمام

```bash
./fp-install.sh --check
```

بيقولك: نسخة Python، مكان `marionette`، مكان `pilot_flutter`، وهل `fp` على
الـPATH.
