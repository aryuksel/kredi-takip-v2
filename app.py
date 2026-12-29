import streamlit as st
import pandas as pd
from supabase import create_client
from datetime import datetime, timedelta

st.set_page_config(page_title="Yükselen Soft - Kredi Takip V2.2", layout="wide", page_icon="💳")

PROJE_ID = "ltxahuaznchnyrcxygko"
SUPABASE_URL = "https://" + PROJE_ID + ".supabase.co"
SUPABASE_KEY = "BURAYA_PUBLISHABLE_KEY_YAPISTIR"

@st.cache_resource
def db_baglan():
    return create_client(SUPABASE_URL, SUPABASE_KEY)

supabase = db_baglan()

def tr_simdi():
    return datetime.utcnow() + timedelta(hours=3)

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
        st.info(f"📅 **{tr_simdi().strftime('%d.%m.%Y  |  %H:%M')}** (TR)")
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
        st.markdown("<div style='text-align: center; color: gray; font-size: 13px; margin-top: 20px;'><b>YÜKSELEN SOFT</b><br><i>Hazırlayan: Ali Rükneddin Yüksel</i><br>© 2027 - Ver: 2.2 Mobil & Bulut</div>", unsafe_allow_html=True)
    st.stop()

kullanici = st.session_state.giris_yapan
simdi = tr_simdi()
bugun_gun = simdi.day
bu_ay_kodu = simdi.strftime("%Y-%m")
ust_c1, ust_c2 = st.columns([3, 1])
ust_c1.markdown(f"#### 💳 Yükselen Soft (Ver: 2.2) — 👤 {kullanici}")
if ust_c2.button("🚪 Çıkış", use_container_width=True):
    st.session_state.giris_yapan = None
    st.rerun()

krediler_res = supabase.table("krediler").select("*").order("gun").order("id").execute()
taksitler_res = supabase.table("taksitler").select("*").execute()

tum_krediler = krediler_res.data
tum_taksitler = taksitler_res.data
aktif_krediler = [k for k in tum_krediler if k.get("arsivli", 0) == 0]
arsiv_krediler = [k for k in tum_krediler if k.get("arsivli", 0) == 1]
taksit_map = {(t["kredi_id"], t["ay_kodu"]): t for t in tum_taksitler}

bugunku_odemeler = []
for k in aktif_krediler:
    if k["gun"] == bugun_gun:
        t_bugun = taksit_map.get((k["id"], bu_ay_kodu))
        if t_bugun and float(t_bugun["tutar"]) > 0 and t_bugun["odendi"] == 0:
            bugunku_odemeler.append((k, t_bugun))

if bugunku_odemeler:
    toplam_bugun = sum(float(t["tutar"]) for _, t in bugunku_odemeler)
    st.warning(f"🔔 **BUGÜN ({simdi.strftime('%d.%m.%Y')}) ÖDEMESİ OLAN KREDİLER — Toplam: {para_fmt(toplam_bugun)} ₺**")
    for k, t in bugunku_odemeler:
        bc1, bc2 = st.columns([2.5, 1])
        bc1.markdown(f"👉 **{k['banka']}** ({k['aciklama']}): **{para_fmt(t['tutar'])} ₺**")
        if bc2.button("✅ Ödendi İşaretle", key=f"bugun_{t['id']}", use_container_width=True, type="primary"):
            supabase.table("taksitler").update({"odendi": 1}).eq("id", t["id"]).execute()
            log_ekle(kullanici, f"[Günlük Uyarıdan Hızlı Ödeme] {k['banka']} ({ay_etiketi(bu_ay_kodu)}) taksitini ÖDENDİ yaptı.")
            st.rerun()

genel_cekilen = sum(float(k["toplam_tutar"]) for k in tum_krediler)
genel_kalan = sum(float(t["tutar"]) for t in tum_taksitler if t["odendi"] == 0)
genel_odenen = genel_cekilen - genel_kalan

st.markdown(f"""
<div style="display:flex; justify-content:space-between; background:#f8fafc; padding:10px; border-radius:8px; border:1px solid #e2e8f0; margin-bottom:10px; font-size:14px;">
  <div><b>Çekilen:</b><br>{para_fmt(genel_cekilen)} ₺</div>
  <div style="color:#16a34a;"><b>Ödenen:</b><br>{para_fmt(genel_odenen)} ₺</div>
  <div style="color:#dc2626;"><b>Kalan:</b><br>{para_fmt(genel_kalan)} ₺</div>
</div>
""", unsafe_allow_html=True)

tum_ay_kodlari = sorted(list(set(t["ay_kodu"] for t in tum_taksitler)))
if not tum_ay_kodlari:
    tum_ay_kodlari = ay_uret("2026-10", 24)

