from datetime import datetime, timezone

from common.async_gws_client.licenses.models import NormalizedSeats, Subscription, SubscriptionSeats


def normalize_subscription_seats(sub: Subscription) -> Subscription:
    """Replace seats with normalized version based on the subscription's seat data.

    The Google Reseller API uses ``numberOfSeats`` for annual/fixed-term plans
    and ``maximumNumberOfSeats`` for flexible plans.  We detect the plan type
    from the seat data itself rather than matching plan-name strings so that
    the logic is resilient to new or renamed plan names.
    """
    raw = sub.seats if isinstance(sub.seats, SubscriptionSeats) else None
    plan_name = sub.plan.planName if sub.plan else None

    if raw is None:
        sub.seats = NormalizedSeats(kind=plan_name)
        return sub

    licensed = raw.licensedNumberOfSeats

    if raw.numberOfSeats is not None:
        # Annual / fixed-term: billed for the purchased seat count
        sub.seats = NormalizedSeats(
            seats=licensed, billed_seats=raw.numberOfSeats, max_seats=raw.numberOfSeats, kind=plan_name
        )
    else:
        # Flexible: billed per seat in use
        sub.seats = NormalizedSeats(
            seats=licensed, billed_seats=licensed, max_seats=raw.maximumNumberOfSeats, kind=plan_name
        )

    end_time_ms = sub.plan.commitmentInterval.endTime if sub.plan and sub.plan.commitmentInterval else None
    if end_time_ms:
        sub.renewalDate = datetime.fromtimestamp(int(end_time_ms) / 1000, tz=timezone.utc).date().isoformat()

    return sub
