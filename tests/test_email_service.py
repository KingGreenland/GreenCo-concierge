import os
import unittest
from unittest.mock import patch

import email_service


class EmailServiceTests(unittest.TestCase):
    def test_builds_plain_text_and_html_email(self):
        draft = email_service.build_draft(
            "client@example.com", "Project update", "Hello <client>\nNext steps"
        )
        self.assertEqual(draft["to"], "client@example.com")
        self.assertEqual(draft["subject"], "Project update")
        self.assertIn("Hello <client>", draft["text"])
        self.assertIn("Hello &lt;client&gt;", draft["html"])
        self.assertIn("<br>", draft["html"])

    def test_rejects_header_injection(self):
        with self.assertRaises(email_service.EmailValidationError):
            email_service.build_draft(
                "client@example.com", "Hello\nBcc: attacker@example.com", "Body"
            )

    def test_email_body_allows_lines_but_rejects_hidden_controls(self):
        draft = email_service.build_draft(
            "client@example.com", "Status update", "First line\nSecond line\tIndented"
        )
        self.assertIn("Second line", draft["text"])
        with self.assertRaises(email_service.EmailValidationError):
            email_service.build_draft(
                "client@example.com", "Status update", "Hidden\x00control"
            )
        with self.assertRaises(email_service.EmailValidationError):
            email_service.build_draft(
                "client@example.com", "Bad\x7fsubject", "Body"
            )

    def test_smtp_status_requires_valid_host_port_and_auth_pair(self):
        with patch.dict(os.environ, {
            "SMTP_HOST": "smtp.example.com", "SMTP_ALLOWED_HOST": "smtp.example.com", "SMTP_FROM": "greenco@example.com",
            "SMTP_PORT": "587", "SMTP_USERNAME": "", "SMTP_PASSWORD": "",
        }, clear=False):
            self.assertTrue(email_service.provider_status()["smtp_delivery_configured"])
        with patch.dict(os.environ, {
            "SMTP_HOST": "smtp.example.com\nInjected", "SMTP_FROM": "greenco@example.com",
            "SMTP_PORT": "587",
        }, clear=False):
            self.assertFalse(email_service.provider_status()["smtp_delivery_configured"])
        with patch.dict(os.environ, {
            "SMTP_HOST": "smtp.example.com", "SMTP_ALLOWED_HOST": "smtp.example.com", "SMTP_FROM": "greenco@example.com",
            "SMTP_PORT": "not-a-port", "SMTP_USERNAME": "user", "SMTP_PASSWORD": "",
        }, clear=False):
            self.assertFalse(email_service.provider_status()["smtp_delivery_configured"])

    def test_rejects_multiple_or_malformed_recipients(self):
        for address in ("a@example.com,b@example.com", "not-an-email", "Name <a@example.com>"):
            with self.subTest(address=address):
                with self.assertRaises(email_service.EmailValidationError):
                    email_service.build_draft(address, "Subject", "Body")

    def test_greenmail_address_uses_greenmail_domain(self):
        self.assertEqual(email_service.greenmail_address("King.Green"), "king.green@greenmail.com")

    def test_greenmail_address_rejects_invalid_usernames(self):
        for username in ("", ".bad", "bad.", "bad..name", "two words", "x" * 65):
            with self.subTest(username=username):
                with self.assertRaises(email_service.EmailValidationError):
                    email_service.greenmail_address(username)

    def test_smtp_delivery_uses_starttls_and_configured_sender(self):
        env = {
            "SMTP_HOST": "smtp.example.com",
            "SMTP_ALLOWED_HOST": "smtp.example.com",
            "SMTP_FROM": "greenco@example.com",
            "SMTP_PORT": "587",
            "SMTP_USERNAME": "greenco",
            "SMTP_PASSWORD": "not-a-real-secret",
        }
        with patch.dict(os.environ, env, clear=False), patch.object(email_service.smtplib, "SMTP") as smtp_cls, patch.object(email_service.access_boundary, "authorize_access", return_value=True) as authorize:
            result = email_service.send_via_smtp(
                "client@example.com", "Approved update", "Hello from GreenCo",
                member_id="member-1", access_grant_id="grant-1", member_confirmed=True,
                usage_cost_approved=True
            )
            smtp = smtp_cls.return_value.__enter__.return_value
            self.assertEqual(result, {"sent": True, "provider": "smtp"})
            authorize.assert_called_once_with("member-1", "grant-1", "email_account", "client@example.com", "send")
            smtp.starttls.assert_called_once()
            smtp.login.assert_called_once_with("greenco", "not-a-real-secret")
            smtp.send_message.assert_called_once()


    def test_smtp_delivery_rejects_host_outside_owner_allowlist(self):
        env = {
            "SMTP_HOST": "smtp-attacker.example",
            "SMTP_ALLOWED_HOST": "smtp.example.com",
            "SMTP_FROM": "greenco@example.com",
            "SMTP_PORT": "587",
        }
        with patch.dict(os.environ, env, clear=False), \
             patch.object(email_service.access_boundary, "authorize_access", return_value=True), \
             patch.object(email_service.smtplib, "SMTP") as smtp_cls:
            with self.assertRaisesRegex(RuntimeError, "owner-approved"):
                email_service.send_via_smtp(
                    "client@example.com", "Not sent", "No outbound delivery",
                    member_id="member-1", access_grant_id="grant-1",
                    member_confirmed=True, usage_cost_approved=True,
                )
            smtp_cls.assert_not_called()

    def test_smtp_delivery_requires_separate_cost_approval(self):
        with patch.object(email_service.access_boundary, "authorize_access", return_value=True), \
             patch.object(email_service.smtplib, "SMTP") as smtp_cls:
            with self.assertRaises(PermissionError):
                email_service.send_via_smtp(
                    "client@example.com", "Unapproved cost", "Do not send",
                    member_id="member-1", access_grant_id="grant-1", member_confirmed=True,
                    usage_cost_approved=False,
                )
            smtp_cls.assert_not_called()

    def test_smtp_delivery_denies_missing_or_insufficient_member_grant(self):
        with patch.object(email_service.access_boundary, "authorize_access", return_value=False) as authorize, \
             patch.object(email_service.smtplib, "SMTP") as smtp_cls:
            with self.assertRaises(PermissionError):
                email_service.send_via_smtp(
                    "client@example.com", "Unapproved", "Do not send",
                    member_id="member-1", access_grant_id="grant-1", member_confirmed=True,
                    usage_cost_approved=True
                )
            authorize.assert_called_once_with("member-1", "grant-1", "email_account", "client@example.com", "send")
            smtp_cls.assert_not_called()

    def test_smtp_delivery_fails_closed_without_configuration(self):
        with patch.dict(os.environ, {"SMTP_HOST": "", "SMTP_FROM": ""}, clear=False), \
             patch.object(email_service.access_boundary, "authorize_access", return_value=True):
            with self.assertRaises(RuntimeError):
                email_service.send_via_smtp("client@example.com", "Subject", "Body",
                    member_id="member-1", access_grant_id="grant-1", member_confirmed=True,
                    usage_cost_approved=True)


if __name__ == "__main__":
    unittest.main()
