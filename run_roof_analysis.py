
# run_roof_analysis.py
import os
import zipfile
import pandas as pd
import matplotlib.pyplot as plt
from datetime import datetime
import numpy as np

# ---------------------
# PARAMETRY (zmień jeśli chcesz)
AREA = 100.0                 # m2, powierzchnia dachu
LAM = 0.04                   # W/mK (przykład)
THICK = 0.20                 # m (200 mm)
TSR_STD = 0.20               # standardowy dach (albedo low => large absorption)
TSR_COOL = 0.70              # chłodny dach typowy
T_IN = 22.0                  # stala temperatura wewnętrzna
PRICE_PLN_PER_KWH = 1.0      # PLN/kWh
EF_CO2 = 0.7                 # kgCO2 / kWh
CLIMATE_DIR = "climate_data"
CITY_FILES = {
    "Warszawa": "POL_Warsaw.epw",
    "Kraków":  "POL_Krakow.epw",
    "Gdańsk":  "POL_Gdansk.epw"
}
OUT_DIR = "results_out"
os.makedirs(OUT_DIR, exist_ok=True)

# ---------------------
# Lekki parser EPW (best-effort)
def parse_epw_simple(path):
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        header = [next(f) for _ in range(8)]
        df = pd.read_csv(f, header=None)
    if df.shape[1] >= 4:
        df_time = df.iloc[:,0:4].copy()
        df_time.columns = ["year","month","day","hour"]
        try:
            df_time["hour"] = df_time["hour"].astype(int) - 1
            times = pd.to_datetime(df_time.assign(minute=0))
        except Exception:
            times = pd.date_range(start="2000-01-01", periods=len(df), freq="H")
    else:
        times = pd.date_range(start="2000-01-01", periods=len(df), freq="H")
    ncols = df.shape[1]
    temp_c = ghi_c = wind_c = rh_c = None
    for c in range(ncols-1, -1, -1):
        col = df.iloc[:,c]
        if col.dropna().between(-40,60).all():
            temp_c = c; break
    for c in range(0, min(12,ncols)):
        col = df.iloc[:,c]
        if col.dropna().between(0,1500).all() and (col>1).sum() > 5:
            ghi_c = c; break
    for c in range(0, min(20,ncols)):
        col = df.iloc[:,c]
        if col.dropna().between(0,60).all() and (col>0).sum() > 10:
            wind_c = c; break
    for c in range(0, min(30,ncols)):
        col = df.iloc[:,c]
        if col.dropna().between(0,100).all() and (col>0).sum() > 10:
            rh_c = c; break
    weather = pd.DataFrame(index=times)
    if ghi_c is not None: weather["GHI_W_m2"] = df.iloc[:,ghi_c].values
    else: weather["GHI_W_m2"] = 0.0
    if temp_c is not None: weather["Tdb_C"] = df.iloc[:,temp_c].values
    else: weather["Tdb_C"] = np.nan
    if wind_c is not None: weather["Wind_m_s"] = df.iloc[:,wind_c].values
    if rh_c is not None: weather["RH_%"] = df.iloc[:,rh_c].values
    return weather

# ---------------------
def calc_hourly_energy(weather_df, area, lam, thick, tsr, t_in=22.0):
    U = lam / thick
    alpha = 1.0 - tsr
    ghi = weather_df["GHI_W_m2"].fillna(0.0)
    tout = weather_df["Tdb_C"].fillna(t_in)
    qW = area * (alpha * ghi + U * (tout - t_in))
    energy_Wh = qW
    return energy_Wh

rows = []
monthly_savings = {}
for city, fname in CITY_FILES.items():
    path = os.path.join(CLIMATE_DIR, fname)
    if not os.path.exists(path):
        print(f"Missing EPW for {city}: expected {path}. Skipping.")
        continue
    print("Parsing", path)
    weather = parse_epw_simple(path)
    weather = weather.copy()
    E_std_Wh = calc_hourly_energy(weather, AREA, LAM, THICK, TSR_STD, T_IN)
    E_cool_Wh = calc_hourly_energy(weather, AREA, LAM, THICK, TSR_COOL, T_IN)
    E_std_kWh = E_std_Wh.sum() / 1000.0
    E_cool_kWh = E_cool_Wh.sum() / 1000.0
    delta_kWh = E_std_kWh - E_cool_kWh
    pln_saved = delta_kWh * PRICE_PLN_PER_KWH
    co2_saved = delta_kWh * EF_CO2
    rows.append({
        "city": city,
        "E_std_kWh": float(E_std_kWh),
        "E_cool_kWh": float(E_cool_kWh),
        "delta_kWh": float(delta_kWh),
        "PLN_saved": float(pln_saved),
        "CO2_kg": float(co2_saved)
    })
    idx = weather.index
    ser_std_monthly = (E_std_Wh/1000.0).resample("M").sum()
    ser_cool_monthly = (E_cool_Wh/1000.0).resample("M").sum()
    monthly_savings[city] = (ser_std_monthly - ser_cool_monthly)

df_res = pd.DataFrame(rows)
csv_path = os.path.join(OUT_DIR, "results.csv")
df_res.to_csv(csv_path, index=False)
print("Wrote", csv_path)

plt.figure(figsize=(10,6))
for city, series in monthly_savings.items():
    months = [d.strftime("%b") for d in series.index]
    plt.plot(months, series.values, marker='o', label=city)
plt.title("Miesięczne oszczędności energii (kWh) — dach standardowy vs chłodny")
plt.ylabel("kWh / miesiąc")
plt.legend()
plt.grid(alpha=0.2)
png_path = os.path.join(OUT_DIR, "monthly_savings.png")
plt.savefig(png_path, dpi=150, bbox_inches="tight")
plt.close()
print("Wrote chart:", png_path)

zip_out = os.path.join(OUT_DIR, "results_package.zip")
with zipfile.ZipFile(zip_out, "w", zipfile.ZIP_DEFLATED) as z:
    z.write(csv_path, os.path.basename(csv_path))
    z.write(png_path, os.path.basename(png_path))
print("Package created:", zip_out)
