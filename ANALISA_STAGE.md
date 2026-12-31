# Analisa detail setiap stage

Dibuat dari `logs/bot.log`, `logs/stage_times.csv`, dan `logs/stage_states.csv` tanggal 29 sampai 30 Des 2026. Isinya 145 stage yang selesai dengan metode tall, di 43 restoran.

**Arti kolom waktu (detik):** Upgrade = menahan tombol upgrade. Stats = membeli upgrade stats. Tunggu koin = panel terbuka, koin belum cukup. Buka panel = mengetuk station sampai panelnya muncul. Geser/cari = menggeser peta dan mencari badge. Pindah stage = dari upgrade terakhir sampai restoran berikutnya terbuka. Lain-lain = kenali restoran, baca nama makanan, pindai peta, jeda antar langkah.

Run yang **terpotong** (bot dimulai ulang di tengah stage) tetap dihitung menitnya, tapi rincian aktivitasnya hilang sebagian. Kolomnya diisi `-` dan run itu tidak dipakai untuk menghitung porsi waktu.

## Temuan utama

1. **Lebih cepat di run berikutnya.** 40 restoran sudah punya dua run atau lebih. Jumlah waktunya turun dari 103,4 menit (run pertama) ke 68,9 menit (run terakhir), 33% lebih cepat. Hanya Dumpling Hut yang melambat (1,6 ke 2,0 menit). Pemasukan koin tiap run bisa berbeda, jadi tidak semua selisih berasal dari perbaikan bot.
2. **Bot lama tidak dibutuhkan lagi.** 14 kali dipanggil pada 29 Des, 1 kali pada sesi pagi 30 Des, lalu 0 kali dalam 73 stage terakhir.
3. **Pindah stage memakan sekitar 10 detik di semua restoran.** Pada restoran satu makanan, itu lebih dari separuh waktunya. Sekitar 6 detik di antaranya adalah jeda dari menekan Renovate/Fly sampai dialog Open dikenali.
4. **Grape Juice paling sering menunggu koin:** 11 dari 18 kejadian "koin kurang", semuanya di restoran besar yang memulai dengan makanan itu.
5. **Ketukan ulang cepat membantu, tapi belum tuntas.** Pada 11 restoran yang punya run sebelum dan sesudahnya, waktu buka panel turun dari 141 ke 114 detik (19%). Namun 77 ketukan ulang tercatat untuk 82 panel, jadi banyak panel masih butuh dua ketukan. Penyebab utamanya sudah ditemukan: ketukan pertama setelah membeli unlock selalu terbuang (41 dari 41). Perbaikannya sudah dibuat dan lolos uji di PC, tapi belum diuji di HP.
6. **Panel yang paling sering gagal dibuka:** Italiano/Lasagne 7 kali, Mezze Bar/Salad 6 kali, Kebab Shop/Burger 4 kali, Cheese Shop/Baguette 4 kali. Lasagne dan Baguette sudah terbukti sembuh di HP. Posisi Salad sudah dibetulkan, tapi Mezze Bar belum dikunjungi lagi.

## Kemajuan antar sesi

| Sesi | Stage | Menit | Dibantu bot lama | Error | Panel gagal dibuka | Posisi layar hilang | Terpotong |
|---|---|---|---|---|---|---|---|
| 29 Des | 51 | 116,3 | 14 | 1 | 33 | 43 | 8 |
| 30 Des 08:56-09:36 | 21 | 41,9 | 1 | 0 | 13 | 12 | 2 |
| 30 Des 09:45-11:01 | 44 | 74,3 | 0 | 0 | 11 | 25 | 1 |
| 30 Des 11:17-12:00 | 29 | 42,6 | 0 | 0 | 4 | 7 | 0 |

## Pembagian waktu per ukuran restoran

Nilai tengah dalam detik, dari run dengan kode terbaru (sejak 30 Des 10:27).

| Ukuran | Jumlah run | Total | Upgrade | Stats | Tunggu koin | Buka panel | Geser/cari | Box | Pindah stage | Lain-lain |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 makanan | 8 | 18 | 2 | 0 | 0 | 2 | 2 | 0 | 10 | 3 |
| 2 makanan | 8 | 26 | 6 | 0 | 0 | 4 | 0 | 0 | 10 | 5 |
| 3 makanan | 8 | 42 | 12 | 3 | 0 | 6 | 0 | 1 | 10 | 10 |
| 4 sampai 7 makanan | 20 | 87 | 30 | 13 | 0 | 12 | 4 | 2 | 10 | 17 |
| 10 makanan | 7 | 265 | 87 | 41 | 20 | 31 | 20 | 7 | 12 | 60 |

## Ringkasan waktu (134 run yang tidak terpotong)

| Aktivitas | Total (menit) | Porsi |
|---|---|---|
| Upgrade | 60,3 | 29% |
| Lain-lain | 45,0 | 21% |
| Buka panel | 26,0 | 12% |
| Stats | 25,7 | 12% |
| Pindah stage | 22,9 | 11% |
| Geser/cari | 14,0 | 7% |
| Tunggu koin | 11,0 | 5% |
| Box | 5,0 | 2% |
| **Total** | **209,8** | 100% |

## Per restoran, dari yang paling lama

| Restoran | Status | Run | Pertama (mnt) | Tercepat (mnt) | Terakhir (mnt) | Penyita waktu terbesar di run terakhir |
|---|---|---|---|---|---|---|
| The Fresh Kitchen | OK | 2 | 10,6 | 8,2 | 8,2 | Upgrade 27%, Tunggu koin 25% |
| Apple Juice Bar | OK | 1 | 6,5 | 6,5 | 6,5 | (run terpotong) |
| Diner | OK | 1 | 6,1 | 6,1 | 6,1 | Upgrade 29%, Lain-lain 25% |
| Mezze Bar | OK | 2 | 6,3 | 5,7 | 5,7 | Upgrade 27%, Lain-lain 18% |
| Restaurant | OK | 4 | 7,7 | 5,5 | 5,5 | Upgrade 35%, Lain-lain 18% |
| Italiano | OK | 3 | 6,2 | 4,2 | 4,2 | Upgrade 34%, Stats 16% |
| Big Drive Thru | OK | 4 | 6,4 | 4,0 | 4,1 | Upgrade 36%, Lain-lain 18% |
| Drive Thru Take Out | OK | 2 | 6,8 | 3,8 | 3,8 | Upgrade 38%, Lain-lain 16% |
| Seafood Restaurant | OK | 2 | 7,8 | 3,8 | 3,8 | Upgrade 38%, Lain-lain 18% |
| Lobster House | OK | 1 | 2,5 | 2,5 | 2,5 | Lain-lain 30%, Upgrade 26% |
| Drive Thru | OK | 4 | 2,6 | 2,4 | 2,5 | Upgrade 33%, Lain-lain 20% |
| Dumpling Hut | CEK | 2 | 1,6 | 1,6 | 2,0 | Lain-lain 33%, Upgrade 22% |
| Coffee House | OK | 3 | 2,2 | 1,8 | 1,9 | Upgrade 32%, Lain-lain 19% |
| Cheese Shop | OK | 4 | 5,8 | 1,8 | 1,8 | Upgrade 33%, Lain-lain 19% |
| Kebab Shop | OK | 3 | 2,9 | 1,6 | 1,6 | Upgrade 33%, Buka panel 17% |
| Sushi Bar | OK | 4 | 2,0 | 1,5 | 1,6 | Upgrade 32%, Lain-lain 21% |
| Fast Food | OK | 4 | 1,8 | 1,5 | 1,5 | Upgrade 33%, Lain-lain 19% |
| Fish and Chips Shop | OK | 4 | 2,8 | 1,5 | 1,5 | Upgrade 33%, Lain-lain 18% |
| Burrito King | OK | 2 | 2,6 | 1,5 | 1,5 | Upgrade 46%, Stats 15% |
| Dessert Co | OK | 4 | 1,8 | 1,4 | 1,4 | Upgrade 37%, Stats 16% |
| Tapas Bar | OK | 4 | 2,3 | 1,4 | 1,4 | Upgrade 32%, Lain-lain 20% |
| Joghurt House | OK | 2 | 1,6 | 1,3 | 1,3 | Upgrade 32%, Lain-lain 18% |
| Mocktail Bar | OK | 5 | 3,7 | 1,2 | 1,3 | Upgrade 35%, Lain-lain 20% |
| Pizzeria | OK | 5 | 2,1 | 1,3 | 1,3 | Upgrade 32%, Lain-lain 17% |
| Cafe | OK | 4 | 1,7 | 1,3 | 1,3 | Upgrade 33%, Lain-lain 20% |
| Baklava Shop | OK | 2 | 1,4 | 1,2 | 1,2 | Upgrade 37%, Lain-lain 19% |
| Cafe Napolita | OK | 4 | 1,6 | 1,2 | 1,2 | Upgrade 34%, Stats 17% |
| Ramen Truck | OK | 3 | 1,0 | 0,7 | 0,7 | Upgrade 26%, Lain-lain 23% |
| Food Truck | OK | 5 | 0,8 | 0,7 | 0,7 | Upgrade 27%, Lain-lain 24% |
| Ice Cream Truck | OK | 7 | 1,5 | 0,7 | 0,7 | Upgrade 30%, Pindah stage 24% |
| Curry Wurst Stand | OK | 2 | 0,6 | 0,6 | 0,6 | Upgrade 39%, Pindah stage 27% |
| Coffee Truck | OK | 6 | 0,9 | 0,6 | 0,6 | Upgrade 31%, Pindah stage 29% |
| News Stand | OK | 3 | 0,7 | 0,5 | 0,5 | Pindah stage 30%, Lain-lain 29% |
| Big Ice Cream Stand | OK | 3 | 1,0 | 0,5 | 0,5 | Pindah stage 35%, Upgrade 22% |
| Floral Stand | OK | 5 | 0,7 | 0,4 | 0,5 | Pindah stage 35%, Upgrade 23% |
| Food Stand | OK | 3 | 0,7 | 0,4 | 0,4 | Pindah stage 39%, Upgrade 25% |
| Taco Stand | OK | 2 | 0,7 | 0,4 | 0,4 | Pindah stage 39%, Upgrade 25% |
| Waffle Stand | OK | 3 | 0,7 | 0,4 | 0,4 | Pindah stage 43%, Upgrade 27% |
| Lemonade Stand | OK | 4 | 0,5 | 0,3 | 0,3 | Pindah stage 48%, Lain-lain 33% |
| Street Nuts | OK | 5 | 0,4 | 0,3 | 0,3 | Pindah stage 47%, Geser/cari 24% |
| Hot Dog Stand | OK | 3 | 0,4 | 0,3 | 0,3 | Pindah stage 56%, Geser/cari 14% |
| Dango Stand | OK | 4 | 0,4 | 0,3 | 0,3 | Pindah stage 57%, Lain-lain 15% |
| Ice Cream Stand | OK | 5 | 0,3 | 0,3 | 0,3 | Pindah stage 60%, Upgrade 14% |

## Rincian per restoran

### The Fresh Kitchen (OK)

Run terakhir 8,2 menit, run pertama 10,6 menit (22% lebih cepat). Waktu terbanyak: upgrade 134 detik dan tunggu koin 122 detik. Tidak pernah error dan tidak pernah dibantu bot lama.

| Run | Selesai | Lokasi | Menit | Upgrade | Stats | Tunggu koin | Buka panel | Geser/cari | Box | Pindah stage | Lain-lain | Catatan |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 29 Des 14:22 | Lyon stage 7 | 10,6 | - | - | - | - | - | - | - | - | peta dipindai (kunjungan pertama); panel gagal: Grape Juice 1x, belum dikenal 2x; koin kurang: Grape Juice 4x, Apple Juice 1x; layar sempat bukan game; terpotong: bot dimulai ulang, rincian waktu tidak lengkap |
| 2 | 30 Des 10:15 | Helsinki stage 7 | 8,2 | 134 | 72 | 122 | 42 | 9 | 13 | 12 | 90 | koin kurang: Grape Juice 4x |

| Makanan | Kali ditahan | Lama ditahan (detik) | Rentang awal-akhir (detik) |
|---|---|---|---|
| Grape Juice | 39 | 43,8 | 311,4 |
| Apple Juice | 23 | 32,0 | 326,3 |
| Tomato Soup | 2 | 7,6 | 8,5 |
| Lasagne | 1 | 6,4 | 6,4 |
| Spaghetti | 2 | 7,9 | 13,4 |
| Ravioli | 1 | 6,4 | 6,4 |
| Ramen | 4 | 9,2 | 16,6 |
| Shish Taouk | 1 | 6,4 | 6,4 |
| Fish | 2 | 7,6 | 14,2 |
| Oyster | 1 | 6,4 | 6,4 |

