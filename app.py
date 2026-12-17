
import streamlit as st
import pandas as pd
import plotly.express as px
from io import BytesIO

# =====================================================
# 1. KONFIGURASI HALAMAN
# =====================================================

st.set_page_config(
    page_title="Dashboard BI - PT Teja Berlian Mitsubishi",
    layout="wide",
    initial_sidebar_state="expanded"
)

# =====================================================
# 2. DESAIN DASHBOARD
# =====================================================

st.markdown("""
<style>
.stApp {
    background-color: #eef3f9;
}

[data-testid="stSidebar"] {
    background-color: #142b4a;
}

[data-testid="stSidebar"] * {
    color: white !important;
}

.main-title {
    color: #17365d;
    font-size: 29px;
    font-weight: 800;
    margin-bottom: 5px;
}

.sub-title {
    color: #52677f;
    font-size: 15px;
    margin-bottom: 25px;
}

.section-title {
    color: #17365d;
    font-size: 21px;
    font-weight: 750;
    margin-top: 22px;
    margin-bottom: 12px;
}

div[data-testid="stMetric"] {
    background-color: white;
    border: 1px solid #d9e3ef;
    padding: 18px;
    border-radius: 12px;
    box-shadow: 0 2px 8px rgba(20,43,74,0.06);
}

div[data-testid="stDataFrame"] {
    background-color: white;
}

</style>
""", unsafe_allow_html=True)


# =====================================================
# 3. MEMBACA DATA AGREGAT
# =====================================================

NAMA_FILE = "data_dashboard_agregat_interaktif.csv"

@st.cache_data
def load_data(file_name, modified_time):
    data = pd.read_csv(file_name, encoding="utf-8-sig")

    kolom_wajib = [
        "FILTER_BULAN",
        "FILTER_MODEL",
        "FILTER_KATEGORI",
        "JENIS_ANALISIS",
        "DIMENSI_1",
        "DIMENSI_2",
        "JUMLAH_CATATAN"
    ]

    for kolom in kolom_wajib:
        if kolom not in data.columns:
            raise ValueError(f"Kolom {kolom} tidak ditemukan.")

    data["JUMLAH_CATATAN"] = pd.to_numeric(
        data["JUMLAH_CATATAN"],
        errors="coerce"
    ).fillna(0)

    return data


try:
    import os
    data = load_data(NAMA_FILE, os.path.getmtime(NAMA_FILE))

except FileNotFoundError:
    st.error(
        "File data_dashboard_agregat_interaktif.csv "
        "tidak ditemukan. Pastikan file CSV berada "
        "dalam satu repositori dengan app.py."
    )
    st.stop()

except Exception as e:
    st.error(f"Terjadi kesalahan saat membaca data: {e}")
    st.stop()


# =====================================================
# 4. FUNGSI PENGAMBILAN DATA SESUAI FILTER
# =====================================================

FILTER_COLUMNS = [
    "FILTER_BULAN",
    "FILTER_MODEL",
    "FILTER_KATEGORI"
]


def get_aggregate(jenis, bulan, model, kategori):

    temp = data[data["JENIS_ANALISIS"] == jenis].copy()

    pilihan_filter = {
        "FILTER_BULAN": bulan,
        "FILTER_MODEL": model,
        "FILTER_KATEGORI": kategori
    }

    for kolom, pilihan in pilihan_filter.items():

        if pilihan:
            temp = temp[temp[kolom].isin(pilihan)]
        else:
            temp = temp[temp[kolom] == "SEMUA"]

    if temp.empty:
        return pd.DataFrame(
            columns=["DIMENSI_1", "DIMENSI_2", "JUMLAH_CATATAN"]
        )

    hasil = (
        temp.groupby(
            ["DIMENSI_1", "DIMENSI_2"],
            dropna=False
        )["JUMLAH_CATATAN"]
        .sum()
        .reset_index()
    )

    return hasil


# =====================================================
# 5. PILIHAN FILTER
# =====================================================

data_bulan = get_aggregate("BULAN", [], [], [])

data_model = get_aggregate("MODEL", [], [], [])

data_kategori = get_aggregate("KATEGORI", [], [], [])

opsi_bulan = sorted(
    data_bulan["DIMENSI_1"].dropna().astype(str).unique()
)

