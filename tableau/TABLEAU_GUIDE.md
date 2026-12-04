# Building the Tableau Public dashboard

Five CSVs in this folder hold everything the dashboard needs. In Tableau Public Desktop, add each one with **Connect → Text file**. Keep them as five separate data sources; they don't need joining.

| File | One row per | Use it for |
|---|---|---|
| `t1_county_risk.csv` | county | map, ranking, KPI numbers |
| `t2_county_year.csv` | county × year | trend line, 2000-2025 |
| `t3_county_month.csv` | county × month | seasonal heatmap |
| `t4_facility_summary.csv` | sample store room | MKT bar chart, quality table |
| `t5_facility_daily.csv` | store room × day | daily temperature line |

**Colours (use them everywhere):** Very high `#B2182B` · High `#EF8A62` · Moderate `#FDDBC7` · Low `#92C5DE`.
Set `risk_band` sort order to Very high, High, Moderate, Low (right-click the field, then **Default Properties → Sort → Manual**).

---

## Dashboard 1: "Where is medicine storage most at risk?"

### Sheet 1: Risk map (`t1`)
1. Right-click `lat` → **Geographic Role → Latitude**. Do the same for `lon` → Longitude.
2. Drag `lon` to Columns and `lat` to Rows. Set both to **Dimension**.
3. Marks: **Circle**. `risk_band` → Colour. `risk_score` → Size. `county` → Detail.
4. Tooltip: *<county> (HQ: <hq_town>) · Risk <risk_score>/100 (<risk_band>) · <days_over_30> days a year above 30 °C · <humid_heat_days> hot and humid days.*
5. **Map → Background Maps → Light**. Zoom to Kenya.

### Sheet 2: Priority ranking (`t1`)
1. `county` → Rows. `risk_score` (SUM) → Columns. Sort descending.
2. `risk_band` → Colour. Show mark labels.
3. Title: *Priority list: medicine heat-risk score, 2021-2025*.

### Sheet 3: KPI numbers (`t1`)
Create three calculated fields and show each as a big number on its own sheet (Text mark, font size 28):
- `Counties High or Very high` = `COUNTD(IF [risk_band]="High" OR [risk_band]="Very high" THEN [county] END)` → 27
- `Counties 300+ days above 30C` = `COUNTD(IF [days_over_30] >= 300 THEN [county] END)` → 10
- `Highest risk county` = `{FIXED : MAX(IF [risk_rank]=1 THEN [county] END)}` → Tana River

### Sheet 4: Seasonal heatmap (`t3`)
1. `month_name` → Columns (sort by `month`). `county` → Rows.
2. Marks: **Square**. `days_over_30` (AVG) → Colour, **Red** sequential, fixed range 0-31.
3. Filter `risk_rank` ≤ 20. Sort `county` by `risk_rank` ascending.
4. Title: *When the risk peaks: average days a month above 30 °C*.

### Sheet 5: 25-year trend (`t2`)
1. `year` (continuous) → Columns. `days_over_30` → Rows. `county` → Colour.
2. Add `county` as a filter and show it as a single-value dropdown (default: Garissa).
3. Add a reference line at the average.

### Assemble Dashboard 1 (1200 × 900)
- Top row: title *Kenya Medicine Heat-Risk Explorer* and subtitle *26 years of NASA POWER daily climate, 47 counties*, then the three KPI sheets.
- Middle: map (left, 60 %) and ranking (right, 40 %).
- Bottom: heatmap (left) and trend (right).
- **Dashboard → Actions → Add Action → Filter:** source the map *and* the ranking, target the trend sheet, run on **Select**, and **filter on the field `county`**. Clicking a county then shows its 25-year line.
- Footer text box: *Data: NASA POWER (real). Store-room temperature = outdoor max + 2 °C (assumption). Gridded data: neighbouring counties can share one series.*

## Dashboard 2: "Store-room loggers" (synthetic data)

### Sheet 6: MKT by store room (`t4`)
1. `facility_name` → Rows. `mkt_c` → Columns. Sort descending.
2. **Analytics → Reference Line**: constant 25 (orange, dashed, label "Store below 25 °C") and constant 30 (red, dashed, label "Store below 30 °C").
3. Colour by a calculated field: `IF [mkt_c] > 30 THEN "Above 30 °C" ELSEIF [mkt_c] > 25 THEN "Above 25 °C" ELSE "Within 25 °C" END`.

### Sheet 7: Daily temperature (`t5`)
1. `date` (continuous, exact date) → Columns. `max_temp_c` and `mean_temp_c` → Rows, as a dual axis synchronised.
2. `facility_name` filter (single-value dropdown). Reference lines at 25 and 30.

### Sheet 8: Data quality table (`t4`)
Text table: `facility_name` × `completeness_pct`, `duplicates_removed`, `spikes`, `out_of_range`, `stuck_hours`, `drift_hours_flagged`.

### Assemble Dashboard 2
MKT chart (top left), quality table (top right), daily line (bottom). Add a filter action from the MKT chart to the daily line. Put this note at the top: **"Logger data is synthetic, generated from real county climate with sensor faults planted on purpose."**

## Publish
1. **File → Save to Tableau Public As…** and name it *Kenya Medicine Heat-Risk*.
2. On the Tableau Public page: **Edit Details** → add a description and the GitHub link, and turn on **Show sheets as tabs**.
3. Copy the share link into the top of `README.md` and into the Streamlit app's sidebar caption.
