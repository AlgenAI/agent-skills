"""Kinds of personal data and of third-party services, as lower-case patterns.

To recognise a new kind or service, add one entry here (or pass --patterns at run time).
Patterns run on the lower-cased line, so write them in lower case.
"""

from __future__ import annotations

import re

# Personal-data kinds. Sensitive kinds first: they raise severity in the review. Patterns avoid
# bare words that are common in code for other reasons (uid, signature, fingerprint, health).
# Personal-data kinds. Sensitive kinds first: they raise severity in the review. Patterns avoid
# bare words that are common in code for other reasons (uid, signature, fingerprint, health).
PII = {
    "aadhaar": r"aadhaa?r|\buidai\b",
    "pan": r"\bpan_?(no|number|card)\b|\bpan\b(?=\s*[:=])",
    "passport": r"passport",
    "bank": r"bank_?account|account_?number|\bifsc\b|\bupi_?id\b|\biban\b|card_?number",
    "salary": r"salary|\bctc\b|payslip|payroll",
    "health": r"\bmedicals?\b|medical_|health_?(record|condition|data|history|insurance|info)|"
              r"diagnos(is|es|ed)(?![a-z])|disabilit|blood_?group|allerg|prescription|"
              r"sick_?leave|pregnan",
    "biometric_photo": r"biometric|face_?(id|scan|image|embedding|match)|"
                       r"fingerprint_?(scan|image|template|data)|\bphoto(graph)?s?\b|"
                       r"profile_?(pic|photo|image)|selfie|"
                       r"\b(e|digital|wet|scanned)_?signature|signature_?(image|file|url|blob)",
    "child": r"\bminors\b|is_?minor|minor_?(age|consent)|guardian_?(name|consent|id)|"
             r"parent(al)?_?consent|under_?18|is_?child|child_?(name|dob|age)",
    "religion_caste": r"religion|\bcaste\b|community_category",
    "dob_age": r"date_?of_?birth|\bdob\b|birth_?date",
    "location": r"latitude|longitude|geoloc|\bgps\b",
    "contact": r"\bemail\b|e_?mail_?address|\bphone\b|mobile_?(no|number)?\b|whatsapp|"
               r"\baddress\b",
    "person_name": r"first_?name|last_?name|full_?name|surname|given_?name",
    "employee_hr": r"employee_?(id|code|no|number)|staff_?(id|code|no)|\bemp_?(id|code)\b|"
                   r"\broster|leave_?(type|balance|request)|resign|terminat(ion|ed)_?date|"
                   r"appraisal|performance_?review|attendance",
    "customer_ids": r"customer_?(id|name|number)|client_?(id|name)|member(ship)?_?(id|no)|"
                    r"loyalty_?(id|number)|account_?holder",
    "identity_other": r"voter_?id|driving_?licen[cs]e|\bssn\b|national_?id",
    "free_text_docs": r"resume|résumé|\bcv\b|cover_?letter|transcript",
    "network_ids": r"ip_?address|user_?agent|device_?id|advertising_?id|\bgaid\b|\bidfa\b",
}
THIRD_PARTY = {
    "llm": r"anthropic|openai|bedrock|vertexai|generativeai|mistral|cohere|groq|together\.ai|"
           r"litellm",
    "speech": r"deepgram|assemblyai|elevenlabs|audio\.transcriptions|audio\.speech|"
              r"speech_?to_?text|text_?to_?speech|polly",
    "email_sms": r"sendgrid|mailgun|\bses\b|smtp|twilio|msg91|textlocal|gupshup|whatsapp|"
                 r"graph\.microsoft\.com|gmail",
    "storage": r"boto3|\bs3\b|cloudfront|azure\.storage|google\.cloud\.storage|cloudinary|"
               r"onedrive|sharepoint|dropbox|firebase",
    "analytics": r"gtag|google-analytics|googletagmanager|mixpanel|@amplitude|amplitude\.(com|"
                 r"init|getinstance)|segment\.(io|com)|hotjar|clarity\.ms|posthog|heap\.io|"
                 r"fullstory|logrocket|facebook\.net|fbq\(|react-ga|reactga\.|datalayer\.push|"
                 r"[\"'`](g-[a-z0-9]{10}|aw-\d{9,11})[\"'`/]|connect\.facebook|"
                 r"linkedin\.com/insight|snap\.licdn",
    "observability": r"sentry|datadog|newrelic|honeycomb|opentelemetry|otlp|logtail|"
                     r"bugsnag|langfuse|langsmith|helicone|traceloop|arize|openlit|"
                     r"wandb|weave\.init",
    "esign_kyc": r"docusign|zoho\s*sign|zohosign|leegality|digio|signzy|idfy|authbridge|"
                 r"digilocker|karza",
    "payments": r"razorpay|stripe|paytm|cashfree|payu|phonepe",
    "calendar_crm": r"googleapis\.com/calendar|calendar\.google|hubspot|salesforce|zoho\.(com|in)",
    "identity_provider": r"login\.microsoftonline|\bmsal|auth0|okta|cognito|keycloak|"
                         r"accounts\.google\.com|firebase/auth",
    "captcha_fonts": r"challenges\.cloudflare\.com|turnstile|recaptcha|hcaptcha|"
                     r"fonts\.googleapis\.com|fonts\.gstatic\.com|use\.typekit",
    "ai_governance": r"traccia|typesafe\.ai",
    "chat_webhooks": r"hooks\.slack\.com|slack_?webhook|discord(app)?\.com/api/webhooks|"
                     r"outlook\.office\.com/webhook|webhook\.office\.com",
}

# Personal-looking addresses at consumer mail domains in source, tests and history (C6).
CONSUMER_EMAIL = re.compile(r"[a-z0-9._%+-]{1,64}@(gmail|googlemail|yahoo|ymail|hotmail|outlook|"
                            r"live|msn|icloud|me|aol|proton|protonmail|rediffmail|zoho|gmx)"
                            r"\.(com|in|co\.in|co\.uk|me|net)\b", re.I)