Angka makanan adalah nilai tengah dari semua run yang tidak terpotong, berurutan dari yang termurah.

### Apple Juice Bar (OK)

Baru satu run, 6,5 menit. Rincian aktivitasnya tidak lengkap karena run ini terpotong. Tidak pernah error dan tidak pernah dibantu bot lama.

| Run | Selesai | Lokasi | Menit | Upgrade | Stats | Tunggu koin | Buka panel | Geser/cari | Box | Pindah stage | Lain-lain | Catatan |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 30 Des 09:00 | Hamburg stage 7 | 6,5 | - | - | - | - | - | - | - | - | posisi layar hilang 3x; terpotong: bot dimulai ulang, rincian waktu tidak lengkap |

### Diner (OK)

Baru satu run, 6,1 menit. Waktu terbanyak: upgrade 105 detik dan lain-lain 91 detik. Tidak pernah error dan tidak pernah dibantu bot lama.

| Run | Selesai | Lokasi | Menit | Upgrade | Stats | Tunggu koin | Buka panel | Geser/cari | Box | Pindah stage | Lain-lain | Catatan |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 30 Des 10:50 | San Diego stage 6 | 6,1 | 105 | 47 | 26 | 36 | 40 | 10 | 12 | 91 | peta dipindai (kunjungan pertama); posisi layar hilang 3x |

| Makanan | Kali ditahan | Lama ditahan (detik) | Rentang awal-akhir (detik) |
|---|---|---|---|
| Coffee | 34 | 40,7 | 123,5 |
| Soda | 1 | 6,4 | 6,4 |
| Egg | 3 | 9,0 | 17,8 |
| Fries | 1 | 6,4 | 6,4 |
| Onion Rings | 3 | 8,4 | 18,1 |
| Burger | 1 | 6,4 | 6,4 |
| Pizza | 1 | 6,4 | 6,4 |
| Ice Cream | 1 | 6,4 | 6,4 |
| Pancakes | 3 | 8,8 | 25,1 |
| Waffles | 1 | 6,4 | 6,4 |

Angka makanan adalah nilai tengah dari semua run yang tidak terpotong, berurutan dari yang termurah.

### Mezze Bar (OK)

Run terakhir 5,7 menit, run pertama 6,3 menit (10% lebih cepat). Waktu terbanyak: upgrade 104 detik dan lain-lain 67 detik. Tidak pernah error dan tidak pernah dibantu bot lama.

| Run | Selesai | Lokasi | Menit | Upgrade | Stats | Tunggu koin | Buka panel | Geser/cari | Box | Pindah stage | Lain-lain | Catatan |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 29 Des 15:24 | Istanbul stage 7 | 6,3 | 104 | 45 | 39 | 48 | 53 | 10 | 13 | 67 | panel gagal: Doner Kebab 2x, belum dikenal 1x |
| 2 | 30 Des 09:50 | Budapest stage 7 | 5,7 | - | - | - | - | - | - | - | - | panel gagal: Salad 6x, belum dikenal 4x, Baklava 1x; posisi layar hilang 2x; posisi station dikoreksi 2x; terpotong: bot dimulai ulang, rincian waktu tidak lengkap |

| Makanan | Kali ditahan | Lama ditahan (detik) | Rentang awal-akhir (detik) |
|---|---|---|---|
| Doner Kebab | 7 | 15,8 | 89,8 |
| Turkish Coffee | 8 | 16,8 | 47,7 |
| Mocktail | 1 | 6,4 | 6,4 |
| Salad | 1 | 6,5 | 6,5 |
| Hummus | 5 | 10,9 | 42,1 |
| Falafel | 1 | 6,4 | 6,4 |
| Shish Taouk | 4 | 10,2 | 35,3 |
| Steak | 6 | 11,6 | 25,4 |
| Baklava | 5 | 9,8 | 23,5 |
| Knaef | 3 | 9,1 | 17,6 |

Angka makanan adalah nilai tengah dari semua run yang tidak terpotong, berurutan dari yang termurah.

### Restaurant (OK)

Run terakhir 5,5 menit, run pertama 7,7 menit (29% lebih cepat). Waktu terbanyak: upgrade 115 detik dan lain-lain 60 detik. Bot lama/error muncul di 1 dari 4 run, terakhir di run 1.

| Run | Selesai | Lokasi | Menit | Upgrade | Stats | Tunggu koin | Buka panel | Geser/cari | Box | Pindah stage | Lain-lain | Catatan |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 29 Des 14:57 | Beijing stage 7 | 7,7 | - | - | - | - | - | - | - | - | peta dipindai (kunjungan pertama); bot lama 1x: peta belum bisa dipindai; koin kurang: Grape Juice 1x; terpotong: bot dimulai ulang, rincian waktu tidak lengkap |
| 2 | 30 Des 09:16 | Zurich stage 7 | 7,1 | 114 | 60 | 104 | 34 | 10 | 12 | 12 | 78 | koin kurang: Grape Juice 1x |
| 3 | 30 Des 10:39 | Seattle stage 7 | 5,9 | 110 | 50 | 54 | 33 | 20 | 11 | 12 | 64 | koin kurang: Grape Juice 1x |
| 4 | 30 Des 11:49 | Hong Kong stage 7 | 5,5 | 115 | 51 | 50 | 25 | 9 | 9 | 12 | 60 | - |

| Makanan | Kali ditahan | Lama ditahan (detik) | Rentang awal-akhir (detik) |
|---|---|---|---|
| Grape Juice | 35 | 41,1 | 173,1 |
| Salad | 3 | 10,5 | 23,9 |
| Tomato Soup | 1 | 6,4 | 6,4 |
| Spaghetti | 3 | 8,4 | 16,7 |
| Special Burger | 2 | 7,1 | 11,2 |
| Fish | 1 | 6,4 | 6,4 |
| Cheese Cake | 1 | 6,4 | 6,4 |
| Turkey | 3 | 8,2 | 18,1 |
| Steak | 1 | 6,4 | 6,4 |
| Lobster | 1 | 6,4 | 6,4 |

Angka makanan adalah nilai tengah dari semua run yang tidak terpotong, berurutan dari yang termurah.

### Italiano (OK)

Run terakhir 4,2 menit, run pertama 6,2 menit (32% lebih cepat). Waktu terbanyak: upgrade 87 detik dan stats 41 detik. Tidak pernah error dan tidak pernah dibantu bot lama.

| Run | Selesai | Lokasi | Menit | Upgrade | Stats | Tunggu koin | Buka panel | Geser/cari | Box | Pindah stage | Lain-lain | Catatan |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 29 Des 15:11 | Bruges stage 7 | 6,2 | 91 | 46 | 32 | 45 | 54 | 9 | 12 | 81 | peta dipindai (kunjungan pertama); panel gagal: Lasagne 2x; posisi layar hilang 4x; koin kurang: Salad 1x; posisi station dikoreksi 1x |
| 2 | 30 Des 09:28 | Milan stage 7 | 6,1 | - | - | - | - | - | - | - | - | panel gagal: Lasagne 5x, belum dikenal 1x; posisi layar hilang 2x; posisi station dikoreksi 1x; terpotong: bot dimulai ulang, rincian waktu tidak lengkap |
| 3 | 30 Des 11:58 | Treviso stage 7 | 4,2 | 87 | 41 | 20 | 29 | 20 | 7 | 12 | 36 | - |

| Makanan | Kali ditahan | Lama ditahan (detik) | Rentang awal-akhir (detik) |
|---|---|---|---|
| Salad | 10 | 21,9 | 102,8 |
| Tomato Soup | 2 | 8,1 | 20,9 |
| Grape Juice | 2 | 7,1 | 10,5 |
| Mozzarella | 2 | 7,7 | 15,5 |
| Spaghetti | 2 | 7,5 | 11,1 |
| Calzone | 2 | 7,6 | 12,1 |
| Pizza | 2 | 7,4 | 13,2 |
| Lasagne | 1 | 6,4 | 6,4 |
| Ravioli | 3 | 8,6 | 26,4 |
| Tiramisu | 2 | 7,2 | 14,1 |

Angka makanan adalah nilai tengah dari semua run yang tidak terpotong, berurutan dari yang termurah.

### Big Drive Thru (OK)

Run terakhir 4,1 menit, run pertama 6,4 menit (36% lebih cepat). Waktu terbanyak: upgrade 87 detik dan lain-lain 45 detik. Tidak pernah error dan tidak pernah dibantu bot lama.

| Run | Selesai | Lokasi | Menit | Upgrade | Stats | Tunggu koin | Buka panel | Geser/cari | Box | Pindah stage | Lain-lain | Catatan |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 29 Des 14:36 | Glasgow stage 7 | 6,4 | 107 | 56 | 50 | 34 | 33 | 11 | 12 | 83 | peta dipindai (kunjungan pertama); posisi layar hilang 2x; posisi station dikoreksi 1x |
| 2 | 30 Des 10:00 | Nairobi stage 7 | 4,0 | 83 | 38 | 4 | 29 | 36 | 6 | 12 | 34 | posisi layar hilang 4x; posisi station dikoreksi 1x |
| 3 | 30 Des 11:00 | Santa Monica stage 7 | 4,4 | 82 | 36 | 7 | 28 | 31 | 7 | 12 | 62 | peta dipindai ulang; posisi layar hilang 3x |
| 4 | 30 Des 11:37 | Luxembourg stage 7 | 4,1 | 87 | 39 | 16 | 32 | 8 | 7 | 12 | 45 | - |

| Makanan | Kali ditahan | Lama ditahan (detik) | Rentang awal-akhir (detik) |
|---|---|---|---|
| Soda | 10 | 21,1 | 73,0 |
| Fries | 1 | 6,3 | 6,4 |
| Onion Rings | 2 | 7,3 | 11,4 |
| Burger | 2 | 7,6 | 14,1 |
| Nuggets | 1 | 6,5 | 6,5 |
| Chicken Bucket | 3 | 8,3 | 16,6 |
| Milk Shake | 2 | 6,9 | 7,5 |
| Pizza | 2 | 7,2 | 11,0 |
| Hot Dog | 3 | 8,2 | 14,0 |
| Special Burger | 2 | 7,0 | 8,6 |

Angka makanan adalah nilai tengah dari semua run yang tidak terpotong, berurutan dari yang termurah.

### Drive Thru Take Out (OK)

Run terakhir 3,8 menit, run pertama 6,8 menit (43% lebih cepat). Waktu terbanyak: upgrade 86 detik dan lain-lain 37 detik. Bot lama/error muncul di 1 dari 2 run, terakhir di run 1.

| Run | Selesai | Lokasi | Menit | Upgrade | Stats | Tunggu koin | Buka panel | Geser/cari | Box | Pindah stage | Lain-lain | Catatan |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 29 Des 11:44 | Toronto stage 6 | 6,8 | - | - | - | - | - | - | - | - | peta dipindai (kunjungan pertama); bot lama 2x: peta belum bisa dipindai; terpotong: bot dimulai ulang, rincian waktu tidak lengkap |
| 2 | 30 Des 10:26 | Sao Paulo stage 7 | 3,8 | 86 | 36 | 14 | 28 | 12 | 5 | 12 | 37 | koin kurang: Soda 1x |

| Makanan | Kali ditahan | Lama ditahan (detik) | Rentang awal-akhir (detik) |
|---|---|---|---|
| Soda | 9 | 18,7 | 77,5 |
| Fries | 3 | 11,0 | 30,8 |
| Onion Rings | 1 | 6,5 | 6,5 |
| Nuggets | 2 | 7,8 | 14,2 |
| Hot Dog | 1 | 6,4 | 6,4 |
| Chicken Bucket | 2 | 8,1 | 13,5 |
| Burger | 1 | 6,4 | 6,4 |
| Doner Kebab | 2 | 7,7 | 10,5 |
| Fish n'Chips | 1 | 6,5 | 6,5 |
| Pizza | 2 | 7,5 | 13,0 |

Angka makanan adalah nilai tengah dari semua run yang tidak terpotong, berurutan dari yang termurah.

### Seafood Restaurant (OK)

Run terakhir 3,8 menit, run pertama 7,8 menit (52% lebih cepat). Waktu terbanyak: upgrade 86 detik dan lain-lain 42 detik. Bot lama/error muncul di 1 dari 2 run, terakhir di run 1.

