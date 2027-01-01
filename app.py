import streamlit as st
import streamlit.components.v1 as components
import pandas as pd
from supabase import create_client
from datetime import datetime, timedelta

st.set_page_config(page_title="Yükselen Soft - Kredi Takip V6.0", layout="wide", page_icon="💳")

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
if "ses_acik" not in st.session_state:
    st.session_state.ses_acik = True
if "yonetim_acik" not in st.session_state:
    st.session_state.yonetim_acik = False
if "calacak_ses" not in st.session_state:
    st.session_state.calacak_ses = None

koyu_mu = (st.session_state.tema == "koyu")

# Antrasit Tonu Koyu Tema & Yüksek Kontrast Gündüz Tema Paleti
bg_ana = "#0b1120" if koyu_mu else "#f1f5f9"
txt_ana = "#f8fafc" if koyu_mu else "#0f172a"
txt_alt = "#94a3b8" if koyu_mu else "#334155"
kart_bg = "#1e293b" if koyu_mu else "#ffffff"
antrasit_bg = "#131c2e" if koyu_mu else "#ffffff"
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
    label, label p, .stTabs [data-baseweb="tab"] {{ color: {txt_ana} !important; font-weight: 600 !important; }}
    input, [data-baseweb="select"] > div {{ background-color: {input_bg} !important; color: {txt_ana} !important; border-color: {kart_border} !important; }}
    .stButton > button {{ height: 38px !important; padding: 0 6px !important; font-weight: 700 !important; border-radius: 2px !important; }}
    
    /* Midas Tarzı Sola Kaydırmalı Antrasit Satır + Bitişik Kırmızı ÖDE */
    .midas-wrap {{
        display: flex; border: 1px solid {kart_border}; border-radius: 2px;
        background: {antrasit_bg}; overflow: hidden; margin-bottom: 6px; align-items: stretch;
    }}
    .midas-scroll {{
        flex: 1; display: flex; overflow-x: auto; scroll-snap-type: x mandatory; scrollbar-width: none;
    }}
    .midas-scroll::-webkit-scrollbar {{ display: none; }}
    .midas-ana {{
        flex: 0 0 100%; scroll-snap-align: start;
        display: flex; justify-content: space-between; align-items: center;
        padding: 10px 12px; box-sizing: border-box; color: {txt_ana};
    }}
    .midas-detay {{
        flex: 0 0 72%; scroll-snap-align: end;
        background: #0f172a; color: #f8fafc;
        display: flex; justify-content: space-around; align-items: center;
        padding: 8px 10px; border-left: 3px solid {mavi_renk}; box-sizing: border-box;
    }}
    .ode-bitisik {{
        width: 84px; background: #dc2626; color: #ffffff !important; text-decoration: none !important;
        border-left: 1px solid #991b1b; display: flex; flex-direction: column;
        align-items: center; justify-content: center; text-align: center; padding: 4px;
    }}
    .ode-bitisik:active {{ background: #991b1b; }}
    
    /* Sayfa Yenilenmeden Anında Açılan Detay (<details>) Stili */
    details.esas-detay > summary {{ list-style: none; cursor: pointer; }}
    details.esas-detay > summary::-webkit-details-marker {{ display: none; }}
    details.esas-detay .lbl-kapat {{ display: none; }}
    details.esas-detay[open] .lbl-ac {{ display: none; }}
    details.esas-detay[open] .lbl-kapat {{ display: inline; }}
</style>
""", unsafe_allow_html=True)

# Finansal Piyasa Ses Motoru (Web Audio API - Sıfır Dosya, Anında Tepki)
ses_kod = st.session_state.calacak_ses if st.session_state.ses_acik else None
st.session_state.calacak_ses = None

components.html(f"""
<script>
const AudioCtx = window.AudioContext || window.webkitAudioContext;
let actx = null;
function initAudio() {{
    if (!actx) actx = new AudioCtx();
    if (actx.state === 'suspended') actx.resume();
}}
function playFinSound(type) {{
    try {{
        initAudio();
        const now = actx.currentTime;
        if (type === 'ode') {{
            // Borsa / Bankacılık Onay Sesi (Klik + Çift Tonlu Yükselen Ding)
            const osc1 = actx.createOscillator();
            const gain1 = actx.createGain();
            osc1.type = 'triangle';
            osc1.frequency.setValueAtTime(660, now);
            osc1.frequency.setValueAtTime(990, now + 0.08);
            gain1.gain.setValueAtTime(0.22, now);
            gain1.gain.exponentialRampToValueAtTime(0.001, now + 0.35);
            osc1.connect(gain1); gain1.connect(actx.destination);
            osc1.start(now); osc1.stop(now + 0.35);
        }} else if (type === 'rüzgar') {{
            // Yumuşak Rüzgar / Kayma (Whoosh) Sesi
            const bufferSize = actx.sampleRate * 0.22;
            const buffer = actx.createBuffer(1, bufferSize, actx.sampleRate);
            const data = buffer.getChannelData(0);
            for (let i = 0; i < bufferSize; i++) data[i] = Math.random() * 2 - 1;
            const noise = actx.createBufferSource();
            noise.buffer = buffer;
            const filter = actx.createBiquadFilter();
            filter.type = 'bandpass';
            filter.frequency.setValueAtTime(300, now);
            filter.frequency.exponentialRampToValueAtTime(1100, now + 0.11);
            filter.frequency.exponentialRampToValueAtTime(250, now + 0.22);
            const gain = actx.createGain();
            gain.gain.setValueAtTime(0.15, now);
            gain.gain.exponentialRampToValueAtTime(0.001, now + 0.22);
            noise.connect(filter); filter.connect(gain); gain.connect(actx.destination);
            noise.start(now);
        }} else if (type === 'geri') {{
            // Yumuşak Geri Dönüş Tınısı
            const osc = actx.createOscillator();
            const gain = actx.createGain();
            osc.type = 'sine';
            osc.frequency.setValueAtTime(520, now);
            osc.frequency.exponentialRampToValueAtTime(340, now + 0.2);
            gain.gain.setValueAtTime(0.18, now);
            gain.gain.exponentialRampToValueAtTime(0.001, now + 0.22);
            osc.connect(gain); gain.connect(actx.destination);
            osc.start(now); osc.stop(now + 0.22);
        }}
    }} catch(e) {{}}
}}

// Sayfa içi Detay (<details>) açılışlarında anında rüzgar sesi çal
const parentDoc = window.parent.document;
if (!parentDoc._finAudioBound) {{
    parentDoc._finAudioBound = true;
    parentDoc.addEventListener('click', function(e) {{
        const sum = e.target.closest('summary');
        if (sum && {"true" if st.session_state.ses_acik else "false"}) {{
            playFinSound('rüzgar');
        }}
    }}, true);
}}

const trigger = "{ses_kod or ''}";
if (trigger) {{
    setTimeout(() => playFinSound(trigger), 60);
}}
</script>
""", height=0)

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
    st.markdown("<div style='text-align: center; color: gray; font-size: 12px; margin-top: 15px;'><b>YÜKSELEN SOFT</b> | <i>Ali Rükneddin Yüksel</i> | © 2027 Ver: 6.0</div>", unsafe_allow_html=True)
    st.stop()

kullanici = st.session_state.giris_yapan
simdi = tr_simdi()
bugun_gun = simdi.day
bu_ay_kodu = simdi.strftime("%Y-%m")
# Tek Dokunuşla ÖDE ve GERİ AL İşlemleri (Ses Efektli)
if "ode" in st.query_params:
    ode_id = int(st.query_params["ode"])
    supabase.table("taksitler").update({"odendi": 1}).eq("id", ode_id).execute()
    log_ekle(kullanici, f"Taksit ÖDENDİ işaretlendi (ID: {ode_id}).")
    st.session_state.calacak_ses = "ode"
    del st.query_params["ode"]
    st.rerun()

if "geri" in st.query_params:
    geri_id = int(st.query_params["geri"])
    supabase.table("taksitler").update({"odendi": 0}).eq("id", geri_id).execute()
    log_ekle(kullanici, f"Taksit ödemesi geri alındı (ID: {geri_id}).")
    st.session_state.calacak_ses = "geri"
    del st.query_params["geri"]
    st.rerun()

# 1. ÜST İKON BAR
st.markdown(f"<div style='font-size:11px; color:{txt_alt}; margin-bottom:2px;'>📅 {simdi.strftime('%d.%m.%Y')} &nbsp;|&nbsp; 🕒 {simdi.strftime('%H:%M')} (TR)</div>", unsafe_allow_html=True)

top1, top2, top3, top4 = st.columns([2.9, 0.9, 1.2, 0.9])
top1.markdown(f"<div style='line-height:1.15;'><span style='font-size:10px; color:{mavi_renk}; font-weight:700;'>KREDİ TAKİP FORMU</span><br><b style='font-size:15px; color:{txt_ana};'>Yükselen Soft (V6.0)</b></div>", unsafe_allow_html=True)
if top2.button("⚙️", help="Ayarlar / Ses / Tema / Ekle", use_container_width=True, type="secondary"):
    st.session_state.yonetim_acik = not st.session_state.yonetim_acik
    st.rerun()
top3.markdown(f"<div style='height:38px; display:flex; align-items:center; justify-content:center; font-size:12px; font-weight:700; background:rgba(56,189,248,0.16); border:1px solid {mavi_renk}; color:{txt_ana}; border-radius:2px;'>👤 {kullanici.split()[0]}</div>", unsafe_allow_html=True)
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

# 2. GENEL DURUM (SAYFA YENİLENMEDEN ANINDA AÇILAN BİTİŞİK PENCERE)
genel_cekilen = sum(float(k["toplam_tutar"]) for k in tum_krediler)
genel_kalan = sum(float(t["tutar"]) for t in tum_taksitler if t["odendi"] == 0)
genel_odenen = genel_cekilen - genel_kalan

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

st.markdown(f'<details class="esas-detay" style="border:1px solid {kart_border}; border-radius:2px; background:{kart_bg}; overflow:hidden; margin-bottom:8px;"><summary style="display:flex; align-items:stretch;"><div style="flex:1; padding:8px 11px; display:flex; flex-direction:column; justify-content:center;"><div style="font-size:10px; color:{txt_alt}; font-weight:800; letter-spacing:0.6px; margin-bottom:4px;">GENEL DURUM</div><div style="display:flex; justify-content:space-between; align-items:baseline;"><div style="color:{txt_ana};"><span style="font-size:10px; color:{txt_alt};">ÇEKİLEN</span><br><b style="font-size:15px;">{para_fmt(genel_cekilen)} ₺</b></div><div style="color:{yesil_renk};"><span style="font-size:10px; color:{txt_alt};">ÖDENEN</span><br><b style="font-size:15px;">{para_fmt(genel_odenen)} ₺</b></div><div style="color:{kirmizi_renk};"><span style="font-size:10px; color:{txt_alt};">KALAN</span><br><b style="font-size:16px;">{para_fmt(genel_kalan)} ₺</b></div></div></div><div style="width:84px; background:rgba(56,189,248,0.16); border-left:1px solid {mavi_renk}; color:{mavi_renk}; display:flex; flex-direction:column; align-items:center; justify-content:center; text-align:center; font-size:11px; font-weight:800; line-height:1.25; padding:4px;"><span class="lbl-ac">📊 Detay<br>İçin Dokun</span><span class="lbl-kapat">✖️ Detayı<br>Kapat</span></div></summary><div style="border-top:1px solid {mavi_renk};"><div style="background:rgba(56,189,248,0.18); padding:6px 10px; display:flex; justify-content:space-between; font-size:11px; font-weight:800; color:{mavi_renk}; border-bottom:1px solid {kart_border};"><span style="width:42%;">KREDİ AYI</span><span style="width:26%; text-align:center;">KREDİ SAYISI</span><span style="width:32%; text-align:right;">TOPLAM</span></div><div style="max-height:310px; overflow-y:auto;">{satirlar_html}</div></div></details>', unsafe_allow_html=True)

# 3. ORTA BÖLÜM: BAŞLIKLI MAKARA + BUGÜN KUTUSU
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
    makara_html = f'<div style="border:1px solid {mavi_renk}; border-radius:2px; background:{kart_bg}; overflow:hidden; height:148px; display:flex; flex-direction:column; box-sizing:border-box;"><div style="background:rgba(56,189,248,0.18); color:{mavi_renk}; font-size:10px; font-weight:800; text-align:center; padding:5px 4px; border-bottom:1px solid {mavi_renk}; letter-spacing:0.4px;">İŞLEM AYINI SEÇİNİZ</div><div style="flex:1; overflow-y:auto; scroll-snap-type:y mandatory; padding:3px 4px; text-align:center;">'
    for ak in sirali_makara:
        if ak == secili_ay:
            makara_html += f'<a href="?{oturum_q}ay={ak}" target="_self" style="display:block; scroll-snap-align:center; text-decoration:none; padding:5px 4px; margin:2px 0; border-radius:2px; font-size:15px; font-weight:900; color:{mavi_renk}; background:rgba(56,189,248,0.16); border-top:1px solid {mavi_renk}; border-bottom:1px solid {mavi_renk};">{ay_etiketi_uzun(ak)}</a>'
        else:
            makara_html += f'<a href="?{oturum_q}ay={ak}" target="_self" style="display:block; scroll-snap-align:center; text-decoration:none; padding:5px 4px; margin:2px 0; border-radius:2px; font-size:12px; font-weight:600; color:{txt_alt};">{ay_etiketi_uzun(ak)}</a>'
    makara_html += '</div></div>'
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

    st.markdown(f'<div style="border:1px solid {kart_border}; border-radius:2px; background:{kart_bg}; overflow:hidden; height:148px; display:flex; flex-direction:column; box-sizing:border-box;"><div style="background:rgba(148,163,184,0.14); color:{txt_ana}; font-size:10px; font-weight:800; text-align:center; padding:5px 4px; border-bottom:1px solid {kart_border}; letter-spacing:0.4px;">📅 BUGÜN ({simdi.strftime("%d.%m.%Y")})</div><div style="flex:1; overflow-y:auto; padding:6px 8px; color:{txt_ana};">{notlar_html}</div></div>', unsafe_allow_html=True)

# 4. AYLIK ÖZET KUTUSU
ay_top = sum(float(t["tutar"]) for t in tum_taksitler if t["ay_kodu"] == secili_ay)
ay_ode = sum(float(t["tutar"]) for t in tum_taksitler if t["ay_kodu"] == secili_ay and t["odendi"] == 1)
ay_kal = ay_top - ay_ode
yuzde = int((ay_ode / ay_top) * 100) if ay_top > 0 else 100

st.markdown(f'<div style="border:1px solid {mavi_renk}; border-radius:2px; padding:8px 12px; margin:6px 0 8px 0; background:{kart_bg};"><div style="font-size:11px; color:{mavi_renk}; font-weight:800; margin-bottom:4px; display:flex; justify-content:space-between;"><span>📊 {ay_etiketi_uzun(secili_ay)} ÖZETİ</span><span>Tamamlanan: %{yuzde}</span></div><div style="display:flex; justify-content:space-between; font-size:13px; border-top:1px solid {kart_border}; padding-top:5px;"><div style="color:{txt_ana};"><span style="font-size:10px; color:{txt_alt};">TOPLAM</span><br><b>{para_fmt(ay_top)} ₺</b></div><div style="color:{yesil_renk};"><span style="font-size:10px; color:{txt_alt};">ÖDENEN</span><br><b>{para_fmt(ay_ode)} ₺</b></div><div style="color:{kirmizi_renk};"><span style="font-size:10px; color:{txt_alt};">KALAN</span><br><b>{para_fmt(ay_kal)} ₺</b></div></div></div>', unsafe_allow_html=True)

# 5. YENİ ESKİZDEKİ ÖDEME YAPILACAKLAR (KAÇINCI TAKSİT HESABI + DÜZENLİ ALT AÇIKLAMA)
bekleyen_listesi = []
odenen_listesi = []
kapanan_listesi = []

for k in aktif_krediler:
    tum_k_taksitler = sorted([t for t in tum_taksitler if t["kredi_id"] == k["id"] and float(t["tutar"]) > 0], key=lambda x: x["ay_kodu"])
    k_taksitler = [t for t in tum_k_taksitler if t["odendi"] == 0]
    k_kalan_tutar = sum(float(t["tutar"]) for t in k_taksitler)
    k_kalan_adet = len(k_taksitler)

    ort_taksit = float(tum_k_taksitler[0]["tutar"]) if tum_k_taksitler else 0.0
    cekilen = float(k["toplam_tutar"])
    if ort_taksit > 0 and cekilen >= ort_taksit:
        gercek_adet = round(cekilen / ort_taksit)
        gercek_toplam = gercek_adet * ort_taksit
    else:
        gercek_adet = len(tum_k_taksitler)
        gercek_toplam = sum(float(t["tutar"]) for t in tum_k_taksitler)

    if k_kalan_tutar == 0:
        kapanan_listesi.append((k, gercek_adet, ort_taksit, gercek_toplam))
        continue

    t_obj = taksit_map.get((k["id"], secili_ay))
    tutar = float(t_obj["tutar"]) if t_obj else 0.0
    if tutar > 0:
        # Seçili ayın kaçıncı taksit olduğunu bul (Toplam vade - seçili aydan sonraki kalan taksitler)
        sonraki_kalan_adet = len([t for t in tum_k_taksitler if t["ay_kodu"] > secili_ay])
        taksit_sirasi = max(1, gercek_adet - sonraki_kalan_adet)

        if t_obj["odendi"] == 0:
            bekleyen_listesi.append((k, t_obj, tutar, k_kalan_tutar, k_kalan_adet, taksit_sirasi))
        else:
            odenen_listesi.append((k, t_obj, tutar, k_kalan_tutar, k_kalan_adet))

st.markdown(f"<div style='margin-bottom:6px;'><b style='font-size:14px; color:{txt_ana};'>🔴 {ay_etiketi_uzun(secili_ay)} — Ödeme Yapılacaklar ({len(bekleyen_listesi)})</b><br><span style='font-size:11px; color:{txt_alt};'>Taksit bilgisi için sola kaydırın 👈</span></div>", unsafe_allow_html=True)

if bekleyen_listesi:
    for k, t_obj, tutar, k_kalan_tutar, k_kalan_adet, taksit_sirasi in bekleyen_listesi:
        aciklama_duzenli = str(k["aciklama"]).replace(" HER AYIN", "<br>HER AYIN").replace(" HERAYIN", "<br>HER AYIN")
        st.markdown(f'<div class="midas-wrap"><div class="midas-scroll"><div class="midas-ana"><div style="display:flex; align-items:center; gap:9px; flex:1;"><span style="font-size:17px; font-weight:900; color:{mavi_renk}; min-width:24px;">{k["gun"]}</span><div style="line-height:1.3;"><b style="font-size:13px;">{k["banka"]}</b><br><span style="font-size:10px; color:{txt_alt};">{aciklama_duzenli}</span></div></div><div style="text-align:right; white-space:nowrap; padding-left:6px;"><b style="font-size:17px; font-weight:900; color:{kirmizi_renk};">{para_fmt(tutar)} ₺</b></div></div><div class="midas-detay"><div style="text-align:center;"><span style="font-size:10px; opacity:0.8;">KALAN TAKSİT</span><br><b>{k_kalan_adet} Ay</b></div><div style="text-align:center;"><span style="font-size:10px; opacity:0.8;">KALAN TUTAR</span><br><b style="color:#fbbf24;">{para_fmt(k_kalan_tutar)} ₺</b></div></div></div><a href="?{oturum_q}{ay_q}ode={t_obj["id"]}" target="_self" class="ode-bitisik"><div style="border-bottom:1px solid rgba(255,255,255,0.35); padding-bottom:2px; margin-bottom:2px; line-height:1;"><b style="font-size:14px;">{taksit_sirasi}</b><span style="font-size:10px; font-weight:700;">. TAKSİT</span></div><b style="font-size:13px; letter-spacing:0.5px;">ÖDE</b></a></div>', unsafe_allow_html=True)
else:
    st.success(f"🎉 {ay_etiketi_uzun(secili_ay)} ayı için bekleyen ödeme kalmadı!")

# 6. YAPILAN ÖDEMELER (SAYFA YENİLENMEDEN ANINDA AÇILAN BİTİŞİK PENCERE)
odenen_toplam_tutar = sum(x[2] for x in odenen_listesi)
if odenen_listesi:
    rows_yap = ""
    for k, t_obj, tutar, k_kalan_tutar, k_kalan_adet in odenen_listesi:
        rows_yap += f'<div style="display:flex; justify-content:space-between; align-items:center; padding:7px 10px; border-bottom:1px solid {kart_border};"><div style="line-height:1.25; color:{txt_ana}; flex:1;"><b style="font-size:12px;">✅ {k["gun"]}. Gün | {k["banka"]}</b><br><span style="font-size:10px; color:{txt_alt};">{k["aciklama"]} (Kalan: {k_kalan_adet} Ay)</span></div><div style="text-align:right; margin-right:10px;"><b style="font-size:13px; color:{yesil_renk};">{para_fmt(tutar)} ₺</b></div><a href="?{oturum_q}{ay_q}geri={t_obj["id"]}" target="_self" title="Ödemeyi Geri Al" style="background:rgba(239,68,68,0.16); border:1px solid {kirmizi_renk}; color:{kirmizi_renk}; border-radius:2px; padding:4px 8px; text-decoration:none; font-size:12px; font-weight:800;">↩️</a></div>'
    yapilan_ic_html = f'<div style="border-top:1px solid {yesil_renk}; max-height:260px; overflow-y:auto;">{rows_yap}</div>'
else:
    yapilan_ic_html = f'<div style="border-top:1px solid {kart_border}; padding:10px; text-align:center; font-size:12px; color:{txt_alt};">Bu ay henüz ödenmiş taksit bulunmuyor.</div>'

st.markdown(f'<details class="esas-detay" style="border:1px solid {kart_border}; border-radius:2px; background:{kart_bg}; overflow:hidden; margin-top:8px; margin-bottom:6px;"><summary style="display:flex; align-items:stretch;"><div style="flex:1; padding:8px 12px; display:flex; justify-content:space-between; align-items:center;"><div style="line-height:1.2;"><span style="font-size:12px; font-weight:800; color:{txt_ana};">✅ YAPILAN ÖDEMELER</span><br><span style="font-size:10px; color:{txt_alt};">({len(odenen_listesi)} Kredi Ödendi)</span></div><b style="font-size:15px; color:{yesil_renk};">{para_fmt(odenen_toplam_tutar)} ₺</b></div><div style="width:84px; background:rgba(34,197,94,0.14); border-left:1px solid {yesil_renk}; color:{yesil_renk}; display:flex; flex-direction:column; align-items:center; justify-content:center; text-align:center; font-size:11px; font-weight:800; line-height:1.25; padding:4px;"><span class="lbl-ac">📋 Detay<br>İçin Dokun</span><span class="lbl-kapat">✖️ Detayı<br>Kapat</span></div></summary>{yapilan_ic_html}</details>', unsafe_allow_html=True)

# 7. KAPANAN KREDİLER (SAYFA YENİLENMEDEN ANINDA AÇILAN BİTİŞİK PENCERE)
kapanan_genel_toplam = sum(x[3] for x in kapanan_listesi)
if kapanan_listesi:
    rows_kap = ""
    for k, top_adet, ort_taksit, top_odenen in kapanan_listesi:
        rows_kap += f'<div style="display:flex; justify-content:space-between; align-items:center; padding:7px 10px; border-bottom:1px solid {kart_border};"><div style="line-height:1.25; color:{txt_ana}; flex:1; padding-right:8px;"><b style="font-size:12px;">✅ {k["gun"]}. Gün | {k["banka"]}</b><br><span style="font-size:10px; color:{txt_alt};">{k["aciklama"]}</span></div><div style="min-width:130px; text-align:right; font-size:11px; line-height:1.3; background:rgba(34,197,94,0.14); border-left:3px solid {yesil_renk}; padding:5px 8px; border-radius:2px;"><span style="color:{txt_ana}; font-weight:600;">{top_adet} Taksit × {para_fmt(ort_taksit)} ₺</span><br><b style="color:{yesil_renk};">Top: {para_fmt(top_odenen)} ₺</b></div></div>'
    kapanan_ic_html = f'<div style="border-top:1px solid {yesil_renk}; max-height:260px; overflow-y:auto;">{rows_kap}</div>'
else:
    kapanan_ic_html = f'<div style="border-top:1px solid {kart_border}; padding:10px; text-align:center; font-size:12px; color:{txt_alt};">Henüz borcu tamamen biten kredi bulunmuyor.</div>'

st.markdown(f'<details class="esas-detay" style="border:1px solid {yesil_renk}; border-radius:2px; background:{kart_bg}; overflow:hidden; margin-top:4px; margin-bottom:8px;"><summary style="display:flex; align-items:stretch;"><div style="flex:1; padding:8px 12px; display:flex; justify-content:space-between; align-items:center;"><div style="line-height:1.2;"><span style="font-size:12px; font-weight:800; color:{txt_ana};">🏁 KAPANAN KREDİLER</span><br><span style="font-size:10px; color:{txt_alt};">({len(kapanan_listesi)} KREDİ)</span></div><b style="font-size:16px; color:{yesil_renk};">{para_fmt(kapanan_genel_toplam)} ₺</b></div><div style="width:84px; background:rgba(34,197,94,0.16); border-left:1px solid {yesil_renk}; color:{yesil_renk}; display:flex; flex-direction:column; align-items:center; justify-content:center; text-align:center; font-size:11px; font-weight:800; line-height:1.25; padding:4px;"><span class="lbl-ac">📋 Detay<br>İçin Dokun</span><span class="lbl-kapat">✖️ Detayı<br>Kapat</span></div></summary>{kapanan_ic_html}</details>', unsafe_allow_html=True)

# 8. YÖNETİM, TEMA & SES AYARLARI PANELİ
if st.session_state.yonetim_acik:
    st.divider()
    st.markdown(f"<h4 style='color:{txt_ana};'>⚙️ Kredi Yönetimi, Tema & Ses Ayarları</h4>", unsafe_allow_html=True)
    
    t_col1, t_col2 = st.columns(2)
    btn_tema_txt = "☀️ Aydınlık Tema" if koyu_mu else "🌙 Koyu Tema"
    if t_col1.button(f"🌓 {btn_tema_txt}", key="tema_degis", use_container_width=True):
        st.session_state.tema = "aydinlik" if koyu_mu else "koyu"
        st.rerun()

    btn_ses_txt = "🔊 Ses: AÇIK" if st.session_state.ses_acik else "🔇 Ses: KAPALI"
    if t_col2.button(btn_ses_txt, key="ses_degis", use_container_width=True):
        st.session_state.ses_acik = not st.session_state.ses_acik
        st.rerun()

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
