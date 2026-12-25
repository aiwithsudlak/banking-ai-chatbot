import re
from typing import Any
from uuid import UUID, uuid4


def _normalize(message: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", message.casefold()).strip()


def _is_choice(message: str, *choices: str) -> bool:
    normalized = _normalize(message)
    return normalized in {_normalize(choice) for choice in choices}


def _is_account_specific(message: str) -> bool:
    normalized = _normalize(message)
    return any(
        phrase in normalized
        for phrase in (
            "account balance",
            "my balance",
            "check balance",
            "my account",
            "account number",
            "my transaction",
            "transaction history",
            "statement for my",
            "card status",
            "my card",
            "block my card",
            "lost my card",
            "my loan balance",
        )
    )


def _answer(reply: str) -> tuple[str, str]:
    return "topic_menu", reply


def _menu(step: str, prompt: str) -> tuple[str, str]:
    return step, prompt


def _secure(action: str) -> tuple[str, str]:
    return (
        "login_help",
        f"To {action}, use Lala Bank’s official online or mobile banking channel. "
        "This demo cannot access your account or complete the request. "
        "Would you like general sign-in steps?",
    )


_FLOW_OPTIONS = {
    "terms": ["Agree", "I don't agree"],
    "customer_status": ["Yes", "No"],
    "digital_registration": ["Yes", "No"],
    "account_or_card": ["Yes", "No"],
    "residency": ["Resident", "Non-resident Indian"],
    "loan_employment": ["Salaried", "Self-employed", "Other"],
    "closed": [],
}

_MENUS: dict[str, tuple[str, dict[str, tuple[str, str]]]] = {
    "topic_menu": (
        "Choose a banking topic below. Select More options to see additional help.",
        {
            "Payments": _menu("payments_menu", "Choose a payment topic."),
            "International payments": _menu(
                "international_menu", "Choose an international payment topic."
            ),
            "Change personal details": _menu(
                "personal_details_menu", "Which detail would you like to update?"
            ),
            "Account opening": _menu(
                "account_opening_menu", "Which account-opening topic can I help with?"
            ),
            "Loans / mortgages": _menu("loan_menu", "Choose a loan or mortgage topic."),
            "Card queries": _menu("card_menu", "Choose a card topic."),
            "Internet banking enquiries": _menu(
                "internet_menu", "Choose an online or mobile banking topic."
            ),
            "Statements / balances": _menu(
                "statement_menu", "Choose a statement or balance topic."
            ),
            "More options": _menu(
                "more_topics", "Here are more general banking topics."
            ),
            "End chat": ("closed", "Thanks for chatting with Lala Bank."),
        },
    ),
    "more_topics": (
        "Choose one of these additional topics, or return to the main topics.",
        {
            "Accounts and savings": _menu(
                "savings_menu", "Choose an account or savings topic."
            ),
            "Fees and charges": _menu("fees_menu", "Choose a fee or charge topic."),
            "Branches and contact": _menu(
                "branch_menu", "Choose a branch or support topic."
            ),
            "Mobile banking": _menu("mobile_menu", "Choose a mobile banking topic."),
            "Security and fraud": _menu("security_menu", "Choose a security topic."),
            "Cheques and cash": _menu("cheque_menu", "Choose a cheque or cash topic."),
            "Standing orders": _menu(
                "standing_order_menu", "Choose a standing order topic."
            ),
            "Back to main topics": _menu(
                "topic_menu", "Choose a general banking topic."
            ),
            "End chat": ("closed", "Thanks for chatting with Lala Bank."),
        },
    ),
    "payments_menu": (
        "Please choose the payment topic you need help with.",
        {
            "Add a biller": _secure("add a biller or set up a bill payment"),
            "Add a beneficiary": _secure("add or manage a payment beneficiary"),
            "Make credit card payments": _secure("make a credit card payment"),
            "Make a transfer": _secure("make or review a bank transfer"),
            "Make an instant payment": _secure("make an instant payment"),
            "Generate a transaction code": _secure(
                "generate a transaction security code"
            ),
            "Make a loan payment": _secure("make a loan payment"),
            "More payment options": _menu(
                "payment_more_menu", "Choose another payment topic."
            ),
            "Back to main topics": _menu(
                "topic_menu", "Choose a general banking topic."
            ),
        },
    ),
    "payment_more_menu": (
        "Choose another payment question.",
        {
            "Payment pending or delayed": _answer(
                "Payment timing can vary by payment type and receiving institution. "
                "Check the status in official online or mobile banking. If it remains "
                "unresolved, contact Lala Bank through its official support channels."
            ),
            "Payment limits": _answer(
                "Payment limits depend on the account, payment type and security "
                "settings. Review the current limits after signing in to an official "
                "Lala Bank channel."
            ),
            "Cancel a scheduled payment": _secure(
                "review or cancel a scheduled payment"
            ),
            "Payment receipt": _secure("view or download a payment receipt"),
            "Payment made in error": _answer(
                "If you sent a payment to the wrong recipient, contact Lala Bank "
                "through the official support channel as soon as possible. This demo "
                "cannot trace or reverse payments."
            ),
            "Back to payments": _menu("payments_menu", "Choose a payment topic."),
            "Back to main topics": _menu(
                "topic_menu", "Choose a general banking topic."
            ),
        },
    ),
    "international_menu": (
        "Choose an international payment topic.",
        {
            "Send money abroad": _secure("set up an international transfer"),
            "Track an international payment": _secure("track an international payment"),
            "Incoming international payment": _answer(
                "Incoming payment times and requirements vary by currency and sending "
                "bank. Check the official Lala Bank guidance for supported currencies "
                "and required details."
            ),
            "Exchange rates": _answer(
                "Exchange rates change over time and may include a bank margin. Check "
                "the rate shown in an official Lala Bank channel before confirming a "
                "transfer."
            ),
            "International transfer fees": _answer(
                "Fees can depend on the currency, destination and payment route. "
                "Review the current charges in Lala Bank’s official schedule before "
                "sending money."
            ),
            "Supported currencies": _answer(
                "Supported currencies and destinations can change. Check the current "
                "list in Lala Bank’s official international-payment guidance."
            ),
            "Recipient details": _secure(
                "add or update an international payment recipient"
            ),
            "More international options": _menu(
                "international_more_menu", "Choose another international topic."
            ),
            "Back to main topics": _menu(
                "topic_menu", "Choose a general banking topic."
            ),
        },
    ),
    "international_more_menu": (
        "Choose another international payment question.",
        {
            "SWIFT / BIC details": _answer(
                "The SWIFT/BIC and other details depend on the receiving bank and "
                "currency. Confirm them with the recipient’s bank before sending."
            ),
            "Transfer limits": _secure("check international transfer limits"),
            "Delayed international payment": _answer(
                "International payments may take several working days depending on "
                "the route and intermediary banks. For a specific payment, check its "
                "status through official banking or support channels."
            ),
            "Payment returned": _answer(
                "A returned international payment may have several causes, including "
                "recipient details or intermediary-bank checks. Contact official "
                "Lala Bank support for help with a specific payment."
            ),
            "Back to international payments": _menu(
                "international_menu", "Choose an international payment topic."
            ),
            "Back to main topics": _menu(
                "topic_menu", "Choose a general banking topic."
            ),
        },
    ),
    "personal_details_menu": (
        "Choose the personal detail you want to update.",
        {
            "Change my address": _secure("update your address"),
            "Update phone number": _secure("update your phone number"),
            "Update email address": _secure("update your email address"),
            "Change my name": _secure("update your name"),
            "Update employment information": _secure(
                "update your employment information"
            ),
            "Update tax residency": _secure("update your tax-residency details"),
            "Change communication preferences": _secure(
                "change your communication preferences"
            ),
            "Back to main topics": _menu(
                "topic_menu", "Choose a general banking topic."
            ),
        },
    ),
    "account_opening_menu": (
        "Choose an account-opening topic.",
        {
            "Savings account": (
                "residency",
                "Are you applying as a resident or a non-resident Indian?",
            ),
            "Current account": _answer(
                "Current account availability and eligibility depend on the account "
                "type. Review Lala Bank’s official account information or visit a "
                "branch for current requirements."
            ),
            "NRI account": _answer(
                "Non-resident account options and required documents can vary. Check "
                "Lala Bank’s current NRI account guidance or ask at a branch."
            ),
            "Joint account": _answer(
                "Joint-account holders generally need to provide identity and address "
                "documents. Confirm the current requirements and operating options "
                "with Lala Bank before applying."
            ),
            "Documents required": _answer(
                "Applications commonly require identity and address evidence. Exact "
                "documents depend on the account and applicant; use Lala Bank’s "
                "official checklist."
            ),
            "Eligibility": _answer(
                "Eligibility depends on the account type and applicant. Check the "
                "current criteria on Lala Bank’s official website or at a branch."
            ),
            "How to apply": _answer(
                "You can start an application through Lala Bank’s official website or "
                "visit a branch. Do not share identity documents or account details "
                "in this demo chat."
            ),
            "Track an application": _secure("check an account application status"),
            "Minor account": _answer(
                "Minor-account rules and guardian-document requirements vary. Check "
                "the current Lala Bank guidance with a parent or guardian."
            ),
            "Back to main topics": _menu(
                "topic_menu", "Choose a general banking topic."
            ),
        },
    ),
    "loan_menu": (
        "Choose a loan or mortgage topic.",
        {
            "Home loan": ("loan_employment", "Which best describes your work?"),
            "Personal loan": ("loan_employment", "Which best describes your work?"),
            "Vehicle loan": ("loan_employment", "Which best describes your work?"),
            "Education loan": ("loan_employment", "Which best describes your work?"),
            "Loan documents": _answer(
                "Loan applications may require identity, income and bank documents; "
                "a home loan may also require property papers. Check the current "
                "product checklist before applying."
            ),
            "Loan eligibility": _answer(
                "Eligibility depends on the product, income and other application "
                "details. Use Lala Bank’s official eligibility information; this "
                "demo cannot assess or approve an application."
            ),
            "Loan repayment": _secure("review or make a loan repayment"),
            "Track a loan application": _secure("check a loan application status"),
            "More loan options": _menu("loan_more_menu", "Choose another loan topic."),
            "Back to main topics": _menu(
                "topic_menu", "Choose a general banking topic."
            ),
        },
    ),
    "loan_more_menu": (
        "Choose another loan or mortgage question.",
        {
            "Interest rates and fees": _answer(
                "Interest rates and charges vary by product and may change. Check "
                "the latest Lala Bank loan schedule and offer terms."
            ),
            "Early repayment": _answer(
                "Early-repayment rules and charges depend on the loan agreement. "
                "Review your official loan terms or contact Lala Bank."
            ),
            "Change a repayment date": _secure("change a loan repayment date"),
            "Payment difficulty": _answer(
                "If you may miss a repayment, contact Lala Bank through its official "
                "support channel as early as possible to discuss available options."
            ),
            "Loan balance": _secure("check a loan balance"),
            "Back to loans": _menu("loan_menu", "Choose a loan or mortgage topic."),
            "Back to main topics": _menu(
                "topic_menu", "Choose a general banking topic."
            ),
        },
    ),
    "card_menu": (
        "Choose a card topic.",
        {
            "Credit card payments": _secure("make or review a credit card payment"),
            "Lost or stolen card": _answer(
                "If your card is lost or stolen, use the official Lala Bank app or "
                "call the number printed on your card to block it immediately. Never "
                "share your PIN, password or one-time code in chat."
            ),
            "Card activation": _secure("activate a card"),
            "Card not received": _answer(
                "Delivery times vary. Check the status in official online banking or "
                "contact Lala Bank through its official support channel."
            ),
            "Card declined": _answer(
                "A payment can be declined for several reasons. Check the card "
                "controls and available information in official banking; this demo "
                "cannot see the decline reason."
            ),
            "Cash withdrawal": _answer(
                "Cash withdrawal limits and fees depend on the card and account. "
                "Check Lala Bank’s current card terms before withdrawing."
            ),
            "Card PIN help": _secure("manage or reset a card PIN"),
            "Card fees and limits": _answer(
                "Card fees and limits depend on the card type. Review the latest "
                "Lala Bank card schedule for the applicable terms."
            ),
            "More card options": _menu("card_more_menu", "Choose another card topic."),
            "Back to main topics": _menu(
                "topic_menu", "Choose a general banking topic."
            ),
        },
    ),
    "card_more_menu": (
        "Choose another card question.",
        {
            "Contactless payments": _answer(
                "Contactless availability and limits depend on the card and current "
                "settings. Check the card controls in official online or mobile "
                "banking."
            ),
            "Card used without permission": _answer(
                "If you see a card payment you did not make, lock the card using the "
                "official app if available and contact Lala Bank immediately through "
                "its official support channel."
            ),
            "Replace a damaged card": _secure("request a replacement card"),
            "Card abroad": _answer(
                "Before travelling, review international-use settings, fees and "
                "limits in the official card terms."
            ),
            "Back to card queries": _menu("card_menu", "Choose a card topic."),
            "Back to main topics": _menu(
                "topic_menu", "Choose a general banking topic."
            ),
        },
    ),
    "internet_menu": (
        "Choose an online or mobile banking topic.",
        {
            "Register for online banking": _secure("register for online banking"),
            "Forgot password": _secure("reset an online-banking password"),
            "Digital security key": _secure("set up or use a digital security key"),
            "Can't sign in": _secure("troubleshoot a sign-in issue"),
            "Change user ID": _secure("change an online-banking user ID"),
            "Secure sign-in advice": _answer(
                "Use only Lala Bank’s official website or app. Never share a "
                "password, PIN, security code or one-time passcode with anyone, "
                "including in this chat."
            ),
            "Online banking locked": _secure("restore access to online banking"),
            "More internet banking help": _menu(
                "internet_more_menu", "Choose another online-banking topic."
            ),
            "Back to main topics": _menu(
                "topic_menu", "Choose a general banking topic."
            ),
        },
    ),
    "internet_more_menu": (
        "Choose another online or mobile banking question.",
        {
            "Change security settings": _secure(
                "review online-banking security settings"
            ),
            "Browser or device support": _answer(
                "For safer access, keep your browser and device updated and use the "
                "official Lala Bank website. Contact official support if the issue "
                "continues."
            ),
            "Update contact for verification": _secure(
                "update the contact method used for verification"
            ),
            "Online banking safety": _answer(
                "Do not follow sign-in links from unexpected messages. Open the "
                "official app or type the bank’s address yourself, and never share "
                "a one-time passcode."
            ),
            "Back to internet banking": _menu(
                "internet_menu", "Choose an online or mobile banking topic."
            ),
            "Back to main topics": _menu(
                "topic_menu", "Choose a general banking topic."
            ),
        },
    ),
    "statement_menu": (
        "Choose a statement or balance topic.",
        {
            "View account balance": _secure("view an account balance"),
            "Download a statement": _secure("download an account statement"),
            "Statement date": _answer(
                "Statement periods and issue dates depend on the account. Check the "
                "statement schedule in Lala Bank’s official account information."
            ),
            "Transaction details": _secure("review account transactions"),
            "Interest certificate": _secure("download an interest certificate"),
            "Tax documents": _secure("view or download tax documents"),
            "More statement options": _menu(
                "statement_more_menu", "Choose another statement topic."
            ),
            "Back to main topics": _menu(
                "topic_menu", "Choose a general banking topic."
            ),
        },
    ),
    "statement_more_menu": (
        "Choose another statement question.",
        {
            "Savings account statement": _secure(
                "download a savings account statement"
            ),
            "Credit card statement": _secure("download a credit card statement"),
            "Loan statement": _secure("download a loan statement"),
            "Paperless statements": _secure("manage paperless statements"),
            "Statement not received": _answer(
                "Check the statement delivery settings in official online banking. "
                "If a statement is missing, contact Lala Bank through official "
                "support."
            ),
            "Back to statements": _menu(
                "statement_menu", "Choose a statement or balance topic."
            ),
            "Back to main topics": _menu(
                "topic_menu", "Choose a general banking topic."
            ),
        },
    ),
    "savings_menu": (
        "Choose an account or savings topic.",
        {
            "Savings account types": _answer(
                "Savings options, features and rates may change. Compare the current "
                "Lala Bank account information before applying."
            ),
            "Fixed deposit": _answer(
                "Fixed-deposit terms, rates and early-withdrawal rules vary. Check "
                "the current Lala Bank product terms."
            ),
            "Recurring deposit": _answer(
                "Recurring-deposit features and eligibility depend on the current "
                "product. Review Lala Bank’s official information before applying."
            ),
            "Open a savings account": _menu(
                "account_opening_menu", "Choose an account-opening topic."
            ),
            "Interest rates": _answer(
                "Rates can change and depend on the product and balance tier. Check "
                "the current Lala Bank rate schedule."
            ),
            "Back to more options": _menu(
                "more_topics", "Choose an additional banking topic."
            ),
            "Back to main topics": _menu(
                "topic_menu", "Choose a general banking topic."
            ),
        },
    ),
    "fees_menu": (
        "Choose a fees and charges topic.",
        {
            "Account fees": _answer(
                "Account fees depend on the account type and service. Review the "
                "latest Lala Bank schedule of charges."
            ),
            "Card fees": _answer(
                "Card fees vary by card type and use. Check the current Lala Bank "
                "card schedule."
            ),
            "International payment fees": _answer(
                "International-payment charges may include bank and intermediary "
                "fees. Review the current fee schedule and transfer details."
            ),
            "Loan fees": _answer(
                "Loan processing and service charges depend on the product and offer. "
                "Check the latest loan terms before applying."
            ),
            "Where to find charges": _answer(
                "The current schedule of charges should be available through Lala "
                "Bank’s official website or a branch."
            ),
            "Back to more options": _menu(
                "more_topics", "Choose an additional banking topic."
            ),
            "Back to main topics": _menu(
                "topic_menu", "Choose a general banking topic."
            ),
        },
    ),
    "branch_menu": (
        "Choose a branch or support topic.",
        {
            "Find a branch": _answer(
                "Use the branch locator on Lala Bank’s official website for current "
                "locations and opening times."
            ),
            "Branch opening hours": _answer(
                "Opening hours can vary by location and holiday. Check the branch "
                "details on Lala Bank’s official website before visiting."
            ),
            "Contact support": _answer(
                "Use the contact details published on Lala Bank’s official website "
                "or printed on your card. This demo does not contact a live agent."
            ),
            "Report a complaint": _answer(
                "Submit complaints through Lala Bank’s official support channel and "
                "keep any reference number you receive."
            ),
            "ATM support": _answer(
                "For an ATM issue involving your card or cash, contact Lala Bank "
                "using official support details as soon as possible."
            ),
            "Back to more options": _menu(
                "more_topics", "Choose an additional banking topic."
            ),
            "Back to main topics": _menu(
                "topic_menu", "Choose a general banking topic."
            ),
        },
    ),
    "mobile_menu": (
        "Choose a mobile banking topic.",
        {
            "Set up mobile banking": _secure("register or set up mobile banking"),
            "New phone or device": _secure("register a new mobile device"),
            "App not working": _answer(
                "Try updating the app from your device’s official app store and "
                "restarting your device. Never install an app from an unexpected "
                "message or link."
            ),
            "Notifications": _secure("manage mobile banking notifications"),
            "Update the app": _answer(
                "Install updates only from your device’s official app store. Contact "
                "Lala Bank through official support if the issue persists."
            ),
            "Mobile payment help": _secure("manage mobile payment settings"),
            "Back to more options": _menu(
                "more_topics", "Choose an additional banking topic."
            ),
            "Back to main topics": _menu(
                "topic_menu", "Choose a general banking topic."
            ),
        },
    ),
    "security_menu": (
        "Choose a security or fraud topic.",
        {
            "Suspected scam": _answer(
                "Do not share passwords or one-time codes, and do not use links in "
                "unexpected messages. Contact Lala Bank through an official channel "
                "if you may have shared information."
            ),
            "Unrecognized card payment": _answer(
                "Lock the card using the official app if available, then contact "
                "Lala Bank immediately through official support. This demo cannot "
                "review or dispute transactions."
            ),
            "Protect my password": _answer(
                "Use a unique password, keep it private and change it only through "
                "the official Lala Bank sign-in page. Never share a one-time code."
            ),
            "Lost phone": _answer(
                "Contact your mobile provider and Lala Bank through their official "
                "channels to protect access. Do not send account details in this chat."
            ),
            "Report suspicious activity": _answer(
                "Contact Lala Bank immediately using the official contact details on "
                "its website or your card. Do not post account numbers or codes here."
            ),
            "Back to more options": _menu(
                "more_topics", "Choose an additional banking topic."
            ),
            "Back to main topics": _menu(
                "topic_menu", "Choose a general banking topic."
            ),
        },
    ),
    "cheque_menu": (
        "Choose a cheque or cash topic.",
        {
            "Order a cheque book": _secure("request a cheque book"),
            "Cheque status": _secure("check a cheque status"),
            "Stop a cheque": _secure("request a cheque stop"),
            "Cash deposit": _answer(
                "Cash-deposit availability and limits depend on the account and "
                "location. Check current Lala Bank guidance before visiting."
            ),
            "Cash withdrawal": _answer(
                "Withdrawal limits and charges depend on the account and channel. "
                "Review the current account terms."
            ),
            "Cheque not received": _answer(
                "Check the order status through official online banking or contact "
                "Lala Bank using official support details."
            ),
            "Back to more options": _menu(
                "more_topics", "Choose an additional banking topic."
            ),
            "Back to main topics": _menu(
                "topic_menu", "Choose a general banking topic."
            ),
        },
    ),
    "standing_order_menu": (
        "Choose a standing order topic.",
        {
            "Set up a standing order": _secure("set up a standing order"),
            "Change a standing order": _secure("change a standing order"),
            "Cancel a standing order": _secure("cancel a standing order"),
            "Standing order not paid": _answer(
                "Check the instruction status and account activity in official "
                "banking. Contact Lala Bank through official support for a specific "
                "payment issue."
            ),
            "Standing order dates": _answer(
                "Processing dates can depend on weekends, holidays and the receiving "
                "bank. Check the instruction details in official banking."
            ),
            "Back to more options": _menu(
                "more_topics", "Choose an additional banking topic."
            ),
            "Back to main topics": _menu(
                "topic_menu", "Choose a general banking topic."
            ),
        },
    ),
    "login_help": (
        "Would you like general sign-in steps?",
        {
            "Yes, show sign-in steps": (
                "login_steps",
                "Open Lala Bank’s official website or app and choose the sign-in "
                "option. Follow its security prompts. Never share your password, "
                "PIN or one-time code here. This demo cannot verify a sign-in.",
            ),
            "No, back to topics": _menu(
                "topic_menu", "Choose a general banking topic."
            ),
        },
    ),
    "login_steps": (
        "What would you like to do next?",
        {
            "I signed in": _answer(
                "I can’t verify a sign-in or access an authenticated account in this "
                "demo. For account-specific help, use the secure service inside "
                "Lala Bank’s official app or website."
            ),
            "I still need help": _answer(
                "For sign-in support, use the contact details published on Lala "
                "Bank’s official website. Never share your password, PIN or "
                "one-time code with support."
            ),
            "Back to topics": _menu("topic_menu", "Choose a general banking topic."),
        },
    ),
}


def _options_for(step: str) -> list[str]:
    menu = _MENUS.get(step)
    if menu is not None:
        return list(menu[1])
    return _FLOW_OPTIONS[step]


def transition(state: dict[str, Any], message: str) -> tuple[dict[str, Any], str]:
    """Apply fixed menu transitions; never generate free-form answers."""
    step = state.get("step", "terms")

    if step == "closed":
        return state, "This chat has ended. Start a new chat for general banking help."

    if step != "terms" and _is_account_specific(message):
        return state, (
            "This demo cannot view account or card information. Sign in to Lala "
            "Bank’s official app or website for account-specific help. I can still "
            "help with general banking topics."
        )

    if step == "terms":
        if _is_choice(message, "agree", "i agree"):
            return {"step": "customer_status"}, (
                "Are you an existing Lala Bank customer?"
            )
        if _is_choice(message, "i don't agree", "don't agree", "disagree", "no"):
            return {"step": "closed"}, "Thanks. You can close this chat."
        return state, "Please confirm whether you agree to the chat terms."

    if step == "customer_status":
        if _is_choice(message, "yes", "i do"):
            return {"step": "digital_registration"}, (
                "Are you registered for Lala Bank online or mobile banking?"
            )
        if _is_choice(message, "no", "not yet", "i don't"):
            return {"step": "topic_menu"}, (
                "This demo is unauthenticated and can help with general banking "
                "topics only. What would you like help with?"
            )
        return state, "Please choose Yes or No."

    if step == "digital_registration":
        if _is_choice(message, "yes", "i am"):
            return {"step": "account_or_card"}, (
                "Is your query about your Lala Bank account or card?"
            )
        if _is_choice(message, "no", "not yet"):
            return {"step": "topic_menu"}, (
                "I can help with general banking topics here. For account access, "
                "use Lala Bank’s official website or app."
            )
        return state, "Please choose Yes or No."

    if step == "account_or_card":
        if _is_choice(message, "yes", "account", "card"):
            return {"step": "login_help"}, (
                "This unauthenticated demo cannot service account or card queries. "
                "For those, sign in to Lala Bank’s official app or website. Would "
                "you like general sign-in steps?"
            )
        if _is_choice(message, "no", "general"):
            return {"step": "topic_menu"}, (
                "I can help with general banking topics. Choose one below."
            )
        return state, "Please choose Yes or No."

    if step == "residency":
        if _is_choice(message, "resident", "resident indian", "i am a resident"):
            return {"step": "topic_menu"}, (
                "For a resident savings account, prepare identity and address proof. "
                "Apply through Lala Bank’s official website or visit a branch; "
                "confirm the latest requirements before applying."
            )
        if _is_choice(
            message,
            "non resident",
            "non resident indian",
            "nri",
            "i am a non resident",
        ):
            return {"step": "topic_menu"}, (
                "For a non-resident savings account, check Lala Bank’s current NRI "
                "account options and document requirements on its official website "
                "or at a branch."
            )
        return state, "Please choose Resident or Non-resident Indian."

    if step == "loan_employment":
        employment = {
            "salaried": "Salaried",
            "self employed": "Self-employed",
            "other": "Other",
        }.get(_normalize(message))
        if employment is None:
            return state, "Please choose Salaried, Self-employed or Other."

        loan_type = state.get("loan_type")
        if loan_type == "Home loan" and employment == "Salaried":
            reply = (
                "Keep recent salary slips, bank statements and property papers ready."
            )
        elif loan_type == "Home loan":
            reply = (
                "Keep income proof, bank statements and property papers ready. "
                "Check the exact requirements with Lala Bank."
            )
        elif employment == "Salaried":
            reply = "Keep recent salary slips and bank statements ready."
        else:
            reply = (
                "Keep recent income proof and bank statements ready. Check the "
                "exact requirements with Lala Bank."
            )
        return {"step": "topic_menu"}, reply

    menu = _MENUS.get(step)
    if menu is not None:
        prompt, actions = menu
        for choice, (next_step, reply) in actions.items():
            if _is_choice(message, choice):
                if next_step == "loan_employment":
                    loan_type = choice
                    return {
                        "step": next_step,
                        "loan_type": loan_type,
                    }, reply
                return {"step": next_step}, reply
        return state, prompt

    raise ValueError(f"Unknown intent-chat step: {step}")


class IntentChatEngine:
    """Keep only short-lived conversation state; no database or model is used."""

    def __init__(self) -> None:
        self._sessions: dict[UUID, dict[str, Any]] = {}

    def respond(
        self,
        message: str,
        session_id: UUID | None = None,
    ) -> tuple[UUID, str, list[str]]:
        active_session_id = session_id or uuid4()
        state = self._sessions.get(active_session_id)
        if session_id is not None and state is None:
            raise ValueError("Unknown chat session. Start a new chat.")
        if state is None:
            state = {"step": "terms"}

        next_state, reply = transition(state, message)
        self._sessions[active_session_id] = next_state
        return active_session_id, reply, _options_for(next_state["step"])
