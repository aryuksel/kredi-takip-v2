import streamlit as st
import pandas as pd
from supabase import create_client
from datetime import datetime, timedelta

st.set_page_config(page_title="Yükselen Soft - Kredi Takip V2.4", layout="wide", page_icon="💳")

PROJE_ID = "ltxahuaznchnyrcxygko"
SUPABASE_URL = "https://" + PROJE_ID + ".supabase.co"
SUPABASE_KEY = "sb_publishable_5uf8DTBWZtHFWSoz6NO_kg_Y636l9JL"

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

if not st.session_state.giris_yapan and "oturum" in st.query_params:
    kayitli_user = st.query_params["oturum"]
    if kayitli_user in ["Ali Rükneddin Yüksel", "Mehmet Yüksel"]:
        st.session_state.giris_yapan = kayitli_user

if "baslangic_ay_offset" not in st.session_state:
    st.session_state.baslangic_ay_offset = 0

if not st.session_state.giris_yapan:
    col1, col2, col3 = st.columns([1, 1.2, 1])
    with col2:
        st.info(f"📅 **{tr_simdi().strftime('%d.%m.%Y  |  %H:%M')}** (TR)")
        st.markdown("<h3 style='text-align: center;'>💳 Kredi Takip Girişi</h3>", unsafe_allow_html=True)
        kullanici_sec = st.selectbox("Kullanıcı:", ["Ali Rükneddin Yüksel", "Mehmet Yüksel"])
        sifre_gir = st.text_input("Şifre:", type="password")
        beni_hatirla = st.checkbox("Oturumu Açık Tut", value=True)
        if st.button("Giriş Yap", use_container_width=True, type="primary"):
            res = supabase.table("kullanicilar").select("*").eq("kullanici_adi", kullanici_sec).execute()
            if res.data and res.data[0]["sifre"] == sifre_gir:
                st.session_state.giris_yapan = kullanici_sec
                if beni_hatirla:
                    st.query_params["oturum"] = kullanici_sec
                st.rerun()
            else:
                st.error("Hatalı şifre!")
        st.markdown("<div style='text-align: center; color: gray; font-size: 12px; margin-top: 15px;'><b>YÜKSELEN SOFT</b> | <i>Ali Rükneddin Yüksel</i> | © 2027 Ver: 2.4</div>", unsafe_allow_html=True)
    st.stop()

kullanici = st.session_state.giris_yapan
simdi = tr_simdi()
bugun_gun = simdi.day
bu_ay_kodu = simdi.strftime("%Y-%m")
u1, u2 = st.columns([3.5, 1])
u1.markdown(f"**💳 Yükselen Soft (V2.4)** — `{kullanici.split()[0]}`")
if u2.button("🚪 Çıkış", use_container_width=True):
    st.session_state.giris_yapan = None
    st.query_params.clear()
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
    st.warning(f"🔔 **BUGÜN ({simdi.strftime('%d.%m')}) ÖDEMESİ ({para_fmt(toplam_bugun)} ₺)**")
    for k, t in bugunku_odemeler:
        bc1, bc2 = st.columns([2.6, 1])
        bc1.markdown(f"👉 **{k['banka']}**: **{para_fmt(t['tutar'])} ₺** <small>({k['aciklama']})</small>", unsafe_allow_html=True)
        if bc2.button("✅ Öde", key=f"bugun_{t['id']}", use_container_width=True, type="primary"):
            supabase.table("taksitler").update({"odendi": 1}).eq("id", t["id"]).execute()
            log_ekle(kullanici, f"[Günlük Uyarı] {k['banka']} ({ay_etiketi(bu_ay_kodu)}) ÖDENDİ.")
            st.rerun()

genel_cekilen = sum(float(k["toplam_tutar"]) for k in tum_krediler)
genel_kalan = sum(float(t["tutar"]) for t in tum_taksitler if t["odendi"] == 0)
genel_odenen = genel_cekilen - genel_kalan

st.markdown(f"""
<div style="display:flex; justify-content:space-between; background:rgba(128,128,128,0.12); padding:8px 12px; border-radius:8px; border:1px solid rgba(128,128,128,0.25); margin-bottom:8px; font-size:13px;">
  <div><b>Çekilen:</b><br>{para_fmt(genel_cekilen)} ₺</div>
  <div style="color:#22c55e;"><b>Ödenen:</b><br>{para_fmt(genel_odenen)} ₺</div>
  <div style="color:#ef4444;"><b>Kalan:</b><br>{para_fmt(genel_kalan)} ₺</div>
</div>
""", unsafe_allow_html=True)

