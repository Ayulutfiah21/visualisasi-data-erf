"""Konfigurasi global: path data, palet warna, dan label."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"

APP_NAME = "EraPhone Retail Intelligence"
FONT = "Plus Jakarta Sans, Segoe UI, system-ui, sans-serif"

# Satu warna = satu makna, dipakai konsisten di semua halaman.
COLORS = {
    "primary": "#C8102E",
    "actual": "#C8102E",       # realisasi / data aktual (merah ritel)
    "actual_soft": "#F0A5AD",  # bulan parsial, elemen sekunder
    "forecast": "#F2A900",     # proyeksi dasar (emas)
    "scenario": "#1F2A44",     # skenario pengguna (navy)
    "target": "#6B7280",       # target bisnis (abu)
    "accent": "#C8102E",
    "positive": "#1E8449",
    "negative": "#2B2F3A",
    "text": "#2A1F1F",
    "muted": "#7A6B6B",
    "grid": "#F0E3E0",
    "surface": "#FFFFFF",
    "bg": "#FBF6F4",
}
SERIES = ["#C8102E", "#1F2A44", "#F2A900", "#8C1C2B", "#5B6B8C", "#E4747F", "#9AA3B2", "#2E7D6B"]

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
