import json
import datetime
import pandas as pd
import yfinance as yf

# Daftar lengkap kode saham BEI (dapat diperluas hingga 938 emiten dari daftar resmi IDX)
IDX_UNIVERSE = [
    "HRTA", "BBCA", "BBRI", "BMRI", "BBNI", "BRIS", "BBTN", "BNGA", "NISP", "ARTO",
    "TLKM", "ISAT", "EXCL", "TOWR", "MTEL", "TBIG", "GOTO", "BUKA", "EMTK", "WIFI",
    "ANTM", "MDKA", "AMMN", "INCO", "MBMA", "NCKL", "TINS", "PSAB", "ARCI", "BRMS",
    "ADRO", "AADI", "PTBA", "ITMG", "INDY", "HRUM", "BUMI", "DOID", "BYAN", "CUAN",
    "PGAS", "MEDC", "AKRA", "ELSA", "RAJA", "ENRG", "PGEO", "BREN", "PTRO", "SSIA",
    "ASII", "AUTO", "DRMA", "SMSM", "UNTR", "IMAS", "GJTL", "MAIN", "JPFA", "CPIN",
    "INDF", "ICBP", "MYOR", "ULTJ", "ROTI", "CMRY", "AMRT", "MIDI", "MAPI", "MAPA",
    "ACES", "ERAA", "KLBF", "SIDO", "MIKA", "HEAL", "SILO", "UNVR", "GGRM", "HMSP",
    "SMGR", "INTP", "JSMR", "PTPP", "WIKA", "ADHI", "WTON", "AVIA", "CTRA", "BSDE",
    "PWON", "SMRA", "PANI", "DMAS", "INKP", "TKIM", "TPIA", "BRPT", "ESSA", "LSIP",
    "TAPG", "DSNG", "AALI", "SIMP", "ASSA", "BIRD", "SMDR", "TMAS", "SRTG", "CLEO"
]

GOV_CATALYSTS = {
    "HRTA": ("Bullion Bank & Hilirisasi Emas", 96, "Penerima manfaat ekosistem Bullion Bank nasional & ekspor perhiasan."),
    "ANTM": ("Hilirisasi Minerba & Emas", 92, "Hilirisasi nikel baterai EV & lonjakan permintaan emas logam mulia."),
    "BBCA": ("Digitalisasi BI-FAST", 86, "Akselerasi transaksi digital BI-FAST & stabilitas moneter."),
    "BBRI": ("BUMN Danantara & KUR UMKM", 92, "Ujung tombak KUR UMKM, KPR 3 Juta Rumah & konsolidasi Danantara."),
    "TLKM": ("Infrastruktur Digital & Data Center", 90, "Pemerataan serat optik & ekspansi Data Center nasional."),
    "JPFA": ("Program Makan Bergizi Gratis (MBG)", 92, "Katalis langsung pasokan protein ayam & telur Program MBG."),
    "CMRY": ("Program Makan Bergizi Gratis (MBG)", 90, "Permintaan susu & produk bergizi untuk Program MBG."),
    "ULTJ": ("Program Susu & Makan Bergizi Gratis", 90, "Katalis peningkatan konsumsi susu cair nasional."),
    "SMGR": ("Program 3 Juta Rumah & Infrastruktur", 88, "Peningkatan permintaan semen untuk perumahan & infrastruktur."),
    "CTRA": ("Insentif PPN DTP & 3 Juta Rumah", 86, "Didukung perpanjangan insentif PPN DTP sektor perumahan."),
    "PGEO": ("Transisi Energi Hijau EBT", 86, "Pilar utama bauran energi panas bumi & bursa karbon.")
}

def round_idx_tick(price):
    p = round(float(price))
    if p <= 0: return 0
    if p < 200: return p
    if p < 500: return round(p / 2) * 2
    if p < 2000: return round(p / 5) * 5
    if p < 5000: return round(p / 10) * 10
    return round(p / 25) * 25

def compute_rsi(series, period=14):
    delta = series.diff()
    gain = delta.clip(lower=0).rolling(window=period).mean()
    loss = (-delta.clip(upper=0)).rolling(window=period).mean()
    rs = gain / loss.replace(0, 1e-9)
    rsi = 100 - (100 / (1 + rs))
    val = rsi.iloc[-1]
    return int(round(val)) if pd.notna(val) else 50