| Run | Selesai | Lokasi | Menit | Upgrade | Stats | Tunggu koin | Buka panel | Geser/cari | Box | Pindah stage | Lain-lain | Catatan |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 29 Des 13:56 | Sydney stage 7 | 7,8 | - | - | - | - | - | - | - | - | peta dipindai (kunjungan pertama); bot lama 1x: tidak ada station yang bisa dikerjakan; panel gagal: Fish 3x; posisi layar hilang 3x; terpotong: bot dimulai ulang, rincian waktu tidak lengkap |
| 2 | 30 Des 11:26 | Brussels stage 7 | 3,8 | 86 | 36 | 6 | 31 | 8 | 5 | 12 | 42 | panel gagal: Salad 1x; posisi station dikoreksi 1x |

| Makanan | Kali ditahan | Lama ditahan (detik) | Rentang awal-akhir (detik) |
|---|---|---|---|
| Grape Juice | 10 | 20,9 | 61,4 |
| Salad | 1 | 6,4 | 6,4 |
| Tomato Soup | 2 | 7,9 | 14,4 |
| Garlic Bread | 2 | 7,2 | 16,1 |
| Fish n'Chips | 3 | 8,5 | 17,5 |
| Shrimps | 1 | 6,3 | 6,3 |
| Fish | 2 | 7,9 | 11,7 |
| Sweet Balls | 1 | 6,4 | 6,4 |
| Lobster | 2 | 7,8 | 11,3 |
| Oyster | 1 | 6,4 | 6,4 |

Angka makanan adalah nilai tengah dari semua run yang tidak terpotong, berurutan dari yang termurah.

### Lobster House (OK)

Baru satu run, 2,5 menit. Waktu terbanyak: lain-lain 45 detik dan upgrade 39 detik. Tidak pernah error dan tidak pernah dibantu bot lama.

| Run | Selesai | Lokasi | Menit | Upgrade | Stats | Tunggu koin | Buka panel | Geser/cari | Box | Pindah stage | Lain-lain | Catatan |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 30 Des 09:07 | Zurich stage 5 | 2,5 | 39 | 19 | 8 | 18 | 8 | 3 | 10 | 45 | peta dipindai (kunjungan pertama) |

| Makanan | Kali ditahan | Lama ditahan (detik) | Rentang awal-akhir (detik) |
|---|---|---|---|
| Grape Juice | 3 | 7,8 | 27,6 |
| Salad | 4 | 7,7 | 17,6 |
| Tomato Soup | 1 | 4,8 | 4,8 |
| Fish n'Chips | 3 | 7,5 | 15,9 |
| Oyster | 2 | 6,1 | 8,5 |
| Lobster | 1 | 4,8 | 4,8 |

Angka makanan adalah nilai tengah dari semua run yang tidak terpotong, berurutan dari yang termurah.

### Drive Thru (OK)

Run terakhir 2,5 menit, run pertama 2,6 menit (hampir sama). Waktu terbanyak: upgrade 49 detik dan lain-lain 30 detik. Tidak pernah error dan tidak pernah dibantu bot lama.

| Run | Selesai | Lokasi | Menit | Upgrade | Stats | Tunggu koin | Buka panel | Geser/cari | Box | Pindah stage | Lain-lain | Catatan |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 29 Des 14:08 | Lyon stage 6 | 2,6 | 42 | 21 | 4 | 24 | 8 | 4 | 10 | 41 | peta dipindai (kunjungan pertama); panel gagal: Croissant 2x |
| 2 | 30 Des 09:35 | Budapest stage 6 | 2,6 | 50 | 23 | 18 | 17 | 6 | 4 | 10 | 29 | koin kurang: Donut 1x |
| 3 | 30 Des 10:33 | Seattle stage 6 | 2,4 | 47 | 21 | 10 | 18 | 6 | 4 | 10 | 28 | koin kurang: Donut 1x |
| 4 | 30 Des 11:23 | Brussels stage 6 | 2,5 | 49 | 23 | 11 | 18 | 5 | 4 | 10 | 30 | koin kurang: Donut 1x |

| Makanan | Kali ditahan | Lama ditahan (detik) | Rentang awal-akhir (detik) |
|---|---|---|---|
| Donut | 4 | 9,4 | 49,5 |
| Coffee | 5 | 11,1 | 31,6 |
| Cookies | 1 | 4,8 | 4,8 |
| Croissant | 3 | 6,4 | 13,8 |
| Muffins | 2 | 6,0 | 13,4 |
| Ice Cream | 1 | 4,8 | 4,8 |
| Milk Shake | 2 | 5,2 | 10,4 |

Angka makanan adalah nilai tengah dari semua run yang tidak terpotong, berurutan dari yang termurah.

### Dumpling Hut (CEK)

Run terakhir 2,0 menit, run pertama 1,6 menit (22% lebih lambat). Waktu terbanyak: lain-lain 39 detik dan upgrade 26 detik. Bot lama/error muncul di 1 dari 2 run, terakhir di run 2.

| Run | Selesai | Lokasi | Menit | Upgrade | Stats | Tunggu koin | Buka panel | Geser/cari | Box | Pindah stage | Lain-lain | Catatan |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 29 Des 14:25 | Glasgow stage 4 | 1,6 | 26 | 12 | 0 | 12 | 6 | 2 | 10 | 30 | peta dipindai (kunjungan pertama) |
| 2 | 29 Des 14:46 | Beijing stage 6 | 2,0 | 26 | 12 | 0 | 21 | 6 | 2 | 10 | 39 | peta dipindai ulang; bot lama 1x: terlalu banyak ketukan meleset; panel gagal: Dumplings 1x, Tomato Soup 1x, Dango 1x; layar sempat bukan game |

| Makanan | Kali ditahan | Lama ditahan (detik) | Rentang awal-akhir (detik) |
|---|---|---|---|
| Dumplings | 4 | 10,4 | 25,7 |
| Tomato Soup | 1 | 4,7 | 4,7 |
| Dango | 2 | 5,2 | 7,2 |
| Sweet Balls | 2 | 5,7 | 7,4 |

Angka makanan adalah nilai tengah dari semua run yang tidak terpotong, berurutan dari yang termurah.

### Coffee House (OK)

Run terakhir 1,9 menit, run pertama 2,2 menit (12% lebih cepat). Waktu terbanyak: upgrade 37 detik dan lain-lain 22 detik. Tidak pernah error dan tidak pernah dibantu bot lama.

| Run | Selesai | Lokasi | Menit | Upgrade | Stats | Tunggu koin | Buka panel | Geser/cari | Box | Pindah stage | Lain-lain | Catatan |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 29 Des 15:17 | Istanbul stage 5 | 2,2 | 36 | 16 | 0 | 18 | 6 | 4 | 10 | 42 | peta dipindai (kunjungan pertama) |
| 2 | 30 Des 09:32 | Budapest stage 5 | 1,8 | 36 | 16 | 3 | 15 | 8 | 3 | 10 | 19 | - |
| 3 | 30 Des 10:44 | San Diego stage 5 | 1,9 | 37 | 16 | 2 | 17 | 8 | 4 | 10 | 22 | - |

| Makanan | Kali ditahan | Lama ditahan (detik) | Rentang awal-akhir (detik) |
|---|---|---|---|
| Turkish Coffee | 3 | 9,0 | 25,3 |
| Mocktail | 2 | 5,5 | 6,8 |
| Nuts | 2 | 6,3 | 12,2 |
| Sandwich | 1 | 4,7 | 4,7 |
| Baklava | 1 | 4,7 | 4,7 |
| Knaef | 3 | 6,5 | 12,4 |

Angka makanan adalah nilai tengah dari semua run yang tidak terpotong, berurutan dari yang termurah.

### Cheese Shop (OK)

Run terakhir 1,8 menit, run pertama 5,8 menit (69% lebih cepat). Waktu terbanyak: upgrade 36 detik dan lain-lain 20 detik. Bot lama/error muncul di 2 dari 4 run, terakhir di run 2.

| Run | Selesai | Lokasi | Menit | Upgrade | Stats | Tunggu koin | Buka panel | Geser/cari | Box | Pindah stage | Lain-lain | Catatan |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 29 Des 14:06 | Lyon stage 5 | 5,8 | - | - | - | - | - | - | - | - | peta dipindai (kunjungan pertama); bot lama 3x: tidak ada station yang bisa dikerjakan; 1 error; posisi layar hilang 5x; layar sempat bukan game; terpotong: bot dimulai ulang, rincian waktu tidak lengkap |
| 2 | 30 Des 09:04 | Zurich stage 4 | 2,9 | 37 | 16 | 1 | 22 | 47 | 5 | 10 | 36 | bot lama 1x: tidak ada station yang bisa dikerjakan; panel gagal: Baguette 4x; posisi layar hilang 2x |
| 3 | 30 Des 10:05 | Helsinki stage 5 | 1,8 | 36 | 16 | 0 | 16 | 4 | 3 | 10 | 22 | posisi station dikoreksi 4x; layar sempat bukan game |
| 4 | 30 Des 11:30 | Luxembourg stage 4 | 1,8 | 36 | 16 | 0 | 16 | 6 | 3 | 10 | 20 | - |

| Makanan | Kali ditahan | Lama ditahan (detik) | Rentang awal-akhir (detik) |
|---|---|---|---|
| Cheese | 3 | 9,2 | 22,9 |
| Mozzarella | 1 | 4,7 | 4,7 |
| Baguette | 2 | 6,0 | 12,8 |
| Feta | 1 | 4,7 | 4,7 |
| Cottage Cheese | 1 | 4,8 | 4,8 |
| Blue Cheese | 2 | 6,1 | 9,2 |

Angka makanan adalah nilai tengah dari semua run yang tidak terpotong, berurutan dari yang termurah.

### Kebab Shop (OK)

Run terakhir 1,6 menit, run pertama 2,9 menit (47% lebih cepat). Waktu terbanyak: upgrade 31 detik dan buka panel 16 detik. Bot lama/error muncul di 1 dari 3 run, terakhir di run 1.

| Run | Selesai | Lokasi | Menit | Upgrade | Stats | Tunggu koin | Buka panel | Geser/cari | Box | Pindah stage | Lain-lain | Catatan |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 29 Des 11:58 | Sydney stage 5 | 2,9 | - | - | - | - | - | - | - | - | bot lama 1x: tidak ada station yang bisa dikerjakan; panel gagal: belum dikenal 1x, Wrap 1x; posisi layar hilang 6x; terpotong: bot dimulai ulang, rincian waktu tidak lengkap |
| 2 | 29 Des 15:15 | Istanbul stage 4 | 1,6 | 31 | 14 | 0 | 18 | 5 | 3 | 10 | 17 | panel gagal: Burger 2x |
| 3 | 29 Des 15:29 | Hamburg stage 5 | 1,6 | 31 | 13 | 0 | 16 | 5 | 2 | 10 | 16 | panel gagal: Burger 2x |

| Makanan | Kali ditahan | Lama ditahan (detik) | Rentang awal-akhir (detik) |
|---|---|---|---|
| Doner Kebab | 3 | 8,8 | 18,4 |
| Burger | 1 | 4,8 | 4,8 |
| Soda | 2 | 6,8 | 13,1 |
| Wrap | 2 | 5,1 | 7,5 |
| Turkish Coffee | 2 | 5,3 | 8,0 |

Angka makanan adalah nilai tengah dari semua run yang tidak terpotong, berurutan dari yang termurah.

### Sushi Bar (OK)

Run terakhir 1,6 menit, run pertama 2,0 menit (21% lebih cepat). Waktu terbanyak: upgrade 30 detik dan lain-lain 19 detik. Tidak pernah error dan tidak pernah dibantu bot lama.

| Run | Selesai | Lokasi | Menit | Upgrade | Stats | Tunggu koin | Buka panel | Geser/cari | Box | Pindah stage | Lain-lain | Catatan |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 29 Des 14:42 | Beijing stage 5 | 2,0 | 41 | 16 | 1 | 16 | 7 | 3 | 10 | 24 | - |
| 2 | 29 Des 15:31 | Hamburg stage 6 | 1,5 | 32 | 14 | 0 | 13 | 3 | 2 | 10 | 16 | - |
| 3 | 30 Des 11:20 | Brussels stage 5 | 1,8 | 32 | 15 | 0 | 18 | 5 | 3 | 10 | 22 | panel gagal: Sashimi 2x |
| 4 | 30 Des 11:42 | Hong Kong stage 5 | 1,6 | 30 | 14 | 0 | 16 | 2 | 2 | 10 | 19 | - |

