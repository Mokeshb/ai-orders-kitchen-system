import os
import asyncio
from flask import Flask, request, jsonify
from signalwire.rest import Client as SignalWireClient
from dotenv import load_dotenv
from twilio.twiml.voice_response import VoiceResponse, Record
from order_processor import OrderProcessor
from models import Session, Order
import json
from threading import Thread

load_dotenv()
app = Flask(__name__)
processor = OrderProcessor()

@app.route('/voice', methods=['POST'])
def voice():
    """SignalWire webhook to handle incoming calls."""
    response = VoiceResponse()
    response.say("Hi! Please tell me your order after the beep. Press any key when done.")
    response.record(
        action='/process_audio',
        method='POST',
        max_length=30,
        finish_on_key='*'
    )
    return str(response)

@app.route('/process_audio', methods=['POST'])
def process_audio():
    """Handle the recorded audio and trigger processing."""
    recording_url = request.form.get('RecordingUrl', '')
    call_sid = request.form.get('CallSid', '')

    def async_process():
        asyncio.run(processor.handle_incoming_call(call_sid, recording_url))

    Thread(target=async_process).start()
    return "<Response><Say>Thanks! We are processing your order now.</Say></Response>"

@app.route('/orders', methods=['GET'])
def get_orders():
    """List all new orders."""
    session = Session()
    orders = session.query(Order).filter_by(status='received').all()
    return jsonify([{
        'id': o.id,
        'items': json.loads(o.items),
        'total': o.total,
        'created_at': o.created_at.isoformat()
    } for o in orders])

@app.route('/orders/<int:order_id>/update', methods=['POST'])
def update_order(order_id):
    """Update order status."""
    session = Session()
    order = session.query(Order).get(order_id)
    if not order:
        return jsonify({'error': 'Order not found'}), 404

    order.status = request.json.get('status', order.status)
    session.commit()
    return jsonify({'status': 'success'})
from flask import send_from_directory

@app.route('/')
def dashboard_redirect():
    return send_from_directory('static', 'kds.html')

if __name__ == '__main__':
    app.run(port=5000)
