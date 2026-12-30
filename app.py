import streamlit as st
import pandas as pd
from supabase import create_client
from datetime import datetime, timedelta

st.set_page_config(page_title="Yükselen Soft - Kredi Takip V2.7", layout="wide", page_icon="💳")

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

def ay_etiketi_uzun(ay_kodu):
    yil, ay = ay_kodu.split("-")
    return f"{AY_ISIMLERI[ay]} {yil}"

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

st.markdown("""
<style>
    .block-container { padding-top: 3.1rem !important; padding-bottom: 2rem !important; max-width: 750px; }
    [data-testid="stHorizontalBlock"] { flex-wrap: nowrap !important; align-items: stretch !important; gap: 0.35rem !important; }
    [data-testid="stColumn"] { min-width: 0 !important; display: flex; flex-direction: column; justify-content: center; }
    .stButton > button { height: 38px !important; padding: 0 6px !important; font-weight: 700 !important; border-radius: 8px !important; }
    .midas-scroll {
        display: flex; overflow-x: auto; scroll-snap-type: x mandatory;
        border: 1px solid rgba(128,128,128,0.28); border-radius: 10px;
        background: rgba(128,128,128,0.07); margin-bottom: 6px;
        scrollbar-width: none;
    }
    .midas-scroll::-webkit-scrollbar { display: none; }
    .midas-ana {
        flex: 0 0 100%; scroll-snap-align: start;
        display: flex; justify-content: space-between; align-items: center;
        padding: 10px 12px; box-sizing: border-box;
    }
    .midas-detay {
        flex: 0 0 68%; scroll-snap-align: end;
        background: #1e293b; color: #f8fafc;
        display: flex; justify-content: space-around; align-items: center;
        padding: 8px 10px; border-left: 3px solid #3b82f6; box-sizing: border-box;
    }
    .makara-kutu {
        border: 1px solid rgba(56,189,248,0.45); border-radius: 10px;
        padding: 4px 6px; text-align: center; background: rgba(15,23,42,0.55);
    }
    .makara-kutu button {
        height: 22px !important; min-height: 22px !important; font-size: 10px !important;
        background: transparent !important; border: none !important; color: #94a3b8 !important;
        padding: 0 !important; margin: 0 !important;
    }
    .makara-aktif {
        font-size: 13px; font-weight: 800; color: #38bdf8;
        border-top: 1px solid rgba(56,189,248,0.3); border-bottom: 1px solid rgba(56,189,248,0.3);
        padding: 3px 0; margin: 2px 0;
    }
</style>
""", unsafe_allow_html=True)

if "giris_yapan" not in st.session_state:
    st.session_state.giris_yapan = None

if not st.session_state.giris_yapan and "oturum" in st.query_params:
    kayitli_user = st.query_params["oturum"]
    if kayitli_user in ["Ali Rükneddin Yüksel", "Mehmet Yüksel"]:
        st.session_state.giris_yapan = kayitli_user

if not st.session_state.giris_yapan:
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
    st.markdown("<div style='text-align: center; color: gray; font-size: 12px; margin-top: 15px;'><b>YÜKSELEN SOFT</b> | <i>Ali Rükneddin Yüksel</i> | © 2027 Ver: 2.7</div>", unsafe_allow_html=True)
    st.stop()

kullanici = st.session_state.giris_yapan
simdi = tr_simdi()
bugun_gun = simdi.day
bu_ay_kodu = simdi.strftime("%Y-%m")
if "yonetim_acik" not in st.session_state:
    st.session_state.yonetim_acik = False

# 1. TARİH SAAT GRUBU + EŞİT RENKLİ ÜST BUTONLAR
st.markdown(f"<div style='font-size:11px; color:#94a3b8; margin-bottom:2px;'>📅 {simdi.strftime('%d.%m.%Y')} &nbsp;|&nbsp; 🕒 {simdi.strftime('%H:%M')} (TR)</div>", unsafe_allow_html=True)

top1, top2, top3, top4 = st.columns([2.9, 0.9, 1.2, 0.9])
top1.markdown("<div style='line-height:1.15;'><span style='font-size:10px; color:#38bdf8; font-weight:700;'>KREDİ TAKİP FORMU</span><br><b style='font-size:15px;'>Yükselen Soft (V2.7)</b></div>", unsafe_allow_html=True)
if top2.button("⚙️", help="Ekle / Düzenle / Sil", use_container_width=True, type="secondary"):
    st.session_state.yonetim_acik = not st.session_state.yonetim_acik
    st.rerun()
