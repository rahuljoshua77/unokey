# 🔐 UnoKey

**Hardware token OTP berbasis Arduino UNO Q untuk mengotorisasi transaksi perbankan.**

UnoKey mengubah Arduino UNO Q menjadi *isolated authenticator*: kode OTP 6 digit dibuat di perangkat keras dan ditampilkan di LED Matrix, jadi kode tidak pernah lewat jaringan atau layar HP. Demo web banking-nya menggabungkan dua lapis pengamanan:

1. **MAC Address Whitelist**: hanya perangkat terpercaya yang boleh melakukan transfer.
2. **Hardware OTP**: setiap aksi sensitif harus dikonfirmasi dengan kode dari token Arduino.

> ⚠️ **Proyek demo/hackathon.** Dibuat untuk memperagakan konsep, bukan untuk dipakai di sistem produksi. Lihat [Batasan](#batasan-yang-perlu-diketahui).

---

## Cara Kerja

```text
┌──────────────────┐   OTP 6 digit (dibaca manual)   ┌──────────────────┐
│  Arduino UNO Q   │ ───────────────────────────────▶ │  Browser (user)  │
│  LED Matrix      │                                  │  index.html      │
│  counter + key   │                                  └────────┬─────────┘
└──────────────────┘                                           │ POST /api/action
        ▲  sama-sama punya SECRET_KEY + counter                ▼
        └──────────────────────────────────────────  ┌──────────────────┐
                                                     │  server.py       │
                                                     │  cek MAC + OTP   │
                                                     └──────────────────┘
```

- **OTP:** `FNV-1a-32("<SECRET_KEY>:<counter>") mod 1.000.000`, diisi nol di depan sampai 6 digit. Algoritma yang sama dipakai di sketch Arduino dan server.
- **Counter-based (seperti HOTP):** tiap OTP dipakai sekali. Server menerima kode dalam jendela *look-ahead* 3 counter ke depan, sehingga masih sinkron walau token sempat dibuat beberapa kali tanpa dipakai.
- **Anti-replay:** setelah OTP diterima, counter server maju melewatinya, jadi kode yang sama ditolak jika dipakai lagi.
- **Deteksi MAC:** server membaca MAC address klien dari `/proc/net/arp`. Perangkat pertama yang membuka web otomatis didaftarkan sebagai perangkat utama.
- **Aksi yang butuh OTP:** `TRANSFER`, `ADD` (tambah perangkat), dan `REVOKE` (cabut akses perangkat).

## Fitur

- 🏦 Dashboard bank demo: saldo, form transfer, riwayat transaksi
- 🛡️ Whitelist perangkat berdasarkan MAC address, bisa ditambah dan dicabut
- 🔢 Token OTP di LED Matrix Arduino UNO Q, dengan kontrol lewat Serial Monitor
- ♻️ Perlindungan replay dengan counter dan look-ahead window
- 🔄 Tombol reset demo dan counter, plus sinkronisasi status otomatis tiap 3 detik

## Struktur Proyek

```text
.
├── app.yaml            # konfigurasi Arduino App Lab
├── python/
│   ├── main.py         # entry point App Lab (template)
│   ├── server.py       # server HTTP: whitelist MAC + verifikasi OTP
│   └── index.html      # UI web banking (HTML/CSS/JS tanpa dependensi)
└── sketch/
    ├── sketch.ino      # firmware generator OTP + LED Matrix
    └── sketch.yaml     # profil board & library
```

## Kebutuhan

- Arduino UNO Q
- [Arduino App Lab](https://docs.arduino.cc/software/app-lab/)
- Library sketch (sudah ada di `sketch.yaml`): `ArduinoGraphics`, `SE_EEPROM`
- Browser pada jaringan yang sama dengan board
- Server memakai standard library Python saja, tidak ada paket tambahan

## Menjalankan

1. **Buka proyek** ini di Arduino App Lab, lalu upload `sketch/` ke UNO Q.
2. **Jalankan `python/server.py`** di sisi Linux board. Server aktif di `http://0.0.0.0:8000`.

   ```bash
   cd python && python3 server.py
   ```

3. **Buka** `http://<ip-board>:8000` dari laptop atau HP di jaringan yang sama. Perangkat pertama yang mengakses otomatis menjadi perangkat terpercaya.
4. **Isi tujuan dan nominal**, lalu klik *Lanjutkan Transfer*. Modal OTP akan muncul.
5. **Minta OTP dari token.** Buka Serial Monitor (9600 baud) dan kirim `G`. Kode 6 digit muncul di LED Matrix dan Serial Monitor.
6. **Masukkan kode** di modal untuk menyelesaikan transfer.

### Perintah Serial Monitor

| Perintah | Fungsi |
|----------|--------|
| `G`      | Generate OTP baru (counter naik) |
| `R`      | Tampilkan ulang OTP terakhir tanpa menaikkan counter |
| `RESET`  | Reset counter ke #1 |

> Perintah lain yang tidak dikenal juga akan men-generate OTP baru.

### Skenario Demo

| Skenario | Hasil yang diharapkan |
|----------|-----------------------|
| Transfer dari perangkat terdaftar + OTP benar | ✅ Berhasil |
| Transfer dengan OTP salah | ❌ Ditolak |
| Memakai ulang OTP yang sudah terpakai | ❌ Ditolak (anti-replay) |
| Transfer dari perangkat yang MAC-nya belum terdaftar | ⛔ Tombol terkunci / ditolak oleh server |
| Tambah atau cabut perangkat tanpa OTP | ❌ Ditolak |

Setelah demo, klik **Reset Demo & Counter #1** di web dan kirim `RESET` di Serial Monitor supaya counter server dan token kembali sinkron di #1.

## API

| Method | Endpoint | Keterangan |
|--------|----------|------------|
| `GET`  | `/` | Halaman web |
| `GET`  | `/api/me` | Info perangkat (IP, MAC, status trusted), saldo, counter, whitelist, riwayat |
| `POST` | `/api/action` | Body JSON `{action, otp, ...}`. Nilai `action`: `TRANSFER`, `ADD`, `REVOKE`, `RESET` |

## Batasan yang Perlu Diketahui

Ini peragaan konsep, jadi ada kompromi yang disengaja. Jangan dipakai apa adanya untuk data atau uang sungguhan:

- **Secret key ditulis langsung di kode** (`server.py` dan `sketch.ino`). Untuk pemakaian nyata, simpan di secure element atau environment config.
- **FNV-1a bukan fungsi hash kriptografis.** Produksi sebaiknya memakai HMAC-SHA1/SHA256 (standar HOTP/TOTP, RFC 4226 / 6238).
- **MAC address bisa dipalsukan** dan hanya terbaca jika klien berada di segmen jaringan yang sama (ARP). Ini bukan identitas perangkat yang kuat.
- **State disimpan di memori.** Saldo, whitelist, dan counter hilang saat server restart. Counter di Arduino juga kembali ke #1 saat board reset karena penyimpanan EEPROM masih dikomentari di sketch.
- **Server belum memakai HTTPS, autentikasi sesi, atau rate limiting** untuk percobaan OTP.
- Data rekening, nama, dan saldo di UI sepenuhnya **fiktif**.

## Ide Pengembangan

- Ganti hash dengan HMAC-SHA256 dan format TOTP berbasis waktu
- Aktifkan penyimpanan counter di EEPROM
- Pindahkan secret ke konfigurasi, bukan hardcode
- Tambah rate limiting dan lockout untuk OTP salah
- Pairing perangkat memakai sertifikat atau token, bukan MAC address

---

Dibuat untuk hackathon 2026 dengan Arduino UNO Q.
