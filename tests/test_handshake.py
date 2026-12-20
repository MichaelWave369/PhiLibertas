import unittest

from philibertas.guardian import Denied, Grant, Guardian, LOCAL_FIXTURE, grant_ref
from philibertas.handshake import OfflineResponder, ObserverSession, Request, target_for


class HandshakeTests(unittest.TestCase):
    def arrange(self, *, mode="exchange", target=None):
        self.now = 1
        req = Request("q", "once", "a", "b", "c", "hi", mode, 20)
        g = Grant("grant", "a", LOCAL_FIXTURE, target or target_for(req), 0, 30)
        guardian = Guardian([g], clock=lambda: self.now)
        return req, guardian, grant_ref("ref", g), ObserverSession("c", guardian, clock=lambda: self.now)

    def test_observed_receipt_requires_exact_prior_observation(self):
        req, _, ref, obs = self.arrange()
        token = obs.begin(req, ref, actor="a")
        r = obs.finish(token, OfflineResponder("b"))
        self.assertEqual(r["classification"], "observed")
        self.assertTrue(obs.has_fixture_witness(r))
        self.assertFalse(obs.has_fixture_witness({**r, "response_digest": "1" * 64}))
        self.assertFalse(obs.has_fixture_witness({**r, "observer_id": "untrusted"}))
        spare = ObserverSession("c", Guardian([], clock=lambda: self.now), clock=lambda: self.now)
        self.assertFalse(spare.has_fixture_witness(r))
        for replay in (lambda: obs.finish(token, OfflineResponder("b")),
                       lambda: obs.begin(req, ref, actor="a")):
            with self.assertRaises(Denied):
                replay()

    def test_nongenuine_receipts_never_pass(self):
        for mode in ("simulated", "cached", "page_readable", "timed_out", "server_error"):
            with self.subTest(mode=mode):
                req, _, ref, obs = self.arrange(mode=mode)
                r = obs.finish(obs.begin(req, ref, actor="a"), OfflineResponder("b"))
                self.assertEqual(r["classification"], mode)
                self.assertFalse(obs.has_fixture_witness(r))
                self.assertFalse(obs.has_fixture_witness({**r, "classification": "observed"}))

    def test_revoked_expired_deadline_and_wrong_responder(self):
        for outcome in ("denied", "timed_out", "server_error"):
            with self.subTest(outcome=outcome):
                req, guardian, ref, obs = self.arrange()
                token = obs.begin(req, ref, actor="a")
                if outcome == "denied":
                    guardian.revoke(ref["grant_id"])
                if outcome == "timed_out":
                    self.now = req.deadline
                r = obs.finish(token, OfflineResponder("wrong" if outcome == "server_error" else "b"))
                self.assertEqual(r["classification"], outcome)
                self.assertIsNone(r["response_digest"])

    def test_endpoint_roles_and_exact_scope_required(self):
        req, _, ref, obs = self.arrange(target="request-digest:"+"0"*64)
        with self.assertRaises(Denied):
            obs.begin(req, ref, actor="a")
        with self.assertRaises(ValueError):
            target_for(Request("x", "unique", "a", "a", "c", "hi", "exchange", 10))
