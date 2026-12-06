"""Konfigurasi global: path data, palet warna, dan label."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"

APP_NAME = "EraPhone Retail Intelligence"
FONT = "Plus Jakarta Sans, Segoe UI, system-ui, sans-serif"

# Satu warna = satu makna, dipakai konsisten di semua halaman.
COLORS = {
    "primary": "#17324D",
    "actual": "#17324D",       # realisasi / data aktual
    "actual_soft": "#8FA3B8",  # bulan parsial, elemen sekunder
    "forecast": "#D98E04",     # proyeksi dasar
    "scenario": "#0E8F86",     # skenario pengguna
    "target": "#4A5568",       # target bisnis
    "accent": "#E30613",       # merek EraPhone (hanya aksen kecil)
    "positive": "#1E8449",
    "negative": "#B03A2E",
    "text": "#1B2430",
    "muted": "#6B7685",
    "grid": "#E3E7EC",
    "surface": "#FFFFFF",
    "bg": "#F5F6F8",
}
SERIES = ["#17324D", "#3F6E9A", "#86A8C9", "#D98E04", "#0E8F86", "#9AA5B1", "#B03A2E", "#5B4B8A"]

# Nama kategori mengikuti data (kolom cat_norm); hanya merapikan huruf.
CATEGORY_LABELS = {
    "DEVICE": "Device",
    "ACCESSORIES + IOT": "Accessories + IoT",
    "BOLTECH": "Boltech",
    "OPERATOR": "Operator",
    "PO": "PO",
    "DEMO": "Demo",
    "E-VOUCHER": "E-Voucher",
}

PAGES = [
    "Ringkasan Eksekutif",
    "Kinerja Penjualan",
    "Produk & Kategori",
    "Wawasan Bisnis",
    "Proyeksi & Simulasi",
]
