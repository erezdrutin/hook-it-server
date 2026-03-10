from pydantic import BaseModel, ConfigDict, Field


class NormalizedSeats(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    seats: int | None = None  # currently in use (licensedNumberOfSeats)
    billed_seats: int | None = Field(default=None, alias="billedSeats")  # paying for
    max_seats: int | None = Field(default=None, alias="maxSeats")  # maximum allowed
    kind: str | None = None  # plan kind (e.g. "ANNUAL_MONTHLY_PAY", "FLEXIBLE", etc.)


class SubscriptionSeats(BaseModel):
    numberOfSeats: int | None = None
    maximumNumberOfSeats: int | None = None
    licensedNumberOfSeats: int | None = None
    kind: str | None = None


class CommitmentInterval(BaseModel):
    startTime: str | None = None
    endTime: str | None = None


class SubscriptionPlan(BaseModel):
    planName: str | None = None
    isCommitmentPlan: bool | None = None
    commitmentInterval: CommitmentInterval | None = None


class SubscriptionRenewalSettings(BaseModel):
    renewalType: str | None = None
    kind: str | None = None


class SubscriptionTrialSettings(BaseModel):
    isInTrial: bool | None = None
    trialEndTime: str | None = None


class Subscription(BaseModel):
    kind: str | None = None
    customerId: str
    subscriptionId: str | None = None
    skuId: str | None = None
    skuName: str | None = None
    creationTime: str | None = None
    seats: SubscriptionSeats | NormalizedSeats | None = None
    plan: SubscriptionPlan | None = None
    status: str | None = None
    customerDomain: str | None = None
    renewalSettings: SubscriptionRenewalSettings | None = None
    renewalDate: str | None = None
    trialSettings: SubscriptionTrialSettings | None = None
    resourceUiUrl: str | None = None
    billingMethod: str | None = None
    suspensionReasons: list[str] | None = None
    purchaseOrderId: str | None = None
    dealCode: str | None = None


class SubscriptionsResponse(BaseModel):
    kind: str | None = None
    subscriptions: list[Subscription] | None = None
    nextPageToken: str | None = None
