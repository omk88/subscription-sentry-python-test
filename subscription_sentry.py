import os
import sys
import webbrowser
import stripe
from flask import Flask, render_template_string, request, jsonify

from dotenv import load_dotenv

load_dotenv() 

STRIPE_SECRET_KEY = os.getenv("STRIPE_SECRET_KEY")
STRIPE_PUBLISHABLE_KEY = os.getenv("STRIPE_PUBLISHABLE_KEY")

if not STRIPE_SECRET_KEY or not STRIPE_PUBLISHABLE_KEY:
    print("\n❌ Error: Missing Stripe API keys in your local .env file!")
    print("Ensure a file named '.env' exists in this directory containing your keys.")
    sys.exit(1)

stripe.api_key = STRIPE_SECRET_KEY

app = Flask(__name__)

HTML_INTERFACE = """
<!DOCTYPE html>
<html>
<head>
    <title>Subscription Sentry - Link Card</title>
    <script src="https://js.stripe.com/v3/"></script>
    <style>
        body { font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; background: #f8fafc; padding: 40px; color: #334155; }
        .container { max-width: 450px; margin: 0 auto; background: white; padding: 30px; border-radius: 12px; box-shadow: 0 4px 6px -1px rgb(0 0 0 / 0.1); }
        h2 { margin-top: 0; color: #1e293b; }
        #card-element { background: #f1f5f9; padding: 12px; border-radius: 6px; border: 1px solid #cbd5e1; }
        button { background: #6366f1; color: white; border: none; width: 100%; padding: 12px; font-size: 16px; border-radius: 6px; font-weight: bold; margin-top: 20px; cursor: pointer; transition: background 0.2s; }
        button:hover { background: #4f46e5; }
        #status { margin-top: 15px; font-weight: 500; text-align: center; }
    </style>
</head>
<body>
    <div class="container">
        <h2>🔒 Link Your Funding Card</h2>
        <p>Type your personal card details below. They go straight to Stripe's encrypted servers.</p>
        <form id="payment-form">
            <div id="card-element"></div>
            <button id="submit-button">Securely Link Card</button>
        </form>
        <div id="status"></div>
    </div>

    <script>
        const stripe = Stripe('{{ publishable_key }}');
        const elements = stripe.elements();
        const card = elements.create('card', { style: { base: { fontSize: '16px' } } });
        card.mount('#card-element');

        const form = document.getElementById('payment-form');
        const statusDiv = document.getElementById('status');

        form.addEventListener('submit', async (event) => {
            event.preventDefault();
            statusDiv.style.color = '#475569';
            statusDiv.textContent = "Tokenizing card details...";

            const { token, error } = await stripe.createToken(card);

            if (error) {
                statusDiv.style.color = '#ef4444';
                statusDiv.textContent = error.message;
            } else {
                statusDiv.style.color = '#22c55e';
                statusDiv.textContent = "Success! Sending token to Python script...";
                
                // Post the token token ID back to the running Python server instance
                fetch('/capture-token', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ token_id: token.id })
                }).then(response => response.json())
                  .then(data => {
                      statusDiv.textContent = "Card verified. Check your terminal logs!";
                  });
            }
        });
    </script>
</body>
</html>
"""

@app.route('/')
def index():
    return render_template_string(HTML_INTERFACE, publishable_key=STRIPE_TEST_PUBLISHABLE_KEY)

@app.route('/capture-token', methods=['POST'])
def capture_token():
    data = request.get_json()
    token_id = data.get('token_id')
    
    print(f"\n⚡ [Python] Received secure card token from browser: {token_id}")
    
    execute_issuing_pipeline(token_id)
    
    func = request.environ.get('werkzeug.server.shutdown')
    if func is not None:
        func()
    
    return jsonify({"status": "received"})

def execute_issuing_pipeline(card_token):
    try:
        print("\n[Stripe] Creating Customer profile for the user...")
        customer = stripe.Customer.create(
            email="info@taqtiq.tech",
            name="Alex Turner",
            source=card_token 
        )
        print(f"✅ Customer Profile Created: {customer.id}")
        print(f"💳 Funding Source Bound Successfully: {customer.default_source}")

        print("\n[Stripe] Building UK-Compliant Cardholder Entity...")
        cardholder = stripe.issuing.Cardholder.create(
            name="Alex Turner",
            email="info@taqtiq.tech",
            phone_number="+447700900077",
            status="active",
            type="individual",
            billing={
                "address": {
                    "line1": "456 Custom Way",
                    "city": "London",
                    "postal_code": "EC1A 1BB",
                    "country": "GB",
                }
            },
            individual={
                "first_name": "Alex",
                "last_name": "Turner",
                "dob": {"day": 15, "month": 8, "year": 1993},
                "card_issuing": {
                    "user_terms_acceptance": {
                        "date": 1718568000,
                        "ip": "127.0.0.1"
                    }
                }
            }
        )
        print(f"✅ Cardholder Document Verified: {cardholder.id}")

        print("\n[Stripe] Forging Virtual 'Subscription Sentry' Intermediary Card...")
        virtual_card = stripe.issuing.Card.create(
            cardholder=cardholder.id,
            currency="gbp",
            type="virtual",
            status="active",
            metadata={
                "funding_customer_id": customer.id,
                "subscription_name": "Netflix Premium",
                "app_toggle_status": "ON"
            }
        )

        print("\n" + "="*50)
        print("🎉 SUCCESS: PIPELINE VALIDATED FROM RAW INPUT TO CARD ISSUED")
        print("="*50)
        print(f"💳 Generated Card ID:    {virtual_card.id}")
        print(f"👤 Linked Customer ID:   {customer.id}")
        print(f"⚡ Backing Card ID:      {customer.default_source}")
        print("="*50)
        print("\nYou can safely close your browser window now.")
        sys.exit(0)

    except stripe.error.StripeError as e:
        print(f"\n❌ Stripe API Exception: {e.user_message if hasattr(e, 'user_message') else e}")
        sys.exit(1)

if __name__ == '__main__':
    print("\n🌍 Spinning up local security portal at http://localhost:5000...")
    webbrowser.open("http://localhost:5000")
    app.run(port=5000, debug=False)