| Makanan | Kali ditahan | Lama ditahan (detik) | Rentang awal-akhir (detik) |
|---|---|---|---|
| Sushi | 4 | 10,7 | 26,7 |
| Sashimi | 1 | 4,8 | 4,8 |
| Green Tea | 2 | 6,0 | 7,9 |
| Mochi | 2 | 7,0 | 12,5 |
| Kare-Raisu | 1 | 4,7 | 4,7 |

Angka makanan adalah nilai tengah dari semua run yang tidak terpotong, berurutan dari yang termurah.

### Fast Food (OK)

Run terakhir 1,5 menit, run pertama 1,8 menit (15% lebih cepat). Waktu terbanyak: upgrade 31 detik dan lain-lain 18 detik. Bot lama/error muncul di 1 dari 4 run, terakhir di run 1.

| Run | Selesai | Lokasi | Menit | Upgrade | Stats | Tunggu koin | Buka panel | Geser/cari | Box | Pindah stage | Lain-lain | Catatan |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 29 Des 11:32 | Toronto stage 4 | 1,8 | - | - | - | - | - | - | - | - | peta dipindai (kunjungan pertama); bot lama 2x: tidak ada station yang bisa dikerjakan; panel gagal: belum dikenal 3x; posisi layar hilang 17x; terpotong: bot dimulai ulang, rincian waktu tidak lengkap |
| 2 | 30 Des 09:31 | Budapest stage 4 | 1,5 | 29 | 13 | 0 | 16 | 4 | 2 | 10 | 16 | - |
| 3 | 30 Des 10:31 | Seattle stage 5 | 1,5 | 31 | 16 | 0 | 12 | 4 | 2 | 10 | 18 | - |
| 4 | 30 Des 11:40 | Hong Kong stage 4 | 1,5 | 31 | 16 | 0 | 13 | 4 | 2 | 10 | 18 | - |

| Makanan | Kali ditahan | Lama ditahan (detik) | Rentang awal-akhir (detik) |
|---|---|---|---|
| Soda | 5 | 11,1 | 30,1 |
| Fries | 1 | 4,7 | 4,7 |
| Burger | 1 | 4,7 | 4,7 |
| Nuggets | 1 | 4,8 | 4,8 |
| Pizza | 1 | 4,8 | 4,8 |

Angka makanan adalah nilai tengah dari semua run yang tidak terpotong, berurutan dari yang termurah.

### Fish and Chips Shop (OK)

Run terakhir 1,5 menit, run pertama 2,8 menit (44% lebih cepat). Waktu terbanyak: upgrade 30 detik dan lain-lain 17 detik. Tidak pernah error dan tidak pernah dibantu bot lama.

| Run | Selesai | Lokasi | Menit | Upgrade | Stats | Tunggu koin | Buka panel | Geser/cari | Box | Pindah stage | Lain-lain | Catatan |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 29 Des 11:50 | Sydney stage 4 | 2,8 | 37 | 19 | 5 | 18 | 20 | 2 | 10 | 55 | peta dipindai (kunjungan pertama); panel gagal: Fish n'Chips 1x, Fries 1x |
| 2 | 29 Des 14:27 | Glasgow stage 5 | 1,7 | 37 | 18 | 2 | 14 | 4 | 2 | 10 | 18 | - |
| 3 | 30 Des 09:08 | Zurich stage 6 | 1,7 | 32 | 16 | 0 | 15 | 11 | 2 | 11 | 18 | - |
| 4 | 30 Des 11:33 | Luxembourg stage 6 | 1,5 | 30 | 16 | 0 | 12 | 6 | 2 | 10 | 17 | - |

| Makanan | Kali ditahan | Lama ditahan (detik) | Rentang awal-akhir (detik) |
|---|---|---|---|
| Fish n'Chips | 4 | 10,8 | 28,4 |
| Fries | 1 | 4,7 | 4,7 |
| Soda | 1 | 4,7 | 4,7 |
| Burger | 3 | 7,0 | 14,0 |
| Sausages | 2 | 5,2 | 6,7 |

Angka makanan adalah nilai tengah dari semua run yang tidak terpotong, berurutan dari yang termurah.

### Burrito King (OK)

Run terakhir 1,5 menit, run pertama 2,6 menit (41% lebih cepat). Waktu terbanyak: upgrade 42 detik dan stats 14 detik. Tidak pernah error dan tidak pernah dibantu bot lama.

| Run | Selesai | Lokasi | Menit | Upgrade | Stats | Tunggu koin | Buka panel | Geser/cari | Box | Pindah stage | Lain-lain | Catatan |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 29 Des 14:30 | Glasgow stage 6 | 2,6 | 36 | 25 | 21 | 13 | 1 | 4 | 10 | 45 | peta dipindai (kunjungan pertama) |
| 2 | 30 Des 10:21 | Sao Paulo stage 5 | 1,5 | 42 | 14 | 0 | 9 | 3 | 2 | 10 | 11 | - |

| Makanan | Kali ditahan | Lama ditahan (detik) | Rentang awal-akhir (detik) |
|---|---|---|---|
| Soda | 8 | 13,1 | 45,7 |
| Tacos | 2 | 6,3 | 13,5 |
| Wrap | 2 | 9,2 | 12,3 |
| Milk Shake | 3 | 10,6 | 14,5 |

Angka makanan adalah nilai tengah dari semua run yang tidak terpotong, berurutan dari yang termurah.

### Dessert Co (OK)

Run terakhir 1,4 menit, run pertama 1,8 menit (20% lebih cepat). Waktu terbanyak: upgrade 32 detik dan stats 14 detik. Tidak pernah error dan tidak pernah dibantu bot lama.

| Run | Selesai | Lokasi | Menit | Upgrade | Stats | Tunggu koin | Buka panel | Geser/cari | Box | Pindah stage | Lain-lain | Catatan |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 29 Des 13:59 | Lyon stage 4 | 1,8 | 30 | 13 | 0 | 16 | 3 | 2 | 10 | 31 | peta dipindai (kunjungan pertama) |
| 2 | 30 Des 09:19 | Milan stage 4 | 1,4 | 29 | 13 | 0 | 14 | 2 | 2 | 10 | 16 | - |
| 3 | 30 Des 10:06 | Helsinki stage 6 | 1,5 | 30 | 15 | 0 | 15 | 2 | 3 | 11 | 15 | - |
| 4 | 30 Des 11:54 | Treviso stage 6 | 1,4 | 32 | 14 | 0 | 12 | 2 | 3 | 12 | 10 | - |

| Makanan | Kali ditahan | Lama ditahan (detik) | Rentang awal-akhir (detik) |
|---|---|---|---|
| Milk Shake | 4 | 9,8 | 27,4 |
| Waffles | 1 | 4,7 | 4,7 |
| Pancakes | 1 | 4,8 | 4,8 |
| Sweet Balls | 1 | 4,7 | 4,7 |
| Tiramisu | 2 | 5,4 | 7,3 |

Angka makanan adalah nilai tengah dari semua run yang tidak terpotong, berurutan dari yang termurah.

### Tapas Bar (OK)

Run terakhir 1,4 menit, run pertama 2,3 menit (41% lebih cepat). Waktu terbanyak: upgrade 26 detik dan lain-lain 16 detik. Tidak pernah error dan tidak pernah dibantu bot lama.

| Run | Selesai | Lokasi | Menit | Upgrade | Stats | Tunggu koin | Buka panel | Geser/cari | Box | Pindah stage | Lain-lain | Catatan |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 29 Des 15:05 | Bruges stage 6 | 2,3 | 26 | 13 | 0 | 17 | 31 | 4 | 10 | 39 | peta dipindai (kunjungan pertama); panel gagal: Olives 2x |
| 2 | 30 Des 09:54 | Nairobi stage 5 | 1,4 | 29 | 15 | 1 | 11 | 3 | 2 | 10 | 15 | - |
| 3 | 30 Des 10:20 | Sao Paulo stage 4 | 1,7 | 25 | 14 | 0 | 14 | 18 | 3 | 10 | 17 | posisi layar hilang 2x; layar sempat bukan game |
| 4 | 30 Des 10:56 | Santa Monica stage 6 | 1,4 | 26 | 13 | 1 | 11 | 2 | 2 | 10 | 16 | - |

| Makanan | Kali ditahan | Lama ditahan (detik) | Rentang awal-akhir (detik) |
|---|---|---|---|
| Apple Juice | 4 | 10,9 | 31,5 |
| Sandwich | 2 | 5,2 | 6,0 |
| Olives | 1 | 4,7 | 4,7 |
| Shrimps | 2 | 5,1 | 5,6 |

Angka makanan adalah nilai tengah dari semua run yang tidak terpotong, berurutan dari yang termurah.

### Joghurt House (OK)

Run terakhir 1,3 menit, run pertama 1,6 menit (19% lebih cepat). Waktu terbanyak: upgrade 25 detik dan lain-lain 14 detik. Tidak pernah error dan tidak pernah dibantu bot lama.

| Run | Selesai | Lokasi | Menit | Upgrade | Stats | Tunggu koin | Buka panel | Geser/cari | Box | Pindah stage | Lain-lain | Catatan |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 30 Des 09:53 | Nairobi stage 4 | 1,6 | 26 | 12 | 0 | 10 | 9 | 2 | 10 | 28 | peta dipindai (kunjungan pertama) |
| 2 | 30 Des 10:54 | Santa Monica stage 5 | 1,3 | 25 | 12 | 0 | 8 | 7 | 2 | 10 | 14 | - |

| Makanan | Kali ditahan | Lama ditahan (detik) | Rentang awal-akhir (detik) |
|---|---|---|---|
| Frozen Joghurt | 4 | 9,4 | 19,5 |
| Popsicle | 2 | 5,1 | 8,3 |
| Ice Cream | 2 | 5,8 | 8,4 |
| Milkshake | 2 | 5,1 | 6,5 |

Angka makanan adalah nilai tengah dari semua run yang tidak terpotong, berurutan dari yang termurah.

### Mocktail Bar (OK)

Run terakhir 1,3 menit, run pertama 3,7 menit (66% lebih cepat). Waktu terbanyak: upgrade 27 detik dan lain-lain 15 detik. Tidak pernah error dan tidak pernah dibantu bot lama.

| Run | Selesai | Lokasi | Menit | Upgrade | Stats | Tunggu koin | Buka panel | Geser/cari | Box | Pindah stage | Lain-lain | Catatan |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 29 Des 11:37 | Toronto stage 5 | 3,7 | - | - | - | - | - | - | - | - | peta dipindai (kunjungan pertama); terpotong: bot dimulai ulang, rincian waktu tidak lengkap |
| 2 | 30 Des 09:55 | Nairobi stage 6 | 1,2 | 28 | 10 | 0 | 9 | 3 | 2 | 10 | 13 | - |
| 3 | 30 Des 10:23 | Sao Paulo stage 6 | 1,2 | 25 | 10 | 0 | 10 | 6 | 1 | 10 | 13 | - |
| 4 | 30 Des 10:53 | Santa Monica stage 4 | 1,5 | 37 | 10 | 0 | 10 | 5 | 2 | 10 | 14 | - |
| 5 | 30 Des 11:43 | Hong Kong stage 6 | 1,3 | 27 | 10 | 0 | 10 | 3 | 2 | 10 | 15 | - |

| Makanan | Kali ditahan | Lama ditahan (detik) | Rentang awal-akhir (detik) |
|---|---|---|---|
| Mocktail | 4 | 10,1 | 23,6 |
| Grape Juice | 2 | 7,7 | 36,3 |
| Nuts | 1 | 4,8 | 4,8 |
| Sandwich | 1 | 4,8 | 4,8 |

Angka makanan adalah nilai tengah dari semua run yang tidak terpotong, berurutan dari yang termurah.

### Pizzeria (OK)

Run terakhir 1,3 menit, run pertama 2,1 menit (40% lebih cepat). Waktu terbanyak: upgrade 24 detik dan lain-lain 13 detik. Tidak pernah error dan tidak pernah dibantu bot lama.

