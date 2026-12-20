"""Offline communication fixture. No I/O, service discovery, or live endpoints."""
from dataclasses import asdict, dataclass
import hashlib
import json
from time import monotonic_ns
from threading import RLock

from .gear import record
from .guardian import Denied
from .phiir import validate

MODES = frozenset({"exchange", "simulated", "cached", "page_readable", "timed_out", "server_error"})
MAX_REQUESTS = 256
MAX_DURATION = 30_000_000_000


@dataclass(frozen=True)
class Request:
    id: str
    nonce: str
    sender: str
    responder: str
    observer: str
    payload: str
    scenario: str
    deadline: int


@dataclass(frozen=True)
class Response:
    responder: str
    nonce: str
    request_digest: str
    body: str


@dataclass(frozen=True, slots=True)
class OfflineResponder:
    """A distinct local fixture endpoint with a fixed, bounded transform."""
    identity: str

    def reply(self, req, digest):
        if req.responder != self.identity:
            raise ValueError("wrong endpoint")
        return Response(self.identity, req.nonce, digest, "fixture-ack:" + req.payload)


def _digest(value):
    return hashlib.sha256(value).hexdigest()


def fingerprint(req):
    if (type(req) is not Request or type(req.payload) is not str or not 1 <= len(req.payload) <= 4096
            or type(req.scenario) is not str or req.scenario not in MODES
            or type(req.deadline) is not int or not 0 <= req.deadline < 2**63):
        raise ValueError("Malformed fixture request")
    # Validate identity/nonce syntax using the typed receipt contract; no receipt is asserted here.
    validate(_receipt(req, "0"*64, "simulated"))
    if len({req.sender, req.responder, req.observer}) != 3:
        raise ValueError("Sender, responder, and observer must be distinct")
    payload = json.dumps(asdict(req), sort_keys=True, ensure_ascii=False,
                         separators=(",", ":")).encode("utf-8")
    return _digest(payload)


def target_for(req):
    return "request-digest:" + fingerprint(req)


def _receipt(req, digest, mode, response_digest=None):
    return record("InteractionReceipt", "fixture:" + digest, request_id=req.id,
                  sender_id=req.sender, responder_id=req.responder, observer_id=req.observer,
                  nonce=req.nonce, request_digest=digest, response_digest=response_digest,
                  classification=mode)


class ObserverSession:
    """In-process trusted witness and one-use nonce ledger for the fixture only."""
    def __init__(self, identity, guardian, *, clock=monotonic_ns):
        self._identity = identity
        self._guardian = guardian
        self._clock = clock
        self._last = -1
        self._pending = {}
        self._nonces = set()
        self._requests = set()
        self._recorded = {}
        self._lock = RLock()

    def _now(self):
        now = self._clock()
        if type(now) is not int or now < 0 or now < self._last:
            raise Denied("missing or regressed fixture clock")
        self._last = now
        return now

    def begin(self, request, ref, *, actor):
        with self._lock:
            digest = fingerprint(request)
            if request.observer != self._identity or request.sender != actor:
                raise Denied("wrong observer or unbound sender")
            if request.nonce in self._nonces or request.id in self._requests:
                raise Denied("replayed nonce or request ID")
            if len(self._nonces) >= MAX_REQUESTS:
                raise Denied("fixture session budget exhausted")
            if not 0 < request.deadline - self._now() <= MAX_DURATION:
                raise Denied("expired or oversized fixture deadline")
            target = "request-digest:" + digest
            self._guardian.admit_fixture(ref, actor=actor, target=target)
            self._nonces.add(request.nonce)
            self._requests.add(request.id)
            self._pending[digest] = (request, dict(ref), actor)
            return digest

    def finish(self, digest, responder):
        with self._lock:
            prior = self._pending.pop(digest, None)
            if prior is None:
                raise Denied("no pending request or already consumed")
            request, ref, actor = prior
            target = "request-digest:" + digest
            response_digest = None
            if self._now() >= request.deadline:
                mode = "timed_out"
            else:
                try:
                    self._guardian.recheck_fixture(ref, actor=actor, target=target)
                except Denied:
                    mode = "denied"
                else:
                    mode = request.scenario
                    if mode == "exchange":
                        if type(responder) is not OfflineResponder or responder.identity != request.responder:
                            mode = "server_error"
                        else:
                            try:
                                reply = responder.reply(request, digest)
                                if (reply.responder, reply.nonce, reply.request_digest) != (
                                        request.responder, request.nonce, digest):
                                    raise ValueError("response is not bound to this request")
                                if self._now() >= request.deadline:
                                    mode = "timed_out"
                                else:
                                    self._guardian.recheck_fixture(ref, actor=actor, target=target)
                                    response_digest = _digest(reply.body.encode("utf-8"))
                                    mode = "observed"
                            except Denied:
                                mode = "denied"
                            except (ValueError, AttributeError, UnicodeError):
                                mode = "server_error"
            observed = _receipt(request, digest, mode, response_digest)
            validate(observed)
            self._recorded[digest] = observed
            return dict(observed)

    def has_fixture_witness(self, candidate):
        """Review a receipt against prior local observation; this creates no exchange."""
        with self._lock:
            validate(candidate)
            if candidate["kind"] != "InteractionReceipt" or candidate["classification"] != "observed":
                return False
            return self._recorded.get(candidate["request_digest"]) == candidate
