# OpaVote voting slip generator

Generate a print-ready PDF with 16 slips per A4 page in two columns of eight. Each slip includes the election title, a voter code, the shared OpaVote code-entry URL, and a QR code that opens the ballot with that voter’s code already supplied.

## Usage

Save the codes issued by OpaVote in a plain UTF-8 text file, one code per line. With [uv](https://docs.astral.sh/uv/) installed, run this from the repository directory with your actual title and election URL.

```sh
uv run voter_slips.py \
  --title "Committee Election" \
  --url "https://opavote.com/code/1234567890" \
  --codes codes.txt \
  --output voter-slips.pdf
```

Print on A4 at actual size and cut along the grid lines. Keep your voter code file and generated PDFs private. Each QR link contains a voting code.