top3.markdown(f"<div style='height:38px; display:flex; align-items:center; justify-content:center; font-size:12px; font-weight:700; background:rgba(56,189,248,0.15); border:1px solid #38bdf8; color:#e0f2fe; border-radius:8px;'>👤 {kullanici.split()[0]}</div>", unsafe_allow_html=True)
if top4.button("🚪", help="Çıkış Yap", use_container_width=True, type="primary"):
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

# 2. GENEL DURUM KUTUSU
genel_cekilen = sum(float(k["toplam_tutar"]) for k in tum_krediler)
genel_kalan = sum(float(t["tutar"]) for t in tum_taksitler if t["odendi"] == 0)
genel_odenen = genel_cekilen - genel_kalan

st.markdown(f"""
<div style="border:1px solid rgba(148,163,184,0.35); border-radius:10px; padding:8px 12px; margin:6px 0; background:rgba(30,41,59,0.5);">
  <div style="font-size:10px; color:#94a3b8; margin-bottom:4px; font-weight:700; letter-spacing:0.5px;">GENEL DURUM</div>
  <div style="display:flex; justify-content:space-between; font-size:13px;">
    <div><span style="color:#cbd5e1; font-size:11px;">ÇEKİLEN</span><br><b>{para_fmt(genel_cekilen)} ₺</b></div>
    <div style="color:#4ade80;"><span style="font-size:11px;">ÖDENEN</span><br><b>{para_fmt(genel_odenen)} ₺</b></div>
    <div style="color:#f87171;"><span style="font-size:11px;">KALAN</span><br><b>{para_fmt(genel_kalan)} ₺</b></div>
  </div>
</div>
""", unsafe_allow_html=True)

tum_ay_kodlari = sorted(list(set(t["ay_kodu"] for t in tum_taksitler)))
if not tum_ay_kodlari:
    tum_ay_kodlari = ay_uret("2026-10", 24)

if "secili_ay_idx" not in st.session_state:
    st.session_state.secili_ay_idx = tum_ay_kodlari.index(bu_ay_kodu) if bu_ay_kodu in tum_ay_kodlari else 0
st.session_state.secili_ay_idx = max(0, min(st.session_state.secili_ay_idx, len(tum_ay_kodlari) - 1))

idx_cur = st.session_state.secili_ay_idx
secili_ay = tum_ay_kodlari[idx_cur]
onceki_yazi = ay_etiketi_uzun(tum_ay_kodlari[idx_cur - 1]) if idx_cur > 0 else "—"
sonraki_yazi = ay_etiketi_uzun(tum_ay_kodlari[idx_cur + 1]) if idx_cur < len(tum_ay_kodlari) - 1 else "—"

# 3. ORTA BÖLÜM: İÇİNDE DÖNDÜRMELİ MAKARA MENÜ | SAĞDA UYARI KUTUSU
bugunku_odemeler = []
gecmis_kalanlar = []
aktif_id_set = {k["id"]: k for k in aktif_krediler}

for k in aktif_krediler:
    if k["gun"] == bugun_gun:
        t_bugun = taksit_map.get((k["id"], bu_ay_kodu))
        if t_bugun and float(t_bugun["tutar"]) > 0 and t_bugun["odendi"] == 0:
            bugunku_odemeler.append((k, t_bugun))

for t in tum_taksitler:
    if t["kredi_id"] in aktif_id_set and t["odendi"] == 0 and float(t["tutar"]) > 0:
        if t["ay_kodu"] < bu_ay_kodu or (t["ay_kodu"] == bu_ay_kodu and aktif_id_set[t["kredi_id"]]["gun"] < bugun_gun):
            gecmis_kalanlar.append((aktif_id_set[t["kredi_id"]], t))

gecmis_kalanlar.sort(key=lambda x: (x[1]["ay_kodu"], x[0]["gun"]))

mid_sol, mid_sag = st.columns([1.05, 1.35])