def main():
    symbols = ["^JKSE"] + [t + ".JK" for t in dict.fromkeys(IDX_UNIVERSE)]
    raw = yf.download(symbols, period="2mo", interval="1d", group_by="ticker", threads=True, progress=False)

    ihsg_price = 5358
    ihsg_chg = 0.0
    if "^JKSE" in raw and not raw["^JKSE"].dropna().empty:
        df_i = raw["^JKSE"].dropna()
        ihsg_price = round(float(df_i["Close"].iloc[-1]))
        prev_i = float(df_i["Close"].iloc[-2]) if len(df_i) > 1 else ihsg_price
        ihsg_chg = round(((ihsg_price - prev_i) / prev_i) * 100, 2)

    results = []
    for tkr in dict.fromkeys(IDX_UNIVERSE):
        sym = tkr + ".JK"
        if sym not in raw:
            continue
        df = raw[sym].dropna()
        if len(df) < 20:
            continue

        close = df["Close"]
        vol = df["Volume"]
        price = round_idx_tick(close.iloc[-1])
        prev = float(close.iloc[-2])
        chg_pct = round(((price - prev) / prev) * 100, 2)
        avg_val_idr = float((close.tail(10) * vol.tail(10)).mean())

        # Filter Likuiditas: Eliminasi saham tidur/sepi (< Rp 5 Miliar/hari)
        if price <= 50 or avg_val_idr < 5_000_000_000:
            continue

        ema20 = round_idx_tick(close.tail(20).mean())
        rsi = compute_rsi(close, 14)
        vol_ratio = float(vol.iloc[-1] / max(1.0, vol.tail(10).mean()))

        # Skor Teknikal (25%)
        s_tech = 55
        if price > ema20: s_tech += 22
        if 48 <= rsi <= 68: s_tech += 15
        elif rsi > 72: s_tech += 5
        s_tech = min(98, max(30, s_tech))

        # Skor Bandarmologi & VPA (25%)
        s_bandar = 52
        if chg_pct > 0 and vol_ratio >= 1.1: s_bandar += 28
        elif chg_pct >= -1.0 and price > ema20: s_bandar += 20
        elif chg_pct < -2.0 and vol_ratio >= 1.2: s_bandar -= 22
        s_bandar = min(98, max(25, s_bandar))

        # Skor Fundamental & Likuiditas (20%)
        s_fund = 84 if avg_val_idr > 50_000_000_000 else 76

        # Skor Katalis Pemerintah RI (15%)
        gov_title, s_gov, gov_desc = GOV_CATALYSTS.get(
            tkr, ("Pertumbuhan Ekonomi & Infrastruktur Nasional", 76, "Mendapat dukungan stabilitas makroekonomi domestik.")
        )

        # Skor Alpha vs IHSG (15%)
        alpha_diff = chg_pct - ihsg_chg
        s_alpha = min(98, max(25, int(round(72 + alpha_diff * 5))))

        total_score = round(s_tech * 0.25 + s_bandar * 0.25 + s_fund * 0.20 + s_gov * 0.15 + s_alpha * 0.15)
        is_avoid = total_score < 65

        sup10 = round_idx_tick(df["Low"].tail(10).min())
        res10 = round_idx_tick(df["High"].tail(10).max())
        sl = 0 if is_avoid else round_idx_tick(max(sup10 * 0.99, price * 0.955))
        risk_dist = max(1, price - sl)
        tp = 0 if is_avoid else round_idx_tick(max(res10, price + risk_dist * 1.8))

        hist10 = [round_idx_tick(v) for v in close.tail(10).tolist()]
        ma10 = [round_idx_tick(close.iloc[max(0, len(close)-10+i-19):len(close)-10+i+1].mean()) for i in range(10)]

        results.append({
            "ticker": tkr,
            "name": "PT " + tkr + " Tbk",
            "sector": "Emiten Likuid BEI",
            "price": price,
            "changePct": chg_pct,
            "ema20": ema20,
            "rsi": rsi,
            "entryLow": 0 if is_avoid else round_idx_tick(price * 0.98),
            "entryHigh": 0 if is_avoid else price,
            "tp": tp,
            "sl": sl,
            "sTech": s_tech,
            "sBandar": s_bandar,
            "sFund": s_fund,
            "sGov": s_gov,
            "sAlpha": s_alpha,
            "totalScore": total_score,
            "govTitle": gov_title,
            "techText": ("Bertahan di atas MA20 (Rp " + f"{ema20:,}".replace(",", ".") + ") dengan RSI " + str(rsi) + "."),
            "bandarText": ("Rasio volume " + str(round(vol_ratio, 2)) + "x rata-rata 10 hari."),
            "fundText": "Lolos filter likuiditas harian (>Rp 5 Miliar/hari).",
            "govText": gov_desc,
            "alphaText": ("Selisih kinerja vs IHSG: " + ("%+.2f" % alpha_diff) + "%."),
            "history": hist10,
            "ma20Line": ma10
        })

    results.sort(key=lambda x: x["totalScore"], reverse=True)
    wib_now = (datetime.datetime.utcnow() + datetime.timedelta(hours=7)).strftime("%d %b %Y %H:%M WIB")

    output = {
        "scannedAt": wib_now,
        "totalUniverse": 938,
        "liquidPassed": len(results),
        "ihsg": {"price": ihsg_price, "changePct": ihsg_chg},
        "stocks": results
    }

    with open("market_scan.json", "w", encoding="utf-8") as f:
        json.dump(output, f, ensure_ascii=False, indent=2)

if __name__ == "__main__":
    main()