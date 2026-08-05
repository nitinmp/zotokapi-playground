# Zotok API Playground

Sample applications and ready-reference code for the [Zotok Integrations API](https://api.zotok.ai/integrations/developer/introduction). Use this repo to authenticate against your workspace, send WhatsApp transaction notifications, and adapt the patterns into your ERP or back-office system.

This project will grow over time as more API examples are added.

## Prerequisites

- Python 3.10+
- Zotok workspace **Client ID** and **Client Secret** ([Authentication](https://api.zotok.ai/integrations/developer/authentication))
- A test **customer code** or **phone number** registered in your Zotok workspace
- Pre-approved WhatsApp templates for the notification types you want to send

## Quick start

```bash
git clone https://github.com/nitinmp/zotokapi-playground.git
cd zotokapi-playground

python3 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt

cp .env.example .env
# Edit .env with your credentials and test recipient
```

**Validate credentials:**

```bash
python transaction_notification.py --auth-only
```

**List supported transaction types:**

```bash
python transaction_notification.py --list-types
```

**Send a test invoice notification:**

```bash
python transaction_notification.py --send --type invoice --pdf /path/to/invoice.pdf
```

**Other transaction types:**

```bash
python transaction_notification.py --send --type credit_note
python transaction_notification.py --send --type debit_note
python transaction_notification.py --send --type payment_receipt
python transaction_notification.py --send --type ledger_statement
```

Pass `--help` for all options and sample body-parameter overrides.

## Project layout

```
zotokapi-playground/
├── transaction_notification.py   # Main script: template loading, payload building, send helpers, CLI
├── zotok/
│   └── client.py                   # Auth and POST /v1/message (shared HTTP client)
├── templates/
│   ├── invoice.json                # Template name + body params per transaction type
│   ├── credit_note.json
│   ├── debit_note.json
│   ├── payment_receipt.json
│   ├── ledger_statement.json
│   └── README.md
├── requirements.txt
└── .env.example
```

Most of the logic lives in **`transaction_notification.py`** so you can read one file top-to-bottom. `zotok/client.py` only handles HTTP calls to the API.

## Transaction notifications

`transaction_notification.py` exposes one function per transaction type. Each reads its WhatsApp template definition from `templates/<type>.json` and sends via [POST /v1/message](https://api.zotok.ai/integrations/developer/api/messaging).

| Type | Function | Assumed template (placeholder) |
|------|----------|--------------------------------|
| Invoice | `send_invoice_notification()` | `seller_send_invoice_pdf` |
| Credit note | `send_credit_note_notification()` | `seller_send_credit_note_pdf` |
| Debit note | `send_debit_note_notification()` | `seller_send_debit_note_pdf` |
| Payment receipt | `send_payment_receipt_notification()` | `seller_send_payment_receipt_pdf` |
| Ledger statement | `send_ledger_statement_notification()` | `seller_send_ledger_statement_pdf` |

**Template names and body parameter order are placeholders.** Update the JSON files under `templates/` once your workspace’s approved templates are confirmed.

### Using as a library

```python
from zotok.client import ZotokClient
from transaction_notification import send_invoice_notification

client = ZotokClient(client_id="...", client_secret="...")
token = client.get_access_token()

with open("invoice.pdf", "rb") as f:
    pdf_bytes = f.read()

send_invoice_notification(
    client,
    token,
    customer_code="CUST001",
    pdf_bytes=pdf_bytes,
    pdf_filename="INV-2026-0001.pdf",
    invoice_number="INV/2026/0001",
    invoice_date="02-08-2026",
    invoice_amount="12500.00",
    due_date="01-09-2026",
)
```

### Document header (PDF attachment)

Templates with a document header upload the PDF as multipart field `files`. The HEADER component references the file by **filename only** (no public URL required). The filename in the JSON payload must match the uploaded file name.

## Updating templates

1. Open the relevant file in `templates/` (e.g. `invoice.json`).
2. Set `template_name`, `language`, and `body_params` to match your approved WhatsApp template.
3. Re-run the script to validate.

See [templates/README.md](templates/README.md) for the JSON schema.

## API documentation

- [Introduction](https://api.zotok.ai/integrations/developer/introduction)
- [Authentication](https://api.zotok.ai/integrations/developer/authentication)
- [Messaging](https://api.zotok.ai/integrations/developer/api/messaging)

## Security

- Never commit `.env` or real credentials.
- Use server-to-server calls only; do not expose `clientSecret` in client-side code.
- Prefer [auth/login](https://api.zotok.ai/integrations/developer/authentication) (HMAC) in production over `auth/access_token` where practical.

## License

MIT — see [LICENSE](LICENSE).