with mid_sol:
    st.markdown('<div class="makara-kutu">', unsafe_allow_html=True)
    if idx_cur > 0:
        if st.button(f"▲ {onceki_yazi}", key="mak_up", use_container_width=True):
            st.session_state.secili_ay_idx -= 1
            st.rerun()
    else:
        st.markdown("<div style='font-size:10px; opacity:0.35; padding:2px 0;'>—</div>", unsafe_allow_html=True)

    st.markdown(f'<div class="makara-aktif">{ay_etiketi_uzun(secili_ay)}</div>', unsafe_allow_html=True)

    if idx_cur < len(tum_ay_kodlari) - 1:
        if st.button(f"▼ {sonraki_yazi}", key="mak_dn", use_container_width=True):
            st.session_state.secili_ay_idx += 1
            st.rerun()
    else:
        st.markdown("<div style='font-size:10px; opacity:0.35; padding:2px 0;'>—</div>", unsafe_allow_html=True)
    st.markdown('</div>', unsafe_allow_html=True)

with mid_sag:
    if bugunku_odemeler:
        top_b = sum(float(t["tutar"]) for _, t in bugunku_odemeler)
        st.markdown(f"""
        <div style="border:1px solid #f59e0b; background:rgba(245,158,11,0.16); border-radius:10px; padding:7px 9px; font-size:11px; margin-bottom:4px;">
            <b>🔔 Bugün ({simdi.strftime('%d.%m')}) Ödemesi:</b> <b style="color:#fbbf24;">{para_fmt(top_b)} ₺</b>
        </div>
        """, unsafe_allow_html=True)

    if gecmis_kalanlar:
        ilk_k, ilk_t = gecmis_kalanlar[0]
        top_g = sum(float(t["tutar"]) for _, t in gecmis_kalanlar)
        st.markdown(f"""
        <div style="border:1px solid #ef4444; background:rgba(239,68,68,0.15); border-radius:10px; padding:7px 9px; font-size:11px; margin-bottom:4px;">
            <b>⚠️ Geçmişten Kalan ({len(gecmis_kalanlar)} Adet)</b><br>
            {ilk_k['banka']} ({ay_etiketi(ilk_t['ay_kodu'])}): <b style="color:#f87171;">{para_fmt(top_g)} ₺</b>
        </div>
        """, unsafe_allow_html=True)
        if st.button(f"👉 {ay_etiketi(ilk_t['ay_kodu'])} Ödemesine Git", key="gecmise_git", use_container_width=True):
            st.session_state.secili_ay_idx = tum_ay_kodlari.index(ilk_t["ay_kodu"])
            st.rerun()
    elif not bugunku_odemeler:
        st.markdown(f"""
        <div style="border:1px solid rgba(148,163,184,0.3); background:rgba(30,41,59,0.45); border-radius:10px; padding:10px; font-size:12px;">
            📅 <b>Bugün ({simdi.strftime('%d.%m')})</b><br>
            Gecikmiş veya bugüne ait ödeme bulunmamaktadır.
        </div>
        """, unsafe_allow_html=True)

# 4. ÇERÇEVELİ & YÜKSEK KONTRASTLI AYLIK ÖZET KUTUSU
ay_top = sum(float(t["tutar"]) for t in tum_taksitler if t["ay_kodu"] == secili_ay)
ay_ode = sum(float(t["tutar"]) for t in tum_taksitler if t["ay_kodu"] == secili_ay and t["odendi"] == 1)
ay_kal = ay_top - ay_ode
yuzde = int((ay_ode / ay_top) * 100) if ay_top > 0 else 100

st.markdown(f"""
<div style="border:1px solid rgba(56,189,248,0.45); border-radius:10px; padding:8px 12px; margin:6px 0 8px 0; background:rgba(15,23,42,0.65);">
  <div style="font-size:11px; color:#38bdf8; font-weight:800; margin-bottom:4px; display:flex; justify-content:space-between;">
    <span>📊 {ay_etiketi_uzun(secili_ay)} ÖZETİ</span>
    <span>Tamamlanan: %{yuzde}</span>
  </div>
  <div style="display:flex; justify-content:space-between; font-size:13px; border-top:1px solid rgba(148,163,184,0.2); padding-top:5px;">
    <div style="color:#f8fafc;"><span style="font-size:10px; color:#94a3b8;">TOPLAM</span><br><b>{para_fmt(ay_top)} ₺</b></div>
    <div style="color:#4ade80;"><span style="font-size:10px; color:#86efac;">ÖDENEN</span><br><b>{para_fmt(ay_ode)} ₺</b></div>
    <div style="color:#f87171;"><span style="font-size:10px; color:#fca5a5;">KALAN</span><br><b>{para_fmt(ay_kal)} ₺</b></div>
  </div>
</div>
""", unsafe_allow_html=True)
# 5. ÖDEME YAPILACAKLAR (MİDAS TARZI SOLA KAYDIRMALI SATIRLAR)
bekleyen_listesi = []
odenen_listesi = []
kapanan_listesi = []

