from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

from cv_reader import CVReadError
from database_integration import rank_database_cv

# --- Temel ayarlar ---
st.set_page_config(
    page_title="Akıllı CV ve İş İlanı Eşleştirme",
    page_icon="📄",
    layout="wide",
)

DB_PATH = Path(__file__).resolve().parent / "data" / "is_ilanlari.db"
MAX_DOSYA_BOYUTU_MB = 10


def yuzde_metni(deger) -> str:
    if isinstance(deger, (int, float)):
        return f"%{deger:.2f}"
    return "—"


def beceri_grubu_goster(baslik: str, veri: dict):
    """Zorunlu veya tercih edilen becerileri üç grupta gösterir."""
    st.markdown(f"#### {baslik}")
    eslesen = veri.get("eslesen") or []
    olasi = veri.get("olasi") or []
    yetersiz = veri.get("yetersiz_kanit") or []
    toplam = veri.get("toplam", len(eslesen) + len(olasi) + len(yetersiz))

    st.caption(
        f"Toplam: {toplam} | Eşleşen: {len(eslesen)} | "
        f"Olası: {len(olasi)} | Yetersiz kanıt: {len(yetersiz)}"
    )

    col1, col2, col3 = st.columns(3)
    with col1:
        st.success("**Tespit Edilen / Eşleşen**")
        if eslesen:
            for b in eslesen:
                st.write(f"• {b}")
        else:
            st.caption("Kayıt yok")

    with col2:
        st.warning("**Olası Eşleşme**")
        if olasi:
            for b in olasi:
                st.write(f"• {b}")
        else:
            st.caption("Kayıt yok")

    with col3:
        st.info("**Yetersiz Kanıt / Eksik**")
        if yetersiz:
            for b in yetersiz:
                st.write(f"• {b}")
        else:
            st.caption("Kayıt yok")


def kategori_etiketi(kategori: str) -> str:
    sozluk = {
        "zorunlu_beceriler": "Zorunlu beceri",
        "tercih_edilen_beceriler": "Tercih edilen beceri",
        "egitim_uyumu": "Eğitim seviyesi",
        "deneyim_uyumu": "Deneyim",
        "dil_uyumu": "Yabancı dil",
        "sertifika_uyumu": "Sertifika",
    }
    return sozluk.get(kategori, kategori)


# --- Başlık ---
st.title("📄 Akıllı CV ve İş İlanı Eşleştirme")
st.write(
    "CV'ni yükle; ilandaki zorunlu ve tercih edilen beceriler, eğitim ve "
    "açıklanabilir kriter puanlarıyla sıralanmış sonuçları incele."
)

# --- Sol panel: Bilgi, uyarılar ve filtreler ---
with st.sidebar:
    st.header("Bilgilendirme")
    st.markdown(
        "**Dosya kuralları**\n"
        "- Desteklenen formatlar: **PDF, DOCX**\n"
        f"- Maksimum boyut: **{MAX_DOSYA_BOYUTU_MB} MB**\n"
        "- Maksimum uzunluk: **50 sayfa**"
    )
    st.warning(
        "**Gizlilik uyarısı:** Gerçek CV'leri herkese açık yerlere yüklemeyin."
    )
    st.info(
        "**Karar desteği notu:** Bu sonuçlar işe alım olasılığı değildir; "
        "yalnızca karar desteğidir."
    )

# --- Dosya yükleme ve analiz ---
yuklenen = st.file_uploader(
    "CV dosyanı seç (PDF veya DOCX)",
    type=["pdf", "docx"],
    help="En fazla 10 MB ve 50 sayfa.",
)

