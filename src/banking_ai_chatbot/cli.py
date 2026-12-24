"""Command-line entry point for the Lala Bank V1 API."""

import argparse
from typing import Sequence


def main(argv: Sequence[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="banking-ai-chatbot")
    commands = parser.add_subparsers(dest="command", required=True)
    api = commands.add_parser("api", help="Start the V1 API.")
    api.add_argument("--host", default="127.0.0.1")
    api.add_argument("--port", type=int, default=8000)
    args = parser.parse_args(argv)

    import uvicorn

    uvicorn.run("banking_ai_chatbot.api.app:app", host=args.host, port=args.port)