opsi_model = sorted(
    data_model["DIMENSI_1"].dropna().astype(str).unique()
)

opsi_kategori = sorted(
    data_kategori["DIMENSI_1"].dropna().astype(str).unique()
)


# =====================================================
# 6. SIDEBAR FILTER
# =====================================================

st.sidebar.title(" DASHBOARD BI")

st.sidebar.markdown("---")

st.sidebar.markdown("### Filter Dashboard")

filter_bulan = st.sidebar.multiselect(
    "Bulan Servis",
    options=opsi_bulan,
    default=[]
)

filter_model = st.sidebar.multiselect(
    "Model Kendaraan",
    options=opsi_model,
    default=[]
)

filter_kategori = st.sidebar.multiselect(
    "Kategori Servis",
    options=opsi_kategori,
    default=[]
)

st.sidebar.markdown("---")

st.sidebar.caption(
    "Business Intelligence Dashboard\n"
    "PT Teja Berlian Mitsubishi"
)


# =====================================================
# 7. MENGAMBIL DATA SESUAI FILTER AKTIF
# =====================================================

def ambil(jenis):
    return get_aggregate(
        jenis,
        filter_bulan,
        filter_model,
        filter_kategori
    )


# =====================================================
# 8. JUDUL DASHBOARD
# =====================================================

st.markdown(
    '<div class="main-title">'
    'DASHBOARD BUSINESS INTELLIGENCE'
    '</div>',
    unsafe_allow_html=True
)

st.markdown(
    '<div class="sub-title">'
    'Analisis Tren dan Distribusi Layanan Servis Kendaraan '
    'PT Teja Berlian Mitsubishi'
    '</div>',
    unsafe_allow_html=True
)


# =====================================================
# 9. FUNGSI PERSENTASE DAN TABEL
# =====================================================

def buat_tabel(df, nama_kolom):

    if df.empty:
        return pd.DataFrame()

    hasil = df.copy()

    hasil = hasil.rename(columns={
        "DIMENSI_1": nama_kolom,
        "JUMLAH_CATATAN": "Jumlah Catatan"
    })

    total = hasil["Jumlah Catatan"].sum()

    if total > 0:
        hasil["Persentase (%)"] = (
            hasil["Jumlah Catatan"] / total * 100
        ).round(2)
    else:
        hasil["Persentase (%)"] = 0

    hasil = hasil.sort_values(
        "Jumlah Catatan",
        ascending=False
    )

    return hasil


def tampilkan_tabel(df, nama_kolom):

    tabel = buat_tabel(df, nama_kolom)

    if not tabel.empty:
        st.dataframe(
            tabel,
            use_container_width=True,
            hide_index=True
        )


def unduh_data(df, nama):

    if df.empty:
        return

    csv = df.to_csv(index=False).encode("utf-8-sig")

    buffer = BytesIO()

    with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
        df.to_excel(
            writer,
            index=False,
            sheet_name="Hasil Analisis"
        )

    kolom1, kolom2 = st.columns(2)

    with kolom1:
        st.download_button(
            "⬇️ Unduh CSV",
            data=csv,
            file_name=f"{nama}.csv",
            mime="text/csv",
            key=f"csv_{nama}"
        )

    with kolom2:
        st.download_button(
            "⬇️ Unduh Excel",
            data=buffer.getvalue(),
            file_name=f"{nama}.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            key=f"xlsx_{nama}"
        )


# =====================================================
# 10. KPI DASHBOARD
# =====================================================

st.markdown(
    '<div class="section-title">Ringkasan Data Servis</div>',
    unsafe_allow_html=True
)

df_bulan = ambil("BULAN")
df_model = ambil("MODEL")
df_kategori = ambil("KATEGORI")

total_servis = int(df_bulan["JUMLAH_CATATAN"].sum())

jumlah_model = df_model["DIMENSI_1"].nunique()

jumlah_kategori = df_kategori["DIMENSI_1"].nunique()

k1, k2, k3 = st.columns(3)

k1.metric("Total Catatan Servis", f"{total_servis:,}")

k2.metric("Jumlah Model Kendaraan", f"{jumlah_model:,}")

k3.metric("Jumlah Kategori Servis", f"{jumlah_kategori:,}")


# =====================================================
# 11. ANALISIS TREN BULANAN
# =====================================================

