# The proof, reproducible

`known.html` is a page whose values are exact: 390x844, 16px page padding,
12px gaps, a 12px radius, a 1px border, 20/16/13 type, four exact colours.
`truth.json` is those values written by hand, independently of any measurement.
`wrong.html` is the same page built wrong: 12px padding, 18px heading, 8px
radius, one colour off by 8.

```sh
node ../../scripts/dom.js --url "file://$PWD/known.html" --viewport 390x844 --dpr 3 \
  --screen known --out /tmp/known.dom.json
wspec measure --in /tmp/known.dom.json --from dom --screen known --out /tmp/known.spec.json
wspec diff truth.json /tmp/known.spec.json          # no differences, exit 0
wspec diff truth.json measured-wrong.json           # 25 hard findings, exit 1
```

`measured.json` and `measured-wrong.json` are the specs from the run that
produced the numbers in the skill's report, kept so a change to the measurer
can be compared against them.
