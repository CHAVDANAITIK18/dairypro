from dataclasses import dataclass

from app.core.config import settings


@dataclass
class CheckoutGatewayResult:
    configured: bool
    gateway: str
    message: str


def create_subscription_checkout(plan_code: str) -> CheckoutGatewayResult:
    """Placeholder/Adapter for Razorpay/Cashfree subscription checkout."""
    gw = settings.payment_gateway.strip()
    if not gw:
        return CheckoutGatewayResult(
            configured=False,
            gateway="unconfigured",
            message=(
                f"Payment gateway credentials (RAZORPAY_KEY_ID / PAYMENT_GATEWAY) are not configured "
                f"for checkout of plan '{plan_code}'."
            ),
        )
    return CheckoutGatewayResult(
        configured=True,
        gateway=gw,
        message=f"Gateway '{gw}' adapter ready for '{plan_code}'",
    )