tum_ay_kodlari = sorted(list(set(t["ay_kodu"] for t in tum_taksitler)))
if not tum_ay_kodlari:
    tum_ay_kodlari = ay_uret("2026-10", 24)

if "secili_ay_idx" not in st.session_state:
    st.session_state.secili_ay_idx = tum_ay_kodlari.index(bu_ay_kodu) if bu_ay_kodu in tum_ay_kodlari else 0
st.session_state.secili_ay_idx = max(0, min(st.session_state.secili_ay_idx, len(tum_ay_kodlari) - 1))

gorunum = st.radio("Mod:", ["📱 Kompakt Mobil", "💻 Geniş Tablo"], horizontal=True, label_visibility="collapsed")

if gorunum.startswith("📱"):
    ay_c1, ay_c2, ay_c3 = st.columns([1, 2.2, 1])
    if ay_c1.button("⬅️", disabled=(st.session_state.secili_ay_idx == 0), use_container_width=True):
        st.session_state.secili_ay_idx -= 1
        st.rerun()

    secilen_ay_dropdown = ay_c2.selectbox(
        "Ay", range(len(tum_ay_kodlari)), index=st.session_state.secili_ay_idx,
        format_func=lambda idx: f"📍 {ay_etiketi(tum_ay_kodlari[idx])}" if tum_ay_kodlari[idx] == bu_ay_kodu else ay_etiketi(tum_ay_kodlari[idx]),
        label_visibility="collapsed"
    )
    if secilen_ay_dropdown != st.session_state.secili_ay_idx:
        st.session_state.secili_ay_idx = secilen_ay_dropdown
        st.rerun()

    if ay_c3.button("➡️", disabled=(st.session_state.secili_ay_idx >= len(tum_ay_kodlari) - 1), use_container_width=True):
        st.session_state.secili_ay_idx += 1
        st.rerun()

    secili_ay = tum_ay_kodlari[st.session_state.secili_ay_idx]

    ay_top = sum(float(t["tutar"]) for t in tum_taksitler if t["ay_kodu"] == secili_ay)
    ay_ode = sum(float(t["tutar"]) for t in tum_taksitler if t["ay_kodu"] == secili_ay and t["odendi"] == 1)
    ay_kal = ay_top - ay_ode
    yuzde = int((ay_ode / ay_top) * 100) if ay_top > 0 else 100

    st.caption(f"**{ay_etiketi(secili_ay)}:** Top: **{para_fmt(ay_top)} ₺** | 🟢 Öd: **{para_fmt(ay_ode)} ₺** | 🔴 Kal: **{para_fmt(ay_kal)} ₺** (%{yuzde})")
    st.progress(min(1.0, max(0.0, yuzde / 100.0)))

    bankalar = ["Tüm Bankalar"] + sorted(list(set(k["banka"] for k in aktif_krediler)))
    banka_filtre = st.selectbox("Banka Filtresi:", bankalar, label_visibility="collapsed")

    bekleyen_listesi = []
    odenen_listesi = []
    kapanan_listesi = []

    for k in aktif_krediler:
        if banka_filtre != "Tüm Bankalar" and k["banka"] != banka_filtre:
            continue
        k_kalan = sum(float(t["tutar"]) for t in tum_taksitler if t["kredi_id"] == k["id"] and t["odendi"] == 0)
        if k_kalan == 0:
            kapanan_listesi.append(k)
            continue
        t_obj = taksit_map.get((k["id"], secili_ay))
        tutar = float(t_obj["tutar"]) if t_obj else 0.0
        if tutar > 0:
            if t_obj["odendi"] == 0:
                bekleyen_listesi.append((k, t_obj, tutar, k_kalan))
            else:
                odenen_listesi.append((k, t_obj, tutar, k_kalan))

    if bekleyen_listesi:
        st.markdown(f"**🔴 Bekleyen Ödemeler ({len(bekleyen_listesi)})**")
        for k, t_obj, tutar, k_kalan in bekleyen_listesi:
            c1, c2 = st.columns([2.8, 1])
            c1.markdown(f"<div style='line-height:1.25; padding:4px 0; border-bottom:1px solid rgba(128,128,128,0.2);'><b>{k['gun']}. Gün | {k['banka']}</b> — <span style='color:#ef4444; font-weight:bold;'>{para_fmt(tutar)} ₺</span><br><span style='font-size:11px; opacity:0.8;'>{k['aciklama']} (Kalan: {para_fmt(k_kalan)} ₺)</span></div>", unsafe_allow_html=True)
            if c2.button("✅ Öde", key=f"bek_{t_obj['id']}", use_container_width=True, type="primary"):
                supabase.table("taksitler").update({"odendi": 1}).eq("id", t_obj["id"]).execute()
                log_ekle(kullanici, f"{k['banka']} ({ay_etiketi(secili_ay)}) ÖDENDİ.")
                st.rerun()
    else:
        st.success(f"🎉 {ay_etiketi(secili_ay)} ayı için bekleyen ödeme kalmadı!")

    if odenen_listesi:
        with st.expander(f"🟢 Bu Ay Ödenenler ({len(odenen_listesi)} Adet — Görmek için dokunun)", expanded=False):
            for k, t_obj, tutar, k_kalan in odenen_listesi:
                c1, c2 = st.columns([2.8, 1])
                c1.markdown(f"<div style='line-height:1.25; padding:4px 0;'><b>{k['gun']}. Gün | {k['banka']}</b> — <span style='color:#22c55e;'>{para_fmt(tutar)} ₺</span><br><span style='font-size:11px; opacity:0.7;'>{k['aciklama']} (Kalan: {para_fmt(k_kalan)} ₺)</span></div>", unsafe_allow_html=True)
                if c2.button("↩️ Al", key=f"ode_{t_obj['id']}", use_container_width=True):
                    supabase.table("taksitler").update({"odendi": 0}).eq("id", t_obj["id"]).execute()
                    log_ekle(kullanici, f"{k['banka']} ({ay_etiketi(secili_ay)}) geri alındı.")
                    st.rerun()

    if kapanan_listesi:
        with st.expander(f"🏁 Hesabı Kapanan Krediler ({len(kapanan_listesi)} Adet)", expanded=False):
            for k in kapanan_listesi:
                st.markdown(f"<div style='background:rgba(34,197,94,0.12); border-left:3px solid #22c55e; padding:6px 10px; margin-bottom:5px; border-radius:4px;'><b>✅ {k['gun']}. Gün | {k['banka']}</b> — BORCU BİTTİ (0 ₺)<br><small>{k['aciklama']}</small></div>", unsafe_allow_html=True)
