from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from langchain_core.exceptions import OutputParserException
from pydantic import BaseModel, ConfigDict, Field, ValidationError

from .llm.llm import (
    ChatMessage,
    LLMAuthenticationError,
    LLMProviderError,
    create_llm,
)

INTENT_TO_DOCS: dict[str, tuple[str, ...]] = {
    "card_payment_fee_charged": (
        "06_debit_cards.md",
        "07_credit_cards.md",
        "11_account_charges_and_fees.md",
    ),
    "direct_debit_payment_not_recognised": (
        "15_security_fraud_and_disputes.md",
        "11_account_charges_and_fees.md",
    ),
    "transaction_charged_twice": (
        "14_failed_transactions_and_refunds.md",
        "15_security_fraud_and_disputes.md",
    ),
    "card_payment_not_recognised": (
        "07_credit_cards.md",
        "15_security_fraud_and_disputes.md",
    ),
    "card_payment_wrong_exchange_rate": (
        "07_credit_cards.md",
        "11_account_charges_and_fees.md",
        "16_digital_banking_services.md",
    ),
    "extra_charge_on_statement": (
        "11_account_charges_and_fees.md",
        "14_failed_transactions_and_refunds.md",
    ),
    "reverted_card_payment": (
        "07_credit_cards.md",
        "14_failed_transactions_and_refunds.md",
    ),
    "pending_card_payment": (
        "07_credit_cards.md",
        "14_failed_transactions_and_refunds.md",
    ),
    "declined_card_payment": ("06_debit_cards.md", "07_credit_cards.md"),
    "card_not_working": ("06_debit_cards.md",),
    "contactless_not_working": (
        "06_debit_cards.md",
        "16_digital_banking_services.md",
    ),
    "balance_not_updated_after_cheque_or_cash_deposit": (
        "12_fixed_and_recurring_deposits.md",
        "02_savings_accounts.md",
    ),
    "wrong_amount_of_cash_received": (
        "08_atm_services.md",
        "14_failed_transactions_and_refunds.md",
    ),
    "cash_withdrawal_charge": (
        "08_atm_services.md",
        "11_account_charges_and_fees.md",
    ),
    "declined_cash_withdrawal": ("08_atm_services.md",),
    "wrong_exchange_rate_for_cash_withdrawal": (
        "08_atm_services.md",
        "11_account_charges_and_fees.md",
    ),
    "cash_withdrawal_not_recognised": (
        "08_atm_services.md",
        "15_security_fraud_and_disputes.md",
    ),
    "pending_cash_withdrawal": (
        "08_atm_services.md",
        "14_failed_transactions_and_refunds.md",
    ),
    "atm_support": ("08_atm_services.md", "06_debit_cards.md"),
    "card_swallowed": ("08_atm_services.md", "06_debit_cards.md"),
    "transfer_fee_charged": (
        "10_neft_rtgs_imps.md",
        "11_account_charges_and_fees.md",
    ),
    "balance_not_updated_after_bank_transfer": (
        "10_neft_rtgs_imps.md",
        "14_failed_transactions_and_refunds.md",
    ),
    "transfer_not_received_by_recipient": (
        "10_neft_rtgs_imps.md",
        "14_failed_transactions_and_refunds.md",
    ),
    "beneficiary_not_allowed": ("10_neft_rtgs_imps.md",),
    "cancel_transfer": (
        "10_neft_rtgs_imps.md",
        "14_failed_transactions_and_refunds.md",
    ),
    "pending_transfer": (
        "10_neft_rtgs_imps.md",
        "14_failed_transactions_and_refunds.md",
    ),
    "failed_transfer": (
        "10_neft_rtgs_imps.md",
        "14_failed_transactions_and_refunds.md",
    ),
    "declined_transfer": ("10_neft_rtgs_imps.md",),
    "transfer_timing": ("10_neft_rtgs_imps.md",),
    "transfer_into_account": (
        "10_neft_rtgs_imps.md",
        "02_savings_accounts.md",
    ),
    "top_up_by_bank_transfer_charge": (
        "10_neft_rtgs_imps.md",
        "11_account_charges_and_fees.md",
    ),
    "request_refund": ("14_failed_transactions_and_refunds.md",),
    "refund_not_showing_up": ("14_failed_transactions_and_refunds.md",),
    "activate_my_card": ("06_debit_cards.md",),
    "card_arrival": ("06_debit_cards.md",),
    "card_delivery_estimate": ("06_debit_cards.md",),
    "card_linking": ("06_debit_cards.md", "16_digital_banking_services.md"),
    "visa_or_mastercard": ("01_bank_overview.md", "06_debit_cards.md"),
    "card_about_to_expire": ("06_debit_cards.md",),
    "getting_spare_card": ("06_debit_cards.md",),
    "supported_cards_and_currencies": (
        "01_bank_overview.md",
        "06_debit_cards.md",
    ),
    "change_pin": ("06_debit_cards.md",),
    "order_physical_card": ("06_debit_cards.md",),
    "get_physical_card": ("06_debit_cards.md",),
    "getting_virtual_card": ("06_debit_cards.md", "16_digital_banking_services.md"),
    "get_disposable_virtual_card": (
        "06_debit_cards.md",
        "16_digital_banking_services.md",
    ),
    "disposable_card_limits": (
        "06_debit_cards.md",
        "16_digital_banking_services.md",
    ),
    "virtual_card_not_working": (
        "06_debit_cards.md",
        "16_digital_banking_services.md",
    ),
    "card_acceptance": ("01_bank_overview.md", "06_debit_cards.md"),
    "why_verify_identity": ("05_kyc_and_account_updates.md",),
    "verify_my_identity": ("05_kyc_and_account_updates.md",),
    "unable_to_verify_identity": ("05_kyc_and_account_updates.md",),
    "verify_source_of_funds": ("05_kyc_and_account_updates.md",),
    "edit_personal_details": ("05_kyc_and_account_updates.md",),
    "lost_or_stolen_phone": (
        "15_security_fraud_and_disputes.md",
        "16_digital_banking_services.md",
    ),
    "pin_blocked": (
        "06_debit_cards.md",
        "05_kyc_and_account_updates.md",
    ),
    "passcode_forgotten": ("16_digital_banking_services.md",),
    "compromised_card": (
        "15_security_fraud_and_disputes.md",
        "06_debit_cards.md",
    ),
    "lost_or_stolen_card": (
        "06_debit_cards.md",
        "15_security_fraud_and_disputes.md",
    ),
    "country_support": ("01_bank_overview.md", "04_account_opening.md"),
    "age_limit": ("04_account_opening.md",),
    "open_savings_account": (
        "02_savings_accounts.md",
        "04_account_opening.md",
    ),
    "terminate_account": (
        "02_savings_accounts.md",
        "17_customer_support_and_complaints.md",
    ),
    "receiving_money": ("02_savings_accounts.md", "03_current_accounts.md"),
    "pending_top_up": (
        "16_digital_banking_services.md",
        "09_upi_and_mobile_banking.md",
    ),
    "top_up_reverted": (
        "16_digital_banking_services.md",
        "14_failed_transactions_and_refunds.md",
    ),
    "top_up_failed": (
        "16_digital_banking_services.md",
        "09_upi_and_mobile_banking.md",
    ),
    "automatic_top_up": ("16_digital_banking_services.md",),
    "fiat_currency_support": (
        "01_bank_overview.md",
        "16_digital_banking_services.md",
    ),
    "apple_pay_or_google_pay": (
        "09_upi_and_mobile_banking.md",
        "16_digital_banking_services.md",
    ),
    "verify_top_up": ("16_digital_banking_services.md",),
    "exchange_charge": (
        "11_account_charges_and_fees.md",
        "16_digital_banking_services.md",
    ),
    "top_up_by_card_charge": (
        "11_account_charges_and_fees.md",
        "16_digital_banking_services.md",
    ),
    "top_up_by_cash_or_cheque": (
        "12_fixed_and_recurring_deposits.md",
        "16_digital_banking_services.md",
    ),
    "exchange_via_app": ("16_digital_banking_services.md",),
    "exchange_rate": ("16_digital_banking_services.md",),
    "topping_up_by_card": ("16_digital_banking_services.md",),
    "top_up_limits": ("16_digital_banking_services.md",),
}

