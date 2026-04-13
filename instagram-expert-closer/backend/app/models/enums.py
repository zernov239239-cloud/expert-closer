from enum import Enum

class FunnelStatus(str, Enum):
    DISCOVERED = "discovered"
    ANALYZED = "analyzed"
    READY_FOR_OUTREACH = "ready_for_outreach"
    OFFER_SENT = "offer_sent"
    IN_DIALOG = "in_dialog"
    OBJECTION_HANDLING = "objection_handling"
    CALL_SCHEDULED = "call_scheduled"
    CALL_COMPLETED_YES = "call_completed_yes"
    CALL_COMPLETED_NO = "call_completed_no"
    PAYMENT_PENDING = "payment_pending"
    PAYMENT_RECEIVED = "payment_received"
    CLOSED_WON = "closed_won"
    CLOSED_LOST = "closed_lost"
    BLACKLIST = "blacklist"

class PaymentStatus(str, Enum):
    NOT_REQUESTED = "not_requested"
    REQUESTED = "requested"
    EXPERT_CLAIMS_PAID = "expert_claims_paid"
    CONFIRMED_BY_ADMIN = "confirmed_by_admin"
    REJECTED_BY_ADMIN = "rejected_by_admin"

class AccountStatus(str, Enum):
    READY = "ready"
    PARSING = "parsing"
    MESSAGING = "messaging"
    BLOCKED = "blocked"
    WARMING = "warming"
    ERROR = "error"

class Psychotype(str, Enum):
    RATIONAL = "rational"
    EMOTIONAL = "emotional"
    ANXIOUS = "anxious"
    AMBITIOUS = "ambitious"