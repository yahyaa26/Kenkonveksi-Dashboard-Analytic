from io import BytesIO
import altair as alt
import pandas as pd
import streamlit as st
from analisis import DATA, LAYANAN, baca_transaksi, harga_nota, pakaian, rekap_bahan, simulasi

st.set_page_config(page_title="KenKonveksi | Analisis usaha", layout="wide")
HIJAU = "#107563"
BIRU = "#395B85"
st.markdown("""
<style>
.block-container {max-width:1280px; padding-top:3.6rem}
[data-testid="stMetric"] {border:1px solid #819a963d; padding:14px 16px;
border-radius:14px; background:#32867409; border-top:3px solid #178574}
[data-testid="stMetricValue"] {font-size:clamp(1.05rem,1.7vw,1.65rem)}
[data-testid="stSidebar"] {background-color:#1578650a}
</style>""", unsafe_allow_html=True)


def rp(nilai):
    return f"Rp{nilai:,.0f}".replace(",", ".")


def kartu(pasangan):
    for kolom, (label, nilai) in zip(st.columns(len(pasangan)), pasangan):
        kolom.metric(label, nilai)


def gambar(grafik, tinggi=280):
    st.altair_chart(grafik.properties(height=tinggi).configure_view(stroke=None)
                     .configure_axis(gridColor="#879B9A33", labelFontSize=12), width="stretch")


def batang(data, nama, ukuran, warna, tinggi=250):
    dasar = alt.Chart(data).encode(
        y=alt.Y(nama + ":N", sort="-x", title=None, axis=alt.Axis(labelLimit=230)),
        x=alt.X(ukuran + ":Q", title=ukuran, scale=alt.Scale(domain=[0, max(data[ukuran])*1.23 or 1])),
        tooltip=list(data.columns)
    )
    gambar(dasar.mark_bar(color=warna, cornerRadiusEnd=5, size=18) +
           dasar.mark_text(align="left", dx=5).encode(text=ukuran + ":Q"), tinggi)


def pilih_produk(ids, kunci, awal):
    pilihan = sorted(ids)
    return st.selectbox("Produk", pilihan, format_func=nama_produk.get,
                        index=pilihan.index(awal) if awal in pilihan else 0, key=kunci)


def ringkasan(tabel):
    produk = pakaian(tabel)
    nilai = tabel.subtotal_rp.sum()
    jumlah = tabel.id_pesanan.nunique()
    kartu([("Nilai transaksi", rp(nilai)), ("Pesanan unik", jumlah),
           ("Potong pakaian", int(produk.jumlah_pcs.sum())), ("Rata-rata per pesanan", rp(nilai/jumlah))])
    st.caption("Nilai dan rata-rata mencakup semua item terpilih. Volume pakaian mencakup produksi dan stok.")
    kiri, kanan = st.columns([1.15, 1])
    with kiri:
        st.subheader("Nilai per bulan")
        bulan = tabel.groupby("periode", as_index=False).subtotal_rp.sum()
        bulan["Juta rupiah"] = bulan.subtotal_rp / 1_000_000
        bulan["Nilai"] = bulan.subtotal_rp.map(rp)
        grafik = alt.Chart(bulan).mark_bar(color=HIJAU, cornerRadiusTopLeft=5,
                                          cornerRadiusTopRight=5, size=32).encode(
            x=alt.X("periode:N", title=None, axis=alt.Axis(labelAngle=-35)),
            y="Juta rupiah:Q", tooltip=["periode", "Nilai"])
        gambar(grafik)
        st.caption("Hanya bulan yang tercatat pada pilihan saat ini yang ditampilkan.")
    with kanan:
        st.subheader("Lima produk dengan volume tertinggi")
        if produk.empty:
            st.info("Pilihan ini hanya memuat jasa.")
        else:
            top = produk.groupby("id_produk").jumlah_pcs.sum().nlargest(5).reset_index()
            top["Produk"] = top.id_produk.map(nama_produk)
            batang(top.rename(columns={"jumlah_pcs": "Potong"}), "Produk", "Potong", BIRU, 280)
    st.subheader("Kontribusi layanan")
    jasa = tabel.groupby("jenis_item").subtotal_rp.sum().sort_values(ascending=False)
    st.dataframe(pd.DataFrame({"Layanan": jasa.index, "Nilai": jasa.map(rp).values,
                               "Kontribusi": (jasa / nilai).map(lambda v: f"{v:.1%}").values}),
                 hide_index=True, width="stretch")
    with st.expander("Lihat dan unduh rincian sesuai filter"):
        st.dataframe(tabel, hide_index=True)
        st.download_button("Unduh rincian", tabel.to_csv(index=False).encode("utf-8-sig"),
                           "rincian_ken.csv", "text/csv")