| Run | Selesai | Lokasi | Menit | Upgrade | Stats | Tunggu koin | Buka panel | Geser/cari | Box | Pindah stage | Lain-lain | Catatan |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 29 Des 14:40 | Beijing stage 4 | 2,1 | 34 | 17 | 6 | 13 | 6 | 3 | 10 | 38 | peta dipindai (kunjungan pertama); panel gagal: Soda 1x |
| 2 | 30 Des 09:20 | Milan stage 5 | 1,3 | 25 | 10 | 0 | 13 | 3 | 2 | 10 | 14 | - |
| 3 | 30 Des 10:42 | San Diego stage 4 | 1,4 | 26 | 12 | 0 | 14 | 3 | 2 | 10 | 17 | - |
| 4 | 30 Des 11:32 | Luxembourg stage 5 | 1,5 | 27 | 12 | 0 | 12 | 2 | 2 | 10 | 21 | panel gagal: Soda 1x |
| 5 | 30 Des 11:52 | Treviso stage 5 | 1,3 | 24 | 12 | 0 | 12 | 3 | 2 | 10 | 13 | - |

| Makanan | Kali ditahan | Lama ditahan (detik) | Rentang awal-akhir (detik) |
|---|---|---|---|
| Pizza | 4 | 10,1 | 24,6 |
| Soda | 1 | 4,7 | 4,7 |
| Garlic Bread | 2 | 6,1 | 9,7 |
| Calzone | 1 | 4,7 | 4,7 |

Angka makanan adalah nilai tengah dari semua run yang tidak terpotong, berurutan dari yang termurah.

### Cafe (OK)

Run terakhir 1,3 menit, run pertama 1,7 menit (27% lebih cepat). Waktu terbanyak: upgrade 25 detik dan lain-lain 15 detik. Tidak pernah error dan tidak pernah dibantu bot lama.

| Run | Selesai | Lokasi | Menit | Upgrade | Stats | Tunggu koin | Buka panel | Geser/cari | Box | Pindah stage | Lain-lain | Catatan |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 29 Des 15:28 | Hamburg stage 4 | 1,7 | 26 | 13 | 1 | 13 | 6 | 2 | 17 | 24 | MAX diperiksa ulang |
| 2 | 30 Des 10:02 | Helsinki stage 4 | 1,4 | 26 | 15 | 1 | 13 | 2 | 2 | 10 | 15 | - |
| 3 | 30 Des 10:29 | Seattle stage 4 | 1,3 | 27 | 12 | 0 | 11 | 2 | 2 | 10 | 16 | - |
| 4 | 30 Des 11:18 | Brussels stage 4 | 1,3 | 25 | 12 | 0 | 11 | 2 | 2 | 10 | 15 | - |

| Makanan | Kali ditahan | Lama ditahan (detik) | Rentang awal-akhir (detik) |
|---|---|---|---|
| Coffee | 4 | 10,4 | 26,4 |
| Muffins | 1 | 4,7 | 4,7 |
| Cheese Cake | 2 | 5,3 | 5,4 |
| Sandwich | 2 | 5,4 | 7,1 |

Angka makanan adalah nilai tengah dari semua run yang tidak terpotong, berurutan dari yang termurah.

### Baklava Shop (OK)

Run terakhir 1,2 menit, run pertama 1,4 menit (10% lebih cepat). Waktu terbanyak: upgrade 27 detik dan lain-lain 14 detik. Tidak pernah error dan tidak pernah dibantu bot lama.

| Run | Selesai | Lokasi | Menit | Upgrade | Stats | Tunggu koin | Buka panel | Geser/cari | Box | Pindah stage | Lain-lain | Catatan |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 29 Des 15:03 | Bruges stage 5 | 1,4 | 24 | 11 | 1 | 10 | 0 | 1 | 10 | 25 | peta dipindai (kunjungan pertama) |
| 2 | 29 Des 15:18 | Istanbul stage 6 | 1,2 | 27 | 11 | 0 | 10 | 1 | 2 | 10 | 14 | - |

| Makanan | Kali ditahan | Lama ditahan (detik) | Rentang awal-akhir (detik) |
|---|---|---|---|
| Baklava | 4 | 9,9 | 25,4 |
| Turkish Delight | 1 | 4,7 | 4,7 |
| Sweet Balls | 1 | 4,7 | 4,7 |
| Knaef | 2 | 6,0 | 8,2 |

Angka makanan adalah nilai tengah dari semua run yang tidak terpotong, berurutan dari yang termurah.

### Cafe Napolita (OK)

Run terakhir 1,2 menit, run pertama 1,6 menit (25% lebih cepat). Waktu terbanyak: upgrade 25 detik dan stats 12 detik. Tidak pernah error dan tidak pernah dibantu bot lama.

| Run | Selesai | Lokasi | Menit | Upgrade | Stats | Tunggu koin | Buka panel | Geser/cari | Box | Pindah stage | Lain-lain | Catatan |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 29 Des 11:59 | Sydney stage 6 | 1,6 | 24 | 10 | 0 | 14 | 11 | 2 | 10 | 27 | peta dipindai (kunjungan pertama) |
| 2 | 29 Des 15:01 | Bruges stage 4 | 1,5 | 23 | 12 | 9 | 16 | 4 | 2 | 10 | 16 | koin kurang: Coffee 1x |
| 3 | 30 Des 09:21 | Milan stage 6 | 1,3 | 25 | 12 | 0 | 12 | 6 | 2 | 10 | 14 | panel gagal: Moon Bar 1x |
| 4 | 30 Des 11:51 | Treviso stage 4 | 1,2 | 25 | 12 | 0 | 11 | 3 | 2 | 10 | 10 | - |

| Makanan | Kali ditahan | Lama ditahan (detik) | Rentang awal-akhir (detik) |
|---|---|---|---|
| Coffee | 4 | 9,4 | 24,2 |
| Moon Bar | 1 | 4,8 | 4,8 |
| Muffins | 1 | 4,7 | 4,7 |
| Baguette | 1 | 4,8 | 4,8 |

Angka makanan adalah nilai tengah dari semua run yang tidak terpotong, berurutan dari yang termurah.

### Ramen Truck (OK)

Run terakhir 0,7 menit, run pertama 1,0 menit (28% lebih cepat). Waktu terbanyak: upgrade 12 detik dan lain-lain 10 detik. Tidak pernah error dan tidak pernah dibantu bot lama.

| Run | Selesai | Lokasi | Menit | Upgrade | Stats | Tunggu koin | Buka panel | Geser/cari | Box | Pindah stage | Lain-lain | Catatan |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 29 Des 14:38 | Beijing stage 3 | 1,0 | 12 | 5 | 0 | 8 | 4 | 1 | 10 | 22 | peta dipindai (kunjungan pertama) |
| 2 | 30 Des 09:01 | Zurich stage 3 | 0,7 | 11 | 3 | 0 | 7 | 2 | 1 | 10 | 9 | - |
| 3 | 30 Des 11:39 | Hong Kong stage 3 | 0,7 | 12 | 3 | 0 | 8 | 2 | 1 | 10 | 10 | - |

| Makanan | Kali ditahan | Lama ditahan (detik) | Rentang awal-akhir (detik) |
|---|---|---|---|
| Ramen | 2 | 4,6 | 9,3 |
| Kare-Raisu | 1 | 3,5 | 3,5 |
| Green Tea | 1 | 3,5 | 3,5 |

Angka makanan adalah nilai tengah dari semua run yang tidak terpotong, berurutan dari yang termurah.

### Food Truck (OK)

Run terakhir 0,7 menit, run pertama 0,8 menit (16% lebih cepat). Waktu terbanyak: upgrade 12 detik dan lain-lain 10 detik. Tidak pernah error dan tidak pernah dibantu bot lama.

| Run | Selesai | Lokasi | Menit | Upgrade | Stats | Tunggu koin | Buka panel | Geser/cari | Box | Pindah stage | Lain-lain | Catatan |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 29 Des 14:24 | Glasgow stage 3 | 0,8 | 11 | 5 | 0 | 6 | 5 | 1 | 10 | 12 | - |
| 2 | 29 Des 15:26 | Hamburg stage 3 | 0,7 | 11 | 5 | 0 | 6 | 0 | 1 | 10 | 9 | - |
| 3 | 30 Des 09:51 | Nairobi stage 3 | 0,7 | 12 | 4 | 0 | 5 | 0 | 1 | 10 | 9 | - |
| 4 | 30 Des 10:16 | Sao Paulo stage 3 | 0,7 | 12 | 4 | 0 | 5 | 0 | 1 | 10 | 9 | - |
| 5 | 30 Des 10:28 | Seattle stage 3 | 0,7 | 12 | 4 | 0 | 6 | 0 | 1 | 10 | 10 | - |

| Makanan | Kali ditahan | Lama ditahan (detik) | Rentang awal-akhir (detik) |
|---|---|---|---|
| Fries | 2 | 4,6 | 9,5 |
| Wrap | 1 | 3,5 | 3,5 |
| Milk Shake | 1 | 3,5 | 3,5 |

Angka makanan adalah nilai tengah dari semua run yang tidak terpotong, berurutan dari yang termurah.

### Ice Cream Truck (OK)

Run terakhir 0,7 menit, run pertama 1,5 menit (54% lebih cepat). Waktu terbanyak: upgrade 12 detik dan pindah stage 10 detik. Bot lama/error muncul di 1 dari 7 run, terakhir di run 1.

| Run | Selesai | Lokasi | Menit | Upgrade | Stats | Tunggu koin | Buka panel | Geser/cari | Box | Pindah stage | Lain-lain | Catatan |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 29 Des 11:47 | Sydney stage 3 | 1,5 | 20 | 0 | 0 | 8 | 21 | 3 | 36 | 2 | peta dipindai (kunjungan pertama); bot lama 1x: tidak ada station yang bisa dikerjakan; panel gagal: belum dikenal 1x |
| 2 | 29 Des 15:13 | Istanbul stage 3 | 1,2 | 21 | 5 | 0 | 15 | 0 | 1 | 10 | 18 | panel gagal: Popsicle 1x |
| 3 | 30 Des 09:17 | Milan stage 3 | 1,0 | 11 | 5 | 0 | 18 | 0 | 1 | 10 | 17 | panel gagal: Popsicle 1x, Moon Bar 1x |
| 4 | 30 Des 10:01 | Helsinki stage 3 | 0,7 | 12 | 3 | 1 | 6 | 0 | 1 | 10 | 10 | - |
| 5 | 30 Des 10:51 | Santa Monica stage 3 | 0,7 | 12 | 3 | 0 | 6 | 0 | 1 | 10 | 11 | - |
| 6 | 30 Des 11:28 | Luxembourg stage 3 | 0,8 | 12 | 6 | 0 | 8 | 0 | 1 | 10 | 11 | - |
| 7 | 30 Des 11:59 | Marrakech stage 3 | 0,7 | 12 | 0 | 0 | 8 | 0 | 1 | 10 | 10 | - |

| Makanan | Kali ditahan | Lama ditahan (detik) | Rentang awal-akhir (detik) |
|---|---|---|---|
| Ice Cream | 2 | 4,6 | 9,9 |
| Popsicle | 1 | 3,5 | 3,5 |
| Moon Bar | 1 | 3,5 | 3,5 |

Angka makanan adalah nilai tengah dari semua run yang tidak terpotong, berurutan dari yang termurah.

### Curry Wurst Stand (OK)

Run terakhir 0,6 menit, run pertama 0,6 menit (hampir sama). Waktu terbanyak: upgrade 14 detik dan pindah stage 10 detik. Tidak pernah error dan tidak pernah dibantu bot lama.

| Run | Selesai | Lokasi | Menit | Upgrade | Stats | Tunggu koin | Buka panel | Geser/cari | Box | Pindah stage | Lain-lain | Catatan |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 29 Des 15:25 | Hamburg stage 2 | 0,6 | 6 | 0 | 0 | 4 | 5 | 1 | 10 | 10 | - |
| 2 | 30 Des 09:01 | Zurich stage 2 | 0,6 | 14 | 0 | 0 | 4 | 1 | 1 | 10 | 7 | - |

| Makanan | Kali ditahan | Lama ditahan (detik) | Rentang awal-akhir (detik) |
|---|---|---|---|
| Soda | 2 | 7,0 | 9,1 |
| Curry Wurst | 1 | 3,0 | 3,0 |

Angka makanan adalah nilai tengah dari semua run yang tidak terpotong, berurutan dari yang termurah.

### Coffee Truck (OK)

Run terakhir 0,6 menit, run pertama 0,9 menit (36% lebih cepat). Waktu terbanyak: upgrade 10 detik dan pindah stage 10 detik. Tidak pernah error dan tidak pernah dibantu bot lama.