if yuklenen is not None:
    dosya_bayt = yuklenen.getvalue()
    dosya_boyutu_mb = len(dosya_bayt) / (1024 * 1024)
    dosya_imzasi = (yuklenen.name, len(dosya_bayt))

    # Yeni bir dosya yüklendiyse eski sonuçları temizle
    if st.session_state.get("dosya_imzasi") != dosya_imzasi:
        st.session_state.pop("sonuclar", None)
        st.session_state["dosya_imzasi"] = dosya_imzasi
        st.session_state["dosya_adi"] = yuklenen.name

    st.caption(f"Seçili dosya: **{yuklenen.name}** ({dosya_boyutu_mb:.2f} MB)")

    if len(dosya_bayt) > MAX_DOSYA_BOYUTU_MB * 1024 * 1024:
        st.error(
            f"Dosya boyutu {MAX_DOSYA_BOYUTU_MB} MB sınırını aşıyor. "
            "Lütfen daha küçük bir dosya yükleyin."
        )
    elif not DB_PATH.exists():
        st.error(f"İlan veritabanı bulunamadı: `{DB_PATH}`")
    else:
        if st.button("Eşleştir", type="primary"):
            with st.spinner(
                "CV analiz ediliyor ve ilanlarla eşleştiriliyor... "
                "İlk analiz yaklaşık 10-15 saniye sürebilir."
            ):
                try:
                    sonuclar = rank_database_cv(
                        yuklenen.name, dosya_bayt, DB_PATH
                    )
                    st.session_state["sonuclar"] = sonuclar
                except CVReadError as hata:
                    st.error(f"CV dosyası okunamadı: {hata}")
                except RuntimeError as hata:
                    st.error(
                        f"Sistem aracı hatası: {hata}\n\n"
                        "PDF'te görsel veya taranmış metin varsa Tesseract OCR'ın "
                        "PATH ayarını kontrol edin."
                    )
                except Exception as hata:
                    st.error(f"Beklenmeyen bir hata oluştu: {hata}")
else:
    st.session_state.pop("sonuclar", None)
    st.session_state.pop("dosya_imzasi", None)
    st.info("Başlamak için yukarıdan bir PDF veya DOCX formatında CV yükleyin.")

# --- Sonuçları göster ---
sonuclar = st.session_state.get("sonuclar")

