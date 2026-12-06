from pathlib import Path

import typer

from recon.engine import load_csv, reconcile, summarize

app = typer.Typer(add_completion=False)


@app.command()
def main(
    file_a: Path = typer.Argument(..., help="First CSV, for example your store orders"),
    file_b: Path = typer.Argument(..., help="Second CSV, for example your fulfillment records"),
    key: str = typer.Option("order_id", help="Column that identifies each record"),
    value: str = typer.Option("order_total", help="Column with the dollar amount"),
    details: bool = typer.Option(False, "--details", help="Also list the problem records"),
):
    for f in (file_a, file_b):
        if not f.exists():
            typer.echo(f"File not found: {f}", err=True)
            raise typer.Exit(1)

    a = load_csv(file_a, key)
    b = load_csv(file_b, key)

    for f, df in ((file_a, a), (file_b, b)):
        for col in (key, value):
            if col not in df.columns:
                typer.echo(f"{f.name} has no column named '{col}'. Columns found: {list(df.columns)}", err=True)
                raise typer.Exit(1)

    try:
        result = reconcile(a, b, key, value, a_label=file_a.name, b_label=file_b.name)
    except ValueError as e:
        typer.echo(f"Problem with the data: {e}", err=True)
        raise typer.Exit(1)

    typer.echo(summarize(result, file_a.name, file_b.name))

    if details:
        typer.echo(f"\nIn {file_a.name} but not {file_b.name}:")
        typer.echo(result.only_in_a.to_string(index=False))
        typer.echo(f"\nIn {file_b.name} but not {file_a.name}:")
        typer.echo(result.only_in_b.to_string(index=False))
        typer.echo("\nAmounts that disagree:")
        typer.echo(result.amount_mismatches.to_string(index=False))