st.markdown(
    '<div class="section-title">1. Analisis Tren Layanan Servis Bulanan</div>',
    unsafe_allow_html=True
)

if not df_bulan.empty:

    tren = df_bulan.copy()

    tren["DIMENSI_1"] = pd.to_datetime(
        tren["DIMENSI_1"],
        format="%Y-%m",
        errors="coerce"
    )

    tren = tren.dropna(subset=["DIMENSI_1"])

    tren = tren.sort_values("DIMENSI_1")

    tren["Bulan"] = tren["DIMENSI_1"].dt.strftime("%b %Y")

    fig = px.line(
        tren,
        x="Bulan",
        y="JUMLAH_CATATAN",
        markers=True,
        text="JUMLAH_CATATAN",
        labels={
            "Bulan": "Bulan Servis",
            "JUMLAH_CATATAN": "Jumlah Catatan"
        }
    )

    fig.update_traces(
        line=dict(color="#2563a6", width=3),
        marker=dict(size=8),
        textposition="top center"
    )

    fig.update_layout(
        plot_bgcolor="white",
        paper_bgcolor="white",
        xaxis_tickangle=-45
    )

    st.plotly_chart(fig, use_container_width=True)


# =====================================================
# 12. DISTRIBUSI MODEL DAN KATEGORI
# =====================================================

st.markdown(
    '<div class="section-title">2. Distribusi Model Kendaraan dan Kategori Servis</div>',
    unsafe_allow_html=True
)

col1, col2 = st.columns(2)

with col1:

    st.markdown("#### Model Kendaraan")

    if not df_model.empty:

        # Menggabungkan data berdasarkan nama model
        model_data = df_model.copy()

        model_data["DIMENSI_1"] = (
            model_data["DIMENSI_1"].astype(str).str.strip()
        )

        model_data = (
            model_data.groupby("DIMENSI_1", as_index=False)["JUMLAH_CATATAN"]
            .sum()
        )

        # Memisahkan data model kosong
        model_kosong = model_data[
            model_data["DIMENSI_1"] == "TIDAK ADA CATATAN UNIT"
        ].copy()

        model_valid = model_data[
            model_data["DIMENSI_1"] != "TIDAK ADA CATATAN UNIT"
        ].copy()

        # Mengambil 10 model dengan jumlah catatan terbanyak
        model_top10 = model_valid.nlargest(
            10, "JUMLAH_CATATAN"
        ).copy()

        # Mengambil model selain 10 teratas
        model_lain = model_valid[
            ~model_valid["DIMENSI_1"].isin(model_top10["DIMENSI_1"])
        ]

        # Menggabungkan seluruh model lainnya
        if not model_lain.empty:
            jumlah_model_lain = model_lain["JUMLAH_CATATAN"].sum()

            baris_lain = pd.DataFrame({
                "DIMENSI_1": ["MODEL KENDARAAN LAIN"],
                "JUMLAH_CATATAN": [jumlah_model_lain]
            })

            model_plot = pd.concat(
                [model_top10, baris_lain],
                ignore_index=True
            )
        else:
            model_plot = model_top10.copy()

        # Menambahkan data kosong secara terpisah
        if not model_kosong.empty:
            model_plot = pd.concat(
                [model_plot, model_kosong],
                ignore_index=True
            )

        # Mengurutkan dari jumlah terkecil ke terbesar
        # agar jumlah terbesar tampil di bagian atas
        model_plot = model_plot.sort_values(
            "JUMLAH_CATATAN",
            ascending=True
        )

        fig_model = px.bar(
            model_plot,
            x="JUMLAH_CATATAN",
            y="DIMENSI_1",
            orientation="h",
            text="JUMLAH_CATATAN",
            color_discrete_sequence=["#287DB5"],
            labels={
                "DIMENSI_1": "Model Kendaraan",
                "JUMLAH_CATATAN": "Jumlah Catatan"
            }
        )

        fig_model.update_traces(
            textposition="outside",
            cliponaxis=False
        )

        fig_model.update_layout(
            plot_bgcolor="white",
            paper_bgcolor="white",
            showlegend=False,
            yaxis_title="Model Kendaraan",
            xaxis_title="Jumlah Catatan",
            height=500,
            margin=dict(l=10, r=35, t=30, b=40)
        )

        st.plotly_chart(
            fig_model,
            use_container_width=True
        )

    else:
        st.info("Tidak ada catatan unit.")


