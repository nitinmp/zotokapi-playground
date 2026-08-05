"""Build WhatsApp template message payloads for Zotok."""

from __future__ import annotations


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
    """Build the JSON body for POST /v1/message."""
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
