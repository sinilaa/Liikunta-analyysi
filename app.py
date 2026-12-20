import pandas as pd
import numpy as np
import streamlit as st
import matplotlib.pyplot as plt
import folium
from streamlit_folium import st_folium

ACC_URL = "https://raw.githubusercontent.com/sinilaa/Liikunta-analyysi/refs/heads/main/Linear%20Acceleration.csv"
GPS_URL = "https://raw.githubusercontent.com/sinilaa/Liikunta-analyysi/refs/heads/main/Location.csv"

st.title("Liikunta-analyysi")

# Luetaan mittausdata
acceleration_data = pd.read_csv("Linear Acceleration.csv")
gps_data = pd.read_csv("Location.csv")


def add_distance_velocity(df, lat_col="Latitude (°)", lon_col="Longitude (°)", time_col="Time (s)"):
    # Järjestetään GPS-havainnot aikajärjestykseen
    df = df.copy()
    df = df.sort_values(time_col)

    # Lasketaan peräkkäisten pisteiden etäisyydet Haversine-kaavalla
    R = 6371000
    lat = np.radians(df[lat_col])
    lon = np.radians(df[lon_col])
    lat_prev = lat.shift(1)
    lon_prev = lon.shift(1)

    dlat = lat - lat_prev
    dlon = lon - lon_prev
    a = np.sin(dlat / 2) ** 2 + np.cos(lat_prev) * np.cos(lat) * np.sin(dlon / 2) ** 2
    c = 2 * np.arctan2(np.sqrt(a), np.sqrt(1 - a))
    distance_m = R * c

    df["distance_m"] = distance_m.fillna(0)
    df["total_distance"] = np.cumsum(df["distance_m"])

    # Lasketaan nopeus ja suodatetaan ilmeiset poikkeamat pois
    time_diff = df[time_col].diff()
    df["velocity_mps"] = df["distance_m"] / time_diff
    threshold = 5 * df["velocity_mps"].std()
    df.loc[df["velocity_mps"] > threshold, "velocity_mps"] = np.nan

    return df


# KIIHTYVYYSDATAN KÄSITTELY

st.header("Kiihtyvyysdata")

# Luetaan aika ja kiihtyvyyden eri suunnat
time = acceleration_data["Time (s)"].values
acc_x = acceleration_data["Linear Acceleration x (m/s^2)"].values
acc_y = acceleration_data["Linear Acceleration y (m/s^2)"].values
acc_z = acceleration_data["Linear Acceleration z (m/s^2)"].values

# Lasketaan eri suuntien keskihajonnat
std_x = np.std(acc_x)
std_y = np.std(acc_y)
std_z = np.std(acc_z)

st.write("X-suunnan keskihajonta:", round(std_x, 3))
st.write("Y-suunnan keskihajonta:", round(std_y, 3))
st.write("Z-suunnan keskihajonta:", round(std_z, 3))

# Valitaan suunta, jossa kiihtyvyys vaihtelee eniten
if std_x >= std_y and std_x >= std_z:
    acceleration = acc_x
    direction = "X"
elif std_y >= std_x and std_y >= std_z:
    acceleration = acc_y
    direction = "Y"
else:
    acceleration = acc_z
    direction = "Z"

st.write("Analyysiin valittu suunta:", direction)

# Poistetaan kiihtyvyysdatan keskiarvo
acceleration = acceleration - np.mean(acceleration)

# Lasketaan näytteenottotaajuus
sampling_interval = np.median(np.diff(time))
sampling_frequency = 1 / sampling_interval

# Suodatetaan kiihtyvyysdata liukuvalla keskiarvolla
window_size = max(1, int(0.12 * sampling_frequency))
window = np.ones(window_size) / window_size

filtered_acceleration = np.convolve(
    acceleration,
    window,
    mode="same"
)

# ASKELTEN LASKEMINEN HUIPUISTA

st.header("Askelmäärä")

# Määritetään huippujen kynnysarvo
threshold = max(0.05, np.std(filtered_acceleration) * 0.5)

# Määritetään huippujen välinen vähimmäisaika
minimum_interval = int(0.35 * sampling_frequency)

# Etsitään kiihtyvyysdatan huiput
peaks = []

for i in range(1, len(filtered_acceleration) - 1):
    if (
        filtered_acceleration[i] > filtered_acceleration[i - 1]
        and filtered_acceleration[i] > filtered_acceleration[i + 1]
        and filtered_acceleration[i] > threshold
    ):
        if len(peaks) == 0:
            peaks.append(i)
        elif i - peaks[-1] >= minimum_interval:
            peaks.append(i)

# Lasketaan askelten määrä
step_count = len(peaks)

st.write("Askelmäärä huippujen perusteella:", step_count)

# ASKELTEN LASKEMINEN FOURIER-MUUNNOKSELLA