for k in aktif_krediler:
    tum_k_taksitler = [t for t in tum_taksitler if t["kredi_id"] == k["id"] and float(t["tutar"]) > 0]
    k_taksitler = [t for t in tum_k_taksitler if t["odendi"] == 0]
    k_kalan_tutar = sum(float(t["tutar"]) for t in k_taksitler)
    k_kalan_adet = len(k_taksitler)
    if k_kalan_tutar == 0:
        ort_taksit = (float(tum_k_taksitler[0]["tutar"]) if tum_k_taksitler else 0.0)
        top_odenen = float(k["toplam_tutar"]) if float(k["toplam_tutar"]) > 0 else sum(float(t["tutar"]) for t in tum_k_taksitler)
        top_adet = round(top_odenen / ort_taksit) if ort_taksit > 0 else len(tum_k_taksitler)
        kapanan_listesi.append((k, top_adet, ort_taksit, top_odenen))
        continue
    t_obj = taksit_map.get((k["id"], secili_ay))
    tutar = float(t_obj["tutar"]) if t_obj else 0.0
    if tutar > 0:
        if t_obj["odendi"] == 0:
            bekleyen_listesi.append((k, t_obj, tutar, k_kalan_tutar, k_kalan_adet))
        else:
            odenen_listesi.append((k, t_obj, tutar, k_kalan_tutar, k_kalan_adet))

st.markdown(f"**🔴 {ay_etiketi_uzun(secili_ay)} — Ödeme Yapılacaklar ({len(bekleyen_listesi)})** <span style='font-size:11px; opacity:0.65;'>(Detay için sola kaydırın 👈)</span>", unsafe_allow_html=True)

if bekleyen_listesi:
    for k, t_obj, tutar, k_kalan_tutar, k_kalan_adet in bekleyen_listesi:
        r1, r2 = st.columns([3.6, 1])
        r1.markdown(f"""
        <div class="midas-scroll">
            <div class="midas-ana">
                <div style="display:flex; align-items:center; gap:8px;">
                    <span style="font-size:16px; font-weight:800; color:#38bdf8; min-width:24px;">{k['gun']}</span>
                    <div style="line-height:1.2;">
                        <b style="font-size:13px;">{k['banka']}</b><br>
                        <span style="font-size:10px; opacity:0.75;">{k['aciklama']}</span>
                    </div>
                </div>
                <div style="text-align:right; white-space:nowrap;">
                    <b style="font-size:14px; color:#f87171;">{para_fmt(tutar)} ₺</b><br>
                    <span style="font-size:10px; opacity:0.6;">◀ Sola kaydır</span>
                </div>
            </div>
            <div class="midas-detay">
                <div style="text-align:center;"><span style="font-size:10px; opacity:0.8;">KALAN TAKSİT</span><br><b>{k_kalan_adet} Ay</b></div>
                <div style="text-align:center;"><span style="font-size:10px; opacity:0.8;">KALAN TUTAR</span><br><b style="color:#fbbf24;">{para_fmt(k_kalan_tutar)} ₺</b></div>
            </div>
        </div>
        """, unsafe_allow_html=True)
        if r2.button("ÖDE", key=f"ode_btn_{t_obj['id']}", use_container_width=True, type="primary"):
            supabase.table("taksitler").update({"odendi": 1}).eq("id", t_obj["id"]).execute()
            log_ekle(kullanici, f"{k['banka']} ({ay_etiketi(secili_ay)}) ÖDENDİ.")
            st.rerun()
else:
    st.success(f"🎉 {ay_etiketi_uzun(secili_ay)} ayı için bekleyen ödeme kalmadı!")

