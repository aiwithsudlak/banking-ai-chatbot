"""Command-line entry points for the local banking chatbot demo."""

import argparse
import json
from collections.abc import Sequence
from dataclasses import asdict
from pathlib import Path


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="lala-chatbot-v3")
    commands = parser.add_subparsers(dest="command", required=True)

    api = commands.add_parser("api", help="Start the public API gateway.")
    api.add_argument("--host", default="127.0.0.1")
    api.add_argument("--port", type=int, default=8000)

    chat = commands.add_parser("chat-service", help="Start the internal chat service.")
    chat.add_argument("--host", default="127.0.0.1")
    chat.add_argument("--port", type=int, default=8002)

    ingest = commands.add_parser("ingest", help="Index the Markdown knowledge base.")
    ingest.add_argument("--knowledge-base", type=Path)

    retail_ingest = commands.add_parser(
        "ingest-retail-data",
        help="Ingest the synthetic retail banking CSV files into SQLite.",
    )
    retail_ingest.add_argument("--csv-directory", type=Path)

    return parser


def main(argv: Sequence[str] | None = None) -> None:
    args = _build_parser().parse_args(argv)

    if args.command == "ingest":
        from .rag.ingestion.pipeline import run_ingestion

        report = run_ingestion(knowledge_base_dir=args.knowledge_base)
        print(json.dumps(asdict(report), indent=2))
        if report.failed_count:
            raise SystemExit(1)
        return

    if args.command == "ingest-retail-data":
        from .customer_data.database import (
            DEFAULT_CSV_DIRECTORY,
            DEFAULT_CUSTOMER_DATABASE,
            RetailBankingDatabase,
        )

        csv_directory = args.csv_directory or DEFAULT_CSV_DIRECTORY
        counts = RetailBankingDatabase(DEFAULT_CUSTOMER_DATABASE).ingest_csv_directory(
            csv_directory
        )
        print(
            json.dumps(
                {
                    "database": str(DEFAULT_CUSTOMER_DATABASE),
                    "counts": counts,
                },
                indent=2,
            )
        )
        return

    import uvicorn

    application = (
        "lala_chatbot_v3.api.app:app"
        if args.command == "api"
        else "lala_chatbot_v3.chat_service.app:app"
    )
    uvicorn.run(application, host=args.host, port=args.port)
