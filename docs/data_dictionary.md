# Data dictionary (Member 1 fills this after the first run)

| Column | Meaning | Raw type | Example | Notes / issues found |
|---|---|---|---|---|
| meter_reading_id | Business key: one building at one hour | text | | Repeats → see duplicate_groups.csv |
| building_id | Building identifier | text | | |
| building_type | Building category, used for peer medians | text | | Check spellings |
| floor_area_sqm | Floor area, square metres | number | | Must be the same for each building_id |
| meter_status | Status reported by the meter | text | | Compare with the kWh values |
| occupancy_count | People in the building | number | | |
| outdoor_temp_c | Outside temperature, °C | number | | |
| _(timestamp col)_ | Reading hour | datetime | | |
| _(kWh col)_ | Energy used in that hour, kWh | number | | Negative or very high values |
