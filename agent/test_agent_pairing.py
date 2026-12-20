"""Run from agent/ with python -m unittest test_agent_pairing."""
import os
import tempfile
import unittest
from unittest.mock import patch


class Pairing(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        home = tempfile.TemporaryDirectory()
        cls.addClassCleanup(home.cleanup)
        with patch.dict(os.environ, TALLYSYNC_HOME=home.name, APPDATA=home.name):
            import agent
        cls.agent = agent

    def setUp(self):
        self.cfg = {"api_url": "https://example.org"}
        self.start = {"user_code": "ABCD-2345", "verification_url": "https://example.org/pair?code=ABCD-2345",
                      "device_code": "private", "interval": 3, "expires_in": 600}

    def test_retry_and_confirm_without_tally(self):
        agent = self.agent
        replies = [self.start, TimeoutError(), {"status": "pending"},
                   {"status": "approved", "token": "new"}, {"enabled_companies": []}]
        with patch.object(agent, "http_json", side_effect=replies) as http, \
                patch.object(agent.webbrowser, "open", return_value=True) as browser, \
                patch.object(agent.STOP, "wait", return_value=False), \
                patch.object(agent, "cycle") as cycle, patch.object(agent, "load_token", return_value=""), \
                patch.object(agent, "save_token") as save, patch.object(agent, "save_state") as reset, \
                patch.object(agent, "save_hashes"), patch.object(agent, "load_state", return_value={}):
            agent.worker(self.cfg, once=True)
            browser.assert_called_once_with(self.start["verification_url"])
            save.assert_called_once_with("new")
            reset.assert_called_once_with({})
            self.assertEqual(http.call_args.args[1:], ("https://example.org/v1/agent/settings", None, "new"))
            cycle.assert_called_once()

    def test_terminal_states_do_not_save_credentials(self):
        agent = self.agent
        for status in ("denied", "expired", "consumed", "invalid"):
            with patch.object(agent, "http_json", side_effect=[self.start, {"status": status}]), \
                    patch.object(agent.webbrowser, "open", return_value=True), \
                    patch.object(agent.STOP, "wait", return_value=False), patch.object(agent, "save_token") as save:
                self.assertFalse(agent.pair(self.cfg))
                save.assert_not_called()
