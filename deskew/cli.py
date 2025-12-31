from pathlib import Path

import shutil
import click

from deskew.core import deskew


@click.command()
@click.argument("pdf", type=click.Path(exists=True, dir_okay=False, path_type=Path))
@click.argument("output", type=click.Path(dir_okay=False, path_type=Path))
@click.option("--page-from", type=int, default=0, show_default=True)
@click.option("--vertical", is_flag=True)
@click.option("--backup", is_flag=True, default=False)
def main(pdf: Path, output: Path, page_from: int, vertical: bool, backup: bool) -> None:
    if output.exists():
        click.confirm(
            f"{output} は既に存在します。上書きしますか？",
            default=False,
            abort=True,
        )

    if backup:
        shutil.copy(pdf, output)
        output, pdf = pdf, output

    deskew(pdf, output_path=output, page_from=page_from, vertical=vertical)


if __name__ == "__main__":
    main()