with col2:

    st.markdown("#### Kategori Servis")

    if not df_kategori.empty:

        kategori_plot = df_kategori.sort_values(
            "JUMLAH_CATATAN",
            ascending=False
        )

        fig_kategori = px.bar(
            kategori_plot,
            x="JUMLAH_CATATAN",
            y="DIMENSI_1",
            orientation="h",
            text="JUMLAH_CATATAN",
            color="JUMLAH_CATATAN",
            color_continuous_scale="Teal",
            labels={
                "DIMENSI_1": "Kategori Servis",
                "JUMLAH_CATATAN": "Jumlah Catatan"
            }
        )

        fig_kategori.update_layout(
            yaxis={"categoryorder": "total ascending"},
            plot_bgcolor="white",
            paper_bgcolor="white",
            coloraxis_showscale=False
        )

        st.plotly_chart(
            fig_kategori,
            use_container_width=True
        )

    else:
        st.info("Tidak ada catatan kategori servis.")


# =====================================================
# 13. KOMBINASI MODEL DAN KATEGORI
# =====================================================

st.markdown(
    '<div class="section-title">3. Kombinasi Model Kendaraan dan Kategori Servis</div>',
    unsafe_allow_html=True
)

df_kombinasi = ambil("MODEL_KATEGORI")

if not df_kombinasi.empty:

    df_kombinasi["Kombinasi"] = (
        df_kombinasi["DIMENSI_1"].astype(str)
        + " | "
        + df_kombinasi["DIMENSI_2"].astype(str)
    )

    kombinasi_plot = df_kombinasi.sort_values(
        "JUMLAH_CATATAN",
        ascending=False
    ).head(15)

    fig_kombinasi = px.bar(
        kombinasi_plot,
        x="JUMLAH_CATATAN",
        y="Kombinasi",
        orientation="h",
        text="JUMLAH_CATATAN",
        color="JUMLAH_CATATAN",
        color_continuous_scale="Purples",
        labels={
            "JUMLAH_CATATAN": "Jumlah Catatan",
            "Kombinasi": "Model dan Kategori Servis"
        }
    )

    fig_kombinasi.update_layout(
        yaxis={"categoryorder": "total ascending"},
        plot_bgcolor="white",
        paper_bgcolor="white",
        coloraxis_showscale=False
    )

    st.plotly_chart(
        fig_kombinasi,
        use_container_width=True
    )

else:
    st.info("Tidak ada catatan kombinasi model dan kategori.")


# =====================================================
# 14. TREN MODEL KENDARAAN
# =====================================================

st.markdown(
    '<div class="section-title">4. Tren Model Kendaraan dari Waktu ke Waktu</div>',
    unsafe_allow_html=True
)

df_tren_model = ambil("BULAN_MODEL")

if not df_tren_model.empty:

    total_model = (
        df_tren_model.groupby("DIMENSI_2")["JUMLAH_CATATAN"]
        .sum()
        .sort_values(ascending=False)
    )

    top_model = total_model.head(8).index.tolist()

    plot_model = df_tren_model[
        df_tren_model["DIMENSI_2"].isin(top_model)
    ].copy()

    plot_model["Bulan"] = pd.to_datetime(
        plot_model["DIMENSI_1"],
        format="%Y-%m",
        errors="coerce"
    )

    plot_model = plot_model.dropna(subset=["Bulan"])

    plot_model["Bulan"] = plot_model["Bulan"].dt.strftime("%b %Y")

    fig = px.line(
        plot_model,
        x="Bulan",
        y="JUMLAH_CATATAN",
        color="DIMENSI_2",
        markers=True,
        labels={
            "Bulan": "Bulan Servis",
            "JUMLAH_CATATAN": "Jumlah Catatan",
            "DIMENSI_2": "Model Kendaraan"
        }
    )

    fig.update_layout(
        plot_bgcolor="white",
        paper_bgcolor="white",
        xaxis_tickangle=-45
    )

    st.plotly_chart(fig, use_container_width=True)

else:
    st.info("Tidak ada catatan tren model kendaraan.")


# =====================================================
# 15. TREN KATEGORI SERVIS
# =====================================================

