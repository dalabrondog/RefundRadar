"""Original fictional layouts, not copies of payment applications. Run with backend Python."""
import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT = Path(__file__).parent


def generate():
    font = ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", 26)
    heading = ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf", 34)
    base = dict(amount_paise=124550, currency="INR", reference="FICTION-UPI-6001", method="UPI P2P", merchant="Mango Meadow Studio", date="2026-12-18", time="14:32:00", payment_status="succeeded")
    cases = []
    for name in ("successful-upi", "failed-upi", "card-payment", "blurry", "low-contrast", "missing-details"):
        fields = dict(base)
        if name == "failed-upi":
            fields.update(reference="FICTION-FAIL-6002", payment_status="failed", amount_paise=209900)
        if name == "card-payment":
            fields.update(reference="FICTION-CARD-6003", method="Debit card", merchant="Paper Kite Books")
        if name == "missing-details":
            fields = {key: fields[key] for key in ("merchant", "currency", "payment_status")}
        background, ink = ("#eeeeec", "#babcb9") if name == "low-contrast" else ("#f7f7f2", "#142d30")
        image = Image.new("RGB", (800, 900), background)
        draw = ImageDraw.Draw(image)
        draw.text((44, 36), "FICTIONAL PAYMENT RECORD", font=heading, fill=ink)
        draw.text((44, 94), "RefundRadar synthetic OCR sample", font=font, fill=ink)
        rows = []
        for key, label in [("merchant", "Recipient"), ("amount_paise", "Amount"), ("currency", "Currency"), ("reference", "Reference"), ("method", "Method"), ("date", "Date"), ("time", "Time"), ("payment_status", "Payment status")]:
            if key in fields:
                value = fields[key]
                if key == "amount_paise":
                    value = f"INR {value // 100}.{value % 100:02}"
                rows.append(f"{label}: {value}")
        for i, row in enumerate(rows):
            draw.text((44, 190 + i * 61), row, font=font, fill=ink)
        draw.text((44, 800), "Invented details. No money moved.", font=font, fill=ink)
        if name == "blurry":
            image = image.filter(ImageFilter.GaussianBlur(3.5))
        suffix = ".jpg" if name == "card-payment" else ".webp" if name == "low-contrast" else ".png"
        path = ROOT / (name + suffix)
        image.save(path)
        cases.append({"file": path.name, "expected": fields})
    (ROOT / "invalid-image.png").write_text("Synthetic invalid image, deliberately not PNG bytes.", encoding="utf-8")
    (ROOT / "labels.json").write_text(json.dumps(cases, indent=2), encoding="utf-8")


if __name__ == "__main__":
    generate()