# 6. YAPILAN ÖDEMELER (ALTA AÇILIR MENÜ)
odenen_toplam_tutar = sum(x[2] for x in odenen_listesi)
with st.expander(f"✅ YAPILAN ÖDEMELER ({len(odenen_listesi)} Kredi — {para_fmt(odenen_toplam_tutar)} ₺ Ödendi)", expanded=False):
    if odenen_listesi:
        for k, t_obj, tutar, k_kalan_tutar, k_kalan_adet in odenen_listesi:
            oc1, oc2 = st.columns([3.5, 1])
            oc1.markdown(f"<div style='font-size:12px; padding:4px 0; border-bottom:1px solid rgba(128,128,128,0.2);'><b>{k['gun']}. Gün | {k['banka']}</b> — <span style='color:#4ade80; font-weight:bold;'>{para_fmt(tutar)} ₺</span><br><span style='font-size:10px; opacity:0.75;'>{k['aciklama']} (Kalan: {k_kalan_adet} Ay / {para_fmt(k_kalan_tutar)} ₺)</span></div>", unsafe_allow_html=True)
            if oc2.button("↩️", key=f"geri_{t_obj['id']}", help="Ödemeyi Geri Al", use_container_width=True):
                supabase.table("taksitler").update({"odendi": 0}).eq("id", t_obj["id"]).execute()
                log_ekle(kullanici, f"{k['banka']} ({ay_etiketi(secili_ay)}) geri alındı.")
                st.rerun()
    else:
        st.caption("Bu ay henüz ödenmiş taksit bulunmuyor.")

# 7. HESABI KAPANAN KREDİLER
with st.expander(f"🏁 HESABI KAPANAN KREDİLER ({len(kapanan_listesi)} Kredi)", expanded=False):
    if kapanan_listesi:
        for k, top_adet, ort_taksit, top_odenen in kapanan_listesi:
            st.markdown(f"""
            <div style='background:rgba(34,197,94,0.12); border-left:3px solid #22c55e; padding:7px 10px; margin-bottom:6px; border-radius:6px; display:flex; justify-content:space-between; align-items:center;'>
                <div style='line-height:1.25;'>
                    <b style='font-size:12px;'>✅ {k['gun']}. Gün | {k['banka']}</b><br>
                    <span style='font-size:10px; opacity:0.8;'>{k['aciklama']}</span>
                </div>
                <div style='text-align:right; font-size:11px; line-height:1.25; background:rgba(15,23,42,0.45); padding:4px 8px; border-radius:6px; border:1px solid rgba(34,197,94,0.3);'>
                    <span style='color:#86efac;'>{top_adet} Taksit × {para_fmt(ort_taksit)} ₺</span><br>
                    <b style='color:#4ade80;'>Top: {para_fmt(top_odenen)} ₺</b>
                </div>
            </div>
            """, unsafe_allow_html=True)
    else:
        st.caption("Henüz borcu tamamen biten kredi bulunmuyor.")