| Run | Selesai | Lokasi | Menit | Upgrade | Stats | Tunggu koin | Buka panel | Geser/cari | Box | Pindah stage | Lain-lain | Catatan |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 29 Des 13:58 | Lyon stage 3 | 0,9 | 11 | 5 | 0 | 7 | 0 | 1 | 10 | 18 | peta dipindai (kunjungan pertama) |
| 2 | 29 Des 15:00 | Bruges stage 3 | 0,6 | 11 | 0 | 0 | 6 | 0 | 1 | 10 | 9 | - |
| 3 | 30 Des 09:29 | Budapest stage 3 | 0,7 | 12 | 3 | 0 | 6 | 0 | 1 | 10 | 10 | - |
| 4 | 30 Des 10:41 | San Diego stage 3 | 0,7 | 12 | 3 | 0 | 6 | 0 | 1 | 10 | 10 | - |
| 5 | 30 Des 11:17 | Brussels stage 3 | 0,7 | 8 | 0 | 0 | 3 | 0 | 0 | 10 | 20 | - |
| 6 | 30 Des 11:50 | Treviso stage 3 | 0,6 | 10 | 0 | 0 | 5 | 0 | 1 | 10 | 8 | - |

| Makanan | Kali ditahan | Lama ditahan (detik) | Rentang awal-akhir (detik) |
|---|---|---|---|
| Coffee | 2 | 4,2 | 6,5 |
| Croissant | 1 | 3,5 | 3,5 |
| Sandwich | 1 | 3,5 | 3,5 |

Angka makanan adalah nilai tengah dari semua run yang tidak terpotong, berurutan dari yang termurah.

### News Stand (OK)

Run terakhir 0,5 menit, run pertama 0,7 menit (19% lebih cepat). Waktu terbanyak: pindah stage 10 detik dan lain-lain 9 detik. Tidak pernah error dan tidak pernah dibantu bot lama.

| Run | Selesai | Lokasi | Menit | Upgrade | Stats | Tunggu koin | Buka panel | Geser/cari | Box | Pindah stage | Lain-lain | Catatan |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 29 Des 14:37 | Beijing stage 2 | 0,7 | 6 | 0 | 0 | 4 | 1 | 1 | 10 | 18 | peta dipindai (kunjungan pertama) |
| 2 | 30 Des 10:00 | Helsinki stage 2 | 0,5 | 6 | 0 | 0 | 6 | 1 | 0 | 10 | 6 | - |
| 3 | 30 Des 10:40 | San Diego stage 2 | 0,5 | 6 | 0 | 0 | 6 | 1 | 0 | 10 | 9 | - |

| Makanan | Kali ditahan | Lama ditahan (detik) | Rentang awal-akhir (detik) |
|---|---|---|---|
| Newspaper | 1 | 3,0 | 3,0 |
| Moon Bar | 1 | 3,0 | 3,0 |

Angka makanan adalah nilai tengah dari semua run yang tidak terpotong, berurutan dari yang termurah.

### Big Ice Cream Stand (OK)

Run terakhir 0,5 menit, run pertama 1,0 menit (54% lebih cepat). Waktu terbanyak: pindah stage 10 detik dan upgrade 6 detik. Bot lama/error muncul di 2 dari 3 run, terakhir di run 2.

| Run | Selesai | Lokasi | Menit | Upgrade | Stats | Tunggu koin | Buka panel | Geser/cari | Box | Pindah stage | Lain-lain | Catatan |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 29 Des 11:46 | Sydney stage 2 | 1,0 | 7 | 0 | 4 | 1 | 14 | 2 | 10 | 20 | peta dipindai (kunjungan pertama); bot lama 1x: tidak ada station yang bisa dikerjakan |
| 2 | 29 Des 14:59 | Bruges stage 2 | 1,4 | 11 | 5 | 3 | 6 | 21 | 3 | 10 | 25 | bot lama 1x: tidak ada station yang bisa dikerjakan; panel gagal: belum dikenal 1x; posisi layar hilang 2x |
| 3 | 30 Des 11:38 | Hong Kong stage 2 | 0,5 | 6 | 0 | 0 | 4 | 2 | 0 | 10 | 5 | - |

| Makanan | Kali ditahan | Lama ditahan (detik) | Rentang awal-akhir (detik) |
|---|---|---|---|
| Ice Cream | 1 | 2,6 | 2,6 |
| Popsicle | 1 | 3,0 | 3,0 |

Angka makanan adalah nilai tengah dari semua run yang tidak terpotong, berurutan dari yang termurah.

### Floral Stand (OK)

Run terakhir 0,5 menit, run pertama 0,7 menit (36% lebih cepat). Waktu terbanyak: pindah stage 9 detik dan upgrade 6 detik. Tidak pernah error dan tidak pernah dibantu bot lama.

| Run | Selesai | Lokasi | Menit | Upgrade | Stats | Tunggu koin | Buka panel | Geser/cari | Box | Pindah stage | Lain-lain | Catatan |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 29 Des 14:23 | Glasgow stage 2 | 0,7 | 6 | 0 | 0 | 5 | 1 | 0 | 10 | 20 | peta dipindai (kunjungan pertama) |
| 2 | 29 Des 15:12 | Istanbul stage 2 | 0,4 | 6 | 0 | 0 | 4 | 0 | 0 | 10 | 5 | - |
| 3 | 30 Des 09:16 | Milan stage 2 | 0,4 | 6 | 0 | 0 | 5 | 0 | 0 | 10 | 6 | - |
| 4 | 30 Des 11:27 | Luxembourg stage 2 | 0,5 | 6 | 0 | 0 | 6 | 0 | 0 | 10 | 7 | - |
| 5 | 30 Des 11:59 | Marrakech stage 2 | 0,5 | 6 | 0 | 0 | 6 | 0 | 0 | 9 | 5 | - |

| Makanan | Kali ditahan | Lama ditahan (detik) | Rentang awal-akhir (detik) |
|---|---|---|---|
| Rose | 1 | 3,0 | 3,0 |
| Cactus | 1 | 3,0 | 3,0 |

Angka makanan adalah nilai tengah dari semua run yang tidak terpotong, berurutan dari yang termurah.

### Food Stand (OK)

Run terakhir 0,4 menit, run pertama 0,7 menit (41% lebih cepat). Waktu terbanyak: pindah stage 10 detik dan upgrade 6 detik. Tidak pernah error dan tidak pernah dibantu bot lama.

| Run | Selesai | Lokasi | Menit | Upgrade | Stats | Tunggu koin | Buka panel | Geser/cari | Box | Pindah stage | Lain-lain | Catatan |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 30 Des 09:51 | Nairobi stage 2 | 0,7 | 6 | 0 | 0 | 4 | 2 | 0 | 10 | 19 | peta dipindai (kunjungan pertama) |
| 2 | 30 Des 10:27 | Seattle stage 2 | 0,4 | 6 | 0 | 0 | 4 | 0 | 0 | 10 | 5 | - |
| 3 | 30 Des 11:01 | Brussels stage 2 | 0,4 | 6 | 0 | 0 | 4 | 0 | 0 | 10 | 5 | - |

| Makanan | Kali ditahan | Lama ditahan (detik) | Rentang awal-akhir (detik) |
|---|---|---|---|
| Soda | 1 | 3,0 | 3,0 |
| Hot Dog | 1 | 3,0 | 3,0 |

Angka makanan adalah nilai tengah dari semua run yang tidak terpotong, berurutan dari yang termurah.

### Taco Stand (OK)

Run terakhir 0,4 menit, run pertama 0,7 menit (40% lebih cepat). Waktu terbanyak: pindah stage 10 detik dan upgrade 6 detik. Tidak pernah error dan tidak pernah dibantu bot lama.

| Run | Selesai | Lokasi | Menit | Upgrade | Stats | Tunggu koin | Buka panel | Geser/cari | Box | Pindah stage | Lain-lain | Catatan |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 30 Des 10:16 | Sao Paulo stage 2 | 0,7 | 6 | 0 | 0 | 4 | 0 | 0 | 10 | 20 | peta dipindai (kunjungan pertama) |
| 2 | 30 Des 10:51 | Santa Monica stage 2 | 0,4 | 6 | 0 | 0 | 4 | 0 | 0 | 10 | 5 | - |

| Makanan | Kali ditahan | Lama ditahan (detik) | Rentang awal-akhir (detik) |
|---|---|---|---|
| Tacos | 1 | 3,0 | 3,0 |
| Wrap | 1 | 3,0 | 3,0 |

Angka makanan adalah nilai tengah dari semua run yang tidak terpotong, berurutan dari yang termurah.

### Waffle Stand (OK)

Run terakhir 0,4 menit, run pertama 0,7 menit (44% lebih cepat). Waktu terbanyak: pindah stage 10 detik dan upgrade 6 detik. Tidak pernah error dan tidak pernah dibantu bot lama.

| Run | Selesai | Lokasi | Menit | Upgrade | Stats | Tunggu koin | Buka panel | Geser/cari | Box | Pindah stage | Lain-lain | Catatan |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 29 Des 13:57 | Lyon stage 2 | 0,7 | 6 | 0 | 0 | 4 | 1 | 0 | 10 | 18 | peta dipindai (kunjungan pertama) |
| 2 | 30 Des 09:28 | Budapest stage 2 | 0,4 | 6 | 0 | 0 | 4 | 0 | 0 | 10 | 5 | - |
| 3 | 30 Des 11:49 | Treviso stage 2 | 0,4 | 6 | 0 | 0 | 3 | 0 | 0 | 10 | 3 | - |

| Makanan | Kali ditahan | Lama ditahan (detik) | Rentang awal-akhir (detik) |
|---|---|---|---|
| Waffles | 1 | 3,0 | 3,0 |
| Donut | 1 | 3,0 | 3,0 |

Angka makanan adalah nilai tengah dari semua run yang tidak terpotong, berurutan dari yang termurah.

### Lemonade Stand (OK)

Run terakhir 0,3 menit, run pertama 0,5 menit (37% lebih cepat). Waktu terbanyak: pindah stage 10 detik dan lain-lain 7 detik. Tidak pernah error dan tidak pernah dibantu bot lama.

| Run | Selesai | Lokasi | Menit | Upgrade | Stats | Tunggu koin | Buka panel | Geser/cari | Box | Pindah stage | Lain-lain | Catatan |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 29 Des 11:45 | Sydney stage 1 | 0,5 | 2 | 0 | 0 | 3 | 2 | 0 | 10 | 14 | peta dipindai (kunjungan pertama) |
| 2 | 29 Des 14:22 | Glasgow stage 1 | 0,3 | 2 | 0 | 0 | 2 | 0 | 0 | 10 | 2 | - |
| 3 | 29 Des 14:58 | Bruges stage 1 | 0,3 | 2 | 0 | 0 | 2 | 0 | 0 | 10 | 3 | - |
| 4 | 30 Des 10:27 | Seattle stage 1 | 0,3 | 2 | 0 | 0 | 1 | 0 | 0 | 10 | 7 | - |

| Makanan | Kali ditahan | Lama ditahan (detik) | Rentang awal-akhir (detik) |
|---|---|---|---|
| Lemonade | 1 | 2,3 | 2,3 |

Angka makanan adalah nilai tengah dari semua run yang tidak terpotong, berurutan dari yang termurah.

### Street Nuts (OK)

Run terakhir 0,3 menit, run pertama 0,4 menit (23% lebih cepat). Waktu terbanyak: pindah stage 10 detik dan geser/cari 5 detik. Tidak pernah error dan tidak pernah dibantu bot lama.

| Run | Selesai | Lokasi | Menit | Upgrade | Stats | Tunggu koin | Buka panel | Geser/cari | Box | Pindah stage | Lain-lain | Catatan |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 29 Des 13:56 | Lyon stage 1 | 0,4 | 2 | 0 | 0 | 3 | 0 | 0 | 11 | 10 | peta dipindai (kunjungan pertama) |
| 2 | 29 Des 15:25 | Hamburg stage 1 | 0,4 | 2 | 0 | 0 | 2 | 5 | 0 | 10 | 3 | posisi layar hilang 2x |
| 3 | 30 Des 09:16 | Milan stage 1 | 0,4 | 2 | 0 | 0 | 2 | 6 | 0 | 10 | 3 | posisi layar hilang 2x |
| 4 | 30 Des 11:27 | Luxembourg stage 1 | 0,4 | 2 | 0 | 0 | 2 | 9 | 0 | 10 | 3 | posisi layar hilang 3x |
| 5 | 30 Des 11:58 | Marrakech stage 1 | 0,3 | 2 | 0 | 0 | 1 | 5 | 0 | 10 | 2 | posisi layar hilang 2x |

