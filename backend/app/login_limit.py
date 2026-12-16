"""Slows down password guessing by limiting failed logins. Knows nothing about HTTP.

Two limits apply over the same period:
- per username from one address: stops guessing one person's password
- per address: stops trying a few common passwords on many usernames
"""

import ipaddress
from datetime import UTC, datetime, timedelta

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.models import LoginAttempt

WINDOW = timedelta(minutes=15)
MAX_FAILURES_PER_USERNAME = 5
MAX_FAILURES_PER_ADDRESS = 20


class TooManyAttempts(Exception):
    def __init__(self, retry_after: timedelta) -> None:
        super().__init__("Too many failed logins.")
        self.retry_after = retry_after


def normalise_address(host: str) -> str:
    """Return the address to count against.

    One home connection usually gets a whole /64 block of IPv6 addresses, so count the
    block. Otherwise an attacker could use a new address for every guess.
    """
    try:
        address = ipaddress.ip_address(host)
    except ValueError:
        return host[:64]
    if isinstance(address, ipaddress.IPv4Address):
        return str(address)
    if address.ipv4_mapped:
        return str(address.ipv4_mapped)
    return str(ipaddress.ip_network((int(address), 64), strict=False))


def start_attempt(session: Session, username: str, ip_address: str) -> None:
    """Count this login as a failure until proven otherwise, or raise TooManyAttempts.

    Call this before checking the password. Counting afterwards would let many guesses
    sent at the same moment all get in before the first failure is recorded.
    """
    # Logins from one address take turns here, until the commit below.
    session.execute(select(func.pg_advisory_xact_lock(func.hashtext(ip_address))))
    now = datetime.now(UTC)
    recent = session.execute(
        select(LoginAttempt.username, LoginAttempt.attempted_at)
        .where(LoginAttempt.ip_address == ip_address, LoginAttempt.attempted_at > now - WINDOW)
        .order_by(LoginAttempt.attempted_at.desc())
    ).all()
    from_address = [attempt.attempted_at for attempt in recent]
    for_username = [attempt.attempted_at for attempt in recent if attempt.username == username]

    # Each list is newest first. A limit lifts once its nth newest failure is too old to count.
    blocked_until = [
        times[limit - 1] + WINDOW
        for times, limit in (
            (for_username, MAX_FAILURES_PER_USERNAME),
            (from_address, MAX_FAILURES_PER_ADDRESS),
        )
        if len(times) >= limit
    ]
    if blocked_until:
        session.rollback()  # release the lock
        # Blocked attempts aren't recorded, so trying again doesn't extend the wait.
        raise TooManyAttempts(max(blocked_until) - now)

    session.add(LoginAttempt(username=username, ip_address=ip_address, attempted_at=now))
    session.commit()


def clear_attempts(session: Session, username: str, ip_address: str | None = None) -> None:
    """Forget failures for a username, from one address or (by default) from all of them.

    Also tidies away everybody's expired rows. The caller commits.
    """
    matches = LoginAttempt.username == username
    if ip_address is not None:
        matches &= LoginAttempt.ip_address == ip_address
    expired = LoginAttempt.attempted_at <= datetime.now(UTC) - WINDOW
    session.execute(delete(LoginAttempt).where(matches | expired))
