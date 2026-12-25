import os
import unittest
from unittest.mock import patch

os.environ["TELEGRAM_ALLOWED_CHAT_IDS"] = "123"
import bot


class BotTest(unittest.TestCase):
    def test_whitelist_and_id(self):
        state = {"subscriptions": {}}
        self.assertIn("未授權", bot.handle_text(999, "/status", state))
        self.assertIn("999", bot.handle_text(999, "/id", state))

    def test_format(self):
        text = bot.format_entry("2026-12-25", {"date": "2026-12-25", "projectName": "示範工程", "items": [1]})
        self.assertIn("示範工程", text)

    def test_push_only_new(self):
        state = {"subscriptions": {"123": {"keyword": "", "seen_ids": ["old"]}}}
        items = [{"id": "old"}, {"id": "new", "name": "demo", "name_zh": "示範",
                  "repo": "demo", "date": "2026-12-26", "size": 1,
                  "port": 1, "category": "x", "status": "released", "title": "示範"}]
        with patch.object(bot, "matching_items", return_value=items), \
             patch.object(bot, "save_state"):
            messages = bot.new_push_messages(state)
        self.assertEqual(len(messages), 1)
        self.assertEqual(state["subscriptions"]["123"]["seen_ids"], ["old", "new"])
        # second run: nothing new, dedup holds
        with patch.object(bot, "matching_items", return_value=items), \
             patch.object(bot, "save_state"):
            self.assertEqual(bot.new_push_messages(state), [])


if __name__ == "__main__":
    unittest.main()
