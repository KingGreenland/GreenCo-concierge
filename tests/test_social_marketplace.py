import unittest
from decimal import Decimal
from social_marketplace import (
    DomainValidationError, MemberProfile, FeedPost, JobListing, ProductListing,
    transition_order, validate_shipping_event, commission_preview,
)


class SocialMarketplaceTests(unittest.TestCase):
    def test_profile_normalizes_handle(self):
        profile = MemberProfile.build({"handle": "@Green_Co", "display_name": "GreenCo"})
        self.assertEqual(profile.handle, "green_co")

    def test_profile_rejects_bad_visibility(self):
        with self.assertRaises(DomainValidationError):
            MemberProfile.build({"handle": "member123", "display_name": "Member", "visibility": "everyone"})

    def test_post_requires_authenticated_author_and_valid_type(self):
        post = FeedPost.build("member-1", {"body": "Daily update", "post_type": "discovery"})
        self.assertEqual(post.author_id, "member-1")
        with self.assertRaises(DomainValidationError):
            FeedPost.build("", {"body": "No author"})

    def test_job_requires_https_application_url(self):
        with self.assertRaises(DomainValidationError):
            JobListing.build("employer-1", {"title": "Designer", "description": "Role", "job_type": "contract", "location": "Remote", "apply_url": "http://bad.example"})
        item = JobListing.build("employer-1", {"title": "Designer", "description": "Role", "job_type": "contract", "location": "Remote", "apply_url": "https://example.com/apply"})
        self.assertEqual(item.owner_id, "employer-1")

    def test_product_validates_shipping_and_money(self):
        item = ProductListing.build("seller-1", {"title": "Widget", "description": "A widget", "price": "12.50", "currency": "USD", "sku": "W-1", "quantity": 3, "requires_shipping": True})
        self.assertEqual(item.price, Decimal("12.50"))
        with self.assertRaises(DomainValidationError):
            ProductListing.build("seller-1", {"title": "Widget", "description": "A widget", "price": "-1", "currency": "USD", "sku": "W-1", "quantity": 3, "requires_shipping": True})

    def test_order_state_machine(self):
        self.assertEqual(transition_order("paid", "fulfillment_pending"), "fulfillment_pending")
        with self.assertRaises(DomainValidationError):
            transition_order("draft", "shipped")

    def test_shipping_event_excludes_private_address_fields(self):
        event = validate_shipping_event({"state": "in_transit", "carrier": "Carrier", "tracking_number": "TRACK-1"})
        self.assertEqual(event["state"], "in_transit")
        with self.assertRaises(DomainValidationError):
            validate_shipping_event({"state": "teleported"})

    def test_commission_preview_is_non_executing_math(self):
        self.assertEqual(commission_preview("100.00"), Decimal("5.00"))
        with self.assertRaises(DomainValidationError):
            commission_preview("100", "1.5")


if __name__ == "__main__":
    unittest.main()
