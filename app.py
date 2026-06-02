import streamlit as st
import gspread
from oauth2client.service_account import ServiceAccountCredentials
import pandas as pd
import plotly.express as px
from sklearn.linear_model import LinearRegression
from datetime import datetime
from openai import OpenAI  # OpenAI Kütüphanesi eklendi

# ==========================================
# 0. AYARLAR VE API ANAHTARI
# ==========================================
# BURAYA KENDİ OPENAI ANAHTARINIZI YAZIN (sk-... ile başlar)
OPENAI_API_KEY ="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"
# Sayfa Ayarları
st.set_page_config(page_title="NutriMind AI", page_icon="🥗", layout="wide")

# 1. GOOGLE SHEETS BAĞLANTISI
@st.cache_resource
def tabloya_baglan():
    try:
        scope = ["https://spreadsheets.google.com/feeds", "https://www.googleapis.com/auth/drive"]
        creds = ServiceAccountCredentials.from_json_keyfile_name("secret_key.json", scope)
        client = gspread.authorize(creds)
        sheet = client.open("NutriMind_Veritabani").sheet1
        return sheet
    except Exception as e:
        st.error(f"Google Sheets Bağlantı Hatası: {e}")
        return None

tablo = tabloya_baglan()

# 2. YAN MENÜ (SIDEBAR)
with st.sidebar:
    st.title("🧭 NutriMind Kontrol")
    st.image("https://cdn-icons-png.flaticon.com/512/2424/2424422.png", width=100)
    sekme = st.sidebar.radio("Gidilecek Sayfa:", ["Ana Sayfa", "Kayıt Formu", "Veri Analizi", "ML Tahmini", "OpenAI Diyetisyen"])
    st.markdown("---")
    st.info("Motor: OpenAI GPT-3.5")

# ==========================================
# SEKME: ANA SAYFA
# ==========================================
if sekme == "Ana Sayfa":
    st.title("🥗 NutriMind AI Beslenme Platformuna Hoş Geldiniz")
    st.markdown("""
    Bu platform, OpenAI ve Veri Analitiği kullanarak size en uygun beslenme tavsiyelerini sunar.
    """)

# ==========================================
# SEKME: KAYIT FORMU
# ==========================================
elif sekme == "Kayıt Formu":
    st.title("📝 Kullanıcı Kayıt Paneli")
    if tablo:
        with st.form("diyet_formu"):
            isim = st.text_input("Adınız Soyadınız:")
            col1, col2 = st.columns(2)
            yas = col1.number_input("Yaşınız:", 1, 120, 25)
            boy = col1.number_input("Boyunuz (cm):", 100, 250, 170)
            kilo = col2.number_input("Kilonuz (kg):", 30, 200, 70)
            hedef = col2.number_input("Hedef Kilonuz:", 30, 200, 60)
            hastalik = st.selectbox("Hastalık Durumu:", ["Yok", "Diyabet", "Tansiyon", "Çölyak", "Gastrit"])
            gonder = st.form_submit_button("Verileri Kaydet")

        if gonder and isim:
            tablo.append_row([datetime.now().strftime("%Y-%m-%d %H:%M"), isim, yas, boy, kilo, hastalik, hedef])
            st.success(f"Kayıt başarılı: {isim}")
            st.balloons()

# ==========================================
# SEKME: VERİ ANALİZİ
# ==========================================
elif sekme == "Veri Analizi":
    st.title("📊 Veri Analiz Paneli")
    if tablo:
        data = tablo.get_all_records()
        if data:
            df = pd.DataFrame(data)
            col_a, col_b = st.columns([1, 3])
            with col_a:
                x_eks = st.selectbox("X Ekseni:", list(df.columns), index=0)
                y_eks = st.selectbox("Y Ekseni:", list(df.columns), index=4 if len(df.columns)>4 else 0)
            with col_b:
                fig = px.bar(df, x=x_eks, y=y_eks, template="plotly_dark")
                st.plotly_chart(fig, use_container_width=True)

# ==========================================
# SEKME: ML TAHMİNİ
# ==========================================
elif sekme == "ML Tahmini":
    st.title("🤖 ML Tahmin Modeli")
    if tablo:
        data = tablo.get_all_records()
        if len(data) >= 3:
            df = pd.DataFrame(data)
            model = LinearRegression().fit(df[['Boy', 'Kilo']], df.iloc[:, -1])
            b = st.slider("Boy:", 140, 220, 175)
            k = st.slider("Kilo:", 40, 160, 75)
            tahmin = model.predict([[b, k]])
            st.metric("İdeal Hedef Kilo Tahmini", f"{tahmin[0]:.1f} kg")

# ==========================================
# SEKME: OPENAI DİYETİSYEN (YENİ)
# ==========================================
elif sekme == "OpenAI Diyetisyen":
    st.title("🧠 OpenAI Destekli Akıllı Diyetisyen")
    if tablo:
        data = tablo.get_all_records()
        if data:
            df = pd.DataFrame(data)
            secilen_kisi = st.selectbox("Kullanıcı Seçin:", df['Isim'].unique())
            
            if st.button("OpenAI ile Plan Oluştur"):
                try:
                    # OpenAI İstemcisi Başlatılıyor
                    client = OpenAI(api_key=OPENAI_API_KEY)
                    
                    kisi = df[df['Isim'] == secilen_kisi].iloc[-1]
                    h_durumu = kisi.get('Hastalık', 'Yok')
                    
                    prompt = f"Sen profesyonel bir diyetisyensin. Kullanıcı: {secilen_kisi}, Yaş: {kisi['Yas']}, Boy: {kisi['Boy']}, Kilo: {kisi['Kilo']}, Sağlık Durumu: {h_durumu}. Bu kişiye özel 1 günlük diyet listesi ve 3 sağlık tavsiyesi ver."
                    
                    with st.spinner("OpenAI yanıt hazırlıyor..."):
                        # OpenAI Chat Completion API çağrısı
                        response = client.chat.completions.create(
                            model="gpt-3.5-turbo", # Daha hızlı ve ekonomik model
                            messages=[{"role": "user", "content": prompt}]
                        )
                        
                        st.success("Plan Hazır!")
                        st.markdown("---")
                        st.write(response.choices[0].message.content)
                        st.balloons()
                except Exception as e:
                    st.error(f"OpenAI Hatası: {e}")