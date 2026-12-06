# EraPhone Retail Intelligence (dashboard BI ritel — Streamlit)

Redesign dari proyek `dashboard-bi-main` menjadi dashboard keputusan untuk manajer ritel.
Framework: **Streamlit** + Plotly. Entry point: `streamlit_app.py`.

## Halaman
| Halaman | Pertanyaan yang dijawab |
|---|---|
| Ringkasan Eksekutif | Bagaimana kondisi penjualan, siapa penyumbang utama, apa temuan pentingnya? |
| Kinerja Penjualan | Bagaimana tren (bulanan/mingguan/harian), apa beda dua periode, hari apa yang kuat? Klik batang bulan untuk drill-down. |
| Produk & Kategori | Kontribusi kategori/brand, konsentrasi ABC, perbandingan produk, kandidat naik kelas. |
| Wawasan Bisnis | Temuan, hal yang perlu perhatian, hari anomali, rekomendasi bundling/cross-selling. |
| Proyeksi & Simulasi | Jika target tumbuh X%, tuas apa yang perlu naik? Skenario Conservative/Baseline/Optimistic. |

Filter global (sidebar): periode, brand, kategori. Semua halaman mengikutinya; state dipertahankan lewat `st.session_state`.
Tema merah ritel diatur di `.streamlit/config.toml` dan `src/ui.py`; toolbar Streamlit disembunyikan (`toolbarMode = "minimal"`). Tombol Share/GitHub di Streamlit Community Cloud adalah milik platform dan hanya tampil bagi pemilik aplikasi yang sedang login.

## Menjalankan lokal
```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
streamlit run streamlit_app.py
```
Diuji dengan Streamlit 1.68, pandas 3.0, numpy 2.5, Plotly 7.2, Python 3.12.
Uji otomatis (opsional): `pip install pytest && pytest -q`.

## Deploy ke Streamlit Community Cloud
1. Push folder ini ke repository GitHub (tanpa folder `.venv`).
2. Di https://share.streamlit.io pilih **Create app** → hubungkan repository.
3. Pilih branch dan **Main file path: `streamlit_app.py`** (halaman ada di folder `app_pages/`).
4. Tidak ada secret yang dibutuhkan (semua data ada di `data/`, ±1 MB).
5. Klik **Deploy**, lalu periksa kelima halaman dan filter setelah aplikasi hidup.

> Status: aplikasi diuji lokal (server Streamlit asli + browser headless + uji otomatis).
> **Belum diuji di Streamlit Community Cloud sungguhan** — lakukan verifikasi pada langkah 5.
> Font Plus Jakarta Sans dimuat dari Google Fonts; bila tidak tersedia, tampilan memakai font sistem.

## Struktur
```
streamlit_app.py        entry point, navigasi
.streamlit/config.toml  tema
data/                   df_analysis.csv, decision_bundling.csv, decision_cross_selling.csv, time_series_revenue_forecast.csv
src/config.py           palet warna, label, halaman
src/data.py             pemuatan data + validasi (cache_data)
src/metrics.py          KPI, bulan parsial, ABC, anomali, insight otomatis
src/simulation.py       proyeksi dasar + simulasi what-if
src/charts.py           semua grafik Plotly
src/ui.py               CSS, sidebar, filter, komponen
app_pages/              skrip halaman untuk navigasi atas (st.navigation)
src/views/              logika dan grafik tiap halaman
tests/test_smoke.py
```
Tidak dipakai lagi dari proyek lama: `decision_priority_actions.csv` (subset dari file bundling/cross-selling), `produk_kelas_A/B/C.csv` (ABC dihitung ulang mengikuti filter; hasilnya dicek identik: 184/234/431 produk), `time_series_revenue_actual.csv` (turunan dari transaksi).

## Keputusan data
- **Catatan detail** (baris identik, definisi transaksi, batasan) sengaja tidak ditampilkan di dashboard agar bersih; semuanya ada di bagian ini.
- **Bulan parsial:** Desember 2025 hanya memuat 7 hari. Ditandai (batang diarsir), dikeluarkan dari pertumbuhan, baseline, dan simulasi. Berlaku juga bila filter periode memotong sebuah bulan.
- **Baris identik (448):** dipertahankan dan hanya dicatat (tidak ada ID order untuk memastikan salah/benar).
- **“Transaksi”** = baris penjualan, bukan struk atau pelanggan.
- **Bundling/cross-selling:** hasil jadi dari proyek lama (kode pembuatnya tidak ada). Pola nilai support menunjukkan basis ±250 “keranjang”, kemungkinan per hari — perlu dikonfirmasi.

## Dokumentasi simulasi
**Skenario bukan prediksi model.** Proyek tidak menyertakan model dengan variabel input, sehingga skenario dihitung dari proyeksi dasar dengan asumsi pengguna:

*Proyeksi dasar — default:* **ARIMA dari analisis Data Science proyek** (`time_series_revenue_forecast.csv`: nilai proyeksi, batas bawah, dan batas atas dipakai apa adanya; batas bawah/atas menjadi Conservative/Optimistic). Berlaku untuk seluruh data tanpa filter brand/kategori/periode, dengan horizon maksimal 3 bulan sesuai file. Bila filter aktif, otomatis beralih ke metode statistik sederhana di bawah.

*Alternatif* (dari bulan penuh): rata-rata bulan penuh · rata-rata 3 bulan penuh terakhir · tren linear (OLS; R² ditampilkan, peringatan bila < 0,3).
Rentang = ±1,96 × simpangan baku historis (bukan interval kepercayaan model). Data < 1 tahun, jadi musiman diabaikan.

*Skenario (metode alternatif):* Conservative / Optimistic = proyeksi dasar × (persentil ke-25 / ke-75 penjualan bulanan ÷ rata-rata).

| Parameter | Arti | Rentang |
|---|---|---|
| Periode proyeksi | Jumlah bulan setelah bulan penuh terakhir | 1–6 |
| Metode proyeksi dasar | Lihat di atas | 4 pilihan |
| Target pertumbuhan | Relatif terhadap proyeksi dasar periode yang sama | 0–50% |
| Perubahan jumlah transaksi | Pengali (1+x) | −30…+60% |
| Perubahan nilai rata-rata per transaksi | Pengali (1+x) | −30…+60% |
| Pertumbuhan per kategori | Perubahan penjualan kategori, dibobot porsi historis | −50…+300% |

Skenario Anda = proyeksi dasar × Σ(porsi kategori × (1+g)) × (1+Δtransaksi) × (1+Δnilai). Tuas dianggap independen; tidak ada elastisitas harga yang diestimasi.
Grafik “apa yang perlu naik” menyelesaikan kenaikan yang dibutuhkan jika satu tuas saja yang digerakkan, dibandingkan dengan kenaikan bulanan terbesar yang pernah tercatat.

## Batasan
- Tidak ada fitur “faktor yang memengaruhi penjualan” dari model, karena tidak ada model/fitur input. Yang ditampilkan adalah sensitivitas aritmetika.
- Tidak ada segmentasi pelanggan (tidak ada ID pelanggan/order).
- 8 bulan penuh membuat semua proyeksi berinterval lebar; gunakan sebagai rentang perencanaan, bukan angka pasti.
