# Desain Tema

Tema dibagi ke tiga tempat: `modules/theme.py` (semua kode warna, template Plotly, dan pemuatan CSS), `assets/style.css` (aturan tampilan antarmuka yang memakai variabel warna `--warna-*` dari `theme.py`), serta `.streamlit/config.toml` (warna komponen bawaan Streamlit). Dengan begitu setiap warna hanya didefinisikan sekali. Nuansanya hijau-tanah khas peternakan dengan latar putih gading.

## Warna antarmuka

| Peran | Hex | Catatan |
|---|---|---|
| Latar halaman & grafik | `#FBFAF6` | putih gading |
| Teks utama | `#1F2A24` | |
| Teks sekunder | `#5F6B63` | kontras 5,3:1 terhadap latar |
| Teks lemah (sumber) | `#687169` | kontras 4,8:1 |
| Aksen merek | `#176938` | judul bagian, kotak insight |
| Catatan netral | teks `#3D5A73` di atas `#EEF3F8` | kontras 6,5:1; dipakai untuk pesan "tidak dapat dibandingkan", sengaja tidak merah agar tidak terbaca sebagai error |
| Tidak ada data / NA | `#D6D4CC` | abu-abu netral |

## Warna data (diuji dengan validator palet)

Semua warna diuji dengan skrip validator (lightness band, chroma floor, pemisahan untuk buta warna protan/deutan dengan simulasi Machado 2009, batas penglihatan normal, dan kontras ≥3:1 terhadap latar).

| Peran | Warna | Hasil uji |
|---|---|---|
| Kategorikal 4 garis (tren) | `#118A4E` telur ayam ras, `#2F6DB5` daging ayam ras, `#C4660F` daging sapi, `#9C3D8F` susu | LULUS semua pemeriksaan (pasangan berdekatan); CVD terburuk ΔE 18,7. Garis juga diberi label langsung di ujungnya |
| Scatter: di atas / di bawah rasio nasional | `#C4660F` / `#2F6DB5` (+ abu `#A3ABA5` untuk "mendekati") | LULUS semua pasangan; CVD ΔE 22,9 |
| Bar divergen: naik / turun | `#2F6DB5` / `#C2502F` | LULUS semua pasangan; CVD ΔE 20,1 |
| Sekuensial (peta, heatmap) | `#D3F1D9` `#AADCB6` `#7CC490` `#4EA86B` `#2C894E` `#176938` `#0E4926` | satu warna (hijau OKLCH h=152), terang → gelap, lightness menurun monoton |

Warna hijau-oranye tidak dipakai berdampingan sebagai pasangan pembeda karena gagal uji protan (ΔE 5,8). Karena itu scatter dan bar divergen memakai pasangan biru-oranye / biru-merah.

## Aturan tampilan grafik

- Satu sumbu y per grafik (tidak ada grafik dua sumbu).
- Garis 2px, penanda 8px dengan cincin latar 2px, ujung bar membulat 4px, celah 2px antar-sel heatmap.
- Grid samar `#ECEAE3`; angka berformat Indonesia (titik ribuan, koma desimal, tanda minus "−").
- Setiap grafik punya tooltip, judul berbasis temuan, label sumbu beserta satuan, sumber, dan tabel data di bawahnya (aksesibilitas).
- Warna mengikuti entitas (komoditas), bukan urutan, sehingga tidak berubah saat filter mengubah jumlah garis.
- Peta digambar sebagai bidang Plotly biasa (bukan `go.Choropleth`), sehingga tidak perlu mengunduh peta dasar dari internet.
- Tahun 2025 selalu ditulis "2025*" dan ruas garis menuju 2025* digambar titik-titik.

## Pembaruan tampilan (banner & aksen)

- **Banner utama**: gradasi hijau `#0E4926` → `#176938` → `#2C894E` dengan teks putih, cahaya matahari lembut, dan padang rumput berisi hewan (emoji) yang berjalan pelan dari kanan ke kiri. Animasi otomatis berhenti bila sistem pengguna meminta "kurangi gerakan" (`prefers-reduced-motion`).
- **Konsistensi warna**: aksen antarmuka diambil dari palet data yang sama. Kartu KPI dan kartu temuan memakai garis aksen hijau `#118A4E`, biru `#2F6DB5`, oranye `#C4660F`, dan ungu `#9C3D8F`, persis warna kategorikal grafik.
- **Panel samping**: latar hijau sangat muda `#EAF2EB`, judul bagian hijau tua.
- **Ikon**: setiap komoditas punya emoji (🐂 sapi potong, 🐄 sapi perah, 🐔 ayam, 🥛 susu, dst.) di panel samping dan kartu KPI. Emoji hanya hiasan; semua informasi tetap tertulis sebagai teks.
