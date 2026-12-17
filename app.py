import streamlit as st

st.set_page_config(page_title="Akıllı CV ve İlan Eşleştirme", page_icon="📄", layout="wide")

st.title("📄 Akıllı CV ve İlan Eşleştirme")
st.write("CV'ni yükle, sana en uygun iş ilanlarını birlikte görelim.")

yuklenen = st.file_uploader("CV dosyanı seç (PDF veya DOCX)", type=["pdf", "docx"])

if yuklenen is not None:
    st.success(f"Yüklendi: {yuklenen.name}")

    if st.button("Eşleştir"):
        with st.spinner("Analiz ediliyor..."):
            # Şimdilik SAHTE örnek veri. Sonra backend'e bağlayacağız.
            ornek_ilanlar = [
                {"baslik": "Yazılım Geliştirici", "sirket": "Örnek A.Ş.", "uyum": 85},
                {"baslik": "Veri Analisti", "sirket": "Deneme Ltd.", "uyum": 72},
                {"baslik": "Proje Asistanı", "sirket": "Test Holding", "uyum": 55},
            ]

        st.subheader("Sana en uygun ilanlar")
        for ilan in ornek_ilanlar:
            st.markdown(f"**{ilan['baslik']}** - {ilan['sirket']}")
            st.progress(ilan["uyum"] / 100, text=f"Uyum: %{ilan['uyum']}")

        st.info("Bu sonuçlar işe alım olasılığı değildir, karar desteğidir.")
        