ACTION_REQUIRED_INTENTS = frozenset(
    {
        "cancel_transfer",
        "terminate_account",
        "lost_or_stolen_card",
        "compromised_card",
        "lost_or_stolen_phone",
        "cash_withdrawal_not_recognised",
        "card_payment_not_recognised",
        "direct_debit_payment_not_recognised",
    }
)


class IntentClassification(BaseModel):
    model_config = ConfigDict(extra="forbid")

    domain: Literal["banking", "non_banking"]
    intent: str | None = Field(
        description=(
            "One exact intent key from the supplied list for supported banking "
            "requests; null if no listed banking intent fits or domain is "
            "non_banking."
        )
    )


@dataclass(frozen=True)
class RouteResult:
    status: Literal[
        "invalid_output",
        "non_banking",
        "unsupported_intent",
        "unknown_intent",
        "routed",
    ]
    intent: str | None
    documents: tuple[str, ...]
    action_required: bool = False
    reason: str | None = None


def route_intent(classification: object) -> RouteResult:
    """Validate a classifier result and deterministically select KB documents."""

    if not isinstance(classification, dict):
        return RouteResult(
            status="invalid_output",
            intent=None,
            documents=(),
            reason="Classifier output must be a dictionary.",
        )

    domain = classification.get("domain")
    intent = classification.get("intent")

    if not isinstance(domain, str) or domain not in {"banking", "non_banking"}:
        return RouteResult(
            status="invalid_output",
            intent=None,
            documents=(),
            reason="Invalid or missing domain.",
        )

    if domain == "non_banking":
        return RouteResult(
            status="non_banking",
            intent=None,
            documents=(),
            reason="Question is outside the banking domain.",
        )

    if intent is None:
        return RouteResult(
            status="unsupported_intent",
            intent=None,
            documents=(),
            reason="Banking intent was not identified.",
        )

    if not isinstance(intent, str) or intent not in INTENT_TO_DOCS:
        return RouteResult(
            status="unknown_intent",
            intent=intent if isinstance(intent, str) else None,
            documents=(),
            reason="Intent is not present in the router mapping.",
        )

    return RouteResult(
        status="routed",
        intent=intent,
        documents=INTENT_TO_DOCS[intent],
        action_required=intent in ACTION_REQUIRED_INTENTS,
    )