| Makanan | Kali ditahan | Lama ditahan (detik) | Rentang awal-akhir (detik) |
|---|---|---|---|
| Nuts | 1 | 2,3 | 2,3 |

Angka makanan adalah nilai tengah dari semua run yang tidak terpotong, berurutan dari yang termurah.

### Hot Dog Stand (OK)

Run terakhir 0,3 menit, run pertama 0,4 menit (31% lebih cepat). Waktu terbanyak: pindah stage 10 detik dan geser/cari 2 detik. Tidak pernah error dan tidak pernah dibantu bot lama.

| Run | Selesai | Lokasi | Menit | Upgrade | Stats | Tunggu koin | Buka panel | Geser/cari | Box | Pindah stage | Lain-lain | Catatan |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 30 Des 09:00 | Zurich stage 1 | 0,4 | 2 | 0 | 0 | 1 | 0 | 0 | 10 | 12 | peta dipindai (kunjungan pertama) |
| 2 | 30 Des 10:00 | Helsinki stage 1 | 0,3 | 2 | 0 | 0 | 1 | 5 | 0 | 10 | 2 | posisi layar hilang 2x |
| 3 | 30 Des 10:39 | San Diego stage 1 | 0,3 | 2 | 0 | 0 | 1 | 2 | 0 | 10 | 2 | - |

| Makanan | Kali ditahan | Lama ditahan (detik) | Rentang awal-akhir (detik) |
|---|---|---|---|
| Hot Dog | 1 | 2,3 | 2,3 |

Angka makanan adalah nilai tengah dari semua run yang tidak terpotong, berurutan dari yang termurah.

### Dango Stand (OK)

Run terakhir 0,3 menit, run pertama 0,4 menit (35% lebih cepat). Waktu terbanyak: pindah stage 10 detik dan lain-lain 3 detik. Tidak pernah error dan tidak pernah dibantu bot lama.

| Run | Selesai | Lokasi | Menit | Upgrade | Stats | Tunggu koin | Buka panel | Geser/cari | Box | Pindah stage | Lain-lain | Catatan |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 29 Des 14:37 | Beijing stage 1 | 0,4 | 2 | 0 | 0 | 2 | 0 | 0 | 10 | 12 | peta dipindai (kunjungan pertama) |
| 2 | 30 Des 09:28 | Budapest stage 1 | 0,3 | 2 | 0 | 0 | 2 | 3 | 0 | 10 | 3 | posisi layar hilang 2x |
| 3 | 30 Des 09:50 | Nairobi stage 1 | 0,3 | 2 | 0 | 0 | 2 | 3 | 0 | 10 | 3 | posisi layar hilang 2x |
| 4 | 30 Des 11:37 | Hong Kong stage 1 | 0,3 | 2 | 0 | 0 | 2 | 0 | 0 | 10 | 3 | - |

| Makanan | Kali ditahan | Lama ditahan (detik) | Rentang awal-akhir (detik) |
|---|---|---|---|
| Dango | 1 | 2,3 | 2,3 |

Angka makanan adalah nilai tengah dari semua run yang tidak terpotong, berurutan dari yang termurah.

### Ice Cream Stand (OK)

Run terakhir 0,3 menit, run pertama 0,3 menit (19% lebih cepat). Waktu terbanyak: pindah stage 10 detik dan upgrade 2 detik. Tidak pernah error dan tidak pernah dibantu bot lama.

| Run | Selesai | Lokasi | Menit | Upgrade | Stats | Tunggu koin | Buka panel | Geser/cari | Box | Pindah stage | Lain-lain | Catatan |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 29 Des 15:11 | Istanbul stage 1 | 0,3 | 2 | 0 | 0 | 2 | 2 | 0 | 10 | 4 | - |
| 2 | 30 Des 10:15 | Sao Paulo stage 1 | 0,3 | 2 | 0 | 0 | 3 | 0 | 0 | 10 | 3 | - |
| 3 | 30 Des 10:50 | Santa Monica stage 1 | 0,3 | 2 | 0 | 0 | 2 | 2 | 0 | 10 | 3 | - |
| 4 | 30 Des 11:00 | Brussels stage 1 | 0,3 | 2 | 0 | 0 | 2 | 2 | 0 | 10 | 3 | - |
| 5 | 30 Des 11:49 | Treviso stage 1 | 0,3 | 2 | 0 | 0 | 2 | 0 | 0 | 10 | 2 | - |

| Makanan | Kali ditahan | Lama ditahan (detik) | Rentang awal-akhir (detik) |
|---|---|---|---|
| Ice Cream | 1 | 2,3 | 2,3 |

Angka makanan adalah nilai tengah dari semua run yang tidak terpotong, berurutan dari yang termurah.

## Semua stage berurutan

