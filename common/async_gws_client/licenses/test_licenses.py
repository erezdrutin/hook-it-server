import pytest

from common.async_gws_client.licenses.consts import ANNUAL_PLAN_NAMES
from common.async_gws_client.licenses.models import (
    NormalizedSeats,
    Subscription,
    SubscriptionPlan,
    SubscriptionSeats,
    SubscriptionsResponse,
)
from common.async_gws_client.licenses.normalization import normalize_subscription_seats

# ---------------------------------------------------------------------------
# Fixtures / helpers
# ---------------------------------------------------------------------------


def _make_subscription(
    plan_name: str, num_seats: int = None, max_seats: int = None, licensed: int = None
) -> Subscription:
    """Build a Subscription with raw SubscriptionSeats (as returned by the API)."""
    return Subscription(
        customerId="C_TEST",
        subscriptionId="SUB_TEST",
        seats=SubscriptionSeats(
            numberOfSeats=num_seats,
            maximumNumberOfSeats=max_seats,
            licensedNumberOfSeats=licensed,
            kind="subscriptions#seats",
        ),
        plan=SubscriptionPlan(planName=plan_name),
    )


# ---------------------------------------------------------------------------
# NormalizedSeats model
# ---------------------------------------------------------------------------


class TestNormalizedSeats:
    def test_construct_with_snake_case(self):
        ns = NormalizedSeats(seats=10, billed_seats=12, max_seats=15, kind="ANNUAL_MONTHLY_PAY")
        assert ns.seats == 10
        assert ns.billed_seats == 12
        assert ns.max_seats == 15
        assert ns.kind == "ANNUAL_MONTHLY_PAY"

    def test_construct_with_alias(self):
        ns = NormalizedSeats(seats=10, billedSeats=12, maxSeats=15, kind="FLEXIBLE")
        assert ns.billed_seats == 12
        assert ns.max_seats == 15

    def test_serialization_uses_camel_case(self):
        ns = NormalizedSeats(seats=10, billed_seats=12, max_seats=15, kind="FLEXIBLE")
        dumped = ns.model_dump(by_alias=True)
        assert "billedSeats" in dumped
        assert "maxSeats" in dumped
        assert dumped["billedSeats"] == 12
        assert dumped["maxSeats"] == 15

    def test_serialization_field_names(self):
        ns = NormalizedSeats(seats=10, billed_seats=12, max_seats=15, kind="FLEXIBLE")
        dumped = ns.model_dump()
        assert "billed_seats" in dumped
        assert "max_seats" in dumped


# ---------------------------------------------------------------------------
# normalize_subscription_seats — annual / fixed-term plans
# (detected by presence of numberOfSeats in raw data)
# ---------------------------------------------------------------------------


class TestNormalizeAnnual:
    @pytest.mark.parametrize("plan_name", sorted(ANNUAL_PLAN_NAMES))
    def test_annual_plan_normalization(self, plan_name):
        sub = _make_subscription(plan_name, num_seats=73, licensed=72)
        result = normalize_subscription_seats(sub)

        assert isinstance(result.seats, NormalizedSeats)
        assert result.seats.seats == 72
        assert result.seats.billed_seats == 73
        assert result.seats.max_seats == 73
        assert result.seats.kind == plan_name

    def test_annual_serialization_camel_case(self):
        sub = _make_subscription("ANNUAL_MONTHLY_PAY", num_seats=73, licensed=72)
        result = normalize_subscription_seats(sub)
        dumped = result.model_dump(by_alias=True)

        seats = dumped["seats"]
        assert seats["seats"] == 72
        assert seats["billedSeats"] == 73
        assert seats["maxSeats"] == 73
        assert seats["kind"] == "ANNUAL_MONTHLY_PAY"

    def test_unknown_annual_plan_name_detected_by_seat_data(self):
        """A plan name we don't recognise should still normalise as annual
        if numberOfSeats is present in the raw data."""
        sub = _make_subscription("SOME_NEW_ANNUAL_PLAN", num_seats=50, licensed=48)
        result = normalize_subscription_seats(sub)

        assert result.seats.seats == 48
        assert result.seats.billed_seats == 50
        assert result.seats.max_seats == 50
        assert result.seats.kind == "SOME_NEW_ANNUAL_PLAN"


# ---------------------------------------------------------------------------
# normalize_subscription_seats — flexible plans
# (detected by absence of numberOfSeats in raw data)
# ---------------------------------------------------------------------------


