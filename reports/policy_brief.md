# Keeping medicines cool: where Kenya's health-facility store rooms face the greatest heat risk

*Policy brief · Benson Mati Kimathi · December 2026*

## Summary

Medicines stored above their label temperature can lose potency without changing in appearance. Most dispensaries and health centres in Kenya have no cooling and no temperature records. Using 26 years of daily climate data for all 47 counties, this analysis estimates how often store rooms pass the two common label limits, 25 °C and 30 °C.

**Key findings**

1. **27 of 47 counties are High or Very high risk.** In 10 counties (Tana River, Mombasa, Kwale, Wajir, Garissa, Mandera, Kitui, Marsabit, Turkana and Isiolo), an uncooled store room is estimated to pass 30 °C on more than 300 days a year.
2. **The coast faces heat and humidity together.** Kilifi, Lamu, Mombasa and Kwale have 150-200 days a year that are both above 30 °C and above 75 % humidity, a hard combination for moisture-sensitive tablets and capsules.
3. **Risk peaks in March and October**, before the rains. July is the coolest month.
4. **Sample logger records show the effect.** In 7 of 12 sample store rooms, the yearly mean kinetic temperature was above 25 °C, and in 4 it was above 30 °C *(illustrative, synthetic logger data)*.
5. **Monitoring data needs checking before it's trusted.** Loggers fail in predictable ways: gaps, stuck sensors, spikes, drift and duplicate uploads. Simple automated rules caught all such faults in the test data.

## Recommendations

| Priority | Action | Where |
|---|---|---|
| 1 | Install continuous temperature loggers and review them monthly using mean kinetic temperature, not single readings | The 12 Very high counties first |
| 2 | Fund passive cooling (ceiling insulation, ventilation, shading, raised shelving) before active cooling | Dispensaries and health centres in High and Very high counties |
| 3 | Schedule deliveries to avoid March and October peaks, and keep stock levels lean in hot months | All High and Very high counties |
| 4 | Prioritise "store below 30 °C" and zone IVb-tested products in procurement for hot, humid counties | Coast and north-east |
| 5 | Adopt standard data-quality rules for logger data before using it for decisions | National and county pharmacy teams |

## Method (short)

- **Data.** NASA POWER daily maximum temperature, mean temperature and humidity, 2000-2025, at each county headquarters (446,359 county-days).
- **Store-room estimate.** Outdoor daily maximum plus 2 °C.
- **Risk score.** A 0-100 score based on days above 30 °C (50 %), above 25 °C (25 %), and hot and humid days (25 %), averaged over 2021-2025.
- **Logger data.** Synthetic, built from the real climate with faults planted to test the cleaning rules.

## Limits

- The climate data is gridded at about 50 km, so some neighbouring counties share one series, and highland or lake towns can be misread.
- The indoor offset is an assumption.
- The dataset is not reliable for long-term trends.
- This brief ranks counties for attention. It does not measure actual medicine quality, which needs real store-room loggers and product testing.

*Full code, data and interactive tools: github.com/matibkimathi-afk/kenya-medicine-heat-risk*