# 8. YÖNETİM PANELİ
if st.session_state.yonetim_acik:
    st.divider()
    st.markdown("#### ⚙️ Kredi Ekle / Düzenle / Sil & Yönetim")
    tab1, tab2, tab3, tab4, tab5 = st.tabs(["➕ Yeni", "✏️ Düzenle/Sil", f"📁 Arşiv({len(arsiv_krediler)})", "📜 Geçmiş", "🔑 Şifre"])
    with tab1:
        with st.form("yeni_kredi_form"):
            y_gun = st.number_input("Ödeme Günü", min_value=1, max_value=31, value=15)
            y_banka = st.text_input("Banka Adı").upper()
            y_aciklama = st.text_input("Açıklama").upper()
            y_toplam = st.number_input("Toplam Tutar", min_value=0.0, step=1000.0)
            y_aylik = st.number_input("Aylık Taksit", min_value=0.0, step=100.0)
            y_vade = st.number_input("Taksit Sayısı (Ay)", min_value=1, max_value=60, value=12)
            y_baslangic = st.selectbox("Başlangıç Ayı", tum_ay_kodlari, format_func=ay_etiketi_uzun)
            if st.form_submit_button("Krediyi Kaydet", type="primary", use_container_width=True):
                res = supabase.table("krediler").insert({"gun": y_gun, "banka": y_banka, "aciklama": y_aciklama, "toplam_tutar": y_toplam, "arsivli": 0}).execute()
                yk_id = res.data[0]["id"]
                yeni_aylar = ay_uret(y_baslangic, y_vade)
                supabase.table("taksitler").insert([{"kredi_id": yk_id, "ay_kodu": a, "tutar": y_aylik, "odendi": 0} for a in yeni_aylar]).execute()
                log_ekle(kullanici, f"Yeni kredi: {y_banka} - {y_aciklama}")
                st.success("Kredi eklendi!")
                st.rerun()

    with tab2:
        if tum_krediler:
            kredi_sec_duzenle = {f"{k['gun']}. Gün | {k['banka']} - {k['aciklama']}": k for k in tum_krediler}
            sec_duz_etiket = st.selectbox("Kredi Seç:", list(kredi_sec_duzenle.keys()))
            sec_k_duz = kredi_sec_duzenle[sec_duz_etiket]
            with st.form("kredi_guncelle_form"):
                yeni_gun = st.number_input("Gün", min_value=1, max_value=31, value=int(sec_k_duz["gun"]))
                yeni_banka = st.text_input("Banka", value=sec_k_duz["banka"]).upper()
                yeni_aciklama = st.text_input("Açıklama", value=sec_k_duz["aciklama"]).upper()
                yeni_toplam = st.number_input("Toplam", min_value=0.0, value=float(sec_k_duz["toplam_tutar"]), step=1000.0)
                if st.form_submit_button("Bilgileri Güncelle", type="primary", use_container_width=True):
                    supabase.table("krediler").update({"gun": yeni_gun, "banka": yeni_banka, "aciklama": yeni_aciklama, "toplam_tutar": yeni_toplam}).eq("id", sec_k_duz["id"]).execute()
                    log_ekle(kullanici, f"Güncellendi: {yeni_banka}")
                    st.rerun()

            kredi_taksitleri = sorted([t for t in tum_taksitler if t["kredi_id"] == sec_k_duz["id"]], key=lambda x: x["ay_kodu"])
            if kredi_taksitleri:
                sec_taksit = st.selectbox("Taksit Ayı:", kredi_taksitleri, format_func=lambda t: f"{ay_etiketi_uzun(t['ay_kodu'])} ({para_fmt(t['tutar'])} ₺)")
                yeni_taksit_tutar = st.number_input("Yeni Tutar:", min_value=0.0, value=float(sec_taksit["tutar"]), step=100.0)
                if st.button("Taksit Tutarını Kaydet", use_container_width=True):
                    supabase.table("taksitler").update({"tutar": yeni_taksit_tutar}).eq("id", sec_taksit["id"]).execute()
                    log_ekle(kullanici, f"{sec_k_duz['banka']} ({ay_etiketi(sec_taksit['ay_kodu'])}) tutar değişti.")
                    st.rerun()

            sil_onay = st.checkbox("Kalıcı silmeyi onayla")
            if st.button("🗑️ Krediyi Sil", disabled=not sil_onay, use_container_width=True):
                supabase.table("taksitler").delete().eq("kredi_id", sec_k_duz["id"]).execute()
                supabase.table("krediler").delete().eq("id", sec_k_duz["id"]).execute()
                log_ekle(kullanici, f"Silindi: {sec_k_duz['banka']}")
                st.rerun()

    with tab3:
        if aktif_krediler:
            kredi_sec_arsiv = {f"{k['gun']}. Gün | {k['banka']} - {k['aciklama']}": k for k in aktif_krediler}
            sec_ar_etiket = st.selectbox("Arşive Gönder:", list(kredi_sec_arsiv.keys()))
            if st.button("📥 Arşive Al", use_container_width=True):
                sec_k = kredi_sec_arsiv[sec_ar_etiket]
                supabase.table("krediler").update({"arsivli": 1}).eq("id", sec_k["id"]).execute()
                st.rerun()
        if arsiv_krediler:
            for ak in arsiv_krediler:
                ac1, ac2 = st.columns([3, 1])
                ac1.write(f"**{ak['gun']}. Gün | {ak['banka']}**")
                if ac2.button("📤", key=f"geri_{ak['id']}"):
                    supabase.table("krediler").update({"arsivli": 0}).eq("id", ak["id"]).execute()
                    st.rerun()

    with tab4:
        loglar = supabase.table("islem_loglari").select("*").order("id", desc=True).limit(20).execute().data
        for lg in loglar:
            zaman = lg["tarih_saat"][:16].replace("T", " ")
            st.text(f"[{zaman}] {lg['kullanici'].split()[0]}: {lg['islem_detayi']}")

    with tab5:
        yeni_sifre = st.text_input("Yeni Şifre:", type="password")
        if st.button("Şifreyi Güncelle", use_container_width=True):
            if len(yeni_sifre) >= 4:
                supabase.table("kullanicilar").update({"sifre": yeni_sifre}).eq("kullanici_adi", kullanici).execute()
                st.success("Güncellendi!")
