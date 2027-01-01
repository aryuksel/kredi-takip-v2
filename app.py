import streamlit as st
import pandas as pd
from supabase import create_client
from datetime import datetime, timedelta
import io
from fpdf import FPDF

st.set_page_config(page_title="Yükselen Soft - Kredi Takip V3.5", layout="wide", page_icon="💳")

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

if "tema" not in st.session_state:
    st.session_state.tema = "koyu"
if "kalan_detay_acik" not in st.session_state:
    st.session_state.kalan_detay_acik = False
if "yonetim_acik" not in st.session_state:
    st.session_state.yonetim_acik = False

koyu_mu = (st.session_state.tema == "koyu")

# Tema Renk Paleti (Gündüz & Gece Tam Uyumlu)
bg_ana = "#0f172a" if koyu_mu else "#f1f5f9"
txt_ana = "#f8fafc" if koyu_mu else "#0f172a"
txt_alt = "#94a3b8" if koyu_mu else "#334155"
kart_bg = "#1e293b" if koyu_mu else "#ffffff"
kart_border = "#334155" if koyu_mu else "#cbd5e1"
yesil_renk = "#4ade80" if koyu_mu else "#15803d"
kirmizi_renk = "#f87171" if koyu_mu else "#dc2626"
mavi_renk = "#38bdf8" if koyu_mu else "#0284c7"
input_bg = "#1e293b" if koyu_mu else "#ffffff"

