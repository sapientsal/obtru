"""Beispiel-Listen, aufgebaut wie die Wagenlisten eines Lieferanten, mit erfundenen Werten."""

import io
from datetime import datetime

import openpyxl


def excel(kopf: list, zeilen: list[list], leer_davor: int = 3) -> bytes:
    mappe = openpyxl.Workbook()
    blatt = mappe.active
    blatt.title = "Cars"
    for _ in range(leer_davor):
        blatt.append([])
    blatt.append(kopf)
    for zeile in zeilen:
        blatt.append(zeile)
    puffer = io.BytesIO()
    mappe.save(puffer)
    return puffer.getvalue()


def einzelfahrzeuge() -> bytes:
    kopf = ["VIN", "Maker", "Model", "Mileage", "Registration Date", "Color", "Fuel", "Transmission", "Country", "Damage Estimate",
            "Händler Price (net - excl. VAT)"]
    return excel(kopf, [["WTEST000000000001", "Mercedes-Benz", "A 250 e", 14915, datetime(2026, 2, 19), "Grey", "Plug-in Hybrid", "Automatic", "Spain", 1000, 26500],
                        ["WTEST000000000002", "Mercedes-Benz", "A 250 e", 24692, datetime(2026, 2, 17), "Grey", "Plug-in Hybrid", "Automatic", "Spain", None, "27.800 €"],
                        [None, None, None, None, None, None, None, None, None, None, None]])


def posten() -> bytes:
    kopf = ["Units", "Sample FIN", "Maker", "Model", "Avg. Mileage", "Avg Registration Date", "Specs", "Color", "Fuel", "Transmission", "Country",
            "Terms", "Price (net)"]
    return excel(kopf, [[32, "VTEST1", "Opel", "Corsa 1.2 75 EDITION", 50000, "2023", "", "Red", "Petrol", "Manual", "France", "No COC", 7500],
                        [44, "VTEST2", "Opel", "Corsa 1.2 100hp GS", 18000, "2025", "Rear-Camera", "multiple", "Petrol", "Manual", "France", "No COC", 11300]])