async def classify_intent(
    message: str,
    history: list[ChatMessage],
) -> IntentClassification:
    """Classify a banking question into a supported document-routing intent."""

    from openai import APIError, AuthenticationError

    try:
        intent_list = ", ".join(sorted(INTENT_TO_DOCS))
        classifier = create_llm().with_structured_output(
            IntentClassification,
            method="function_calling",
        )
        classification_messages: list[ChatMessage] = [
            {
                "role": "system",
                "content": (
                    "Classify the customer's latest message for a banking support "
                    "assistant. Use conversation history only to resolve references "
                    "in the latest message. Do not answer the customer. Return "
                    "domain='non_banking' for unrelated requests. For banking "
                    "requests, choose the single best exact intent from this list; "
                    "if none fits, return domain='banking' and intent=null. Do not "
                    "invent intent names. Available intents: "
                    f"{intent_list}"
                ),
            },
            *history[-8:],
            {"role": "user", "content": message},
        ]
        result = await classifier.ainvoke(classification_messages)
    except AuthenticationError as exc:
        raise LLMAuthenticationError("Groq rejected the configured API key.") from exc
    except APIError as exc:
        raise LLMProviderError("Groq intent classification failed.") from exc
    except (OutputParserException, ValidationError) as exc:
        raise LLMProviderError(
            "Groq returned an invalid intent classification."
        ) from exc

    if isinstance(result, IntentClassification):
        return result
    try:
        return IntentClassification.model_validate(result)
    except ValidationError as exc:
        raise LLMProviderError(
            "Groq returned an invalid intent classification."
        ) from exc
