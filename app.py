from flask import Flask, request, redirect, render_template_string
import requests
import os

app = Flask(__name__)

# --- Configuration ---
GUMROAD_VERIFY_URL = "https://api.gumroad.com/v2/licenses/verify"
PRODUCT_ID = os.getenv("PRODUCT_ID", "YOUR_GUMROAD_PRODUCT_ID")
GPT_LINK = os.getenv("GPT_LINK", "https://chat.openai.com/g/g-xxxxxx-your-gpt")

BRAND_PRIMARY = os.getenv("BRAND_PRIMARY", "#0B8F3E")  # SustainPro/DEKRA-like green
BRAND_DARK = os.getenv("BRAND_DARK", "#0A6F31")
BRAND_ACCENT = os.getenv("BRAND_ACCENT", "#F3F7F4")

# --- Minimal, branded HTML template ---
PAGE_TMPL = r"""
<!doctype html>
<html lang="en">
  <head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>SustainPro.ai — License Verification</title>
    <style>
      :root {
        --brand-primary: {{ brand_primary }};
        --brand-dark: {{ brand_dark }};
        --brand-accent: {{ brand_accent }};
      }
      * { box-sizing: border-box; }
      body {
        margin: 0;
        font-family: ui-sans-serif, -apple-system, Segoe UI, Roboto, Helvetica, Arial, "Apple Color Emoji","Segoe UI Emoji";
        background: linear-gradient(180deg, var(--brand-accent), #ffffff 50%);
        color: #0f172a;
      }
      header {
        display: flex;
        gap: 12px;
        align-items: center;
        padding: 24px 20px;
        background: white;
        border-bottom: 1px solid #e5e7eb;
      }
      .logo {
        width: 40px; height: 40px; border-radius: 12px;
        background: var(--brand-primary);
        display: grid; place-items: center;
        color: white; font-weight: 800;
      }
      .brand {
        font-size: 20px; font-weight: 700; letter-spacing: .2px;
      }
      main {
        max-width: 700px; margin: 40px auto; padding: 0 20px;
      }
      .card {
        background: white;
        border: 1px solid #e5e7eb;
        border-radius: 16px;
        padding: 24px;
        box-shadow: 0 10px 25px rgba(16,24,40,.06);
      }
      h1 {
        margin: 0 0 6px 0; font-size: 24px;
      }
      p.lead {
        margin-top: 0; color: #334155;
      }
      form {
        margin-top: 18px;
        display: grid; gap: 12px;
      }
      label { font-weight: 600; color: #1f2937; }
      input[type="text"] {
        width: 100%;
        padding: 14px 16px;
        border: 1px solid #cbd5e1;
        border-radius: 12px;
        font-size: 16px;
        outline: none;
      }
      input[type="text"]:focus {
        border-color: var(--brand-primary);
        box-shadow: 0 0 0 4px rgba(11,143,62,.12);
      }
      button {
        appearance: none;
        border: 0;
        background: var(--brand-primary);
        color: #fff;
        padding: 12px 16px;
        border-radius: 12px;
        font-weight: 700;
        cursor: pointer;
        transition: transform .02s ease-in-out, filter .2s ease;
      }
      button:hover { filter: brightness(1.05); }
      button:active { transform: translateY(1px); }
      .note {
        font-size: 14px; color: #475569; margin-top: 8px;
      }
      .alert {
        margin-top: 16px;
        padding: 12px 14px;
        border-radius: 12px;
        background: #fef2f2;
        border: 1px solid #fecaca;
        color: #991b1b;
        font-weight: 600;
      }
      .success {
        margin-top: 16px;
        padding: 12px 14px;
        border-radius: 12px;
        background: #ecfdf5;
        border: 1px solid #bbf7d0;
        color: #065f46;
        font-weight: 600;
      }
      .footer {
        margin-top: 30px; color: #64748b; font-size: 13px;
        text-align: center;
      }
      .hidden { display: none; }
    </style>
    <script>
      // Auto-fill license key from query param (?license_key=...)
      window.addEventListener('DOMContentLoaded', () => {
        const params = new URLSearchParams(window.location.search);
        const key = params.get('license_key');
        if (key) {
          const field = document.getElementById('license_key');
          field.value = key;
          document.getElementById('verifyForm').submit();
        }
      });
    </script>
  </head>
  <body>
    <header>
      <div class="logo">S</div>
      <div class="brand">SustainPro.ai</div>
    </header>
    <main>
      <div class="card">
        <h1>Verify Your License</h1>
        <p class="lead">Enter the Gumroad license key from your purchase to access the private GPT.</p>

        {% if error %}
          <div class="alert">{{ error }}</div>
        {% endif %}

        {% if success %}
          <div class="success">{{ success }}</div>
        {% endif %}

        <form id="verifyForm" action="/verify" method="post" autocomplete="off">
          <label for="license_key">Gumroad License Key</label>
          <input id="license_key" name="license_key" type="text" placeholder="XXXX-XXXX-XXXX-XXXX" required>
          <button type="submit">Verify & Continue</button>
          <div class="note">Tip: If you came from Gumroad, the key may auto-fill.</div>
        </form>

        <div class="footer">
          Need help? Contact support@sustainpro.ai
        </div>
      </div>
    </main>
  </body>
</html>
"""

def license_is_active(result: dict) -> bool:
    """Implements Gumroad's ACTIVE rules."""
    if not result.get("success"):
        return False
    p = result.get("purchase", {})
    # Treat active only if all conditions are satisfied
    if p.get("refunded") or p.get("disputed"):
        return False
    if p.get("subscription_cancelled_at") or p.get("subscription_ended_at") or p.get("subscription_failed_at"):
        return False
    return True

@app.route("/", methods=["GET"])
def home():
    return render_template_string(
        PAGE_TMPL,
        brand_primary=BRAND_PRIMARY,
        brand_dark=BRAND_DARK,
        brand_accent=BRAND_ACCENT,
        error=None, success=None
    )

@app.route("/verify", methods=["GET", "POST"])
def verify():
    # Support GET with query param and POST with form
    license_key = request.values.get("license_key", "").strip()

    if not license_key:
        return render_template_string(
            PAGE_TMPL,
            brand_primary=BRAND_PRIMARY,
            brand_dark=BRAND_DARK,
            brand_accent=BRAND_ACCENT,
            error="Please enter a license key.", success=None
        ), 400

    try:
        r = requests.post(GUMROAD_VERIFY_URL, data={
            "product_id": PRODUCT_ID,
            "license_key": license_key,
            "increment_uses_count": "false"
        }, timeout=10)
        r.raise_for_status()
        result = r.json()
    except Exception as e:
        return render_template_string(
            PAGE_TMPL,
            brand_primary=BRAND_PRIMARY,
            brand_dark=BRAND_DARK,
            brand_accent=BRAND_ACCENT,
            error="Verification service is temporarily unavailable. Please try again.", success=None
        ), 502

    if not license_is_active(result):
        return render_template_string(
            PAGE_TMPL,
            brand_primary=BRAND_PRIMARY,
            brand_dark=BRAND_DARK,
            brand_accent=BRAND_ACCENT,
            error="Your subscription appears inactive (refunded/cancelled/ended/failed). Please renew on Gumroad.", success=None
        ), 403

    # Success → redirect to the private GPT
    return redirect(GPT_LINK, code=302)

if __name__ == "__main__":
    # Replit usually sets PORT; default to 5000
    port = int(os.getenv("PORT", "5000"))
    app.run(host="0.0.0.0", port=port)
