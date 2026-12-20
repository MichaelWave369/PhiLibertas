"""Fail-closed authority for fixed local operations. Does not dispatch commands."""
from dataclasses import dataclass
from threading import RLock
from time import monotonic_ns

from .gear import record
from .phiir import RecordError, content_digest, validate

CREATE_CLAIM = "claim.create"
LOCAL_FIXTURE = "handshake.fixture"
ACTIONS = frozenset({CREATE_CLAIM, LOCAL_FIXTURE})
MAX_GRANT_DURATION = 300_000_000_000


class Denied(PermissionError):
    pass


@dataclass(frozen=True)
class Grant:
    id: str
    actor: str
    action: str
    target: str
    not_before: int
    expires: int
    allowed: bool = True


def grant_ref(ref_id, grant):
    """A reference is deliberately not an authorization."""
    return record("AuthorizationReference", ref_id, grant_id=grant.id, actor_id=grant.actor,
                  action=grant.action, target_id=grant.target)


class Guardian:
    def __init__(self, trusted_grants, *, clock=monotonic_ns):
        self._grants = {}
        for grant in trusted_grants:
            if type(grant) is not Grant:
                raise ValueError("Only provisioned Grant objects are accepted")
            if (grant.id in self._grants or grant.action not in ACTIONS or type(grant.allowed) is not bool
                    or type(grant.not_before) is not int or type(grant.expires) is not int
                    or grant.not_before < 0 or not 0 < grant.expires - grant.not_before <= MAX_GRANT_DURATION):
                raise ValueError("Invalid grant")
            validate(grant_ref("provisioning-check", grant))
            self._grants[grant.id] = grant
        self._revoked = set()
        self._consumed = set()
        self._clock = clock
        self._last = -1
        self._lock = RLock()

    def revoke(self, grant_id):
        with self._lock:
            if grant_id not in self._grants:
                raise Denied("missing grant")
            self._revoked.add(grant_id)

    def _check(self, ref, *, actor, action, target, already_admitted=False):
        if action not in ACTIONS:
            raise Denied("prohibited action")
        if ref is None:
            raise Denied("missing reference")
        try:
            validate(ref)
        except RecordError as exc:
            raise Denied("invalid reference") from exc
        if ref["kind"] != "AuthorizationReference":
            raise Denied("wrong record kind")
        if (ref["actor_id"], ref["action"], ref["target_id"]) != (actor, action, target):
            raise Denied("exact scope mismatch")
        grant = self._grants.get(ref["grant_id"])
        if grant is None:
            raise Denied("missing grant")
        if (grant.actor, grant.action, grant.target) != (actor, action, target):
            raise Denied("exact scope mismatch")
        if grant.id in self._revoked:
            raise Denied("revoked grant")
        if not grant.allowed:
            raise Denied("explicit denial")
        try:
            now = self._clock()
        except Exception as exc:
            raise Denied("clock unavailable") from exc
        if type(now) is not int or now < 0 or now < self._last:
            raise Denied("clock unavailable or regressed")
        self._last = now
        if now < grant.not_before or now >= grant.expires:
            raise Denied("inactive or expired grant")
        if (grant.id in self._consumed) != already_admitted:
            raise Denied("grant already used" if not already_admitted else "grant not admitted")
        return grant.id

    def create_claim(self, gear, ref, *, actor, claim_id, statement):
        """Authorize the exact canonical record immediately before the local mutation."""
        candidate = record("Claim", claim_id, statement=statement, author_id=actor)
        target = "claim-digest:" + content_digest(candidate)
        with self._lock:
            grant_id = self._check(ref, actor=actor, action=CREATE_CLAIM, target=target)
            self._consumed.add(grant_id)
            return gear.claim(claim_id, statement, actor)

    def admit_fixture(self, ref, *, actor, target):
        """Reserve one synthetic request. No connection, callback or process launch."""
        with self._lock:
            grant_id = self._check(ref, actor=actor, action=LOCAL_FIXTURE, target=target)
            self._consumed.add(grant_id)

    def recheck_fixture(self, ref, *, actor, target):
        with self._lock:
            self._check(ref, actor=actor, action=LOCAL_FIXTURE, target=target, already_admitted=True)
