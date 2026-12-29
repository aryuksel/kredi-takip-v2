import streamlit as st
import pandas as pd
from supabase import create_client
from datetime import datetime

st.set_page_config(page_title="Yükselen Soft - Kredi Takip V2.0", layout="wide", page_icon="💳")

PROJE_ID = "ltxahuaznchnyrcxygko"
SUPABASE_URL = "https://" + PROJE_ID + ".supabase.co"
SUPABASE_KEY = "sb_publishable_5uf8DTBWZtHFWSoz6NO_kg_Y636l9JL"

@st.cache_resource
def db_baglan():
    return create_client(SUPABASE_URL, SUPABASE_KEY)

supabase = db_baglan()

AY_ISIMLERI = {
    "01": "OCAK", "02": "ŞUBAT", "03": "MART", "04": "NİSAN",
    "05": "MAYIS", "06": "HAZİRAN", "07": "TEMMUZ", "08": "AĞUSTOS",
    "09": "EYLÜL", "10": "EKİM", "11": "KASIM", "12": "ARALIK"
}

def ay_etiketi(ay_kodu):
    yil, ay = ay_kodu.split("-")
    return f"{AY_ISIMLERI[ay]}'{yil[2:]}"

def ay_uret(baslangic_kodu, adet):
    yil, ay = map(int, baslangic_kodu.split("-"))
    sonuc = []
    for _ in range(adet):
        sonuc.append(f"{yil:04d}-{ay:02d}")
        ay += 1
        if ay > 12:
            ay = 1
            yil += 1
    return sonuc

def log_ekle(kullanici, detay):
    supabase.table("islem_loglari").insert({"kullanici": kullanici, "islem_detayi": detay}).execute()

def para_fmt(val):
    return f"{val:,.0f}".replace(",", ".")

if "giris_yapan" not in st.session_state:
    st.session_state.giris_yapan = None
if "baslangic_ay_offset" not in st.session_state:
    st.session_state.baslangic_ay_offset = 0

if not st.session_state.giris_yapan:
    col1, col2, col3 = st.columns([1, 1.2, 1])
    with col2:
        st.markdown("---")
        st.info(f"📅 **{datetime.now().strftime('%d.%m.%Y  |  %H:%M')}**")
        st.markdown("<h2 style='text-align: center;'>💳 Kredi Takip Girişi</h2>", unsafe_allow_html=True)
        
        kullanici_sec = st.selectbox("Kullanıcı Seçiniz:", ["Ali Rükneddin Yüksel", "Mehmet Yüksel"])
        sifre_gir = st.text_input("Şifreniz:", type="password")
        
        if st.button("Giriş Yap", use_container_width=True, type="primary"):
            res = supabase.table("kullanicilar").select("*").eq("kullanici_adi", kullanici_sec).execute()
            if res.data and res.data[0]["sifre"] == sifre_gir:
                st.session_state.giris_yapan = kullanici_sec
                st.rerun()
            else:
                st.error("Hatalı şifre girdiniz!")
        
        st.markdown("<div style='text-align: center; color: gray; font-size: 13px; margin-top: 25px;'><b>YÜKSELEN SOFT</b><br><i>Hazırlayan: Ali Rükneddin Yüksel</i><br>© 2027 - Ver: 2.0 Bulut & Mobil</div>", unsafe_allow_html=True)
    st.stop()

kullanici = st.session_state.giris_yapan
ust_c1, ust_c2, ust_c3 = st.columns([3, 1, 1])

ust_c1.markdown(f"### 💳 Yükselen Soft — Kredi Takip (Ver: 2.0)")
ust_c2.success(f"👤 {kullanici}")
if ust_c3.button("🚪 Çıkış Yap", use_container_width=True):
    st.session_state.giris_yapan = None
    st.rerun()

krediler_res = supabase.table("krediler").select("*").order("gun").order("id").execute()
taksitler_res = supabase.table("taksitler").select("*").execute()

tum_krediler = krediler_res.data
tum_taksitler = taksitler_res.data

aktif_krediler = [k for k in tum_krediler if k.get("arsivli", 0) == 0]
arsiv_krediler = [k for k in tum_krediler if k.get("arsivli", 0) == 1]

genel_cekilen = sum(float(k["toplam_tutar"]) for k in tum_krediler)
genel_kalan = sum(float(t["tutar"]) for t in tum_taksitler if t["odendi"] == 0)
genel_odenen = genel_cekilen - genel_kalan

m1, m2, m3 = st.columns(3)
m1.metric("TOPLAM ÇEKİLEN", f"{para_fmt(genel_cekilen)} ₺")
m2.metric("TOPLAM ÖDENEN", f"{para_fmt(genel_odenen)} ₺")
m3.metric("TOPLAM KALAN", f"{para_fmt(genel_kalan)} ₺")

