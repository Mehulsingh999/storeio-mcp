"""Builds data/inventory.csv: 5 stores x 24 products (on hand + units sold in the last 30 days). Seeded."""
import csv
import pathlib
import random

R = random.Random(8)
STORES = ["Downtown", "Lakeside", "Northgate", "Riverside", "Uptown"]
PRODUCTS = [
    ("BEV-SYR-002", "Caramel Syrup 750ml", "Beverages"), ("BEV-SYR-003", "Vanilla Syrup 750ml", "Beverages"),
    ("BEV-TEA-007", "Peach Iced Tea 12-pack", "Beverages"), ("BEV-WTR-010", "Sparkling Water 500ml", "Beverages"),
    ("BEV-COF-012", "Cold Brew Coffee 1L", "Beverages"), ("DRY-MLK-004", "Oat Milk 1L", "Dairy Alt"),
    ("DRY-MLK-005", "Almond Milk 1L", "Dairy Alt"), ("DRY-OAT-011", "Rolled Oats 1kg", "Pantry"),
    ("PAN-RCE-020", "Basmati Rice 5kg", "Pantry"), ("PAN-PAS-021", "Penne Pasta 500g", "Pantry"),
    ("PAN-SAU-022", "Marinara Sauce 680g", "Pantry"), ("PAN-OIL-023", "Olive Oil 1L", "Pantry"),
    ("SNK-CHP-004", "Sea Salt Chips 200g", "Snacks"), ("SNK-CHP-005", "BBQ Chips 200g", "Snacks"),
    ("SNK-NUT-008", "Roasted Almonds 300g", "Snacks"), ("SNK-BAR-009", "Granola Bars 6-pack", "Snacks"),
    ("FRZ-PIZ-030", "Margherita Pizza", "Frozen"), ("FRZ-BER-031", "Mixed Berries 500g", "Frozen"),
    ("FRZ-ICE-032", "Vanilla Ice Cream 1.5L", "Frozen"), ("HOU-DET-040", "Laundry Detergent 2L", "Household"),
    ("HOU-PAP-041", "Paper Towels 6-roll", "Household"), ("HOU-SOP-042", "Dish Soap 750ml", "Household"),
    ("PER-SHM-050", "Shampoo 400ml", "Personal Care"), ("PER-TPT-051", "Toothpaste 120g", "Personal Care"),
]


def main():
    out = pathlib.Path(__file__).resolve().parents[1] / "data" / "inventory.csv"
    with out.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["store", "sku", "name", "category", "on_hand", "sold_30d"])
        for s in STORES:
            for sku, name, cat in PRODUCTS:
                sold = R.randint(15, 180)
                cover_days = R.choice([2, 3, 4, 5, 9, 12, 15, 20, 30])
                w.writerow([s, sku, name, cat, max(0, round(sold / 30 * cover_days)), sold])
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