st.markdown(
    '<div class="section-title">5. Tren Kategori Servis dari Waktu ke Waktu</div>',
    unsafe_allow_html=True
)

df_tren_kategori = ambil("BULAN_KATEGORI")

if not df_tren_kategori.empty:

    total_kategori = (
        df_tren_kategori.groupby("DIMENSI_2")["JUMLAH_CATATAN"]
        .sum()
        .sort_values(ascending=False)
    )

    top_kategori = total_kategori.head(8).index.tolist()

    plot_kategori = df_tren_kategori[
        df_tren_kategori["DIMENSI_2"].isin(top_kategori)
    ].copy()

    plot_kategori["Bulan"] = pd.to_datetime(
        plot_kategori["DIMENSI_1"],
        format="%Y-%m",
        errors="coerce"
    )

    plot_kategori = plot_kategori.dropna(subset=["Bulan"])

    plot_kategori["Bulan"] = (
        plot_kategori["Bulan"].dt.strftime("%b %Y")
    )

    fig = px.line(
        plot_kategori,
        x="Bulan",
        y="JUMLAH_CATATAN",
        color="DIMENSI_2",
        markers=True,
        labels={
            "Bulan": "Bulan Servis",
            "JUMLAH_CATATAN": "Jumlah Catatan",
            "DIMENSI_2": "Kategori Servis"
        }
    )

    fig.update_layout(
        plot_bgcolor="white",
        paper_bgcolor="white",
        xaxis_tickangle=-45
    )

    st.plotly_chart(fig, use_container_width=True)

else:
    st.info("Tidak ada catatan tren kategori servis.")

# =====================================================
# 16. DISTRIBUSI PENAWARAN DAN STATUS
# =====================================================

st.markdown(
    '<div class="section-title">6. Distribusi Penawaran dan Status Tindak Lanjut</div>',
    unsafe_allow_html=True
)

col1, col2 = st.columns(2)

with col1:

    st.markdown("#### Distribusi Penawaran")

    df_penawaran = ambil("PENAWARAN")

    if not df_penawaran.empty:

        fig = px.pie(
            df_penawaran,
            names="DIMENSI_1",
            values="JUMLAH_CATATAN",
            hole=0.4,
            color_discrete_sequence=px.colors.qualitative.Set2
        )

        fig.update_traces(
            textposition="inside",
            textinfo="percent",
            domain=dict(
                x=[0.20, 0.80],
                y=[0.10, 0.90]
            )
        )

        fig.update_layout(
            paper_bgcolor="white",
            height=350,
            margin=dict(l=10, r=10, t=10, b=20),
            showlegend=True,
            legend=dict(
                orientation="h",
                yanchor="bottom",
                y=-0.15,
                xanchor="center",
                x=0.5
            )
        )

        st.plotly_chart(
            fig,
            use_container_width=True,
            config={"displayModeBar": False}
        )

    else:
        st.info("Tidak ada catatan penawaran.")


with col2:

    st.markdown("#### Status Tindak Lanjut")

    df_status = ambil("STATUS")

    if not df_status.empty:

        fig = px.pie(
            df_status,
            names="DIMENSI_1",
            values="JUMLAH_CATATAN",
            hole=0.4,
            color_discrete_sequence=px.colors.qualitative.Pastel
        )

        fig.update_traces(
            textposition="inside",
            textinfo="percent",
            domain=dict(
                x=[0.20, 0.80],
                y=[0.10, 0.90]
            )
        )

        fig.update_layout(
            paper_bgcolor="white",
            height=350,
            margin=dict(l=10, r=10, t=10, b=20),
            showlegend=True,
            legend=dict(
                orientation="h",
                yanchor="bottom",
                y=-0.15,
                xanchor="center",
                x=0.5
            )
        )

        st.plotly_chart(
            fig,
            use_container_width=True,
            config={"displayModeBar": False}
        )

    else:
        st.info("Tidak ada catatan status.")


# =====================================================
# 17. CATATAN AKHIR
# =====================================================

st.markdown("---")

st.markdown(
    """
    <div style="text-align:center; color:#52677f; font-size:13px;">
    Dashboard Business Intelligence<br>
    PT Teja Berlian Mitsubishi
    </div>
    """,
    unsafe_allow_html=True
)
