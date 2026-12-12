# dur-parse

Parse human duration strings into seconds.

Each non-empty, non-comment line is a duration such as `45s`, `1m30s`,
`2h15m`, `1d2h`, `250ms`, or `1.5h`. Units are `ms`, `s`, `m`, `h`, and
`d`, and may be combined. A bare number is treated as seconds. Spaces
are ignored and units are case-insensitive. A unit may not be repeated
on the same line. Parsed rows are printed with the seconds value and a
normalized `d/h/m/s` form. A JSON summary is printed to stderr. The
process exits 1 when any line cannot be parsed.

Standard library only. Requires Python 3.

## How to run

Parse a list of step durations:

```bash
python3 dur_parse.py samples/durations.txt
```

Run the tests:

```bash
python3 -m unittest -v
```

## Example output

From a real run of

`python3 dur_parse.py samples/durations.txt`.

The JSON summary is written to stderr; the table is written to stdout.
The exit code is 1 because line 10, `later`, is not a duration. The
other eight lines parse, and their seconds add up to 118125.25.

```
{
  "durations": "samples/durations.txt",
  "lines": 9,
  "parsed": 8,
  "unparsed": 1,
  "total_seconds": 118125.25,
  "ok": false
}
line  input  seconds  normalized  parsed
2     45s    45       45s         yes   
3     1m30s  90       1m30s       yes   
4     2h15m  8100     2h15m0s     yes   
5     1d2h   93600    1d2h0m0s    yes   
6     90     90       1m30s       yes   
7     3h     10800    3h0m0s      yes   
8     250ms  0.25     0.25s       yes   
9     1.5h   5400     1h30m0s     yes   
10    later                       no    
```
