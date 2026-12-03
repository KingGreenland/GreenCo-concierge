import hmac
import json
import os
import re
import threading
import time
from collections import defaultdict, deque
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import database
import complaint_reporting
import human_connection_flow
import owner_auth
from dataclasses import asdict
from program_creation_ai import ProgramRequestError, ProgramSafetyBlock, create_program_plan

STARTED_AT = time.time()
VERSION = "0.8.6"
ROOT = Path(__file__).resolve().parent
RATE_WINDOW_SECONDS = 600
RATE_MAX_REQUESTS = 5
RATE_LOCK = threading.Lock()
RATE_BUCKETS = defaultdict(deque)
ALLOWED_STATUSES = {"new", "reviewing", "waiting", "accepted", "closed"}
PARTICIPATION_DISCLOSURE_VERSION = "setup-disclosure-1.2"
ALLOWED_PARTICIPATION_STATUSES = {"pending", "reviewing", "agreement_required", "approved", "declined"}

PRIVACY = """<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Privacy | GreenCo Concierge</title><body style="font:16px/1.7 system-ui;max-width:760px;margin:60px auto;padding:0 22px;color:#203328"><p><a href="/">← GreenCo Concierge</a></p><h1>Privacy notice</h1><p>This website does not currently provide user accounts or payment processing. Online inquiry storage remains disabled until GreenCo completes configuration, testing and publication of its privacy contact details.</p><h2>When online inquiry intake is enabled</h2><p>GreenCo will collect the name, email address, area of interest and project message that a visitor submits, together with the submission time and inquiry status. This information will be used only to review, respond to and manage the inquiry.</p><p>Inquiry records are retained for 365 days from submission. Records older than 365 days are automatically deleted the next time the inquiry database is accessed; if the system is idle, cleanup may occur later. Status updates do not restart that period. Records may be retained longer only where required by law or necessary to establish, exercise or defend legal claims.</p><p>Before online intake is enabled, GreenCo will publish a privacy contact address for requests to access or delete inquiry information. Until then, the website form only prepares a message in the visitor's email application; the visitor chooses the recipient and sends it. The website does not receive or store that draft. The visitor's email provider may process it under its own privacy terms.</p><h2>Product participation registration</h2><p>When product participation registration is enabled, GreenCo will collect contact details, country, GreenCo product reference and name, optional product URL, sales platform, optional non-secret merchant/account, product/catalog and price/plan references, currency, and acknowledgement records. This information is used to review product eligibility and assess whether a supported transaction integration can be configured. The product's sales/transaction currency is recorded separately from its preferred payout currency. Registration is a setup request only; it does not authorize billing or payouts. An administrator may later record the accepting customer's email, external signature method and document reference, final terms hash, acceptance/effective/expiry timestamps and review note for a separately signed product agreement. A retention schedule and privacy contact covering registration and agreement records will be published before this registration is enabled.</p><p>Do not submit passwords, API keys, bank login details, payment-card details, private keys, sensitive personal information, or confidential materials through this website.</p><p><a href="/">Return to home</a></p></body></html>"""