def bahan(tabel):
    kategori = st.selectbox("Kategori produk", ["Semua"] + sorted(katalog.kategori.unique()))
    pilihan = katalog if kategori == "Semua" else katalog[katalog.kategori == kategori]
    produk = pakaian(tabel[tabel.id_produk.isin(pilihan.id_produk)])
    rekap = rekap_bahan(pilihan, produk)
    st.caption("Bahan mengikuti katalog. Satu pesanan dapat memuat lebih dari satu bahan.")
    kiri, kanan = st.columns(2)
    with kiri:
        st.subheader("Volume pakaian per bahan")
        batang(rekap, "bahan", "Potong", HIJAU, max(170, len(rekap)*29))
    with kanan:
        st.subheader("Frekuensi dan ragam katalog")
        st.dataframe(rekap.rename(columns={"bahan": "Bahan"}), hide_index=True,
                     width="stretch", height="content")
        st.caption("Pesanan dihitung dari ID pesanan unik. Produk dihitung dari seluruh katalog dalam kategori terpilih.")
    cek = produk[produk.id_produk.isin(["PR006", "PR007", "PR022"])]
    if not cek.empty:
        st.warning("Aturan harga mencatat perbedaan bahan pada produk berikut. Konfirmasi bahan sebelum merencanakan pembelian kain.")
        st.dataframe(cek[["id_pesanan", "id_produk", "nama_item", "bahan", "jumlah_pcs"]], hide_index=True)
    st.subheader("Ragam produk dalam katalog")
    matriks = pd.crosstab(pilihan.bahan, pilihan.kategori).reset_index().melt(
        id_vars="bahan", var_name="Kategori", value_name="Produk")
    petak = alt.Chart(matriks).encode(x=alt.X("Kategori:N", title=None, axis=alt.Axis(orient="top", labelAngle=0)),
                                     y=alt.Y("bahan:N", title=None), tooltip=["bahan", "Kategori", "Produk"])
    gambar(petak.mark_rect().encode(color=alt.Color("Produk:Q", scale=alt.Scale(scheme="tealblues"), legend=None)) +
           petak.mark_text().encode(text="Produk:Q", color=alt.condition(
               alt.datum.Produk > matriks.Produk.max()/2, alt.value("white"), alt.value("#172D34"))),
           max(140, len(rekap)*25))
    with st.expander("Produk tanpa pesanan produksi atau stok pada pilihan ini"):
        st.dataframe(pilihan[~pilihan.id_produk.isin(produk.id_produk)], hide_index=True)


def acuan(baris):
    bawah, atas = int(baris.tarif_min_rp), int(baris.tarif_maks_rp)
    tarif = rp(bawah) if bawah == atas else f"{rp(bawah)} – {rp(atas)}"
    st.markdown(f"**Acuan per potong · {tarif}**")
    st.caption(f"{baris.id_aturan} · {baris.status_aturan.replace('_', ' ')} · {baris.keterangan}")


def harga(tabel):
    kode = pilih_produk(katalog.id_produk, "produk_harga", "PR009")
    opsi = aturan[aturan.id_produk == kode]
    for baris in opsi.itertuples():
        st.write(f"{baris.jenis_layanan.capitalize().replace('_', ' ')} · Penyedia kain: {baris.penyedia_bahan.replace('_', ' ')}")
        acuan(baris)
    st.subheader("Harga pada nota")
    data = tabel[(tabel.id_produk == kode) & (tabel.jenis_item != "Bordir")]
    if data.empty:
        st.info("Belum ada nota produk ini pada periode dan layanan terpilih.")
        return
    nota = harga_nota(data)
    nota["Kelompok"] = nota.jenis_item + " · " + nota.penyedia_bahan
    titik = alt.Chart(nota).mark_circle(size=150).encode(
        x=alt.X("Potong:Q", title="Jumlah potong per pesanan", scale=alt.Scale(zero=False, padding=35)),
        y=alt.Y("Harga:Q", title="Harga per potong (Rp)", scale=alt.Scale(zero=False, padding=25)),
        color=alt.Color("Kelompok:N", legend=alt.Legend(orient="bottom", title="Layanan dan penyedia kain")),
        tooltip=["id_pesanan", "Kelompok", "Potong", "Harga"])
    gambar(titik, 230)
    st.dataframe(nota[["id_pesanan", "Kelompok", "Potong", "Harga"]].assign(Harga=nota.Harga.map(rp)), hide_index=True)
    st.caption("Harga rata-rata tertimbang per pesanan = total subtotal produk ÷ total potong dalam kelompok yang sama.")