st.divider()

tum_ay_kodlari = sorted(list(set(t["ay_kodu"] for t in tum_taksitler)))
if not tum_ay_kodlari:
    tum_ay_kodlari = ay_uret("2026-10", 24)

bas_idx = max(0, min(st.session_state.baslangic_ay_offset, max(0, len(tum_ay_kodlari) - 24)))
gorunen_aylar = tum_ay_kodlari[bas_idx:bas_idx + 24]

nav1, nav2, nav3 = st.columns([1, 3, 1])
if nav1.button("⬅️ Önceki Ay", disabled=(bas_idx == 0), use_container_width=True):
    st.session_state.baslangic_ay_offset -= 1
    st.rerun()
nav2.markdown(f"<div style='text-align:center; font-weight:bold; padding-top:6px;'>Gösterilen Dönem: {ay_etiketi(gorunen_aylar[0])} — {ay_etiketi(gorunen_aylar[-1])} (Toplam {len(tum_ay_kodlari)} Ay Kayıtlı)</div>", unsafe_allow_html=True)
if nav3.button("Sonraki Ay ➡️", disabled=(bas_idx + 24 >= len(tum_ay_kodlari)), use_container_width=True):
    st.session_state.baslangic_ay_offset += 1
    st.rerun()

taksit_map = {(t["kredi_id"], t["ay_kodu"]): t for t in tum_taksitler}

tablo_satirlari = []
aylik_top = {ay: 0.0 for ay in gorunen_aylar}
aylik_ode = {ay: 0.0 for ay in gorunen_aylar}
aylik_kal = {ay: 0.0 for ay in gorunen_aylar}

for idx, k in enumerate(aktif_krediler, start=1):
    k_id = k["id"]
    k_kalan = sum(float(t["tutar"]) for t in tum_taksitler if t["kredi_id"] == k_id and t["odendi"] == 0)
    satir = {
        "SIRA": idx,
        "GÜN": k["gun"],
        "BANKA": k["banka"],
        "AÇIKLAMA": k["aciklama"],
        "TOPLAM": float(k["toplam_tutar"]),
        "KALAN": k_kalan
    }
    for ay in gorunen_aylar:
        t_obj = taksit_map.get((k_id, ay))
        tutar = float(t_obj["tutar"]) if t_obj else 0.0
        odendi = t_obj["odendi"] if t_obj else 0
        aylik_top[ay] += tutar
        if odendi == 1:
            aylik_ode[ay] += tutar
        else:
            aylik_kal[ay] += tutar
        etiket = ay_etiketi(ay)
        satir[etiket] = f"✅ {para_fmt(tutar)}" if (odendi == 1 and tutar > 0) else para_fmt(tutar)
    tablo_satirlari.append(satir)

ozet_satirlari = [
    {"AÇIKLAMA": "🟡 AYLIK TOPLAM", **{ay_etiketi(ay): para_fmt(aylik_top[ay]) for ay in gorunen_aylar}},
    {"AÇIKLAMA": "🟢 AYLIK ÖDEME", **{ay_etiketi(ay): para_fmt(aylik_ode[ay]) for ay in gorunen_aylar}},
    {"AÇIKLAMA": "🔴 AYLIK KALAN", **{ay_etiketi(ay): para_fmt(aylik_kal[ay]) for ay in gorunen_aylar}},
]

st.dataframe(pd.DataFrame(ozet_satirlari), use_container_width=True, hide_index=True)

st.dataframe(
    pd.DataFrame(tablo_satirlari),
    use_container_width=True,
    hide_index=True,
    height=480,
    column_config={
        "BANKA": st.column_config.TextColumn(pinned=True),
        "AÇIKLAMA": st.column_config.TextColumn(pinned=True),
        "KALAN": st.column_config.NumberColumn(format="%,.0f ₺", pinned=True),
        "TOPLAM": st.column_config.NumberColumn(format="%,.0f ₺")
    }
)

st.subheader("⚡ Hızlı Taksit İşaretleme & Düzenleme")
islem_c1, islem_c2, islem_c3, islem_c4 = st.columns([2, 1.2, 1, 1])

kredi_secenekleri = {f"{k['gun']}. Gün | {k['banka']} - {k['aciklama']}": k for k in aktif_krediler}
secilen_kredi_etiket = islem_c1.selectbox("Kredi Seçiniz:", list(kredi_secenekleri.keys()))
secilen_kredi = kredi_secenekleri[secilen_kredi_etiket]

secilen_ay = islem_c2.selectbox("Ay Seçiniz:", gorunen_aylar, format_func=ay_etiketi)
aktif_taksit = taksit_map.get((secilen_kredi["id"], secilen_ay))

