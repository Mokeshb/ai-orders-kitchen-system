import os
import json
import logging
from typing import Optional
from datetime import datetime
from deepgram import Deepgram
from elevenlabs import generate, play, set_api_key
from models import Session, MenuItem, Order, Customer
from payment import process_payment
from dotenv import load_dotenv

load_dotenv()
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class OrderProcessor:
    def __init__(self):
        self.dg_client = Deepgram(os.getenv("DEEPGRAM_API_KEY"))
        set_api_key(os.getenv("ELEVENLABS_API_KEY"))
        self.session = Session()
        self.current_order = {
            'restaurant_id': 1,
            'items': [],
            'customer': None,
            'status': 'in_progress'
        }

    async def transcribe_audio(self, audio_url: str) -> Optional[str]:
        try:
            source = { 'url': audio_url }
            options = {
                'model': 'nova-2',
                'punctuate': True,
                'interim_results': False
            }
            transcription = await self.dg_client.transcription.prerecorded(source, options)
            return transcription['results']['channels'][0]['alternatives'][0]['transcript']
        except Exception as e:
            logger.error(f"Transcription error: {e}")
            return None

    def speak(self, text: str):
        try:
            audio = generate(
                text=text,
                voice=os.getenv("ELEVENLABS_VOICE_ID"),
                model="eleven_monolingual_v2"
            )
            play(audio)
            logger.info(f"AI: {text}")
        except Exception as e:
            logger.error(f"TTS error: {e}")

    def find_menu_item(self, query: str) -> Optional[MenuItem]:
        items = self.session.query(MenuItem).filter(
            MenuItem.restaurant_id == self.current_order['restaurant_id'],
            MenuItem.available == 1
        ).all()
        query = query.lower()
        for item in items:
            if query in item.name.lower():
                return item
        return None

    def process_order_item(self, item_name: str, quantity: int = 1) -> bool:
        item = self.find_menu_item(item_name)
        if not item:
            self.speak(f"Sorry, {item_name} is not on the menu.")
            return False

        selected_options = {}
        if item.options:
            for option, choices in item.options.items():
                self.speak(f"What {option} would you like? Options are: {', '.join(choices)}")
                response = choices[0]  # Placeholder
                selected_options[option] = response

        order_item = {
            'item_id': item.id,
            'name': item.name,
            'quantity': quantity,
            'price': item.price,
            'options': selected_options
        }

        self.current_order['items'].append(order_item)
        self.speak(f"Added {quantity} {item.name} to your order.")
        return True

    async def handle_incoming_call(self, call_sid: str, audio_url: str):
        self.speak("Thank you for calling! What would you like to order today?")
        transcript = await self.transcribe_audio(audio_url)

        if not transcript:
            self.speak("Sorry, I didn't catch that.")
            return

        if any(word in transcript.lower() for word in ["cancel", "stop"]):
            self.speak("Order canceled. Goodbye!")
            return

        self.process_order_item(transcript, 1)
        await self.finalize_order()

    async def finalize_order(self):
        if not self.current_order['items']:
            self.speak("No items in order.")
            return

        self.speak("Here is your order summary:")
        for item in self.current_order['items']:
            options = ", ".join([f"{k}: {v}" for k, v in item['options'].items()]) if item['options'] else "no options"
            self.speak(f"{item['quantity']} x {item['name']} with {options}")

        total = sum(item['price'] * item['quantity'] for item in self.current_order['items'])
        self.speak(f"Your total is ${total:.2f}. Processing payment now.")

        phone = "+15551234567"
        customer = self.session.query(Customer).filter_by(phone=phone).first()
        if not customer:
            customer = Customer(phone=phone)
            self.session.add(customer)
            self.session.commit()

        order = Order(
            restaurant_id=self.current_order['restaurant_id'],
            customer_id=customer.id,
            items=json.dumps(self.current_order['items']),
            total=total,
            status='received'
        )
        self.session.add(order)
        self.session.commit()

        payment_result = process_payment(total, "card_1234")
        if payment_result['success']:
            order.payment_status = 'paid'
            self.session.commit()
            self.speak(f"Payment received. Your order number is {order.id}. Thank you!")
        else:
            self.speak("Payment failed. Please try again.")
