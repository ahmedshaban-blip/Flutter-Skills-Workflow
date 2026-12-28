# fp live check

- commit: 11ac7fe2b1eca290e5b186243536c0f717c4f97e
- run: https://github.com/ahmedshaban-blip/Flutter-Skills-Workflow/actions/runs/52212596739
- endpoint that drove the app: ws://127.0.0.1:39731/ucdgzK_y9V4=/ws
- candidates tried: 2
- fp snap per candidate:
    --- endpoint 1: fp snap | exit 1 | 141 chars | 224 ms
    --- endpoint 2: fp snap | exit 0 | 171 chars | 317 ms
- first failing fp command: --- endpoint 1: fp snap | exit 1 | 141 chars | 224 ms
- log lines: 134

## fp commands, one line each
```
--- endpoint 1: fp use | exit 0 | 40 chars | 43 ms
--- endpoint 1: fp snap | exit 1 | 141 chars | 224 ms
--- endpoint 2: fp use | exit 0 | 40 chars | -775 ms
--- endpoint 2: fp snap | exit 0 | 171 chars | 317 ms
--- fp use | exit 0 | 40 chars | 78 ms
--- fp snap | exit 0 | 171 chars | 252 ms
--- fp find | exit 0 | 33 chars | 40 ms
--- tap by selector | exit 0 | 128 chars | 707 ms
--- type by selector | exit 0 | 28 chars | 811 ms
--- fp run two steps | exit 0 | 168 chars | 700 ms
--- fp snap after run | exit 0 | 110 chars | 256 ms
--- test init | exit 0 | 890 chars | 43 ms
--- record start | exit 0 | 9 chars | 41 ms
--- back to the form | exit 0 | 125 chars | 749 ms
--- record step: submit | exit 0 | 120 chars | 472 ms
--- record stop | exit 0 | 73 chars | 43 ms
--- replay | exit 0 | 136 chars | 1393 ms
--- state | exit 0 | 73 chars | 44 ms
```