if "secili_ay" not in st.session_state or st.session_state.secili_ay not in tum_ay_kodlari:
    st.session_state.secili_ay = bu_ay_kodu if bu_ay_kodu in tum_ay_kodlari else tum_ay_kodlari[0]

gorunum = st.radio("Ekran Modu:", ["📱 Mobil Liste (Sağa-Sola Kaydırmalı Aylar)", "💻 Geniş Tablo (PC Görünümü)"], horizontal=True)

if gorunum.startswith("📱"):
    secili_ay = st.segmented_control(
        "Aylar (Sağa-Sola Kaydırın):",
        options=tum_ay_kodlari,
        default=st.session_state.secili_ay,
        format_func=lambda x: f"📍 {ay_etiketi(x)}" if x == bu_ay_kodu else ay_etiketi(x)
    )
    if secili_ay:
        st.session_state.secili_ay = secili_ay
    else:
        secili_ay = st.session_state.secili_ay

    ay_top = sum(float(t["tutar"]) for t in tum_taksitler if t["ay_kodu"] == secili_ay)
    ay_ode = sum(float(t["tutar"]) for t in tum_taksitler if t["ay_kodu"] == secili_ay and t["odendi"] == 1)
    ay_kal = ay_top - ay_ode

    st.info(f"**{ay_etiketi(secili_ay)} Özeti:** Toplam: **{para_fmt(ay_top)} ₺** | 🟢 Ödenen: **{para_fmt(ay_ode)} ₺** | 🔴 Kalan: **{para_fmt(ay_kal)} ₺**")

    devam_edenler = []
    kapananlar = []

    for k in aktif_krediler:
        k_kalan = sum(float(t["tutar"]) for t in tum_taksitler if t["kredi_id"] == k["id"] and t["odendi"] == 0)
        if k_kalan == 0:
            kapananlar.append(k)
        else:
            devam_edenler.append((k, k_kalan))

    for k, k_kalan in devam_edenler:
        t_obj = taksit_map.get((k["id"], secili_ay))
        tutar = float(t_obj["tutar"]) if t_obj else 0.0
        if tutar > 0:
            odendi = t_obj["odendi"]
            durum_ikon = "🟢 ÖDENDİ" if odendi == 1 else "🔴 BEKLİYOR"
            with st.container(border=True):
                c1, c2 = st.columns([2.3, 1.2])
                c1.markdown(f"**{k['gun']}. Gün | {k['banka']}** — `{durum_ikon}`<br><small>{k['aciklama']}</small><br><b>Taksit: {para_fmt(tutar)} ₺</b> <small>(Kalan: {para_fmt(k_kalan)} ₺)</small>", unsafe_allow_html=True)
                btn_yazi = "↩️ Geri Al" if odendi == 1 else "✅ Ödendi Yap"
                btn_tip = "secondary" if odendi == 1 else "primary"
                if c2.button(btn_yazi, key=f"mob_{t_obj['id']}", use_container_width=True, type=btn_tip):
                    yeni_d = 0 if odendi == 1 else 1
                    supabase.table("taksitler").update({"odendi": yeni_d}).eq("id", t_obj["id"]).execute()
                    log_ekle(kullanici, f"{k['banka']} ({ay_etiketi(secili_ay)}) taksitini {'ÖDENDİ' if yeni_d==1 else 'ÖDENMEDİ'} yaptı.")
                    st.rerun()

    if kapananlar:
        st.markdown("##### 🏁 Hesabı Kapanan Krediler (Borcu Sıfırlananlar)")
        for k in kapananlar:
            t_obj = taksit_map.get((k["id"], secili_ay))
            tutar = float(t_obj["tutar"]) if t_obj else 0.0
            taksit_notu = f"Bu Ayki Taksit: {para_fmt(tutar)} ₺ (Ödendi)" if tutar > 0 else "Bu ayda taksiti yok"
            st.markdown(f"""
            <div style="background-color:#ecfdf5; border:1px solid #a7f3d0; border-radius:8px; padding:10px 14px; margin-bottom:8px; color:#065f46;">
                <b>✅ {k['gun']}. Gün | {k['banka']}</b> — <span style="font-size:12px; background:#d1fae5; padding:2px 6px; border-radius:4px;">BORCU BİTTİ (0 ₺)</span><br>
                <small>{k['aciklama']} | {taksit_notu}</small>
            </div>
            """, unsafe_allow_html=True)
