# WhatsApp template definitions

Each JSON file describes one **pre-approved WhatsApp template** used for a transaction notification. The Python helpers in `transaction_notification.py` read these files to build the correct API payload.

## Files

| File | Transaction | Assumed template name |
|------|-------------|----------------------|
| `invoice.json` | Sales invoice | `seller_send_invoice_pdf` |
| `credit_note.json` | Credit note | `seller_send_credit_note_pdf` |
| `debit_note.json` | Debit note | `seller_send_debit_note_pdf` |
| `payment_receipt.json` | Payment receipt | `seller_send_payment_receipt_pdf` |
| `ledger_statement.json` | Ledger statement | `seller_send_ledger_statement_pdf` |

## Updating templates

When Zotok confirms the real template names and parameter order for your workspace:

1. Edit the matching JSON file under this folder.
2. Update `template_name`, `language`, and `body_params` (name, order, examples).
3. Re-run `transaction_notification.py` to validate.

Template names and body parameter order **must match** what is approved in your WhatsApp Business account. A mismatch typically returns HTTP 400 from the messaging API.

## Document header

All current templates assume a **document header** (PDF attachment). The PDF is uploaded as multipart form field `files`; the HEADER component references it by `filename` only — see the [Messaging API](https://api.zotok.ai/integrations/developer/api/messaging).