if sonuclar is not None:
    if not sonuclar:
        st.warning("Veritabanında eşleştirilecek aktif ilan bulunamadı.")
        st.stop()

    # Sol panelde filtreler (sonuçlar hazır olunca görünür)
    sehirler = sorted(
        {
            (s.get("ilan") or {}).get("lokasyon")
            for s in sonuclar
            if (s.get("ilan") or {}).get("lokasyon")
        }
    )
    calisma_sekilleri = sorted(
        {
            (s.get("ilan") or {}).get("calisma_sekli")
            for s in sonuclar
            if (s.get("ilan") or {}).get("calisma_sekli")
        }
    )

    with st.sidebar:
        st.divider()
        st.header("Filtreler")
        arama = st.text_input("İlan veya şirket ara", placeholder="Örn: Veri, Stajyer")
        secili_sehirler = st.multiselect("Şehir", sehirler)
        secili_sekiller = st.multiselect("Çalışma şekli", calisma_sekilleri)
        min_uyum = st.slider("Minimum uyum (%)", 0, 100, 0, step=1)

    filtrelenmis = []
    arama_kucuk = arama.strip().lower()
    for s in sonuclar:
        ilan = s.get("ilan") or {}
        puanlama = s.get("puanlama") or {}
        uyum = float(puanlama.get("uyum_yuzdesi") or 0)
        if arama_kucuk:
            metin = f"{ilan.get('baslik', '')} {ilan.get('sirket', '')}".lower()
            if arama_kucuk not in metin:
                continue
        if secili_sehirler and ilan.get("lokasyon") not in secili_sehirler:
            continue
        if secili_sekiller and ilan.get("calisma_sekli") not in secili_sekiller:
            continue
        if uyum < min_uyum:
            continue
        filtrelenmis.append(s)

    if not filtrelenmis:
        st.warning("Seçtiğiniz filtrelere uyan ilan bulunamadı. Filtreleri gevşetmeyi deneyin.")
        st.stop()

    # Üst özet kartları
    uyum_degerleri = [
        float((s.get("puanlama") or {}).get("uyum_yuzdesi") or 0)
        for s in filtrelenmis
    ]
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Toplam İlan", len(sonuclar))
    c2.metric("Filtrelenen İlan", len(filtrelenmis))
    c3.metric("En Yüksek Uyum", f"%{max(uyum_degerleri):.2f}")
    c4.metric("Ortalama Uyum", f"%{sum(uyum_degerleri) / len(uyum_degerleri):.2f}")

    st.divider()

    # Ana sekmeler
    tab_genel, tab_detay, tab_oneri = st.tabs(
        ["📊 Genel Sıralama", "🔍 İlan Detayı ve Beceriler", "🎯 Gelişim Önerileri"]
    )

    # ---------- SEKME 1: GENEL SIRALAMA ----------
    with tab_genel:
        satirlar = []
        for s in filtrelenmis:
            ilan = s.get("ilan") or {}
            puanlama = s.get("puanlama") or {}
            zorunlu = s.get("zorunlu_beceriler") or {}
            uyum = float(puanlama.get("uyum_yuzdesi") or 0)
            alt_p = float(puanlama.get("alt_puan") if puanlama.get("alt_puan") is not None else uyum)
            ust_p = float(puanlama.get("ust_puan") if puanlama.get("ust_puan") is not None else uyum)
            eslesen_s = len(zorunlu.get("eslesen") or [])
            toplam_s = zorunlu.get("toplam", 0)
            puan_bandi = (
                f"%{alt_p:.1f} – %{ust_p:.1f}" if abs(ust_p - alt_p) > 0.05 else f"%{uyum:.1f}"
            )
            satirlar.append(
                {
                    "İlan": ilan.get("baslik", "—"),
                    "Şirket": ilan.get("sirket", "—"),
                    "Şehir": ilan.get("lokasyon", "—"),
                    "Çalışma": ilan.get("calisma_sekli", "—"),
                    "Uyum (%)": round(uyum, 2),
                    "Puan Bandı": puan_bandi,
                    "Alt Puan": round(alt_p, 2),
                    "Üst Puan": round(ust_p, 2),
                    "Zorunlu Beceri": f"{eslesen_s}/{toplam_s}",
                    "İnceleme": "Gerekli" if puanlama.get("inceleme_gerekli") else "—",
                }
            )

        df_sirali = pd.DataFrame(satirlar).sort_values("Uyum (%)", ascending=False)

        st.subheader("İlk 10 İlan: Mevcut Uyum ve Potansiyel Üst Sınır")
        st.caption(
            "Açık gri çubuk, eğitim gibi belirsiz kriterler doğrulandığında "
            "ulaşılabilecek üst puan sınırını gösterir."
        )
        df_ilk10 = df_sirali.head(10).copy()
        df_ilk10["Etiket"] = df_ilk10.apply(
            lambda r: f"{r['İlan']} ({r['Şirket']})", axis=1
        )
        sira_etiket = df_ilk10["Etiket"].tolist()

        grafik_ust = (
            alt.Chart(df_ilk10)
            .mark_bar(color="#94a3b8", opacity=0.35, cornerRadiusEnd=4)
            .encode(
                x=alt.X("Üst Puan:Q", scale=alt.Scale(domain=[0, 100]), title="Uyum Puanı (%)"),
               y=alt.Y("Etiket:N", sort=sira_etiket, title=None, axis=alt.Axis(labelLimit=420)),
                tooltip=["İlan", "Şirket", "Uyum (%)", "Alt Puan", "Üst Puan"],
            )
        )
        grafik_alt = (
            alt.Chart(df_ilk10)
            .mark_bar(color="#2563eb", cornerRadiusEnd=4)
            .encode(
                x=alt.X("Uyum (%):Q", scale=alt.Scale(domain=[0, 100])),
               y=alt.Y("Etiket:N", sort=sira_etiket, title=None, axis=alt.Axis(labelLimit=420)),
                tooltip=["İlan", "Şirket", "Uyum (%)", "Alt Puan", "Üst Puan", "Zorunlu Beceri"],
            )
        )
        st.altair_chart(
            (grafik_ust + grafik_alt).properties(height=max(260, len(df_ilk10) * 38)),
            width="stretch",
        )

        st.subheader("Tüm Eşleşme Tablosu")
        st.dataframe(
            df_sirali[
                ["İlan", "Şirket", "Şehir", "Çalışma", "Uyum (%)", "Puan Bandı", "Zorunlu Beceri", "İnceleme"]
            ],
            width="stretch",
            hide_index=True,
            column_config={
                "Uyum (%)": st.column_config.ProgressColumn(
                    "Uyum (%)",
                    format="%.2f%%",
                    min_value=0,
                    max_value=100,
                ),
            },
        )

    # ---------- SEKME 2: İLAN DETAYI ----------
    with tab_detay:
        secili_indeks = st.selectbox(
            "İncelemek istediğin ilanı seç",
            options=list(range(len(filtrelenmis))),
            format_func=lambda i: (
                f"{(filtrelenmis[i].get('ilan') or {}).get('baslik', '—')} — "
                f"{(filtrelenmis[i].get('ilan') or {}).get('sirket', '—')} "
                f"(%{float((filtrelenmis[i].get('puanlama') or {}).get('uyum_yuzdesi') or 0):.2f})"
            ),
        )

        secili = filtrelenmis[secili_indeks]
        ilan = secili.get("ilan") or {}
        puanlama = secili.get("puanlama") or {}
        aciklama = secili.get("aciklama") or {}

        uyum = float(puanlama.get("uyum_yuzdesi") or 0)
        alt_p = float(puanlama.get("alt_puan") if puanlama.get("alt_puan") is not None else uyum)
        ust_p = float(puanlama.get("ust_puan") if puanlama.get("ust_puan") is not None else uyum)

        st.subheader(f"{ilan.get('baslik', '—')} — {ilan.get('sirket', '—')}")
        st.caption(
            f"📍 {ilan.get('lokasyon', '—')}  |  "
            f"💼 {ilan.get('calisma_sekli', '—')}  |  "
            f"🎓 {ilan.get('egitim_seviyesi', '—')}  |  "
            f"🧭 {ilan.get('deneyim_seviyesi', '—')}  |  "
            f"💰 {ilan.get('maas_araligi', 'Belirtilmemiş')}"
        )

        st.progress(min(max(uyum / 100.0, 0.0), 1.0), text=f"Mevcut Uyum: %{uyum:.2f}")
        if abs(ust_p - alt_p) > 0.05:
            st.caption(
                f"Puan bandı: **%{alt_p:.2f} – %{ust_p:.2f}** "
                "(belirsiz kriterler doğrulandığında puan üst sınıra çıkabilir)."
            )

        if aciklama.get("ozet"):
            st.write(aciklama["ozet"])

        if ilan.get("aciklama"):
            with st.expander("İlan açıklamasını görüntüle"):
                st.write(ilan["aciklama"])

        # Kriter puan katkısı ve kaybı grafiği
        kriterler = aciklama.get("kriterler") or []
        degerlendirilen_satirlar = []
        for k in kriterler:
            if k.get("durum") == "Değerlendirildi":
                baslik = k.get("baslik", k.get("kriter", "Kriter"))
                katki = float(k.get("puan_katkisi") or 0)
                kayip = float(k.get("puan_kaybi") or 0)
                degerlendirilen_satirlar.append(
                    {"Kriter": baslik, "Tür": "Kazanılan Puan", "Puan": round(katki, 2)}
                )
                degerlendirilen_satirlar.append(
                    {"Kriter": baslik, "Tür": "Kayıp / Belirsiz Puan", "Puan": round(kayip, 2)}
                )

        if degerlendirilen_satirlar:
            st.markdown("#### Kriter Bazlı Puan Dağılımı")
            df_kriter = pd.DataFrame(degerlendirilen_satirlar)
            kriter_grafik = (
                alt.Chart(df_kriter)
                .mark_bar(cornerRadiusEnd=3)
                .encode(
                    x=alt.X("Puan:Q", title="Toplam Puana Etki"),
                    y=alt.Y("Kriter:N", title=None),
                    color=alt.Color(
                        "Tür:N",
                        scale=alt.Scale(
                            domain=["Kazanılan Puan", "Kayıp / Belirsiz Puan"],
                            range=["#16a34a", "#f59e0b"],
                        ),
                        legend=alt.Legend(orient="top", title=None),
                    ),
                    tooltip=["Kriter", "Tür", "Puan"],
                )
                .properties(height=max(180, (len(degerlendirilen_satirlar) // 2) * 52))
            )
            st.altair_chart(kriter_grafik, width="stretch")

        # İnceleme nedenleri
        inceleme_nedenleri = aciklama.get("inceleme_nedenleri") or []
        if inceleme_nedenleri:
            with st.expander(f"🔎 Manuel inceleme önerilen maddeler ({len(inceleme_nedenleri)})"):
                for neden in inceleme_nedenleri:
                    st.write(f"• {neden}")

        st.divider()
        beceri_grubu_goster("Zorunlu Beceriler", secili.get("zorunlu_beceriler") or {})
        st.write("")
        beceri_grubu_goster("Tercih Edilen Beceriler", secili.get("tercih_edilen_beceriler") or {})

        # Şeffaf kanıt tablosu
        kanitlar = aciklama.get("beceri_kanitlari") or []
        if kanitlar:
            with st.expander("📋 Detaylı beceri kanıtları (hangi cümleyle eşleşti?)"):
                kanit_satirlari = []
                for b in kanitlar:
                    benzerlik = b.get("benzerlik")
                    kanit_satirlari.append(
                        {
                            "Beceri": b.get("beceri", "—"),
                            "Kategori": kategori_etiketi(b.get("kategori", "")),
                            "Durum": b.get("durum", "—"),
                            "Yöntem": b.get("yontem", "—"),
                            "Benzerlik": (
                                f"{benzerlik:.2f}" if isinstance(benzerlik, (int, float)) else "—"
                            ),
                            "CV Kanıtı": b.get("kanit") or "Doğrudan kanıt bulunamadı",
                        }
                    )
                st.dataframe(
                    pd.DataFrame(kanit_satirlari),
                    width="stretch",
                    hide_index=True,
                )

    # ---------- SEKME 3: GELİŞİM ÖNERİLERİ ----------
    with tab_oneri:
        st.subheader(
            f"Seçili İlan İçin Gelişim Önerileri: "
            f"{(filtrelenmis[secili_indeks].get('ilan') or {}).get('baslik', '—')}"
        )
        st.caption("İlanı değiştirmek için 'İlan Detayı ve Beceriler' sekmesindeki seçimi güncelleyebilirsiniz.")

        secili_oneri_ilan = filtrelenmis[secili_indeks]
        guclu_yonler = (secili_oneri_ilan.get("aciklama") or {}).get("guclu_yonler") or []
        if guclu_yonler:
            st.markdown("#### ✅ Güçlü Yönler")
            for g in guclu_yonler:
                st.write(f"• {g}")

        oneriler = secili_oneri_ilan.get("gelisim_onerileri") or []
        st.markdown("#### 🛠️ Öncelikli Gelişim Önerileri")
        if oneriler:
            sirali_oneriler = sorted(oneriler, key=lambda x: x.get("oncelik", 99))
            for o in sirali_oneriler:
                oncelik = o.get("oncelik", 3)
                rozet = "🔴 Yüksek öncelik" if oncelik == 1 else "🟡 Orta/Düşük öncelik"
                with st.container(border=True):
                    st.markdown(
                        f"**{o.get('gereksinim', '—')}** · "
                        f"{kategori_etiketi(o.get('kategori', ''))} · {rozet}"
                    )
                    st.caption(f"Durum: {o.get('durum', '—')} | Eylem: {o.get('eylem', '—')}")
                    st.write(o.get("oneri", ""))
        else:
            st.success("Bu ilan için ek gelişim önerisi listelenmedi.")
