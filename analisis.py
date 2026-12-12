"""Perhitungan yang dapat diperiksa terpisah dari antarmuka Streamlit."""
from pathlib import Path
import pandas as pd

DATA = Path(__file__).resolve().parent / "data"
LAYANAN = ["Produksi", "Stok", "Ongkos proses", "Bordir"]
ANGKA = ["jumlah_pcs", "harga_satuan_rp", "subtotal_rp"]


def baca_transaksi(sumber, katalog):
    tabel = pd.read_csv(sumber, dtype=str, keep_default_na=False, encoding="utf-8-sig")
    wajib = pd.read_csv(DATA / "transaksi.csv", nrows=0).columns
    kurang = wajib.difference(tabel.columns)
    if len(kurang):
        raise ValueError("Kolom belum tersedia: " + ", ".join(kurang))
    if tabel.empty:
        raise ValueError("CSV belum berisi transaksi.")
    tabel = tabel[wajib].apply(lambda kolom: kolom.str.strip())

    def periksa(salah, pesan):
        if salah.any():
            baris = ", ".join(str(i + 2) for i in tabel.index[salah][:5])
            raise ValueError(f"{pesan} Periksa baris {baris}.")

    periksa(tabel[["id_pesanan", "id_item", "nama_item"]].eq("").any(axis=1),
            "Identitas item atau pesanan kosong.")
    periksa(tabel.id_item.duplicated(), "ID item berulang.")
    periksa(~tabel.periode.str.fullmatch(r"[0-9]{4}-(0[1-9]|1[0-2])"), "Gunakan periode YYYY-MM.")
    periksa(~tabel.jenis_item.isin(LAYANAN), "Jenis layanan tidak dikenal.")
    boleh_kosong = tabel.jenis_item.eq("Bordir") & tabel.id_produk.eq("")
    periksa(~tabel.id_produk.isin(katalog.id_produk) & ~boleh_kosong,
            "ID produk belum cocok dengan katalog.")
    for kolom in ANGKA:
        periksa(~tabel[kolom].str.fullmatch(r"[0-9]+"), f"{kolom} harus berupa angka tanpa pemisah.")
        tabel[kolom] = tabel[kolom].astype("int64")
        periksa(tabel[kolom].le(0), f"{kolom} harus lebih dari nol.")
    periksa(tabel.jumlah_pcs * tabel.harga_satuan_rp != tabel.subtotal_rp, "Subtotal tidak sesuai.")
    tabel["penyedia_bahan"] = tabel.penyedia_bahan.replace("", "Tidak tercatat")
    return tabel.merge(katalog, on="id_produk", how="left", validate="many_to_one")


def pakaian(tabel):
    return tabel[tabel.jenis_item.isin(["Produksi", "Stok"])]


def rekap_bahan(katalog, tabel):
    ragam = katalog.groupby("bahan").id_produk.nunique().rename("Produk")
    volume = pakaian(tabel).groupby("bahan").agg(
        Pesanan=("id_pesanan", "nunique"), Potong=("jumlah_pcs", "sum")
    )
    hasil = ragam.to_frame().join(volume).fillna(0).astype(int)
    return hasil.sort_values("Potong", ascending=False).reset_index()


def harga_nota(tabel):
    kunci = ["id_pesanan", "id_produk", "jenis_item", "penyedia_bahan"]
    hasil = tabel.groupby(kunci, as_index=False).agg(
        Potong=("jumlah_pcs", "sum"), Nilai=("subtotal_rp", "sum")
    )
    hasil["Harga"] = hasil.Nilai / hasil.Potong
    return hasil.sort_values("Potong")


def simulasi(harga, hpp, jumlah, target):
    sisa = 100 - target
    return {
        "nilai": harga * jumlah,
        "biaya": hpp * jumlah,
        "laba": (harga - hpp) * jumlah,
        "margin": (harga - hpp) / harga * 100,
        "batas": harga * sisa // 100,
        "minimum": (hpp * 100 + sisa - 1) // sisa,
    }
