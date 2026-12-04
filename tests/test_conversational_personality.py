import unittest
from datetime import datetime, timedelta, timezone

from conversational_personality import (
    ConversationProfile, ConversationProfileError, build_social_conversation_starters,
    conversation_style_context, profile_for_storage,
)


class ConversationalPersonalityTests(unittest.TestCase):
    def test_builds_voice_dialect_and_delivery_preferences(self):
        profile = ConversationProfile.build({
            "voice_provider": "configured-provider",
            "voice_id": "voice-en-01",
            "voice_label": "Warm neutral",
            "locale": "en-US",
            "dialect": "Pennsylvania English",
            "speech_rate": 1.05,
            "tone": "warm",
            "formality": "casual",
            "pace": "natural",
            "preferred_phrases": ["Sounds good"],
            "avoid_phrases": ["As an AI language model"],
            "interests": ["robotics", "science"],
        })
        context = conversation_style_context(profile)
        self.assertEqual(context["voice"]["voice_id"], "voice-en-01")
        self.assertEqual(context["voice"]["dialect"], "Pennsylvania English")
        self.assertEqual(context["delivery"]["preferred_phrases"], ["Sounds good"])
        self.assertEqual(context["interests"], ["robotics", "science"])

    def test_rejects_unsupported_rate_and_feed_without_opt_in(self):
        with self.assertRaises(ConversationProfileError):
            ConversationProfile.build({"speech_rate": 2.0})
        with self.assertRaises(ConversationProfileError):
            ConversationProfile.build({"social_feed_mode": "highlights"})

    def test_learning_can_be_disabled_and_profile_is_json_safe(self):
        profile = ConversationProfile.build({"learning_enabled": False, "interests": ["science"]})
        stored = profile_for_storage(profile)
        self.assertFalse(stored["learning_enabled"])
        self.assertEqual(stored["interests"], ["science"])
        self.assertNotIn("audio", stored)
        self.assertNotIn("biometric_template", stored)

    def test_social_feed_requires_explicit_opt_in_and_uses_only_authorized_friend_posts(self):
        now = datetime.now(timezone.utc)
        profile = ConversationProfile.build({
            "social_feed_enabled": True,
            "social_feed_mode": "conversation_starters",
            "interests": ["robotics"],
        })
        posts = [
            {"authorized": True, "is_friend": True, "visibility": "friends",
             "is_private_message": False, "post_id": "p1", "author_display_name": "Alex",
             "body": "I visited a robotics exhibit", "created_at": now - timedelta(hours=2)},
            {"authorized": False, "is_friend": True, "visibility": "friends",
             "is_private_message": False, "post_id": "p2", "author_display_name": "Sam",
             "body": "robotics", "created_at": now},
            {"authorized": True, "is_friend": True, "visibility": "private",
             "is_private_message": False, "post_id": "p3", "author_display_name": "Pat",
             "body": "robotics", "created_at": now},
            {"authorized": True, "is_friend": True, "visibility": "friends",
             "is_private_message": True, "post_id": "p4", "author_display_name": "Jo",
             "body": "robotics", "created_at": now},
        ]
        result = build_social_conversation_starters(profile, posts, now=now)
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["post_id"], "p1")
        self.assertEqual(result[0]["topic_matches"], ["robotics"])

    def test_feed_off_returns_no_prompts(self):
        profile = ConversationProfile.build({"social_feed_enabled": False})
        self.assertEqual(build_social_conversation_starters(profile, []), [])

    def test_stale_and_future_posts_are_ignored(self):
        now = datetime.now(timezone.utc)
        profile = ConversationProfile.build({"social_feed_enabled": True, "social_feed_mode": "highlights"})
        posts = [
            {"authorized": True, "is_friend": True, "visibility": "public",
             "is_private_message": False, "post_id": "old", "author_display_name": "A",
             "body": "news", "created_at": now - timedelta(days=20)},
            {"authorized": True, "is_friend": True, "visibility": "public",
             "is_private_message": False, "post_id": "future", "author_display_name": "B",
             "body": "news", "created_at": now + timedelta(days=1)},
        ]
        self.assertEqual(build_social_conversation_starters(profile, posts, now=now), [])


if __name__ == "__main__":
    unittest.main()
