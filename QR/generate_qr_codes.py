#!/usr/bin/env python3
"""
Utility script to generate QR codes that include the table identifier in a web URL.
"""

from __future__ import annotations

import argparse
import csv
from datetime import datetime
from pathlib import Path
from typing import Iterable, List
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse

try:
    import qrcode
except ImportError as exc:  # pragma: no cover - dependency missing
    raise SystemExit(
        "Missing dependency 'qrcode'. Install it first with `pip install qrcode[pil]`."
    ) from exc


def parse_range_expression(expression: str) -> List[str]:
    """
    Expand a comma separated string of numbers and ranges into a list of string IDs.

    Example inputs::
        "1-3, 5" -> ["1", "2", "3", "5"]
        "10"     -> ["10"]
    """
    ids: List[str] = []
    for chunk in expression.split(","):
        item = chunk.strip()
        if not item:
            continue
        if "-" in item:
            start_text, end_text = item.split("-", 1)
            try:
                start = int(start_text)
                end = int(end_text)
            except ValueError as err:
                raise argparse.ArgumentTypeError(
                    f"Invalid numeric range '{item}'. Expected format like '1-5'."
                ) from err
            if end < start:
                raise argparse.ArgumentTypeError(
                    f"Range '{item}' has the end smaller than the start."
                )
            ids.extend(str(value) for value in range(start, end + 1))
        else:
            try:
                ids.append(str(int(item)))
            except ValueError as err:
                raise argparse.ArgumentTypeError(
                    f"Invalid table identifier '{item}'. Provide integers or ranges."
                ) from err
    if not ids:
        raise argparse.ArgumentTypeError("No valid table identifiers were parsed.")
    return ids


def build_target_url(base_url: str, param_name: str, table_id: str) -> str:
    """
    Inject the table ID into the provided base URL using the given parameter name.
    Existing query parameters are preserved.
    """
    parsed = urlparse(base_url)
    if not parsed.scheme or not parsed.netloc:
        raise ValueError(
            f"Base URL '{base_url}' is invalid. Include the scheme (e.g. https://example.com)."
        )

    query = dict(parse_qsl(parsed.query, keep_blank_values=True))
    query[param_name] = table_id
    encoded_query = urlencode(query)
    return urlunparse(
        (parsed.scheme, parsed.netloc, parsed.path, parsed.params, encoded_query, parsed.fragment)
    )


def ensure_output_directory(output_dir: Path) -> Path:
    output_dir.mkdir(parents=True, exist_ok=True)
    return output_dir


def write_manifest(manifest_path: Path, rows: Iterable[dict]) -> None:
    with manifest_path.open("w", newline="", encoding="utf-8") as csv_file:
        writer = csv.DictWriter(csv_file, fieldnames=["table_id", "url", "file"])
        writer.writeheader()
        for row in rows:
            writer.writerow(row)


def generate_qr_codes(args: argparse.Namespace) -> None:
    if args.count is not None:
        if args.count <= 0:
            raise ValueError("`--count` must be greater than zero.")
        start = args.start_from
        table_ids = [str(start + offset) for offset in range(args.count)]
    else:
        table_ids = parse_range_expression(args.tables)

    output_dir = ensure_output_directory(
        Path(args.output_dir)
        if args.output_dir
        else Path(__file__).parent.joinpath("generated")
    )

    manifest_rows = []
    timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")

    for table_id in table_ids:
        label = f"{args.label_prefix}{table_id}"
        url = build_target_url(args.base_url, args.param_name, label)
        filename = args.filename_template.format(id=label, table=label, ts=timestamp)
        output_path = output_dir / filename

        qr = qrcode.QRCode(
            version=None,
            error_correction=qrcode.constants.ERROR_CORRECT_M,
            box_size=args.box_size,
            border=args.border,
        )
        qr.add_data(url)
        qr.make(fit=True)
        image = qr.make_image(fill_color=args.fill_color, back_color=args.background_color)
        image.save(output_path)

        manifest_rows.append({"table_id": label, "url": url, "file": output_path.name})

    if not args.no_manifest:
        manifest_path = output_dir / "manifest.csv"
        write_manifest(manifest_path, manifest_rows)

    print(f"Created {len(table_ids)} QR codes in '{output_dir}'.")
    if not args.no_manifest:
        print(f"Manifest written to '{manifest_path}'.")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Generate QR codes for restaurant tables linking to your web app."
    )
    parser.add_argument(
        "--base-url",
        required=True,
        help="Landing page URL users should open after scanning (e.g. https://example.com/order).",
    )
    parser.add_argument(
        "--param-name",
        default="table",
        help="Query parameter name used to include the table identifier (default: table).",
    )
    parser.add_argument(
        "--label-prefix",
        default="",
        help="Optional prefix that is added to every table identifier for the URL and filename.",
    )
    parser.add_argument(
        "--output-dir",
        default=None,
        help="Where to store the generated QR images (default: ./QR/generated).",
    )
    parser.add_argument(
        "--filename-template",
        default="table_{id}.png",
        help="Filename template. Available variables: {id}, {table}, {ts}. Default: table_{id}.png",
    )
    parser.add_argument(
        "--fill-color",
        default="black",
        help="Foreground color for the QR code (default: black).",
    )
    parser.add_argument(
        "--background-color",
        default="white",
        help="Background color for the QR code (default: white).",
    )
    parser.add_argument(
        "--box-size",
        type=int,
        default=10,
        help="Pixel size of each QR module (default: 10).",
    )
    parser.add_argument(
        "--border",
        type=int,
        default=4,
        help="Border size in modules (default: 4).",
    )
    parser.add_argument(
        "--no-manifest",
        action="store_true",
        help="Skip writing the manifest.csv file.",
    )

    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument(
        "--tables",
        help="Comma separated list or ranges of table numbers. Example: 1-10,15.",
    )
    group.add_argument(
        "--count",
        type=int,
        help="Total number of tables (starting from `--start-from`, default 1).",
    )

    parser.add_argument(
        "--start-from",
        type=int,
        default=1,
        help="Starting number when using --count (default: 1).",
    )

    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()
    generate_qr_codes(args)


if __name__ == "__main__":  # pragma: no cover - CLI entry point
    main()
