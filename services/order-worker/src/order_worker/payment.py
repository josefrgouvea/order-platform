import random
import time
from decimal import Decimal

PAYMENT_LIMIT = Decimal("5000.00")


def is_payment_approved(total: Decimal) -> bool:
    """O pagamento é recusado se o total passar de R$ 5.000,00."""
    return total <= PAYMENT_LIMIT


def simulate_payment_delay() -> None:
    """O pagamento simulado demora de 1 a 2 segundos."""
    time.sleep(random.uniform(1, 2))
