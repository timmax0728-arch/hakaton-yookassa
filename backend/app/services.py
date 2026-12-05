import csv
import json
import io
import base64
from typing import List, Dict
import qrcode

def parse_menu_file(content: bytes, filename: str) -> List[Dict]:
    items = []
    text = content.decode("utf-8-sig")

    if filename.endswith(".json"):
        raw = json.loads(text)
        for row in raw:
            items.append({
                "name": row["name"],
                "description": row.get("description", ""),
                "category": row.get("category", "Основное"),
                "price": float(row["price"]),
                "calories": int(row.get("calories", 0)),
                "proteins": float(row.get("proteins", 0)),
                "fats": float(row.get("fats", 0)),
                "carbs": float(row.get("carbs", 0)),
                "allergens": [a.strip().lower() for a in row.get("allergens", [])],
                "upsell_tags": [u.strip().lower() for u in row.get("upsell_tags", [])],
                "image_url": row.get("image_url", ""),
                "is_available": True
            })
    elif filename.endswith(".csv"):
        reader = csv.DictReader(io.StringIO(text))
        for row in reader:
            allergens = [a.strip().lower() for a in row.get("allergens", "").split(",") if a.strip()]
            upsell = [u.strip().lower() for u in row.get("upsell_tags", "").split(",") if u.strip()]
            items.append({
                "name": row["name"],
                "description": row.get("description", ""),
                "category": row.get("category", "Основное"),
                "price": float(row["price"]),
                "calories": int(row.get("calories", 0)),
                "proteins": float(row.get("proteins", 0)),
                "fats": float(row.get("fats", 0)),
                "carbs": float(row.get("carbs", 0)),
                "allergens": allergens,
                "upsell_tags": upsell,
                "image_url": row.get("image_url", ""),
                "is_available": True
            })
    else:
        raise ValueError("Поддерживаются только файлы .csv и .json")
    return items

def generate_qr_base64(url: str) -> str:
    qr = qrcode.QRCode(version=1, box_size=8, border=2)
    qr.add_data(url)
    qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white")
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return f"data:image/png;base64,{base64.b64encode(buf.getvalue()).decode()}"
