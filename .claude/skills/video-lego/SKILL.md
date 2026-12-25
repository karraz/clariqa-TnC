---
name: video-lego
description: Buat video TikTok menegak bergaya figura bata Lego (stop-motion 3D Blender) dengan suara klon ElevenLabs, sari kata dan bunyi "hus". Guna bila pengguna sebut "video lego", minta video baru dalam gaya itu, atau mahu ubah video "Di Kota Ini".
---

# Video Lego

Bila pengguna kata **"video lego"**, buat video baru dalam gaya "Di Kota Ini".
Kalau topik diberi, terus buat. Kalau tiada topik, tanya satu soalan sahaja: tajuk atau ceritanya.
Balas dalam bahasa Melayu.

## Kehendak pengguna

- Watak utama / pencerita: tanya pengguna namanya, kemudian ganti `NAMA` dan `NAMA PENUH` dalam skrip dan `work/comp.py`. Jangan simpan nama sebenar di sini, repo ini awam.
- Suara: klon sendiri pengguna dalam ElevenLabs (cari dengan `voices_list_mine`; jangan tulis nama atau ID suara di sini, repo ini awam)
- Bahasa Melayu harian: "aku", "mak", "okey je"
- Semua orang ala Lego; jangan guna logo atau nama rasmi LEGO
- "Hus hus hus" = bunyi whoosh + whip-pan pada pertukaran babak; tinggalkan pada babak paling sayu
- Cerita mesti ada jalan yang baik, bukan sekadar senarai babak
- Pengguna tidak suka menunggu: beri anggaran masa yang jujur dan guna tetapan render laju di bawah

## Rupa

- 1080x1920, 45-60 saat, animasi 12 fps (stop-motion), fail akhir 24 fps
- Kulit kuning, plastik berkilat, latar kabur (DOF), Menara Berkembar bata
- NAMA: hoodie jingga-merah, seluar biru tua, rambut hitam. Pakcik: kopiah putih, misai kelabu, apron merah. Mak: tudung merah jambu, kurung hijau berbunga
- Font Fredoka; sari kata putih, perkataan yang disebut jadi kuning, y sekitar 1390 (atas kepala untuk babak luas)
- Bingkai pertama sudah ada tajuk besar. Kad akhir ialah soalan untuk penonton

## Formula cerita

Masalah yang semua orang rasa -> janji atau pembohongan kecil -> rutin yang sunyi -> satu orang asing yang baik -> balasan -> ulang ayat awal dengan maksud baru -> soalan kepada penonton.

## Langkah

1. Salin `work/` dan `audio/` ke scratchpad, sebelah-menyebelah. Jangan render dalam repo.
2. Pasang: `python3 -m venv ven && ven/bin/pip install bpy pillow numpy` (bpy 5.3.1 dengan Python 3.13 berjaya).
3. Tulis skrip (~110 patah perkataan = ~49 saat). Jana dengan `creative_generate_speech`, model `eleven_v4`, tag seperti `[softly]`, `[warmly]`. Simpan sebagai `audio/vo.mp3`. Status flow memberi masa mula/tamat setiap perkataan.
4. `timing.py`: `CUTS` = jeda tambahan, mesti jatuh pada senyap (semak dengan ffmpeg `silencedetect`); `SHOTS` = babak ikut masa suara.
5. `film.py`: satu fungsi `sh_*` bagi setiap babak, daftar dalam `BUILD`. Guna semula `Fig`, `hero()`, `pakcik()`, `makf()`, `extra()`, `city()`, `stall()`, `carriage()`, `Rain`, `phone()`, `teh()`.
6. Uji: `ven/bin/python film.py test all .12,.5,.92` lalu lihat gambar dalam `test/`.
7. Render penuh di latar belakang, dua proses dengan babak dibahagi sama banyak: `film.py render babak1,babak2`. Bingkai yang sudah ada dilangkau, jadi boleh disambung.
8. `comp.py`: kemas kini `WD` (perkataan + masa), `PH` (bilangan perkataan setiap sari kata), tajuk, kad akhir, `WH` (babak tanpa hus).
9. `mix.py`: laras `bed()` dan senarai babak tanpa hus. Jalankan, kemudian `bash fin.sh`. Bahagian bingkai dalam `fin.sh` (339 x 4) ikut 24 x tempoh.
10. Semak helaian bingkai, kemudian hantar MP4 dengan SendUserFile serta cadangan kapsyen.

## Pelajaran

- Tetapan render: 576x1024, 4 sampel, denoise FAST, 4 teras: kira-kira 25 minit untuk 56 saat. 720x1280 dengan 8 sampel makan ~90 minit dan hampir tiada beza.
- Semasa render `S.render.threads`: 2 kalau dua proses, 4 kalau satu proses (fail ini kini 4).
- Telefon di telinga: `la=138, lo=7` dan `phone(..., ear=True)`. Lambaian ke luar: `lo=-12`.
- Pastikan laluan `y` orang lalu-lalang tidak bertembung dengan NAMA.
- Objek yang satah depannya sama menghasilkan tompok hitam; bezakan tebalnya sedikit.
- Kos ElevenLabs: ~1,260 kredit (suara 2 versi 720, muzik 450, bunyi selebihnya). Klip video AI ~14,000 kredit setiap satu: jangan guna tanpa kebenaran.
- Claude tidak boleh mendengar audio: minta pengguna semak sebutan. Ingatkan label "AI-generated content" di TikTok.

## Video pertama: Di Kota Ini (56 saat)

> Di kota ini, ada berjuta orang. Tapi tak seorang pun tahu nama aku.
> Aku datang dengan satu beg... dan satu janji pada mak. "NAMA okey je, mak."
> Hari-hari, tren yang sama. Bahu berlaga bahu. Tapi tak ada siapa pun yang pandang.
> Sampai satu malam, hujan lebat. Aku singgah di sebuah warung.
> Pakcik tu letak teh tarik depan aku, lalu tanya... "Nama siapa, dik?"
> "NAMA. NAMA PENUH."
> Esoknya, aku datang lagi. Belum sempat duduk, dia dah senyum. "NAMA! Teh tarik kurang manis, kan?"
> Malam tu, aku telefon mak. Dan kali ni, aku tak tipu. "NAMA okey, mak."
> Di kota ini, kadang-kadang kita cuma perlukan seorang... yang ingat nama kita.

Kad akhir: "Siapa yang ingat nama kau?"

Babak: crowd, alone, arrive, call1, train, trainclose, rain, warung, name, nextday, remember, roof, mak, final.

`vo.mp3` dan MP4 akhir tidak disimpan di sini. Rakaman suara ada dalam akaun ElevenLabs pengguna, flow bertajuk "Di Kota Ini" (cari dengan `creative_list_flows`).