else:
    bas_idx = max(0, min(st.session_state.baslangic_ay_offset, max(0, len(tum_ay_kodlari) - 24)))
    gorunen_aylar = tum_ay_kodlari[bas_idx:bas_idx + 24]
    nav1, nav2, nav3 = st.columns([1, 3, 1])
    if nav1.button("⬅️ Önceki", disabled=(bas_idx == 0), use_container_width=True):
        st.session_state.baslangic_ay_offset -= 1
        st.rerun()
    nav2.markdown(f"<div style='text-align:center; font-weight:bold; padding-top:6px;'>{ay_etiketi(gorunen_aylar[0])} — {ay_etiketi(gorunen_aylar[-1])}</div>", unsafe_allow_html=True)
    if nav3.button("Sonraki ➡️", disabled=(bas_idx + 24 >= len(tum_ay_kodlari)), use_container_width=True):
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

with st.expander("⚙️ Yönetim & Kredi İşlemleri (Ekle / Düzenle / Sil / Geçmiş)", expanded=False):
    tab1, tab2, tab3, tab4, tab5 = st.tabs(["➕ Yeni", "✏️ Düzenle/Sil", f"📁 Arşiv({len(arsiv_krediler)})", "📜 Geçmiş", "🔑 Şifre"])
    with tab1:
        with st.form("yeni_kredi_form"):
            f1, f2, f3 = st.columns(3)
            y_gun = f1.number_input("Gün", min_value=1, max_value=31, value=15)
            y_banka = f2.text_input("Banka").upper()
            y_aciklama = f3.text_input("Açıklama").upper()
            f4, f5, f6, f7 = st.columns(4)
            y_toplam = f4.number_input("Toplam Tutar", min_value=0.0, step=1000.0)
            y_aylik = f5.number_input("Aylık Taksit", min_value=0.0, step=100.0)
            y_vade = f6.number_input("Vade (Ay)", min_value=1, max_value=60, value=12)
            y_baslangic = f7.selectbox("Başlangıç", tum_ay_kodlari, format_func=ay_etiketi)
            if st.form_submit_button("Kaydet", type="primary"):
                res = supabase.table("krediler").insert({"gun": y_gun, "banka": y_banka, "aciklama": y_aciklama, "toplam_tutar": y_toplam, "arsivli": 0}).execute()
                yk_id = res.data[0]["id"]
                yeni_aylar = ay_uret(y_baslangic, y_vade)
                supabase.table("taksitler").insert([{"kredi_id": yk_id, "ay_kodu": a, "tutar": y_aylik, "odendi": 0} for a in yeni_aylar]).execute()
                log_ekle(kullanici, f"Yeni kredi: {y_banka} - {y_aciklama}")
                st.success("Eklendi!")
                st.rerun()

    with tab2:
        if tum_krediler:
            kredi_sec_duzenle = {f"{k['gun']}. Gün | {k['banka']} - {k['aciklama']}": k for k in tum_krediler}
            sec_duz_etiket = st.selectbox("Kredi Seç:", list(kredi_sec_duzenle.keys()))
            sec_k_duz = kredi_sec_duzenle[sec_duz_etiket]
            with st.form("kredi_guncelle_form"):
                dg1, dg2 = st.columns(2)
                yeni_gun = dg1.number_input("Gün", min_value=1, max_value=31, value=int(sec_k_duz["gun"]))
                yeni_banka = dg2.text_input("Banka", value=sec_k_duz["banka"]).upper()
                dg3, dg4 = st.columns(2)
                yeni_aciklama = dg3.text_input("Açıklama", value=sec_k_duz["aciklama"]).upper()
                yeni_toplam = dg4.number_input("Toplam", min_value=0.0, value=float(sec_k_duz["toplam_tutar"]), step=1000.0)
                if st.form_submit_button("Bilgileri Güncelle", type="primary"):
                    supabase.table("krediler").update({"gun": yeni_gun, "banka": yeni_banka, "aciklama": yeni_aciklama, "toplam_tutar": yeni_toplam}).eq("id", sec_k_duz["id"]).execute()
                    log_ekle(kullanici, f"Güncellendi: {yeni_banka}")
                    st.rerun()

            kredi_taksitleri = sorted([t for t in tum_taksitler if t["kredi_id"] == sec_k_duz["id"]], key=lambda x: x["ay_kodu"])
            if kredi_taksitleri:
                tc1, tc2, tc3 = st.columns([1.5, 1.5, 1])
                sec_taksit = tc1.selectbox("Ay:", kredi_taksitleri, format_func=lambda t: f"{ay_etiketi(t['ay_kodu'])} ({para_fmt(t['tutar'])} ₺)")
                yeni_taksit_tutar = tc2.number_input("Yeni Tutar:", min_value=0.0, value=float(sec_taksit["tutar"]), step=100.0)
                if tc3.button("Kaydet", use_container_width=True):
                    supabase.table("taksitler").update({"tutar": yeni_taksit_tutar}).eq("id", sec_taksit["id"]).execute()
                    log_ekle(kullanici, f"{sec_k_duz['banka']} ({ay_etiketi(sec_taksit['ay_kodu'])}) tutar değişti.")
                    st.rerun()

            sil_onay = st.checkbox("Kalıcı silmeyi onayla")
            if st.button("🗑️ Krediyi Sil", disabled=not sil_onay):
                supabase.table("taksitler").delete().eq("kredi_id", sec_k_duz["id"]).execute()
                supabase.table("krediler").delete().eq("id", sec_k_duz["id"]).execute()
                log_ekle(kullanici, f"Silindi: {sec_k_duz['banka']}")
                st.rerun()

    with tab3:
        if aktif_krediler:
            kredi_sec_arsiv = {f"{k['gun']}. Gün | {k['banka']} - {k['aciklama']}": k for k in aktif_krediler}
            sec_ar_etiket = st.selectbox("Arşive Gönder:", list(kredi_sec_arsiv.keys()))
            if st.button("📥 Arşive Al"):
                sec_k = kredi_sec_arsiv[sec_ar_etiket]
                supabase.table("krediler").update({"arsivli": 1}).eq("id", sec_k["id"]).execute()
                st.rerun()
        if arsiv_krediler:
            for ak in arsiv_krediler:
                ac1, ac2 = st.columns([4, 1])
                ac1.write(f"**{ak['gun']}. Gün | {ak['banka']}**")
                if ac2.button("📤 Geri Al", key=f"geri_{ak['id']}"):
                    supabase.table("krediler").update({"arsivli": 0}).eq("id", ak["id"]).execute()
                    st.rerun()

    with tab4:
        loglar = supabase.table("islem_loglari").select("*").order("id", desc=True).limit(20).execute().data
        for lg in loglar:
            zaman = lg["tarih_saat"][:16].replace("T", " ")
            st.text(f"[{zaman}] {lg['kullanici'].split()[0]}: {lg['islem_detayi']}")

    with tab5:
        yeni_sifre = st.text_input("Yeni Şifre:", type="password")
        if st.button("Güncelle"):
            if len(yeni_sifre) >= 4:
                supabase.table("kullanicilar").update({"sifre": yeni_sifre}).eq("kullanici_adi", kullanici).execute()
                st.success("Güncellendi!")