else:
    bas_idx = max(0, min(st.session_state.baslangic_ay_offset, max(0, len(tum_ay_kodlari) - 24)))
    gorunen_aylar = tum_ay_kodlari[bas_idx:bas_idx + 24]
    nav1, nav2, nav3 = st.columns([1, 3, 1])
    if nav1.button("⬅️ Önceki Ay", disabled=(bas_idx == 0), use_container_width=True):
        st.session_state.baslangic_ay_offset -= 1
        st.rerun()
    nav2.markdown(f"<div style='text-align:center; font-weight:bold; padding-top:6px;'>Dönem: {ay_etiketi(gorunen_aylar[0])} — {ay_etiketi(gorunen_aylar[-1])}</div>", unsafe_allow_html=True)
    if nav3.button("Sonraki Ay ➡️", disabled=(bas_idx + 24 >= len(tum_ay_kodlari)), use_container_width=True):
        st.session_state.baslangic_ay_offset += 1
        st.rerun()

    tablo_satirlari = []
    aylik_top = {ay: 0.0 for ay in gorunen_aylar}
    aylik_ode = {ay: 0.0 for ay in gorunen_aylar}
    aylik_kal = {ay: 0.0 for ay in gorunen_aylar}

    for idx, k in enumerate(aktif_krediler, start=1):
        k_id = k["id"]
        k_kalan = sum(float(t["tutar"]) for t in tum_taksitler if t["kredi_id"] == k_id and t["odendi"] == 0)
        satir = {"SIRA": idx, "GÜN": k["gun"], "BANKA": k["banka"], "AÇIKLAMA": k["aciklama"], "TOPLAM": float(k["toplam_tutar"]), "KALAN": k_kalan}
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
    st.dataframe(pd.DataFrame(tablo_satirlari), use_container_width=True, hide_index=True, height=450)

st.divider()
tab1, tab2, tab3, tab4 = st.tabs(["➕ Yeni Kredi (48 Ay)", f"📁 Arşiv ({len(arsiv_krediler)})", "📜 İşlem Geçmişi", "🔑 Şifre"])

with tab1:
    with st.form("yeni_kredi_form"):
        f1, f2, f3 = st.columns(3)
        y_gun = f1.number_input("Ödeme Günü (1-31)", min_value=1, max_value=31, value=15)
        y_banka = f2.text_input("Banka Adı").upper()
        y_aciklama = f3.text_input("Açıklama").upper()
        f4, f5, f6, f7 = st.columns(4)
        y_toplam = f4.number_input("Toplam Çekilen Tutar", min_value=0.0, step=1000.0)
        y_aylik = f5.number_input("Aylık Taksit Tutarı", min_value=0.0, step=100.0)
        y_vade = f6.number_input("Taksit Sayısı", min_value=1, max_value=60, value=12)
        y_baslangic = f7.selectbox("İlk Taksit Ayı", tum_ay_kodlari, format_func=ay_etiketi)
        if st.form_submit_button("Krediyi Buluta Kaydet", type="primary"):
            res = supabase.table("krediler").insert({"gun": y_gun, "banka": y_banka, "aciklama": y_aciklama, "toplam_tutar": y_toplam, "arsivli": 0}).execute()
            yk_id = res.data[0]["id"]
            yeni_aylar = ay_uret(y_baslangic, y_vade)
            supabase.table("taksitler").insert([{"kredi_id": yk_id, "ay_kodu": a, "tutar": y_aylik, "odendi": 0} for a in yeni_aylar]).execute()
            log_ekle(kullanici, f"Yeni kredi eklendi: {y_banka} - {y_aciklama} ({y_vade} Taksit)")
            st.success("Kredi eklendi!")
            st.rerun()

with tab2:
    if aktif_krediler:
        kredi_sec_arsiv = {f"{k['gun']}. Gün | {k['banka']} - {k['aciklama']}": k for k in aktif_krediler}
        sec_ar_etiket = st.selectbox("Arşive Gönderilecek Kredi:", list(kredi_sec_arsiv.keys()))
        if st.button("📥 Seçili Krediyi Arşive Gönder"):
            sec_k = kredi_sec_arsiv[sec_ar_etiket]
            supabase.table("krediler").update({"arsivli": 1}).eq("id", sec_k["id"]).execute()
            log_ekle(kullanici, f"Arşive gönderildi: {sec_k['banka']} - {sec_k['aciklama']}")
            st.rerun()
    if arsiv_krediler:
        for ak in arsiv_krediler:
            ac1, ac2 = st.columns([4, 1])
            ac1.write(f"**{ak['gun']}. Gün | {ak['banka']}** - {ak['aciklama']}")
            if ac2.button("📤 Geri Al", key=f"geri_{ak['id']}"):
                supabase.table("krediler").update({"arsivli": 0}).eq("id", ak["id"]).execute()
                log_ekle(kullanici, f"Arşivden geri alındı: {ak['banka']} - {ak['aciklama']}")
                st.rerun()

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
            st.success("Şifreniz güncellendi!")
