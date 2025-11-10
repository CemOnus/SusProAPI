# SustainPro.ai — Gumroad License Gateway (for ChatGPT GPT)

This tiny Flask app acts as a **secure gateway** between your **Gumroad subscription** and your **private ChatGPT GPT**.

- ✅ Verifies the buyer’s **Gumroad license key** server-side
- ✅ Blocks **refunded / disputed / canceled / ended / failed** subscriptions
- ✅ **Redirects** valid users to your private GPT link
- ✅ Branded, single-file, easy to deploy on **Replit**

---

## Quick Start (Replit)

1. Go to **Replit → Create Repl → Python (Flask)**.
2. Upload these files or paste `app.py` content into `main.py` and rename to `app.py` (either works).
3. Create a file named **`.env`** with:

```
PRODUCT_ID=YOUR_GUMROAD_PRODUCT_ID
GPT_LINK=https://chat.openai.com/g/g-xxxxxx-your-gpt
BRAND_PRIMARY=#0B8F3E
BRAND_DARK=#0A6F31
BRAND_ACCENT=#F3F7F4
```

4. Click **Run**. Copy the public URL.
5. In **Gumroad → Product → Post‑Purchase → Redirect URL**, set your Replit URL to:
   - `https://YOUR-REPL-URL/verify?license_key={{license_key}}`
   (This auto-fills the key so users don’t have to paste it.)

---

## How It Works

1. Gumroad redirects buyers to `/verify?license_key=...` after checkout.
2. The app calls `POST https://api.gumroad.com/v2/licenses/verify` with:
   - `product_id`
   - `license_key`
   - `increment_uses_count=false` (safe for frequent checks)
3. It treats a license as **ACTIVE** only if:
   - `success == true`
   - `refunded == false`
   - `disputed == false`
   - `subscription_cancelled_at == null`
   - `subscription_ended_at == null`
   - `subscription_failed_at == null`
4. If active ⇒ 302 redirect to your **GPT link**; else shows an error.

---

## Files

- `app.py` – Flask app (HTML and logic in one file)
- `requirements.txt` – Python deps
- `.env.example` – Example environment variables
- `README.md` – This guide

---

## Security Notes

- Keep your **GPT link private**; rotate if it leaks.
- Consider making your GPT **unlisted/private** and changing the link periodically.
- You can optionally rate‑limit or log requests by IP/license key.

---

## Troubleshooting

- **Invalid License**: Ensure the `PRODUCT_ID` matches the product that issued the license.
- **Always Inactive**: If the purchase is a one‑time product, ensure you’re not using subscription fields to gate. (The code checks both subscription and refund/dispute.)
- **Replit Port**: The app respects the `PORT` env var set by Replit.

---

© SustainPro.ai
