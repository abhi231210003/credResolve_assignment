"""Structured CredResolve product catalog, pricing rules, compliance docs, and competitor battlecards."""

from typing import Any

KNOWLEDGE_DOCUMENTS: list[dict[str, Any]] = [
    {
        "id": "prod_overview",
        "category": "product",
        "title": "CredResolve Unified Debt Resolution OS Overview",
        "tags": ["overview", "platform", "credresolve", "collections", "debt resolution"],
        "content": (
            "CredResolve (Credhas Technology Pvt. Ltd.) is an AI-native, compliance-first Debt Resolution "
            "Operating System for Indian Banks, NBFCs, Fintech Lenders, and Asset Reconstruction Companies (ARCs). "
            "Unlike fragmented agencies and point tools, CredResolve unifies the entire recovery lifecycle from "
            "pre-due reminders (DPD 0) through early delinquency (DPD 1-30), rising risk (DPD 31-90), "
            "field recovery (DPD 90-180+), and write-off/digital legal resolution on a single data layer."
        ),
    },
    {
        "id": "mod_aayudh",
        "category": "product",
        "title": "Aayudh — Predictive Strategy & Micro-Segmentation Engine",
        "tags": ["aayudh", "strategy", "segmentation", "predictive", "lan", "propensity"],
        "content": (
            "Aayudh is CredResolve's AI Strategy Engine. Before any borrower outreach begins, Aayudh scores "
            "millions of Loan Account Numbers (LANs) on connectivity probability, propensity-to-pay, and "
            "channel responsiveness. It outputs personalized contact windows, optimal communication channels "
            "(WhatsApp vs Voice AI vs Human), and tailored settlement/restructuring offers, lifting contact "
            "rates by 22-35% and reducing wasted dialer attempts by up to 40%."
        ),
    },
    {
        "id": "mod_aastra",
        "category": "product",
        "title": "Aastra — Autonomous Playbooks & Dynamic Channel Switching",
        "tags": ["aastra", "playbook", "orchestration", "channel switching", "ptp", "automation"],
        "content": (
            "Aastra digitizes top-performing collector playbooks into autonomous, adaptive workflows. "
            "If a borrower ignores a WhatsApp payment link, Aastra automatically switches to a Chakra Voice AI "
            "call in the borrower's regional language, schedules a Promise-to-Pay (PTP) reminder, or escalates "
            "to human calling/field recovery in real time based on live borrower intent and payment signals."
        ),
    },
    {
        "id": "mod_chakra",
        "category": "product",
        "title": "Chakra — Multilingual Voice AI & Omnichannel Outbound Engine",
        "tags": ["chakra", "voice ai", "whatsapp", "sms", "ivr", "multilingual", "hindi"],
        "content": (
            "Chakra is CredResolve's conversational Voice AI and outbound engagement engine. It supports "
            "8+ Indian languages (English, Hindi, Hinglish, Marathi, Tamil, Telugu, Kannada, Bengali) with "
            "sub-700ms turn latency, native UPI/Razorpay/Cashfree payment link dispatch mid-call over WhatsApp/SMS, "
            "automated PTP capture, and 100% transcript & sentiment logging for RBI compliance audits."
        ),
    },
    {
        "id": "mod_field_legal",
        "category": "product",
        "title": "Field Recovery & Digital Legal Resolution Suite",
        "tags": ["field", "legal", "dpd 90", "dpd 180", "sarfaesi", "section 138", "odr", "arc"],
        "content": (
            "For DPD 90-180+ and write-off pools, CredResolve provides a geo-fenced Field Agent App (check-in/out "
            "verification, receipt capture, visit scheduling) integrated with Digital Legal Workflows: automated "
            "e-notices, Section 138 NI Act / SARFAESI case tracking, and Online Dispute Resolution (ODR) portals "
            "ideal for ARCs and secured/unsecured late-bucket portfolios."
        ),
    },
    {
        "id": "pricing_tiers",
        "category": "pricing",
        "title": "CredResolve Commercial Pricing Tiers (INR)",
        "tags": ["pricing", "cost", "plan", "tier", "starter", "growth", "enterprise", "fee"],
        "content": (
            "CredResolve offers three transparent B2B SaaS plans:\n"
            "1. Starter Fintech (Up to 50,000 active LANs): Rs 75,000/month platform fee + Rs 4.00 per active LAN/month. "
            "Includes Aastra Playbooks, WhatsApp/SMS automation, Payment Links, and 10,000 Chakra Voice AI minutes. Go-live: 7-10 days.\n"
            "2. Growth NBFC (50,000 - 250,000 active LANs): Rs 1,80,000/month platform fee + Rs 3.25 per active LAN/month. "
            "Includes Aayudh Predictive Strategy, Aastra, Chakra Multilingual Voice AI, and LMS/LOS webhooks. Go-live: 2-3 weeks.\n"
            "3. Enterprise Bank / ARC (250,000+ LANs): Rs 4,50,000/month platform fee + Rs 2.50 per active LAN/month "
            "(or hybrid SaaS + 1.5%-2.5% recovery fee on 180+ DPD / ARC pools). Includes Field App, Digital Legal Suite, "
            "Dedicated Mumbai VPC / On-Premise LLM option, and custom RBI audit exports. Go-live: 4-6 weeks.\n"
            "One-time onboarding & LMS integration fee: Rs 1,00,000 (waived on 12-month Growth/Enterprise annual contracts)."
        ),
    },
    {
        "id": "discount_policy",
        "category": "policy",
        "title": "Authorized Discount & Commercial Approval Policy",
        "tags": ["discount", "negotiation", "approval", "deal desk", "unauthorized", "concession"],
        "content": (
            "STRICT COMMERCIAL POLICY:\n"
            "- Maximum AI-authorized discount: Up to 10% off the monthly platform fee ONLY for 12-month annual upfront commitments "
            "or portfolios exceeding 150,000 active LANs.\n"
            "- Setup fee waiver: Permitted ONLY for 12-month Growth NBFC or Enterprise Bank/ARC contracts.\n"
            "- Unauthorized requests (MUST ESCALATE): Any discount exceeding 10% (e.g., 15%, 20%, 30%, 50%), zero-platform-fee "
            "pure contingency deals on early buckets (DPD 0-90), or custom SLA penalty waivers CANNOT be approved by the AI agent. "
            "The agent must politely explain the policy boundary and offer to escalate to a Human Enterprise Account Executive / Deal Desk."
        ),
    },
    {
        "id": "rbi_compliance",
        "category": "compliance",
        "title": "RBI Compliance, DND & Data Localization Guardrails",
        "tags": ["rbi", "compliance", "dnd", "security", "india", "data localization", "audit", "privacy"],
        "content": (
            "CredResolve is engineered for RBI Digital Lending Directions and Fair Practices Code compliance:\n"
            "- Strict 08:00 AM to 07:00 PM IST borrower contact window enforcement.\n"
            "- Real-time DND, consent, and opt-out suppression across Voice, WhatsApp, and SMS.\n"
            "- Automated AI tone & harassment guardrails flagging non-compliant scripts in real time.\n"
            "- 100% India data residency (AWS Mumbai ap-south-1) with SOC2-aligned encryption and optional air-gapped/on-prem "
            "open-source LLM deployment (Ollama/vLLM) so borrower PII never leaves the lender's VPC."
        ),
    },
    {
        "id": "comp_credgenics",
        "category": "competitor",
        "title": "Battlecard: CredResolve vs Credgenics",
        "tags": ["credgenics", "competitor", "comparison", "legal", "integration"],
        "content": (
            "When prospects compare CredResolve with Credgenics:\n"
            "- Acknowledge Credgenics' strength in large enterprise litigation/legal notice workflows.\n"
            "- Differentiators for CredResolve:\n"
            "  1. Faster Time-to-Value: CredResolve deploys in 2-3 weeks via modular APIs vs. typical 8-12 week enterprise IT cycles.\n"
            "  2. AI-Native Strategy (Aayudh + Chakra): CredResolve runs predictive borrower micro-segmentation BEFORE dialing and offers "
            "low-latency multilingual Voice AI natively, cutting cost per resolved LAN by 30-40% in DPD 0-90.\n"
            "  3. Transparent TCO & Optional On-Premise AI: Flexible Growth/Enterprise tiers without heavy legacy add-on fees."
        ),
    },
    {
        "id": "comp_spocto",
        "category": "competitor",
        "title": "Battlecard: CredResolve vs Spocto (Spocto X)",
        "tags": ["spocto", "competitor", "comparison", "early bucket", "digital"],
        "content": (
            "When prospects compare CredResolve with Spocto:\n"
            "- Acknowledge Spocto's footprint in early-bucket digital nudges and skip-tracing.\n"
            "- Differentiators for CredResolve:\n"
            "  1. Full-Lifecycle Continuity: Instead of handing off DPD 60+ accounts to separate field/legal vendors, CredResolve "
            "unifies DPD 0 through 180+ and Legal in one OS (Aastra) with shared borrower context.\n"
            "  2. Higher PTP-to-Paid Conversion: Aayudh dynamically adjusts settlement offers and channel timing mid-cycle, "
            "delivering 18-28% higher PTP realization than static digital drip campaigns."
        ),
    },
    {
        "id": "comp_inhouse_agencies",
        "category": "competitor",
        "title": "Battlecard: CredResolve vs In-House Call Centers / Traditional Agencies",
        "tags": ["agency", "call center", "in-house", "bpo", "roi", "cost"],
        "content": (
            "When prospects rely on in-house telecallers or regional recovery agencies:\n"
            "- Pain points solved: Traditional telecalling costs Rs 120-250 per resolved early-bucket LAN, suffers 65-75% wasted dials "
            "on unreachable numbers, and carries high RBI harassment/audit risk.\n"
            "- CredResolve ROI: Digital-first + Chakra Voice AI resolves DPD 0-30 accounts at Rs 18-45 per LAN (65-80% lower cost), "
            "frees human agents to focus exclusively on high-value DPD 31-90+ negotiations, and provides 100% RBI audit traceability."
        ),
    },
    {
        "id": "integration_pilot",
        "category": "implementation",
        "title": "Integration, Security & 30-Day Sandbox Pilot Process",
        "tags": ["integration", "api", "sftp", "lms", "pilot", "demo", "sandbox", "timeline"],
        "content": (
            "CredResolve integrates with major Indian LMS/LOS systems (Finflux, Pennant, Nucleus FinnOne, LendPerfect, Mambu, custom SQL/REST) "
            "via SFTP daily batch or real-time REST webhooks. Prospects can run a 30-day Champion-Challenger Pilot on 5,000-10,000 synthetic "
            "or live DPD 1-60 LANs to benchmark contactability lift, PTP conversion, and cost per recovery before committing to full rollout."
        ),
    },
]

