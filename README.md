# Liikunta-analyysi / Movement Analysis

## Description

This is a course project developed as a Streamlit-based physical activity analysis application that processes simultaneous accelerometer and GPS measurements from Phyphox.

The script automatically selects the acceleration axis with the highest standard deviation, filters the signal, estimates step counts using both peak detection and Fourier analysis, and computes distance, average speed, and step length from GPS data.

## Calculations

- **Step count (peak detection):** Counts local maxima in the filtered acceleration signal above a threshold and minimum peak interval.
- **Step count (Fourier analysis):** Finds the dominant frequency in the 0.5–4 Hz range from the power spectrum and multiplies it by measurement duration.
- **Distance:** Calculated cumulatively between GPS points using the Haversine formula with basic outlier filtering.
- **Average speed:** Computed from GPS velocity (converted to km/h).
- **Step length:** Total distance divided by the peak-based step count (returns 0 if no steps are detected).

## Visualizations

- Filtered acceleration time series used for step counting.
- Power spectrum of the selected acceleration axis.
- Cumulative distance over time.
- Interactive GPS route map rendered with Folium.

## Technologies used

- Python
- Streamlit
- pandas
- NumPy
- Matplotlib
- Folium
- streamlit-folium

## Running the application

1. Clone the repository.
2. Ensure `Linear Acceleration.csv` and `Location.csv` are in the repository root (or update the data source URL for public `streamlit run <url>` execution).
3. Install the dependencies listed in `requirements.txt`.
4. Run `streamlit run app.py` (replace `app.py` with your script filename).