st.markdown(f"""
<style>
    .stApp {{ background-color: {bg_ana} !important; color: {txt_ana} !important; }}
    .block-container {{ padding-top: 3.1rem !important; padding-bottom: 2rem !important; max-width: 750px; }}
    [data-testid="stHorizontalBlock"] {{ flex-wrap: nowrap !important; align-items: stretch !important; gap: 0.35rem !important; }}
    [data-testid="stColumn"] {{ min-width: 0 !important; display: flex; flex-direction: column; justify-content: center; }}
    
    /* Gündüz/Gece Form Etiketleri, Sekmeler ve Input Kutuları Tam Kontrast */
    label, label p, .stTabs [data-baseweb="tab"], [data-testid="stExpander"] summary p {{
        color: {txt_ana} !important; font-weight: 600 !important;
    }}
    input, [data-baseweb="select"] > div {{
        background-color: {input_bg} !important; color: {txt_ana} !important; border-color: {kart_border} !important;
    }}
    .stButton > button {{ height: 38px !important; padding: 0 6px !important; font-weight: 700 !important; border-radius: 8px !important; }}
    
    .midas-scroll {{
        display: flex; overflow-x: auto; scroll-snap-type: x mandatory;
        border: 1px solid {kart_border}; border-radius: 10px;
        background: {kart_bg}; margin-bottom: 6px; scrollbar-width: none;
    }}
    .midas-scroll::-webkit-scrollbar {{ display: none; }}
    .midas-ana {{
        flex: 0 0 100%; scroll-snap-align: start;
        display: flex; justify-content: space-between; align-items: center;
        padding: 10px 12px; box-sizing: border-box; color: {txt_ana};
    }}
    .midas-detay {{
        flex: 0 0 68%; scroll-snap-align: end;
        background: #1e293b; color: #f8fafc;
        display: flex; justify-content: space-around; align-items: center;
        padding: 8px 10px; border-left: 3px solid #3b82f6; box-sizing: border-box;
    }}
    /* Kaydırmalı (Scroll) Makara Ay Kutusu */
    .makara-scroll-kutu {{
        height: 122px; overflow-y: auto; scroll-snap-type: y mandatory;
        border: 1px solid {mavi_renk}; border-radius: 10px; background: {kart_bg};
        padding: 4px; text-align: center;
    }}
    .makara-scroll-kutu a {{
        display: block; scroll-snap-align: center; text-decoration: none !important;
        padding: 6px 4px; margin: 2px 0; border-radius: 6px;
        font-size: 12px; color: {txt_alt} !important; font-weight: 600;
    }}
    .makara-scroll-kutu a.aktif-ay {{
        font-size: 15px !important; font-weight: 900 !important;
        color: {mavi_renk} !important; background: rgba(56,189,248,0.16);
        border-top: 1px solid {mavi_renk}; border-bottom: 1px solid {mavi_renk};
    }}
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
    st.markdown("<div style='text-align: center; color: gray; font-size: 12px; margin-top: 15px;'><b>YÜKSELEN SOFT</b> | <i>Ali Rükneddin Yüksel</i> | © 2027 Ver: 2.8</div>", unsafe_allow_html=True)
    st.stop()

kullanici = st.session_state.giris_yapan
simdi = tr_simdi()
bugun_gun = simdi.day
bu_ay_kodu = simdi.strftime("%Y-%m")

# 1. TARİH SAAT GRUBU + EŞİT RENKLİ ÜST BUTONLAR
st.markdown(f"<div style='font-size:11px; color:{txt_alt}; margin-bottom:2px;'>📅 {simdi.strftime('%d.%m.%Y')} &nbsp;|&nbsp; 🕒 {simdi.strftime('%H:%M')} (TR)</div>", unsafe_allow_html=True)

top1, top2, top3, top4 = st.columns([2.9, 0.9, 1.2, 0.9])
top1.markdown(f"<div style='line-height:1.15;'><span style='font-size:10px; color:{mavi_renk}; font-weight:700;'>KREDİ TAKİP FORMU</span><br><b style='font-size:15px; color:{txt_ana};'>Yükselen Soft (V3.5)</b></div>", unsafe_allow_html=True)
if top2.button("⚙️", help="Ayarlar / Tema / Ekle / Sil", use_container_width=True, type="secondary"):
    st.session_state.yonetim_acik = not st.session_state.yonetim_acik
    st.rerun()
top3.markdown(f"<div style='height:38px; display:flex; align-items:center; justify-content:center; font-size:12px; font-weight:700; background:rgba(56,189,248,0.16); border:1px solid {mavi_renk}; color:{txt_ana}; border-radius:8px;'>👤 {kullanici.split()[0]}</div>", unsafe_allow_html=True)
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

# Tek dokunuşla Ödeme Geri Alma (Satır içi ↩️ linki için)
if "geri" in st.query_params:
    geri_id = int(st.query_params["geri"])
    supabase.table("taksitler").update({"odendi": 0}).eq("id", geri_id).execute()
    log_ekle(kullanici, f"Taksit ödemesi geri alındı (ID: {geri_id}).")
    del st.query_params["geri"]
    st.rerun()

if "detay" in st.query_params:
    st.session_state.kalan_detay_acik = (st.query_params["detay"] == "1")
if "yapilan" not in st.session_state:
    st.session_state.yapilan_acik = False
if "kapanan" not in st.session_state:
    st.session_state.kapanan_acik = False
if "yapilan" in st.query_params:
    st.session_state.yapilan_acik = (st.query_params["yapilan"] == "1")
if "kapanan" in st.query_params:
    st.session_state.kapanan_acik = (st.query_params["kapanan"] == "1")

tum_ay_kodlari = sorted(list(set(t["ay_kodu"] for t in tum_taksitler)))
if not tum_ay_kodlari:
    tum_ay_kodlari = ay_uret("2026-10", 24)

if "ay" in st.query_params and st.query_params["ay"] in tum_ay_kodlari:
    st.session_state.secili_ay_idx = tum_ay_kodlari.index(st.query_params["ay"])

if "secili_ay_idx" not in st.session_state:
    st.session_state.secili_ay_idx = tum_ay_kodlari.index(bu_ay_kodu) if bu_ay_kodu in tum_ay_kodlari else 0
st.session_state.secili_ay_idx = max(0, min(st.session_state.secili_ay_idx, len(tum_ay_kodlari) - 1))

idx_cur = st.session_state.secili_ay_idx
secili_ay = tum_ay_kodlari[idx_cur]

oturum_q = f"oturum={kullanici}&" if "oturum" in st.query_params else ""
ay_q = f"ay={secili_ay}&"
detay_state_q = f"detay={'1' if st.session_state.kalan_detay_acik else '0'}&"
yap_state_q = f"yapilan={'1' if st.session_state.yapilan_acik else '0'}&"
kap_state_q = f"kapanan={'1' if st.session_state.kapanan_acik else '0'}&"

# 2. ESAS ŞABLON - 1: GENEL DURUM (R2 KÖŞE + BİTİŞİK AÇILAN KAYMALI TABLO)
genel_cekilen = sum(float(k["toplam_tutar"]) for k in tum_krediler)
genel_kalan = sum(float(t["tutar"]) for t in tum_taksitler if t["odendi"] == 0)
genel_odenen = genel_cekilen - genel_kalan

yeni_detay_val = "0" if st.session_state.kalan_detay_acik else "1"
btn_etiket = "✖️ Detayı<br>Kapat" if st.session_state.kalan_detay_acik else "📊 Detay<br>İçin Dokun"

genel_detay_html = ""
if st.session_state.kalan_detay_acik:
    aktif_id_ler = {k["id"] for k in aktif_krediler}
    ay_ozet_dict = {}
    for t in tum_taksitler:
        if t["kredi_id"] in aktif_id_ler and t["odendi"] == 0 and float(t["tutar"]) > 0:
            ak = t["ay_kodu"]
            if ak not in ay_ozet_dict:
                ay_ozet_dict[ak] = {"adet": 0, "tutar": 0.0}
            ay_ozet_dict[ak]["adet"] += 1
            ay_ozet_dict[ak]["tutar"] += float(t["tutar"])

    satirlar_html = ""
    for ak in sorted(ay_ozet_dict.keys()):
        bilgi = ay_ozet_dict[ak]
        satirlar_html += f'<div style="display:flex; justify-content:space-between; padding:7px 10px; border-bottom:1px solid {kart_border}; font-size:12px; color:{txt_ana};"><span style="width:42%; font-weight:700;">{ay_etiketi_uzun(ak)}</span><span style="width:26%; text-align:center; color:{mavi_renk}; font-weight:700;">{bilgi["adet"]} Kredi</span><span style="width:32%; text-align:right; color:{kirmizi_renk}; font-weight:700;">{para_fmt(bilgi["tutar"])} ₺</span></div>'
    if not satirlar_html:
        satirlar_html = f"<div style='padding:12px; text-align:center; color:{yesil_renk};'>Tüm taksitler ödenmiş!</div>"

    genel_detay_html = f'<div style="border-top:1px solid {mavi_renk};"><div style="background:rgba(56,189,248,0.18); padding:6px 10px; display:flex; justify-content:space-between; font-size:11px; font-weight:800; color:{mavi_renk}; border-bottom:1px solid {kart_border};"><span style="width:42%;">KREDİ AYI</span><span style="width:26%; text-align:center;">KREDİ SAYISI</span><span style="width:32%; text-align:right;">TOPLAM</span></div><div style="max-height:310px; overflow-y:auto;">{satirlar_html}</div></div>'

st.markdown(f"""
<div style="border:1px solid {kart_border}; border-radius:2px; background:{kart_bg}; overflow:hidden; margin-bottom:8px;">
    <div style="display:flex; align-items:stretch;">
        <div style="flex:1; padding:8px 11px; display:flex; flex-direction:column; justify-content:center;">
            <div style="font-size:10px; color:{txt_alt}; font-weight:800; letter-spacing:0.6px; margin-bottom:4px;">GENEL DURUM</div>
            <div style="display:flex; justify-content:space-between; align-items:baseline;">
                <div style="color:{txt_ana};"><span style="font-size:10px; color:{txt_alt};">ÇEKİLEN</span><br><b style="font-size:15px;">{para_fmt(genel_cekilen)} ₺</b></div>
                <div style="color:{yesil_renk};"><span style="font-size:10px; color:{txt_alt};">ÖDENEN</span><br><b style="font-size:15px;">{para_fmt(genel_odenen)} ₺</b></div>
                <div style="color:{kirmizi_renk};"><span style="font-size:10px; color:{txt_alt};">KALAN</span><br><b style="font-size:16px;">{para_fmt(genel_kalan)} ₺</b></div>
            </div>
        </div>
        <a href="?{oturum_q}{ay_q}{yap_state_q}{kap_state_q}detay={yeni_detay_val}" target="_self" style="width:84px; background:rgba(56,189,248,0.16); border-left:1px solid {mavi_renk}; color:{mavi_renk}; text-decoration:none; display:flex; flex-direction:column; align-items:center; justify-content:center; text-align:center; font-size:11px; font-weight:800; line-height:1.25; padding:4px;">
            {btn_etiket}
        </a>
    </div>
    {genel_detay_html}
</div>
""", unsafe_allow_html=True)
# 3. ORTA BÖLÜM: BAŞLIKLI MAKARA + EŞİT YÜKSEKLİKTE BUGÜN KUTUSU (R2 KÖŞE)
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

mid_sol, mid_sag = st.columns([1.05, 1.35], gap="small")

with mid_sol:
    bas_mak = max(0, idx_cur - 1)
    sirali_makara = tum_ay_kodlari[bas_mak:] + tum_ay_kodlari[:bas_mak]
    makara_html = f"""
    <div style="border:1px solid {mavi_renk}; border-radius:2px; background:{kart_bg}; overflow:hidden; height:148px; display:flex; flex-direction:column; box-sizing:border-box;">
        <div style="background:rgba(56,189,248,0.18); color:{mavi_renk}; font-size:10px; font-weight:800; text-align:center; padding:5px 4px; border-bottom:1px solid {mavi_renk}; letter-spacing:0.4px;">
            İŞLEM AYINI SEÇİNİZ
        </div>
        <div style="flex:1; overflow-y:auto; scroll-snap-type:y mandatory; padding:3px 4px; text-align:center;">
    """
    for ak in sirali_makara:
        if ak == secili_ay:
            makara_html += f'<a href="?{oturum_q}{detay_state_q}{yap_state_q}{kap_state_q}ay={ak}" target="_self" style="display:block; scroll-snap-align:center; text-decoration:none; padding:5px 4px; margin:2px 0; border-radius:2px; font-size:15px; font-weight:900; color:{mavi_renk}; background:rgba(56,189,248,0.16); border-top:1px solid {mavi_renk}; border-bottom:1px solid {mavi_renk};">{ay_etiketi_uzun(ak)}</a>'
        else:
            makara_html += f'<a href="?{oturum_q}{detay_state_q}{yap_state_q}{kap_state_q}ay={ak}" target="_self" style="display:block; scroll-snap-align:center; text-decoration:none; padding:5px 4px; margin:2px 0; border-radius:2px; font-size:12px; font-weight:600; color:{txt_alt};">{ay_etiketi_uzun(ak)}</a>'
    makara_html += "</div></div>"
    st.markdown(makara_html, unsafe_allow_html=True)

with mid_sag:
    notlar_html = ""
    if bugunku_odemeler:
        for k, t in bugunku_odemeler:
            notlar_html += f"<div style='padding:5px 7px; margin-bottom:5px; border-left:3px solid #f59e0b; background:rgba(245,158,11,0.15); border-radius:2px; font-size:11px;'>🔔 <b>Bugün:</b> {k['banka']} — <b style='color:#fbbf24;'>{para_fmt(t['tutar'])} ₺</b></div>"
    if gecmis_kalanlar:
        for gk, gt in gecmis_kalanlar:
            notlar_html += f"<div style='padding:5px 7px; margin-bottom:5px; border-left:3px solid {kirmizi_renk}; background:rgba(239,68,68,0.15); border-radius:2px; font-size:11px;'>⚠️ <b>Geciken ({ay_etiketi(gt['ay_kodu'])}):</b> {gk['banka']} — <b style='color:{kirmizi_renk};'>{para_fmt(gt['tutar'])} ₺</b></div>"
    if not notlar_html:
        notlar_html = f"<div style='padding:26px 8px; text-align:center; font-size:12px; color:{txt_alt};'>Gecikmiş veya bugüne ait ödeme bulunmamaktadır.</div>"

    st.markdown(f"""
    <div style="border:1px solid {kart_border}; border-radius:2px; background:{kart_bg}; overflow:hidden; height:148px; display:flex; flex-direction:column; box-sizing:border-box;">
        <div style="background:rgba(148,163,184,0.14); color:{txt_ana}; font-size:10px; font-weight:800; text-align:center; padding:5px 4px; border-bottom:1px solid {kart_border}; letter-spacing:0.4px;">
            📅 BUGÜN ({simdi.strftime('%d.%m.%Y')})
        </div>
        <div style="flex:1; overflow-y:auto; padding:6px 8px; color:{txt_ana};">
            {notlar_html}
        </div>
    </div>
    """, unsafe_allow_html=True)
    if gecmis_kalanlar:
        ilk_t = gecmis_kalanlar[0][1]
        if st.button(f"👉 {ay_etiketi(ilk_t['ay_kodu'])} Ödemesine Git", key="gecmise_git", use_container_width=True):
            st.session_state.secili_ay_idx = tum_ay_kodlari.index(ilk_t["ay_kodu"])
            st.rerun()

# 4. AYLIK ÖZET KUTUSU (R2 KÖŞE)
ay_top = sum(float(t["tutar"]) for t in tum_taksitler if t["ay_kodu"] == secili_ay)
ay_ode = sum(float(t["tutar"]) for t in tum_taksitler if t["ay_kodu"] == secili_ay and t["odendi"] == 1)
ay_kal = ay_top - ay_ode
yuzde = int((ay_ode / ay_top) * 100) if ay_top > 0 else 100

st.markdown(f"""
<div style="border:1px solid {mavi_renk}; border-radius:2px; padding:8px 12px; margin:6px 0 8px 0; background:{kart_bg};">
  <div style="font-size:11px; color:{mavi_renk}; font-weight:800; margin-bottom:4px; display:flex; justify-content:space-between;">
    <span>📊 {ay_etiketi_uzun(secili_ay)} ÖZETİ</span>
    <span>Tamamlanan: %{yuzde}</span>
  </div>
  <div style="display:flex; justify-content:space-between; font-size:13px; border-top:1px solid {kart_border}; padding-top:5px;">
    <div style="color:{txt_ana};"><span style="font-size:10px; color:{txt_alt};">TOPLAM</span><br><b>{para_fmt(ay_top)} ₺</b></div>
    <div style="color:{yesil_renk};"><span style="font-size:10px; color:{txt_alt};">ÖDENEN</span><br><b>{para_fmt(ay_ode)} ₺</b></div>
    <div style="color:{kirmizi_renk};"><span style="font-size:10px; color:{txt_alt};">KALAN</span><br><b>{para_fmt(ay_kal)} ₺</b></div>
  </div>
</div>
""", unsafe_allow_html=True)

# 5. ÖDEME YAPILACAKLAR
bekleyen_listesi = []
odenen_listesi = []
kapanan_listesi = []

for k in aktif_krediler:
    tum_k_taksitler = [t for t in tum_taksitler if t["kredi_id"] == k["id"] and float(t["tutar"]) > 0]
    k_taksitler = [t for t in tum_k_taksitler if t["odendi"] == 0]
    k_kalan_tutar = sum(float(t["tutar"]) for t in k_taksitler)
    k_kalan_adet = len(k_taksitler)
    if k_kalan_tutar == 0:
        ort_taksit = float(tum_k_taksitler[0]["tutar"]) if tum_k_taksitler else 0.0
        cekilen = float(k["toplam_tutar"])
        if ort_taksit > 0 and cekilen >= ort_taksit:
            gercek_adet = round(cekilen / ort_taksit)
            gercek_toplam = gercek_adet * ort_taksit
        else:
            gercek_adet = len(tum_k_taksitler)
            gercek_toplam = sum(float(t["tutar"]) for t in tum_k_taksitler)
        kapanan_listesi.append((k, gercek_adet, ort_taksit, gercek_toplam))
        continue
    t_obj = taksit_map.get((k["id"], secili_ay))
    tutar = float(t_obj["tutar"]) if t_obj else 0.0
    if tutar > 0:
        if t_obj["odendi"] == 0:
            bekleyen_listesi.append((k, t_obj, tutar, k_kalan_tutar, k_kalan_adet))
        else:
            odenen_listesi.append((k, t_obj, tutar, k_kalan_tutar, k_kalan_adet))

st.markdown(f"<div style='font-weight:700; color:{txt_ana}; margin-bottom:4px;'>🔴 {ay_etiketi_uzun(secili_ay)} — Ödeme Yapılacaklar ({len(bekleyen_listesi)}) <span style='font-size:11px; color:{txt_alt};'>(Detay için sola kaydırın 👈)</span></div>", unsafe_allow_html=True)

if bekleyen_listesi:
    for k, t_obj, tutar, k_kalan_tutar, k_kalan_adet in bekleyen_listesi:
        r1, r2 = st.columns([3.6, 1])
        r1.markdown(f"""
        <div class="midas-scroll" style="border-radius:2px;">
            <div class="midas-ana">
                <div style="display:flex; align-items:center; gap:8px;">
                    <span style="font-size:16px; font-weight:800; color:{mavi_renk}; min-width:24px;">{k['gun']}</span>
                    <div style="line-height:1.2;">
                        <b style="font-size:13px;">{k['banka']}</b><br>
                        <span style="font-size:10px; color:{txt_alt};">{k['aciklama']}</span>
                    </div>
                </div>
                <div style="text-align:right; white-space:nowrap;">
                    <b style="font-size:14px; color:{kirmizi_renk};">{para_fmt(tutar)} ₺</b><br>
                    <span style="font-size:10px; color:{txt_alt};">◀ Sola kaydır</span>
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

# 6. ESAS ŞABLON - 2: YAPILAN ÖDEMELER (R2 KÖŞE + BİTİŞİK AÇILAN KAYMALI LİSTE + SATIR İÇİ ↩️)
odenen_toplam_tutar = sum(x[2] for x in odenen_listesi)
yeni_yap_val = "0" if st.session_state.yapilan_acik else "1"
btn_yap_txt = "✖️ Detayı<br>Kapat" if st.session_state.yapilan_acik else "📋 Detay<br>İçin Dokun"

yapilan_detay_html = ""
if st.session_state.yapilan_acik:
    if odenen_listesi:
        rows_yap = ""
        for k, t_obj, tutar, k_kalan_tutar, k_kalan_adet in odenen_listesi:
            rows_yap += f'<div style="display:flex; justify-content:space-between; align-items:center; padding:7px 10px; border-bottom:1px solid {kart_border};"><div style="line-height:1.25; color:{txt_ana}; flex:1;"><b style="font-size:12px;">✅ {k["gun"]}. Gün | {k["banka"]}</b><br><span style="font-size:10px; color:{txt_alt};">{k["aciklama"]} (Kalan: {k_kalan_adet} Ay)</span></div><div style="text-align:right; margin-right:10px;"><b style="font-size:13px; color:{yesil_renk};">{para_fmt(tutar)} ₺</b></div><a href="?{oturum_q}{ay_q}{detay_state_q}{yap_state_q}{kap_state_q}geri={t_obj["id"]}" target="_self" title="Ödemeyi Geri Al" style="background:rgba(239,68,68,0.16); border:1px solid {kirmizi_renk}; color:{kirmizi_renk}; border-radius:2px; padding:4px 8px; text-decoration:none; font-size:12px; font-weight:800;">↩️</a></div>'
        yapilan_detay_html = f'<div style="border-top:1px solid {yesil_renk}; max-height:260px; overflow-y:auto;">{rows_yap}</div>'
    else:
        yapilan_detay_html = f'<div style="border-top:1px solid {kart_border}; padding:10px; text-align:center; font-size:12px; color:{txt_alt};">Bu ay henüz ödenmiş taksit bulunmuyor.</div>'

st.markdown(f"""
<div style="border:1px solid {kart_border}; border-radius:2px; background:{kart_bg}; overflow:hidden; margin-top:8px; margin-bottom:6px;">
    <div style="display:flex; align-items:stretch;">
        <div style="flex:1; padding:8px 12px; display:flex; justify-content:space-between; align-items:center;">
            <div style="line-height:1.2;">
                <span style="font-size:12px; font-weight:800; color:{txt_ana};">✅ YAPILAN ÖDEMELER</span><br>
                <span style="font-size:10px; color:{txt_alt};">({len(odenen_listesi)} Kredi Ödendi)</span>
            </div>
            <b style="font-size:15px; color:{yesil_renk};">{para_fmt(odenen_toplam_tutar)} ₺</b>
        </div>
        <a href="?{oturum_q}{ay_q}{detay_state_q}{kap_state_q}yapilan={yeni_yap_val}" target="_self" style="width:84px; background:rgba(34,197,94,0.14); border-left:1px solid {yesil_renk}; color:{yesil_renk}; text-decoration:none; display:flex; flex-direction:column; align-items:center; justify-content:center; text-align:center; font-size:11px; font-weight:800; line-height:1.25; padding:4px;">
            {btn_yap_txt}
        </a>
    </div>
    {yapilan_detay_html}
</div>
""", unsafe_allow_html=True)

# 7. ESAS ŞABLON - 3: KAPANAN KREDİLER (R2 KÖŞE + BİTİŞİK AÇILAN KAYMALI LİSTE)
kapanan_genel_toplam = sum(x[3] for x in kapanan_listesi)
yeni_kap_val = "0" if st.session_state.kapanan_acik else "1"
btn_kap_txt = "✖️ Detayı<br>Kapat" if st.session_state.kapanan_acik else "📋 Detay<br>İçin Dokun"

kapanan_detay_html = ""
if st.session_state.kapanan_acik:
    if kapanan_listesi:
           
            rows_kap += f'<div style="display:flex; justify-content:space-between; align-items:center; padding:7px 10px; border-bottom:1px solid {kart_border};"><div style="line-height:1.25; color:{txt_ana}; flex:1; padding-right:8px;"><b style="font-size:12px;">✅ {k["gun"]}. Gün | {k["banka"]}</b><br><span style="font-size:10px; color:{txt_alt};">{k["aciklama"]}</span></div><div style="min-width:130px; text-align:right; font-size:11px; line-height:1.3; background:rgba(34,197,94,0.14); border-left:3px solid {yesil_renk}; padding:5px 8px; border-radius:2px;"><span style="color:{txt_ana}; font-weight:600;">{top_adet} Taksit × {para_fmt(ort_taksit)} ₺</span><br><b style="color:{yesil_renk};">Top: {para_fmt(top_odenen)} ₺</b></div></div>'
        for k, top_adet, ort_taksit, top_odenen in kapanan_listesi:
            rows_kap += f'<div style="display:flex; justify-content:space-between; align-items:center; padding:7px 10px; border-bottom:1px solid {kart_border};"><div style="line-height:1.25; color:{txt_ana};"><b style="font-size:12px;">✅ {k["gun"]}. Gün | {k["banka"]}</b><br><span style="font-size:10px; color:{txt_alt};">{k["aciklama"]}</span></div><div style="text-align:right; font-size:11px; line-height:1.25; background:rgba(34,197,94,0.14); padding:4px 8px; border-radius:2px; border:1px solid {yesil_renk};"><span style="color:{txt_ana}; font-weight:600;">{top_adet} Taksit × {para_fmt(ort_taksit)} ₺</span><br><b style="color:{yesil_renk};">Top: {para_fmt(top_odenen)} ₺</b></div></div>'
        kapanan_detay_html = f'<div style="border-top:1px solid {yesil_renk}; max-height:260px; overflow-y:auto;">{rows_kap}</div>'
    else:
        kapanan_detay_html = f'<div style="border-top:1px solid {kart_border}; padding:10px; text-align:center; font-size:12px; color:{txt_alt};">Henüz borcu tamamen biten kredi bulunmuyor.</div>'

st.markdown(f"""
<div style="border:1px solid {yesil_renk}; border-radius:2px; background:{kart_bg}; overflow:hidden; margin-top:4px; margin-bottom:8px;">
    <div style="display:flex; align-items:stretch;">
        <div style="flex:1; padding:8px 12px; display:flex; justify-content:space-between; align-items:center;">
            <div style="line-height:1.2;">
                <span style="font-size:12px; font-weight:800; color:{txt_ana};">🏁 KAPANAN KREDİLER</span><br>
                <span style="font-size:10px; color:{txt_alt};">({len(kapanan_listesi)} KREDİ)</span>
            </div>
            <b style="font-size:16px; color:{yesil_renk};">{para_fmt(kapanan_genel_toplam)} ₺</b>
        </div>
        <a href="?{oturum_q}{ay_q}{detay_state_q}{yap_state_q}kapanan={yeni_kap_val}" target="_self" style="width:84px; background:rgba(34,197,94,0.16); border-left:1px solid {yesil_renk}; color:{yesil_renk}; text-decoration:none; display:flex; flex-direction:column; align-items:center; justify-content:center; text-align:center; font-size:11px; font-weight:800; line-height:1.25; padding:4px;">
            {btn_kap_txt}
        </a>
    </div>
    {kapanan_detay_html}
</div>
""", unsafe_allow_html=True)

# 8. YÖNETİM & TEMA SEÇİMİ PANELİ
if st.session_state.yonetim_acik:
    st.divider()
    st.markdown(f"<h4 style='color:{txt_ana};'>⚙️ Kredi Yönetimi & Tema Ayarları</h4>", unsafe_allow_html=True)
    
    t_col1, t_col2 = st.columns([2, 1])
    t_col1.markdown(f"<div style='padding-top:8px; font-weight:700; color:{txt_ana};'>🌓 Görünüm Teması: {'🌙 Koyu Mod' if koyu_mu else '☀️ Aydınlık Mod'}</div>", unsafe_allow_html=True)
    btn_tema_txt = "☀️ Aydınlık Yap" if koyu_mu else "🌙 Koyu Yap"
    if t_col2.button(btn_tema_txt, key="tema_degis", use_container_width=True):
        st.session_state.tema = "aydinlik" if koyu_mu else "koyu"
        st.rerun()

    tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs(["➕ Yeni", "✏️ Düzenle/Sil", f"📁 Arşiv({len(arsiv_krediler)})", "📜 Geçmiş", "🔑 Şifre", "📥 Döküm"])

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

    with tab6:
        st.markdown(f"<b style='color:{txt_ana};'>📊 Tüm Kredi & Taksit Dökümü İndir</b>", unsafe_allow_html=True)
        
        def tr_temiz(metin):
            degisim = {"ğ":"g","Ğ":"G","ü":"u","Ü":"U","ş":"s","Ş":"S","ı":"i","İ":"I","ö":"o","Ö":"O","ç":"c","Ç":"C","₺":"TL"}
            for k_harf, v_harf in degisim.items():
                metin = str(metin).replace(k_harf, v_harf)
            return metin

        # Excel Hazırlığı
        excel_satirlar = []
        for k in aktif_krediler:
            k_kal = sum(float(t["tutar"]) for t in tum_taksitler if t["kredi_id"] == k["id"] and t["odendi"] == 0)
            satir = {"GUN": k["gun"], "BANKA": k["banka"], "ACIKLAMA": k["aciklama"], "TOPLAM": float(k["toplam_tutar"]), "KALAN": k_kal}
            for ak in tum_ay_kodlari:
                t_obj = taksit_map.get((k["id"], ak))
                tutar = float(t_obj["tutar"]) if t_obj else 0.0
                durum = " (ODENDI)" if (t_obj and t_obj["odendi"] == 1 and tutar > 0) else ""
                satir[ay_etiketi(ak)] = f"{para_fmt(tutar)}{durum}" if tutar > 0 else "0"
            excel_satirlar.append(satir)

        excel_buf = io.BytesIO()
        with pd.ExcelWriter(excel_buf, engine="openpyxl") as writer:
            pd.DataFrame(excel_satirlar).to_excel(writer, index=False, sheet_name="Kredi_Takip")

        # PDF Hazırlığı
        pdf = FPDF()
        pdf.add_page()
        pdf.set_font("Arial", "B", 13)
        pdf.cell(0, 10, tr_temiz(f"YUKSELEN SOFT - KREDI TAKIP RAPORU ({simdi.strftime('%d.%m.%Y')})"), ln=True, align="C")
        pdf.set_font("Arial", "", 10)
        pdf.cell(0, 8, tr_temiz(f"Cekilen: {para_fmt(genel_cekilen)} TL  |  Odenen: {para_fmt(genel_odenen)} TL  |  Kalan: {para_fmt(genel_kalan)} TL"), ln=True, align="C")
        pdf.ln(4)

        pdf.set_font("Arial", "B", 9)
        pdf.cell(15, 7, "GUN", border=1)
        pdf.cell(45, 7, "BANKA", border=1)
        pdf.cell(70, 7, "ACIKLAMA", border=1)
        pdf.cell(30, 7, "TOPLAM", border=1, align="R")
        pdf.cell(30, 7, "KALAN", border=1, align="R", ln=True)

        pdf.set_font("Arial", "", 8)
        for k in aktif_krediler:
            k_kal = sum(float(t["tutar"]) for t in tum_taksitler if t["kredi_id"] == k["id"] and t["odendi"] == 0)
            pdf.cell(15, 6, str(k["gun"]), border=1)
            pdf.cell(45, 6, tr_temiz(k["banka"])[:22], border=1)
            pdf.cell(70, 6, tr_temiz(k["aciklama"])[:34], border=1)
            pdf.cell(30, 6, f"{para_fmt(k['toplam_tutar'])} TL", border=1, align="R")
            pdf.cell(30, 6, f"{para_fmt(k_kal)} TL", border=1, align="R", ln=True)

        pdf_bytes = bytes(pdf.output())

        d_c1, d_c2 = st.columns(2)
        d_c1.download_button(
            label="📗 Excel İndir (.xlsx)",
            data=excel_buf.getvalue(),
            file_name=f"Kredi_Takip_{simdi.strftime('%Y_%m_%d')}.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            use_container_width=True
        )
        d_c2.download_button(
            label="📕 PDF Rapor İndir (.pdf)",
            data=pdf_bytes,
            file_name=f"Kredi_Rapor_{simdi.strftime('%Y_%m_%d')}.pdf",
            mime="application/pdf",
            use_container_width=True
        )
