## Install

```sh
uv tool install -e .
```

To update after source changes:

```sh
uv tool install -e --force .
```

## Usage

```sh
deskew-pdf input.pdf output.pdf --page-from 39 --vertical
```

Options:
- `--page-from`: first page number to process (1-based). Pages before this are copied as-is.
- `--vertical`: use vertical writing mode (column projection).
