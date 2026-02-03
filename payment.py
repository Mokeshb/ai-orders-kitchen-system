import stripe
import logging
from dotenv import load_dotenv
import os

load_dotenv()
logging.basicConfig(level=logging.INFO)

stripe.api_key = os.getenv("STRIPE_API_KEY")

def process_payment(amount: float, payment_method: str) -> dict:
    """Simulates payment processing using Stripe"""
    try:
        # Stripe expects amount in cents
        amount_cents = int(amount * 100)

        # Stripe test payment intent (no real card)
        payment_intent = stripe.PaymentIntent.create(
            amount=amount_cents,
            currency='usd',
            payment_method_types=["card"],
            description="Restaurant Order Payment"
        )

        if payment_intent.status in ["requires_payment_method", "requires_confirmation"]:
            return {'success': True, 'transaction_id': payment_intent.id}
        else:
            return {'success': False, 'error': 'Unexpected payment status.'}
    except Exception as e:
        logging.error(f"Payment error: {str(e)}")
        return {'success': False, 'error': str(e)}