# Lasketaan Fourier-muunnos
data_length = len(filtered_acceleration)

fourier_transform = np.fft.rfft(
    filtered_acceleration * np.hanning(data_length)
)

frequencies = np.fft.rfftfreq(
    data_length,
    d=sampling_interval
)

# Lasketaan tehospektritiheys
power_spectrum = (
    np.abs(fourier_transform) ** 2
    / (sampling_frequency * np.sum(np.hanning(data_length) ** 2))
)

# Muutetaan spektri yksipuoliseksi
if data_length % 2 == 0:
    power_spectrum[1:-1] = power_spectrum[1:-1] * 2
else:
    power_spectrum[1:] = power_spectrum[1:] * 2

# Etsitään kävelyä vastaava taajuusalue
frequency_range = np.where(
    (frequencies >= 0.5) & (frequencies <= 4)
)

# Etsitään suurin teho taajuusalueelta
dominant_index = frequency_range[0][
    np.argmax(power_spectrum[frequency_range])
]

dominant_frequency = frequencies[dominant_index]

# Lasketaan Fourier-menetelmällä arvioitu askelmäärä
measurement_time = time[-1] - time[0]
fourier_steps = round(dominant_frequency * measurement_time)

st.write("Kävelyn hallitseva taajuus:", round(dominant_frequency, 2), "Hz")
st.write("Askelmäärä Fourier-menetelmällä:", fourier_steps)

# SUODATETUN KIIHTYVYYSDATAN KUVAAJA

st.subheader("Suodatettu kiihtyvyysdata")

# Rajataan kuvaajan aikaväli luettavuuden parantamiseksi
mask = time <= 58
time_plot = time[mask]
filtered_plot = filtered_acceleration[mask]

# Koostetaan suodatettu aikasarja kuvaajaa varten
chart_df = pd.DataFrame({
    "Aika (s)": time_plot,
    "Kiihtyvyys": filtered_plot
})

# Piirretään askelten laskennassa käytetty suodatettu kiihtyvyys ajan funktiona
st.line_chart(
    chart_df,
    x="Aika (s)",
    y="Kiihtyvyys",
    x_label="Aika (s)",
    y_label="Kiihtyvyys"
)

# TEHOSPEKTRI

st.subheader("Kiihtyvyysdatan tehospektri")

fig2, ax2 = plt.subplots()

ax2.plot(frequencies, power_spectrum)

ax2.set_xlim(0, 5)
ax2.set_xlabel("Taajuus (Hz)")
ax2.set_ylabel("Tehotiheys ((m/s²)²/Hz)")
ax2.grid()

st.pyplot(fig2)

# GPS-DATAN KÄSITTELY

st.header("GPS-data")

# Lasketaan etäisyydet ja nopeudet Haversine-kaavalla
gps_data = add_distance_velocity(gps_data)

gps_time = gps_data["Time (s)"].values
latitude = gps_data["Latitude (°)"].values
longitude = gps_data["Longitude (°)"].values
cumulative_distance = gps_data["total_distance"].values
distance = float(cumulative_distance[-1])

# Lasketaan keskinopeus
if "Velocity (m/s)" in gps_data.columns:
    average_velocity = float(np.mean(gps_data["Velocity (m/s)"].values))
else:
    average_velocity = float(np.nanmean(gps_data["velocity_mps"].values))

# Muutetaan nopeus kilometreiksi tunnissa
average_speed = average_velocity * 3.6

# Lasketaan askelpituus huippujen perusteella
if step_count > 0:
    step_length = distance / step_count
else:
    step_length = 0

# TULOSTETAAN TULOKSET

st.subheader("Mittauksen tulokset")

st.write("Kokonaismatka:", round(distance, 1), "m")
st.write("Keskinopeus:", round(average_speed, 2), "km/h")
st.write("Askelpituus:", round(step_length, 2), "m")

# GPS-MATKAN KUVAAJA

st.subheader("Kuljettu matka ajan funktiona")

gps_data["Distance (m)"] = cumulative_distance

st.line_chart(
    gps_data,
    x="Time (s)",
    y="Distance (m)",
    x_label="Aika (s)",
    y_label="Matka (m)"
)

# GPS-REITTI KARTALLA

st.subheader("GPS-reitti kartalla")

# Lasketaan kartan keskipiste
start_lat = gps_data["Latitude (°)"].mean()
start_long = gps_data["Longitude (°)"].mean()

# Luodaan kartta
route_map = folium.Map(
    location=[start_lat, start_long],
    zoom_start=16
)

# Piirretään reitti kartalle
folium.PolyLine(
    gps_data[["Latitude (°)", "Longitude (°)"]].values.tolist(),
    color="blue",
    weight=3.5,
    opacity=1
).add_to(route_map)

# Näytetään kartta
st_map = st_folium(route_map, width=900, height=650)