| No | Selesai | City | Stage | Restoran | Menit | Catatan |
|---|---|---|---|---|---|---|
| 1 | 29 Des 11:32 | Toronto | 4 | Fast Food | 1,8 | peta dipindai (kunjungan pertama); bot lama 2x: tidak ada station yang bisa dikerjakan; panel gagal: belum dikenal 3x; posisi layar hilang 17x; terpotong: bot dimulai ulang, rincian waktu tidak lengkap |
| 2 | 29 Des 11:37 | Toronto | 5 | Mocktail Bar | 3,7 | peta dipindai (kunjungan pertama); terpotong: bot dimulai ulang, rincian waktu tidak lengkap |
| 3 | 29 Des 11:44 | Toronto | 6 | Drive Thru Take Out | 6,8 | peta dipindai (kunjungan pertama); bot lama 2x: peta belum bisa dipindai; terpotong: bot dimulai ulang, rincian waktu tidak lengkap |
| 4 | 29 Des 11:45 | Sydney | 1 | Lemonade Stand | 0,5 | peta dipindai (kunjungan pertama) |
| 5 | 29 Des 11:46 | Sydney | 2 | Big Ice Cream Stand | 1,0 | peta dipindai (kunjungan pertama); bot lama 1x: tidak ada station yang bisa dikerjakan |
| 6 | 29 Des 11:47 | Sydney | 3 | Ice Cream Truck | 1,5 | peta dipindai (kunjungan pertama); bot lama 1x: tidak ada station yang bisa dikerjakan; panel gagal: belum dikenal 1x |
| 7 | 29 Des 11:50 | Sydney | 4 | Fish and Chips Shop | 2,8 | peta dipindai (kunjungan pertama); panel gagal: Fish n'Chips 1x, Fries 1x |
| 8 | 29 Des 11:58 | Sydney | 5 | Kebab Shop | 2,9 | bot lama 1x: tidak ada station yang bisa dikerjakan; panel gagal: belum dikenal 1x, Wrap 1x; posisi layar hilang 6x; terpotong: bot dimulai ulang, rincian waktu tidak lengkap |
| 9 | 29 Des 11:59 | Sydney | 6 | Cafe Napolita | 1,6 | peta dipindai (kunjungan pertama) |
| 10 | 29 Des 13:56 | Sydney | 7 | Seafood Restaurant | 7,8 | peta dipindai (kunjungan pertama); bot lama 1x: tidak ada station yang bisa dikerjakan; panel gagal: Fish 3x; posisi layar hilang 3x; terpotong: bot dimulai ulang, rincian waktu tidak lengkap |
| 11 | 29 Des 13:56 | Lyon | 1 | Street Nuts | 0,4 | peta dipindai (kunjungan pertama) |
| 12 | 29 Des 13:57 | Lyon | 2 | Waffle Stand | 0,7 | peta dipindai (kunjungan pertama) |
| 13 | 29 Des 13:58 | Lyon | 3 | Coffee Truck | 0,9 | peta dipindai (kunjungan pertama) |
| 14 | 29 Des 13:59 | Lyon | 4 | Dessert Co | 1,8 | peta dipindai (kunjungan pertama) |
| 15 | 29 Des 14:06 | Lyon | 5 | Cheese Shop | 5,8 | peta dipindai (kunjungan pertama); bot lama 3x: tidak ada station yang bisa dikerjakan; 1 error; posisi layar hilang 5x; layar sempat bukan game; terpotong: bot dimulai ulang, rincian waktu tidak lengkap |
| 16 | 29 Des 14:08 | Lyon | 6 | Drive Thru | 2,6 | peta dipindai (kunjungan pertama); panel gagal: Croissant 2x |
| 17 | 29 Des 14:22 | Lyon | 7 | The Fresh Kitchen | 10,6 | peta dipindai (kunjungan pertama); panel gagal: Grape Juice 1x, belum dikenal 2x; koin kurang: Grape Juice 4x, Apple Juice 1x; layar sempat bukan game; terpotong: bot dimulai ulang, rincian waktu tidak lengkap |
| 18 | 29 Des 14:22 | Glasgow | 1 | Lemonade Stand | 0,3 | - |
| 19 | 29 Des 14:23 | Glasgow | 2 | Floral Stand | 0,7 | peta dipindai (kunjungan pertama) |
| 20 | 29 Des 14:24 | Glasgow | 3 | Food Truck | 0,8 | - |
| 21 | 29 Des 14:25 | Glasgow | 4 | Dumpling Hut | 1,6 | peta dipindai (kunjungan pertama) |
| 22 | 29 Des 14:27 | Glasgow | 5 | Fish and Chips Shop | 1,7 | - |
| 23 | 29 Des 14:30 | Glasgow | 6 | Burrito King | 2,6 | peta dipindai (kunjungan pertama) |
| 24 | 29 Des 14:36 | Glasgow | 7 | Big Drive Thru | 6,4 | peta dipindai (kunjungan pertama); posisi layar hilang 2x; posisi station dikoreksi 1x |
| 25 | 29 Des 14:37 | Beijing | 1 | Dango Stand | 0,4 | peta dipindai (kunjungan pertama) |
| 26 | 29 Des 14:37 | Beijing | 2 | News Stand | 0,7 | peta dipindai (kunjungan pertama) |
| 27 | 29 Des 14:38 | Beijing | 3 | Ramen Truck | 1,0 | peta dipindai (kunjungan pertama) |
| 28 | 29 Des 14:40 | Beijing | 4 | Pizzeria | 2,1 | peta dipindai (kunjungan pertama); panel gagal: Soda 1x |
| 29 | 29 Des 14:42 | Beijing | 5 | Sushi Bar | 2,0 | - |
| 30 | 29 Des 14:46 | Beijing | 6 | Dumpling Hut | 2,0 | peta dipindai ulang; bot lama 1x: terlalu banyak ketukan meleset; panel gagal: Dumplings 1x, Tomato Soup 1x, Dango 1x; layar sempat bukan game |
| 31 | 29 Des 14:57 | Beijing | 7 | Restaurant | 7,7 | peta dipindai (kunjungan pertama); bot lama 1x: peta belum bisa dipindai; koin kurang: Grape Juice 1x; terpotong: bot dimulai ulang, rincian waktu tidak lengkap |
| 32 | 29 Des 14:58 | Bruges | 1 | Lemonade Stand | 0,3 | - |
| 33 | 29 Des 14:59 | Bruges | 2 | Big Ice Cream Stand | 1,4 | bot lama 1x: tidak ada station yang bisa dikerjakan; panel gagal: belum dikenal 1x; posisi layar hilang 2x |
| 34 | 29 Des 15:00 | Bruges | 3 | Coffee Truck | 0,6 | - |
| 35 | 29 Des 15:01 | Bruges | 4 | Cafe Napolita | 1,5 | koin kurang: Coffee 1x |
| 36 | 29 Des 15:03 | Bruges | 5 | Baklava Shop | 1,4 | peta dipindai (kunjungan pertama) |
| 37 | 29 Des 15:05 | Bruges | 6 | Tapas Bar | 2,3 | peta dipindai (kunjungan pertama); panel gagal: Olives 2x |
| 38 | 29 Des 15:11 | Bruges | 7 | Italiano | 6,2 | peta dipindai (kunjungan pertama); panel gagal: Lasagne 2x; posisi layar hilang 4x; koin kurang: Salad 1x; posisi station dikoreksi 1x |
| 39 | 29 Des 15:11 | Istanbul | 1 | Ice Cream Stand | 0,3 | - |
| 40 | 29 Des 15:12 | Istanbul | 2 | Floral Stand | 0,4 | - |
| 41 | 29 Des 15:13 | Istanbul | 3 | Ice Cream Truck | 1,2 | panel gagal: Popsicle 1x |
| 42 | 29 Des 15:15 | Istanbul | 4 | Kebab Shop | 1,6 | panel gagal: Burger 2x |
| 43 | 29 Des 15:17 | Istanbul | 5 | Coffee House | 2,2 | peta dipindai (kunjungan pertama) |
| 44 | 29 Des 15:18 | Istanbul | 6 | Baklava Shop | 1,2 | - |
| 45 | 29 Des 15:24 | Istanbul | 7 | Mezze Bar | 6,3 | panel gagal: Doner Kebab 2x, belum dikenal 1x |
| 46 | 29 Des 15:25 | Hamburg | 1 | Street Nuts | 0,4 | posisi layar hilang 2x |
| 47 | 29 Des 15:25 | Hamburg | 2 | Curry Wurst Stand | 0,6 | - |
| 48 | 29 Des 15:26 | Hamburg | 3 | Food Truck | 0,7 | - |
| 49 | 29 Des 15:28 | Hamburg | 4 | Cafe | 1,7 | MAX diperiksa ulang |
| 50 | 29 Des 15:29 | Hamburg | 5 | Kebab Shop | 1,6 | panel gagal: Burger 2x |
| 51 | 29 Des 15:31 | Hamburg | 6 | Sushi Bar | 1,5 | - |
| 52 | 30 Des 09:00 | Hamburg | 7 | Apple Juice Bar | 6,5 | posisi layar hilang 3x; terpotong: bot dimulai ulang, rincian waktu tidak lengkap |
| 53 | 30 Des 09:00 | Zurich | 1 | Hot Dog Stand | 0,4 | peta dipindai (kunjungan pertama) |
| 54 | 30 Des 09:01 | Zurich | 2 | Curry Wurst Stand | 0,6 | - |
| 55 | 30 Des 09:01 | Zurich | 3 | Ramen Truck | 0,7 | - |
| 56 | 30 Des 09:04 | Zurich | 4 | Cheese Shop | 2,9 | bot lama 1x: tidak ada station yang bisa dikerjakan; panel gagal: Baguette 4x; posisi layar hilang 2x |
| 57 | 30 Des 09:07 | Zurich | 5 | Lobster House | 2,5 | peta dipindai (kunjungan pertama) |
| 58 | 30 Des 09:08 | Zurich | 6 | Fish and Chips Shop | 1,7 | - |
| 59 | 30 Des 09:16 | Zurich | 7 | Restaurant | 7,1 | koin kurang: Grape Juice 1x |
| 60 | 30 Des 09:16 | Milan | 1 | Street Nuts | 0,4 | posisi layar hilang 2x |
| 61 | 30 Des 09:16 | Milan | 2 | Floral Stand | 0,4 | - |
| 62 | 30 Des 09:17 | Milan | 3 | Ice Cream Truck | 1,0 | panel gagal: Popsicle 1x, Moon Bar 1x |
| 63 | 30 Des 09:19 | Milan | 4 | Dessert Co | 1,4 | - |
| 64 | 30 Des 09:20 | Milan | 5 | Pizzeria | 1,3 | - |
| 65 | 30 Des 09:21 | Milan | 6 | Cafe Napolita | 1,3 | panel gagal: Moon Bar 1x |
| 66 | 30 Des 09:28 | Milan | 7 | Italiano | 6,1 | panel gagal: Lasagne 5x, belum dikenal 1x; posisi layar hilang 2x; posisi station dikoreksi 1x; terpotong: bot dimulai ulang, rincian waktu tidak lengkap |
| 67 | 30 Des 09:28 | Budapest | 1 | Dango Stand | 0,3 | posisi layar hilang 2x |
| 68 | 30 Des 09:28 | Budapest | 2 | Waffle Stand | 0,4 | - |
| 69 | 30 Des 09:29 | Budapest | 3 | Coffee Truck | 0,7 | - |
| 70 | 30 Des 09:31 | Budapest | 4 | Fast Food | 1,5 | - |
| 71 | 30 Des 09:32 | Budapest | 5 | Coffee House | 1,8 | - |
| 72 | 30 Des 09:35 | Budapest | 6 | Drive Thru | 2,6 | koin kurang: Donut 1x |
| 73 | 30 Des 09:50 | Budapest | 7 | Mezze Bar | 5,7 | panel gagal: Salad 6x, belum dikenal 4x, Baklava 1x; posisi layar hilang 2x; posisi station dikoreksi 2x; terpotong: bot dimulai ulang, rincian waktu tidak lengkap |
| 74 | 30 Des 09:50 | Nairobi | 1 | Dango Stand | 0,3 | posisi layar hilang 2x |
| 75 | 30 Des 09:51 | Nairobi | 2 | Food Stand | 0,7 | peta dipindai (kunjungan pertama) |
| 76 | 30 Des 09:51 | Nairobi | 3 | Food Truck | 0,7 | - |
| 77 | 30 Des 09:53 | Nairobi | 4 | Joghurt House | 1,6 | peta dipindai (kunjungan pertama) |
| 78 | 30 Des 09:54 | Nairobi | 5 | Tapas Bar | 1,4 | - |
| 79 | 30 Des 09:55 | Nairobi | 6 | Mocktail Bar | 1,2 | - |
| 80 | 30 Des 10:00 | Nairobi | 7 | Big Drive Thru | 4,0 | posisi layar hilang 4x; posisi station dikoreksi 1x |
| 81 | 30 Des 10:00 | Helsinki | 1 | Hot Dog Stand | 0,3 | posisi layar hilang 2x |
| 82 | 30 Des 10:00 | Helsinki | 2 | News Stand | 0,5 | - |
| 83 | 30 Des 10:01 | Helsinki | 3 | Ice Cream Truck | 0,7 | - |
| 84 | 30 Des 10:02 | Helsinki | 4 | Cafe | 1,4 | - |
| 85 | 30 Des 10:05 | Helsinki | 5 | Cheese Shop | 1,8 | posisi station dikoreksi 4x; layar sempat bukan game |
| 86 | 30 Des 10:06 | Helsinki | 6 | Dessert Co | 1,5 | - |
| 87 | 30 Des 10:15 | Helsinki | 7 | The Fresh Kitchen | 8,2 | koin kurang: Grape Juice 4x |
| 88 | 30 Des 10:15 | Sao Paulo | 1 | Ice Cream Stand | 0,3 | - |
| 89 | 30 Des 10:16 | Sao Paulo | 2 | Taco Stand | 0,7 | peta dipindai (kunjungan pertama) |
| 90 | 30 Des 10:16 | Sao Paulo | 3 | Food Truck | 0,7 | - |
| 91 | 30 Des 10:20 | Sao Paulo | 4 | Tapas Bar | 1,7 | posisi layar hilang 2x; layar sempat bukan game |
| 92 | 30 Des 10:21 | Sao Paulo | 5 | Burrito King | 1,5 | - |
| 93 | 30 Des 10:23 | Sao Paulo | 6 | Mocktail Bar | 1,2 | - |
| 94 | 30 Des 10:26 | Sao Paulo | 7 | Drive Thru Take Out | 3,8 | koin kurang: Soda 1x |
| 95 | 30 Des 10:27 | Seattle | 1 | Lemonade Stand | 0,3 | - |
| 96 | 30 Des 10:27 | Seattle | 2 | Food Stand | 0,4 | - |
| 97 | 30 Des 10:28 | Seattle | 3 | Food Truck | 0,7 | - |
| 98 | 30 Des 10:29 | Seattle | 4 | Cafe | 1,3 | - |
| 99 | 30 Des 10:31 | Seattle | 5 | Fast Food | 1,5 | - |
| 100 | 30 Des 10:33 | Seattle | 6 | Drive Thru | 2,4 | koin kurang: Donut 1x |
| 101 | 30 Des 10:39 | Seattle | 7 | Restaurant | 5,9 | koin kurang: Grape Juice 1x |
| 102 | 30 Des 10:39 | San Diego | 1 | Hot Dog Stand | 0,3 | - |
| 103 | 30 Des 10:40 | San Diego | 2 | News Stand | 0,5 | - |
| 104 | 30 Des 10:41 | San Diego | 3 | Coffee Truck | 0,7 | - |
| 105 | 30 Des 10:42 | San Diego | 4 | Pizzeria | 1,4 | - |
| 106 | 30 Des 10:44 | San Diego | 5 | Coffee House | 1,9 | - |
| 107 | 30 Des 10:50 | San Diego | 6 | Diner | 6,1 | peta dipindai (kunjungan pertama); posisi layar hilang 3x |
| 108 | 30 Des 10:50 | Santa Monica | 1 | Ice Cream Stand | 0,3 | - |
| 109 | 30 Des 10:51 | Santa Monica | 2 | Taco Stand | 0,4 | - |
| 110 | 30 Des 10:51 | Santa Monica | 3 | Ice Cream Truck | 0,7 | - |
| 111 | 30 Des 10:53 | Santa Monica | 4 | Mocktail Bar | 1,5 | - |
| 112 | 30 Des 10:54 | Santa Monica | 5 | Joghurt House | 1,3 | - |
| 113 | 30 Des 10:56 | Santa Monica | 6 | Tapas Bar | 1,4 | - |
| 114 | 30 Des 11:00 | Santa Monica | 7 | Big Drive Thru | 4,4 | peta dipindai ulang; posisi layar hilang 3x |
| 115 | 30 Des 11:00 | Brussels | 1 | Ice Cream Stand | 0,3 | - |
| 116 | 30 Des 11:01 | Brussels | 2 | Food Stand | 0,4 | - |
| 117 | 30 Des 11:17 | Brussels | 3 | Coffee Truck | 0,7 | - |
| 118 | 30 Des 11:18 | Brussels | 4 | Cafe | 1,3 | - |
| 119 | 30 Des 11:20 | Brussels | 5 | Sushi Bar | 1,8 | panel gagal: Sashimi 2x |
| 120 | 30 Des 11:23 | Brussels | 6 | Drive Thru | 2,5 | koin kurang: Donut 1x |
| 121 | 30 Des 11:26 | Brussels | 7 | Seafood Restaurant | 3,8 | panel gagal: Salad 1x; posisi station dikoreksi 1x |
| 122 | 30 Des 11:27 | Luxembourg | 1 | Street Nuts | 0,4 | posisi layar hilang 3x |
| 123 | 30 Des 11:27 | Luxembourg | 2 | Floral Stand | 0,5 | - |
| 124 | 30 Des 11:28 | Luxembourg | 3 | Ice Cream Truck | 0,8 | - |
| 125 | 30 Des 11:30 | Luxembourg | 4 | Cheese Shop | 1,8 | - |
| 126 | 30 Des 11:32 | Luxembourg | 5 | Pizzeria | 1,5 | panel gagal: Soda 1x |
| 127 | 30 Des 11:33 | Luxembourg | 6 | Fish and Chips Shop | 1,5 | - |
| 128 | 30 Des 11:37 | Luxembourg | 7 | Big Drive Thru | 4,1 | - |
| 129 | 30 Des 11:37 | Hong Kong | 1 | Dango Stand | 0,3 | - |
| 130 | 30 Des 11:38 | Hong Kong | 2 | Big Ice Cream Stand | 0,5 | - |
| 131 | 30 Des 11:39 | Hong Kong | 3 | Ramen Truck | 0,7 | - |
| 132 | 30 Des 11:40 | Hong Kong | 4 | Fast Food | 1,5 | - |
| 133 | 30 Des 11:42 | Hong Kong | 5 | Sushi Bar | 1,6 | - |
| 134 | 30 Des 11:43 | Hong Kong | 6 | Mocktail Bar | 1,3 | - |
| 135 | 30 Des 11:49 | Hong Kong | 7 | Restaurant | 5,5 | - |
| 136 | 30 Des 11:49 | Treviso | 1 | Ice Cream Stand | 0,3 | - |
| 137 | 30 Des 11:49 | Treviso | 2 | Waffle Stand | 0,4 | - |
| 138 | 30 Des 11:50 | Treviso | 3 | Coffee Truck | 0,6 | - |
| 139 | 30 Des 11:51 | Treviso | 4 | Cafe Napolita | 1,2 | - |
| 140 | 30 Des 11:52 | Treviso | 5 | Pizzeria | 1,3 | - |
| 141 | 30 Des 11:54 | Treviso | 6 | Dessert Co | 1,4 | - |
| 142 | 30 Des 11:58 | Treviso | 7 | Italiano | 4,2 | - |
| 143 | 30 Des 11:58 | Marrakech | 1 | Street Nuts | 0,3 | posisi layar hilang 2x |
| 144 | 30 Des 11:59 | Marrakech | 2 | Floral Stand | 0,5 | - |
| 145 | 30 Des 11:59 | Marrakech | 3 | Ice Cream Truck | 0,7 | - |