def simulator():
    tersedia = aturan[(aturan.jenis_layanan == "produksi") & (aturan.penyedia_bahan == "konveksi")]
    kode = pilih_produk(tersedia.id_produk, "produk_margin", "PR017")
    opsi = tersedia[tersedia.id_produk == kode].iloc[0]
    acuan(opsi)
    st.caption("Simulasi produksi satu warna dengan kain dari konveksi, sebelum tambahan bordir. Masukkan HPP per potong sesuai perhitungan pemilik.")
    a, b, c, d = st.columns(4)
    jual = a.number_input("Harga jual per potong (Rp)", min_value=1, value=int(opsi.tarif_min_rp),
                          step=1000, key="jual"+kode)
    biaya = b.number_input("HPP per potong (Rp)", min_value=0, value=None, step=1000,
                           placeholder="Isi biaya", key="hpp"+kode)
    pcs = c.number_input("Jumlah potong", min_value=int(opsi.min_pcs), max_value=int(opsi.max_pcs), value=30)
    target = d.slider("Target margin (%)", 0, 95, 25)
    if not opsi.tarif_min_rp <= jual <= opsi.tarif_maks_rp:
        st.info("Harga yang diuji berada di luar acuan produk.")
    batas = jual * (100-target) // 100
    st.write(f"Untuk target **{target}%**, batas HPP pada harga ini **{rp(batas)} per potong**.")
    if biaya is None:
        st.info("Isi HPP untuk melihat laba kotor dan harga jual minimum.")
        return
    hasil = simulasi(jual, biaya, pcs, target)
    kartu([("Nilai penawaran", rp(hasil["nilai"])), ("Total HPP", rp(hasil["biaya"])),
           ("Laba kotor", rp(hasil["laba"])), ("Margin kotor", f"{hasil['margin']:.2f}%")])
    if biaya <= hasil["batas"]:
        st.success(f"Target tercapai. Harga jual minimum untuk target ini {rp(hasil['minimum'])} per potong.")
    else:
        st.warning(f"Target belum tercapai. Pada HPP ini, tawarkan minimal {rp(hasil['minimum'])} per potong.")
    st.subheader("Jika harga penawaran berubah")
    skenario = []
    for nilai in sorted({int(opsi.tarif_min_rp), jual, int(opsi.tarif_maks_rp)}):
        hasil = simulasi(nilai, biaya, pcs, target)
        skenario.append({"Harga per potong": rp(nilai), "Batas HPP": rp(hasil["batas"]),
                         "Laba kotor pesanan": rp(hasil["laba"]), "Margin": f"{hasil['margin']:.2f}%"})
    st.dataframe(skenario, hide_index=True, width="stretch")


katalog = pd.read_csv(DATA / "katalog.csv", usecols=["id_produk", "kategori", "model", "bahan"])
aturan = pd.read_csv(DATA / "aturan_harga_tunggal.csv")
nama_produk = {r.id_produk: f"{r.kategori} {r.model} · {r.bahan}" for r in katalog.itertuples()}
st.sidebar.title("KenKonveksi")
halaman = st.sidebar.radio("Analisis usaha", ["Ringkasan", "Produk dan bahan", "Riwayat harga", "Simulasi margin"])
st.title(halaman)

with st.sidebar:
    with st.expander("Perbarui transaksi"):
        st.caption("Unggah satu CSV lengkap untuk menggantikan tampilan selama sesi ini. Hapus unggahan untuk kembali ke data awal.")
        st.download_button("Unduh contoh CSV", (DATA / "transaksi.csv").read_bytes(), "transaksi.csv", "text/csv")
        unggah = st.file_uploader("Pilih CSV transaksi", type="csv")
        sintetis = st.checkbox("Unggahan berisi data simulasi", value=True) if unggah else False
if halaman == "Simulasi margin":
    simulator()
    st.stop()

with st.sidebar:
    try:
        transaksi = baca_transaksi(BytesIO(unggah.getvalue()) if unggah else DATA / "transaksi.csv", katalog)
    except (ValueError, OverflowError, pd.errors.ParserError) as pesan:
        st.error(f"CSV gagal dibaca. {pesan}")
        st.stop()
    st.subheader("Filter transaksi")
    periode = st.multiselect("Bulan", sorted(transaksi.periode.unique()), placeholder="Semua bulan", key="bulan")
    layanan = st.multiselect("Jenis layanan", LAYANAN, placeholder="Semua layanan", key="layanan")
    def reset():
        st.session_state.bulan = []
        st.session_state.layanan = []
    st.button("Reset filter", on_click=reset)

if periode:
    transaksi = transaksi[transaksi.periode.isin(periode)]
if layanan:
    transaksi = transaksi[transaksi.jenis_item.isin(layanan)]
sumber = "Simulasi" if sintetis else "Transaksi historis"
st.caption(f"{sumber} · {unggah.name if unggah else 'transaksi.csv'} · {len(transaksi)} item sesuai filter")
if transaksi.empty:
    st.info("Tidak ada transaksi yang cocok. Ubah bulan atau jenis layanan.")
elif halaman == "Ringkasan":
    ringkasan(transaksi)
elif halaman == "Produk dan bahan":
    bahan(transaksi)
else:
    harga(transaksi)