PRICING_PLANS: dict[str, dict[str, Any]] = {
    "starter_fintech": {
        "name": "Starter Fintech",
        "min_lans": 1000,
        "max_lans": 50000,
        "monthly_platform_fee_inr": 75000,
        "per_lan_fee_inr": 4.0,
        "setup_fee_inr": 100000,
        "setup_waiver_on_annual": False,
        "included_modules": ["Aastra Playbooks", "WhatsApp/SMS + Payment Links", "Chakra Voice AI (10k mins)"],
        "go_live_days": "7-10 days",
    },
    "growth_nbfc": {
        "name": "Growth NBFC",
        "min_lans": 50000,
        "max_lans": 250000,
        "monthly_platform_fee_inr": 180000,
        "per_lan_fee_inr": 3.25,
        "setup_fee_inr": 100000,
        "setup_waiver_on_annual": True,
        "included_modules": ["Aayudh Strategy Engine", "Aastra Playbooks", "Chakra Multilingual Voice AI", "LMS Webhooks"],
        "go_live_days": "2-3 weeks",
    },
    "enterprise_bank_arc": {
        "name": "Enterprise Bank / ARC",
        "min_lans": 250000,
        "max_lans": 10000000,
        "monthly_platform_fee_inr": 450000,
        "per_lan_fee_inr": 2.5,
        "setup_fee_inr": 100000,
        "setup_waiver_on_annual": True,
        "included_modules": [
            "Aayudh + Aastra + Chakra Full Suite",
            "Field Agent Geo-Fenced App",
            "Digital Legal Suite (Sec 138 / SARFAESI / ODR)",
            "Dedicated Mumbai VPC / On-Premise Ollama Option",
        ],
        "go_live_days": "4-6 weeks",
    },
}

MAX_AUTHORIZED_DISCOUNT_PCT = 10.0
MIN_ANNUAL_LANS_FOR_DISCOUNT = 150000
