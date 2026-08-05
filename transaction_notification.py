#!/usr/bin/env python3
"""
Send transaction notifications via Zotok standard WhatsApp templates.

Supports: invoice, credit note, debit note, payment receipt, ledger statement.

Each transaction type maps to a template definition in templates/*.json.
Template names and body parameters are placeholders until confirmed with Zotok.

Usage:
  python transaction_notification.py --auth-only
  python transaction_notification.py --send --type invoice --pdf invoice.pdf
  python transaction_notification.py --list-types

API reference:
  https://api.zotok.ai/integrations/developer/introduction
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from typing import Any

import requests

from zotok.client import ZotokClient

# Folder holding one JSON file per transaction type (invoice.json, etc.)
TEMPLATES_DIR = Path(__file__).resolve().parent / "templates"

# Minimal valid PDF for local testing when no file is provided.
MINIMAL_PDF = b"""%PDF-1.4
1 0 obj<</Type/Catalog/Pages 2 0 R>>endobj
2 0 obj<</Type/Pages/Kids[3 0 R]/Count 1>>endobj
3 0 obj<</Type/Page/MediaBox[0 0 612 792]/Parent 2 0 R>>endobj
xref
0 4
0000000000 65535 f
0000000009 00000 n
0000000052 00000 n
0000000101 00000 n
trailer<</Size 4/Root 1 0 R>>
startxref
178
%%EOF"""


def load_dotenv(path: Path = Path(".env")) -> None:
    if not path.is_file():
        return
    for line in path.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        os.environ.setdefault(key.strip(), value.strip())


def list_templates() -> list[str]:
    """Return available transaction types (one JSON file per type in templates/)."""
    return sorted(p.stem for p in TEMPLATES_DIR.glob("*.json"))


def load_template(transaction_type: str) -> dict[str, Any]:
    """Load templates/<transaction_type>.json (template name, language, body params)."""
    path = TEMPLATES_DIR / f"{transaction_type}.json"
    if not path.is_file():
        available = ", ".join(list_templates()) or "(none)"
        raise FileNotFoundError(
            f"Unknown transaction type '{transaction_type}'. Available: {available}"
        )
    return json.loads(path.read_text())


def build_template_payload(
    *,
    template_name: str,
    template_language: str,
    customer_code: str | None,
    phone: str | None,
    body_params: list[str],
    pdf_filename: str | None = None,
    has_document_header: bool = False,
) -> dict:
    """Build the JSON payload for POST /v1/message."""
    components: list[dict] = []

    if has_document_header:
        if not pdf_filename:
            raise ValueError("pdf_filename is required when the template has a document header")
        components.append(
            {
                "type": "HEADER",
                "parameters": [
                    {
                        "type": "document",
                        "document": {"filename": pdf_filename},
                    }
                ],
            }
        )

    if body_params:
        components.append(
            {
                "type": "BODY",
                "parameters": [{"type": "text", "text": value} for value in body_params],
            }
        )

    payload: dict = {
        "template": {
            "name": template_name,
            "language": template_language,
            "components": components,
        },
    }

    if customer_code:
        payload["customerCode"] = customer_code
    elif phone:
        payload["phone"] = phone
    else:
        raise ValueError("Provide customer_code or phone")

    return payload


def _recipient(
    customer_code: str | None,
    phone: str | None,
) -> tuple[str | None, str | None]:
    if customer_code:
        return customer_code, None
    if phone:
        return None, phone
    raise ValueError("Provide customer_code or phone")


def _send_notification(
    client: ZotokClient,
    token: str,
    *,
    transaction_type: str,
    customer_code: str | None,
    phone: str | None,
    pdf_bytes: bytes,
    pdf_filename: str,
    body_params: list[str],
) -> requests.Response:
    template = load_template(transaction_type)
    has_document_header = template.get("header", {}).get("type") == "document"

    payload = build_template_payload(
        template_name=template["template_name"],
        template_language=template.get("language", "en"),
        customer_code=customer_code,
        phone=phone,
        body_params=body_params,
        pdf_filename=pdf_filename if has_document_header else None,
        has_document_header=has_document_header,
    )

    return client.send_template_message(
        token,
        payload,
        pdf_bytes=pdf_bytes if has_document_header else None,
        pdf_filename=pdf_filename if has_document_header else None,
    )


def send_invoice_notification(
    client: ZotokClient,
    token: str,
    *,
    customer_code: str | None = None,
    phone: str | None = None,
    pdf_bytes: bytes,
    pdf_filename: str,
    invoice_number: str,
    invoice_date: str,
    invoice_amount: str,
    due_date: str,
) -> requests.Response:
    """Send invoice-ready WhatsApp notification with PDF header."""
    cc, ph = _recipient(customer_code, phone)
    return _send_notification(
        client,
        token,
        transaction_type="invoice",
        customer_code=cc,
        phone=ph,
        pdf_bytes=pdf_bytes,
        pdf_filename=pdf_filename,
        body_params=[invoice_number, invoice_date, invoice_amount, due_date],
    )


def send_credit_note_notification(
    client: ZotokClient,
    token: str,
    *,
    customer_code: str | None = None,
    phone: str | None = None,
    pdf_bytes: bytes,
    pdf_filename: str,
    credit_note_number: str,
    credit_note_date: str,
    credit_amount: str,
    reason: str,
) -> requests.Response:
    """Send credit note WhatsApp notification with PDF header."""
    cc, ph = _recipient(customer_code, phone)
    return _send_notification(
        client,
        token,
        transaction_type="credit_note",
        customer_code=cc,
        phone=ph,
        pdf_bytes=pdf_bytes,
        pdf_filename=pdf_filename,
        body_params=[credit_note_number, credit_note_date, credit_amount, reason],
    )


def send_debit_note_notification(
    client: ZotokClient,
    token: str,
    *,
    customer_code: str | None = None,
    phone: str | None = None,
    pdf_bytes: bytes,
    pdf_filename: str,
    debit_note_number: str,
    debit_note_date: str,
    debit_amount: str,
    reason: str,
) -> requests.Response:
    """Send debit note WhatsApp notification with PDF header."""
    cc, ph = _recipient(customer_code, phone)
    return _send_notification(
        client,
        token,
        transaction_type="debit_note",
        customer_code=cc,
        phone=ph,
        pdf_bytes=pdf_bytes,
        pdf_filename=pdf_filename,
        body_params=[debit_note_number, debit_note_date, debit_amount, reason],
    )


def send_payment_receipt_notification(
    client: ZotokClient,
    token: str,
    *,
    customer_code: str | None = None,
    phone: str | None = None,
    pdf_bytes: bytes,
    pdf_filename: str,
    receipt_number: str,
    payment_date: str,
    payment_amount: str,
    payment_mode: str,
) -> requests.Response:
    """Send payment receipt WhatsApp notification with PDF header."""
    cc, ph = _recipient(customer_code, phone)
    return _send_notification(
        client,
        token,
        transaction_type="payment_receipt",
        customer_code=cc,
        phone=ph,
        pdf_bytes=pdf_bytes,
        pdf_filename=pdf_filename,
        body_params=[receipt_number, payment_date, payment_amount, payment_mode],
    )


def send_ledger_statement_notification(
    client: ZotokClient,
    token: str,
    *,
    customer_code: str | None = None,
    phone: str | None = None,
    pdf_bytes: bytes,
    pdf_filename: str,
    period_start: str,
    period_end: str,
    opening_balance: str,
    closing_balance: str,
) -> requests.Response:
    """Send ledger statement WhatsApp notification with PDF header."""
    cc, ph = _recipient(customer_code, phone)
    return _send_notification(
        client,
        token,
        transaction_type="ledger_statement",
        customer_code=cc,
        phone=ph,
        pdf_bytes=pdf_bytes,
        pdf_filename=pdf_filename,
        body_params=[period_start, period_end, opening_balance, closing_balance],
    )


# Maps CLI --type to send function and default sample values for quick testing.
NOTIFICATION_HANDLERS: dict[str, dict[str, Any]] = {
    "invoice": {
        "send": send_invoice_notification,
        "defaults": {
            "invoice_number": ("ZOTOK_INVOICE_NUMBER", "INV/2026/0001"),
            "invoice_date": ("ZOTOK_INVOICE_DATE", "02-08-2026"),
            "invoice_amount": ("ZOTOK_INVOICE_AMOUNT", "12500.00"),
            "due_date": ("ZOTOK_DUE_DATE", "01-09-2026"),
        },
        "cli_args": {
            "invoice_number": "invoice-number",
            "invoice_date": "invoice-date",
            "invoice_amount": "invoice-amount",
            "due_date": "due-date",
        },
        "pdf_name_field": "invoice_number",
    },
    "credit_note": {
        "send": send_credit_note_notification,
        "defaults": {
            "credit_note_number": ("ZOTOK_CREDIT_NOTE_NUMBER", "CN/2026/0001"),
            "credit_note_date": ("ZOTOK_CREDIT_NOTE_DATE", "02-08-2026"),
            "credit_amount": ("ZOTOK_CREDIT_AMOUNT", "2500.00"),
            "reason": ("ZOTOK_CREDIT_REASON", "Goods returned"),
        },
        "cli_args": {
            "credit_note_number": "credit-note-number",
            "credit_note_date": "credit-note-date",
            "credit_amount": "credit-amount",
            "reason": "credit-reason",
        },
        "pdf_name_field": "credit_note_number",
    },
    "debit_note": {
        "send": send_debit_note_notification,
        "defaults": {
            "debit_note_number": ("ZOTOK_DEBIT_NOTE_NUMBER", "DN/2026/0001"),
            "debit_note_date": ("ZOTOK_DEBIT_NOTE_DATE", "02-08-2026"),
            "debit_amount": ("ZOTOK_DEBIT_AMOUNT", "1500.00"),
            "reason": ("ZOTOK_DEBIT_REASON", "Price revision"),
        },
        "cli_args": {
            "debit_note_number": "debit-note-number",
            "debit_note_date": "debit-note-date",
            "debit_amount": "debit-amount",
            "reason": "debit-reason",
        },
        "pdf_name_field": "debit_note_number",
    },
    "payment_receipt": {
        "send": send_payment_receipt_notification,
        "defaults": {
            "receipt_number": ("ZOTOK_RECEIPT_NUMBER", "RCPT/2026/0001"),
            "payment_date": ("ZOTOK_PAYMENT_DATE", "02-08-2026"),
            "payment_amount": ("ZOTOK_PAYMENT_AMOUNT", "12500.00"),
            "payment_mode": ("ZOTOK_PAYMENT_MODE", "UPI"),
        },
        "cli_args": {
            "receipt_number": "receipt-number",
            "payment_date": "payment-date",
            "payment_amount": "payment-amount",
            "payment_mode": "payment-mode",
        },
        "pdf_name_field": "receipt_number",
    },
    "ledger_statement": {
        "send": send_ledger_statement_notification,
        "defaults": {
            "period_start": ("ZOTOK_PERIOD_START", "01-07-2026"),
            "period_end": ("ZOTOK_PERIOD_END", "31-07-2026"),
            "opening_balance": ("ZOTOK_OPENING_BALANCE", "5000.00"),
            "closing_balance": ("ZOTOK_CLOSING_BALANCE", "17500.00"),
        },
        "cli_args": {
            "period_start": "period-start",
            "period_end": "period-end",
            "opening_balance": "opening-balance",
            "closing_balance": "closing-balance",
        },
        "pdf_name_field": None,
    },
}


def parse_args() -> argparse.Namespace:
    load_dotenv()

    pre = argparse.ArgumentParser(add_help=False)
    pre.add_argument(
        "--type",
        choices=list(NOTIFICATION_HANDLERS),
        default=os.environ.get("ZOTOK_TRANSACTION_TYPE", "invoice"),
    )
    pre_args, _ = pre.parse_known_args()

    parser = argparse.ArgumentParser(
        description="Send Zotok WhatsApp transaction notifications (invoice, credit note, etc.).",
    )
    parser.add_argument("--auth-only", action="store_true", help="Validate credentials only")
    parser.add_argument("--send", action="store_true", help="Send a test notification")
    parser.add_argument(
        "--list-types",
        action="store_true",
        help="List supported transaction types and their template definitions",
    )
    parser.add_argument(
        "--type",
        choices=list(NOTIFICATION_HANDLERS),
        default=os.environ.get("ZOTOK_TRANSACTION_TYPE", "invoice"),
        help="Transaction type to notify (default: invoice)",
    )
    parser.add_argument("--client-id", default=os.environ.get("ZOTOK_CLIENT_ID"))
    parser.add_argument("--client-secret", default=os.environ.get("ZOTOK_CLIENT_SECRET"))
    parser.add_argument("--customer-code", default=os.environ.get("ZOTOK_CUSTOMER_CODE"))
    parser.add_argument("--phone", default=os.environ.get("ZOTOK_PHONE"))
    parser.add_argument("--pdf", type=Path, help="PDF to attach (defaults to a stub PDF)")
    parser.add_argument("--quiet", action="store_true", help="Suppress request logging")

    handler = NOTIFICATION_HANDLERS[pre_args.type]
    for arg_name, (env_key, default) in handler["defaults"].items():
        cli_flag = handler.get("cli_args", {}).get(arg_name, arg_name.replace("_", "-"))
        parser.add_argument(
            f"--{cli_flag}",
            default=os.environ.get(env_key, default),
            dest=arg_name,
            help=f"Body param for {pre_args.type}: {arg_name}",
        )

    return parser.parse_args()


def main() -> int:
    args = parse_args()

    if args.list_types:
        print("Supported transaction types:\n")
        for name in list_templates():
            tpl = load_template(name)
            params = ", ".join(p["name"] for p in tpl["body_params"])
            print(f"  {name}")
            print(f"    template: {tpl['template_name']}")
            print(f"    params:   {params}\n")
        return 0

    if not args.client_id or not args.client_secret:
        print(
            "Error: set ZOTOK_CLIENT_ID and ZOTOK_CLIENT_SECRET in .env or pass --client-id / --client-secret.",
            file=sys.stderr,
        )
        return 1

    client = ZotokClient(
        client_id=args.client_id,
        client_secret=args.client_secret,
        verbose=not args.quiet,
    )

    try:
        token = client.get_access_token()
    except requests.HTTPError:
        print("\nAuth failed.", file=sys.stderr)
        return 1

    if not args.send:
        print("\nAuth OK. Run with --send --type <invoice|credit_note|...> to test messaging.")
        return 0

    handler = NOTIFICATION_HANDLERS[args.type]
    kwargs = {name: getattr(args, name) for name in handler["defaults"]}

    if args.pdf:
        if not args.pdf.is_file():
            print(f"Error: PDF not found: {args.pdf}", file=sys.stderr)
            return 1
        pdf_bytes = args.pdf.read_bytes()
        pdf_filename = args.pdf.name
    else:
        pdf_bytes = MINIMAL_PDF
        name_field = handler.get("pdf_name_field")
        doc_id = kwargs.get(name_field, args.type) if name_field else args.type
        pdf_filename = f"{doc_id}.pdf"
        if not args.quiet:
            print(f"  (using built-in stub PDF as {pdf_filename})")

    send_fn = handler["send"]
    try:
        resp = send_fn(
            client,
            token,
            customer_code=args.customer_code,
            phone=args.phone,
            pdf_bytes=pdf_bytes,
            pdf_filename=pdf_filename,
            **kwargs,
        )
        resp.raise_for_status()
    except (ValueError, FileNotFoundError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    except requests.HTTPError:
        print("\nMessage send failed.", file=sys.stderr)
        return 1

    print(f"\n{args.type} notification accepted for delivery (200).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