if aktif_taksit:
    durum_yazi = "ÖDENDİ (Yeşil)" if aktif_taksit["odendi"] == 1 else "ÖDENMEDİ"
    islem_c3.metric("Taksit Durumu", durum_yazi, f"{para_fmt(aktif_taksit['tutar'])} ₺")
    
    if islem_c4.button("✅ Ödendi / Geri Al", use_container_width=True, type="primary"):
        yeni_d = 0 if aktif_taksit["odendi"] == 1 else 1
        supabase.table("taksitler").update({"odendi": yeni_d}).eq("id", aktif_taksit["id"]).execute()
        log_ekle(kullanici, f"{secilen_kredi['banka']} ({ay_etiketi(secilen_ay)}) taksitini {'ÖDENDİ' if yeni_d==1 else 'ÖDENMEDİ'} yaptı.")
        st.rerun()

tab1, tab2, tab3, tab4 = st.tabs(["➕ Yeni Kredi Ekle (48 Aya Kadar)", f"📁 Arşivlenen Krediler ({len(arsiv_krediler)})", "📜 İşlem Geçmişi", "🔑 Şifre Değiştir"])

with tab1:
    with st.form("yeni_kredi_form"):
        f1, f2, f3 = st.columns(3)
        y_gun = f1.number_input("Ödeme Günü (1-31)", min_value=1, max_value=31, value=15)
        y_banka = f2.text_input("Banka Adı").upper()
        y_aciklama = f3.text_input("Açıklama").upper()
        
        f4, f5, f6, f7 = st.columns(4)
        y_toplam = f4.number_input("Toplam Çekilen Tutar", min_value=0.0, step=1000.0)
        y_aylik = f5.number_input("Aylık Taksit Tutarı", min_value=0.0, step=100.0)
        y_vade = f6.number_input("Taksit Sayısı (36/48 Ay Dahil)", min_value=1, max_value=60, value=12)
        y_baslangic = f7.selectbox("İlk Taksit Ayı", tum_ay_kodlari, format_func=ay_etiketi)
        
        if st.form_submit_button("Krediyi Buluta Kaydet", type="primary"):
            res = supabase.table("krediler").insert({"gun": y_gun, "banka": y_banka, "aciklama": y_aciklama, "toplam_tutar": y_toplam, "arsivli": 0}).execute()
            yk_id = res.data[0]["id"]
            yeni_aylar = ay_uret(y_baslangic, y_vade)
            eklenecek_taksitler = [{"kredi_id": yk_id, "ay_kodu": a, "tutar": y_aylik, "odendi": 0} for a in yeni_aylar]
            supabase.table("taksitler").insert(eklenecek_taksitler).execute()
            log_ekle(kullanici, f"Yeni kredi eklendi: {y_banka} - {y_aciklama} ({y_vade} Taksit)")
            st.success("Kredi başarıyla buluta eklendi!")
            st.rerun()

with tab2:
    col_ar1, col_ar2 = st.columns([3, 1])
    if col_ar2.button("📥 Seçili Krediyi Arşive Gönder", use_container_width=True):
        supabase.table("krediler").update({"arsivli": 1}).eq("id", secilen_kredi["id"]).execute()
        log_ekle(kullanici, f"Arşive gönderildi: {secilen_kredi['banka']} - {secilen_kredi['aciklama']}")
        st.rerun()
    if arsiv_krediler:
        for ak in arsiv_krediler:
            ac1, ac2 = st.columns([4, 1])
            ac1.write(f"**{ak['gun']}. Gün | {ak['banka']}** - {ak['aciklama']} (Toplam: {para_fmt(ak['toplam_tutar'])} ₺)")
            if ac2.button("📤 Ekrana Geri Al", key=f"geri_{ak['id']}"):
                supabase.table("krediler").update({"arsivli": 0}).eq("id", ak["id"]).execute()
                log_ekle(kullanici, f"Arşivden geri alındı: {ak['banka']} - {ak['aciklama']}")
                st.rerun()
    else:
        st.info("Henüz arşive alınmış kredi bulunmuyor.")

with tab3:
    loglar = supabase.table("islem_loglari").select("*").order("id", desc=True).limit(30).execute().data
    for lg in loglar:
        zaman = lg["tarih_saat"][:16].replace("T", " ")
        st.text(f"[{zaman}] 👤 {lg['kullanici']}: {lg['islem_detayi']}")

with tab4:
    yeni_sifre = st.text_input("Yeni Şifrenizi Giriniz:", type="password")
    if st.button("Şifremi Güncelle"):
        if len(yeni_sifre) >= 4:
            supabase.table("kullanicilar").update({"sifre": yeni_sifre}).eq("kullanici_adi", kullanici).execute()
            log_ekle(kullanici, "Giriş şifresini güncelledi.")
            st.success("Şifreniz başarıyla güncellendi!")
        else:
            st.warning("Şifre en az 4 karakter olmalıdır.")
