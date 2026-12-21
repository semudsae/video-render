# Contoh Video A4 Cozy Storytelling

Render di GitHub Actions lewat workflow **Render A4 Cozy Storytelling**
(file `.github/workflows/render-a4.yml`, dibuat manual oleh pemilik repo
karena GitHub App Muse tidak punya izin menulis file workflow).

## Referensi
- TikTok @parentingwi: https://www.tiktok.com/@parentingwi/video/7720372626618617119
- Tema yang diadaptasi: 4 aturan membesarkan anak yang kuat —
  tetap hadir di hari sulit, jangan selesaikan semua pertengkaran anak,
  biarkan anak belajar dari akibat pilihannya, dan beri anak kesempatan berusaha.
- Naskah ditulis ulang dalam Bahasa Indonesia, bukan salinan teks referensi.

## Karakter unik
- **Kiko**: anak kecil dengan tunas daun bergoyang di kepala, overall mustard, sepatu merah.
- **Ibu Nara**: sanggul dengan syal oranye, gaun teal, celemek krem.

## Gerakan
Animasi 2D per frame (720x1280, 30 fps): jalan dengan ayunan kaki/tangan,
berkedip, melambai, memeluk, bola memantul, menyiram tanaman sampai berbunga,
awan bergerak, matahari tersenyum berputar, hati melayang, burung terbang,
zoom kamera pelan, dan transisi crossfade antar adegan.

## Audio
Voice over Bahasa Indonesia (edge-tts, suara id-ID-GadisNeural) + musik latar
lembut yang dibuat programatis. Bila voice over gagal dibuat, video tetap
dirender dengan musik dan subtitle.

## File
- `a4/render_a4.py` — script render (Pillow + ffmpeg).
- Hasil: artifact `hasil-render-a4` berisi `hasil-a4-cozy.mp4`.