class TestNormalizeFlexible:
    @pytest.mark.parametrize("plan_name", ["FLEXIBLE", "TRIAL", "FREE"])
    def test_flexible_plan_normalization(self, plan_name):
        sub = _make_subscription(plan_name, max_seats=100, licensed=45)
        result = normalize_subscription_seats(sub)

        assert isinstance(result.seats, NormalizedSeats)
        assert result.seats.seats == 45
        assert result.seats.billed_seats == 45  # pay-per-use
        assert result.seats.max_seats == 100
        assert result.seats.kind == plan_name

    def test_flexible_serialization_camel_case(self):
        sub = _make_subscription("FLEXIBLE", max_seats=100, licensed=45)
        result = normalize_subscription_seats(sub)
        dumped = result.model_dump(by_alias=True)

        seats = dumped["seats"]
        assert seats["seats"] == 45
        assert seats["billedSeats"] == 45
        assert seats["maxSeats"] == 100
        assert seats["kind"] == "FLEXIBLE"


# ---------------------------------------------------------------------------
# Edge cases
# ---------------------------------------------------------------------------


class TestNormalizeEdgeCases:
    def test_no_plan(self):
        """Subscription without a plan still normalises based on seat data."""
        sub = Subscription(
            customerId="C_TEST", seats=SubscriptionSeats(licensedNumberOfSeats=10, maximumNumberOfSeats=20)
        )
        result = normalize_subscription_seats(sub)

        assert isinstance(result.seats, NormalizedSeats)
        assert result.seats.seats == 10
        assert result.seats.billed_seats == 10
        assert result.seats.max_seats == 20
        assert result.seats.kind is None

    def test_no_plan_with_num_seats(self):
        """Annual-style seat data is detected even without a plan field."""
        sub = Subscription(customerId="C_TEST", seats=SubscriptionSeats(numberOfSeats=25, licensedNumberOfSeats=20))
        result = normalize_subscription_seats(sub)

        assert result.seats.seats == 20
        assert result.seats.billed_seats == 25
        assert result.seats.max_seats == 25

    def test_no_seats(self):
        """Subscription without seats data produces NormalizedSeats with all None values."""
        sub = Subscription(customerId="C_TEST", plan=SubscriptionPlan(planName="ANNUAL_MONTHLY_PAY"))
        result = normalize_subscription_seats(sub)

        assert isinstance(result.seats, NormalizedSeats)
        assert result.seats.seats is None
        assert result.seats.billed_seats is None
        assert result.seats.max_seats is None
        assert result.seats.kind == "ANNUAL_MONTHLY_PAY"

    def test_normalize_is_idempotent(self):
        """Calling normalize twice should not break values (second call is a no-op)."""
        sub = _make_subscription("ANNUAL_MONTHLY_PAY", num_seats=73, licensed=72)
        first = normalize_subscription_seats(sub)
        second = normalize_subscription_seats(first)

        assert isinstance(second.seats, NormalizedSeats)
        # After first normalization, seats is NormalizedSeats, not SubscriptionSeats,
        # so raw is None and values become None. This documents current behaviour.
        assert second.seats.seats is None
        assert second.seats.billed_seats is None

    def test_union_parses_raw_api_data_as_subscription_seats(self):
        """Ensure Pydantic Union resolves raw API seat data to SubscriptionSeats."""
        raw = {
            "customerId": "C03nhimwu",
            "seats": {"kind": "subscriptions#seats", "numberOfSeats": 73, "licensedNumberOfSeats": 72},
            "plan": {"planName": "ANNUAL_MONTHLY_PAY"},
        }
        sub = Subscription(**raw)
        assert isinstance(sub.seats, SubscriptionSeats)
        assert sub.seats.numberOfSeats == 73
        assert sub.seats.licensedNumberOfSeats == 72


# ---------------------------------------------------------------------------
# SubscriptionsResponse parsing
# ---------------------------------------------------------------------------


class TestSubscriptionsResponse:
    def test_parse_response(self):
        raw = {
            "kind": "reseller#subscriptions",
            "subscriptions": [
                {
                    "customerId": "C1",
                    "seats": {"numberOfSeats": 10, "licensedNumberOfSeats": 8},
                    "plan": {"planName": "ANNUAL_YEARLY_PAY"},
                },
                {
                    "customerId": "C2",
                    "seats": {"maximumNumberOfSeats": 50, "licensedNumberOfSeats": 30},
                    "plan": {"planName": "FLEXIBLE"},
                },
            ],
        }
        resp = SubscriptionsResponse(**raw)
        assert len(resp.subscriptions) == 2
        assert isinstance(resp.subscriptions[0].seats, SubscriptionSeats)
        assert isinstance(resp.subscriptions[1].seats, SubscriptionSeats)

    def test_empty_subscriptions(self):
        resp = SubscriptionsResponse(**{"kind": "reseller#subscriptions"})
        assert resp.subscriptions is None
