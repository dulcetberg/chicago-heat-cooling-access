# Chicago Heat Deaths & Cooling Center Access

July 2026 was Cook County's deadliest heat month in more than a decade. This
project checks whether the neighborhoods where heat-related deaths were
recorded this year are actually underserved by cooling centers — and whether
those cooling centers are reachable without a car.

## What it does

- Pulls 2026 heat-related death records from the [Cook County Medical
  Examiner Case Archive](https://datacatalog.cookcountyil.gov/Health-Human-Services/Medical-Examiner-Case-Archive/cjeq-bs86)
  and aggregates them to the Chicago community-area level only — no exact
  addresses or individual points are used or published anywhere in this
  repo, on principle. The raw record-level pull is gitignored locally for
  the same reason.
- Pulls all 287 active [Chicago cooling centers](https://data.cityofchicago.org/Health-Human-Services/Cooling-Centers/msrk-w9ih)
  and [community area boundaries](https://data.cityofchicago.org/Facilities-Geographic-Boundaries/Boundaries-Community-Areas/igwz-8jzy).
- Pulls live CTA bus route geometry from CTA's own GTFS feed (routes.txt /
  trips.txt / shapes.txt — reduced to one representative shape per route),
  plus CTA rail, Metra, and Pace layers reused from the
  [food-pantry transit project](https://github.com/dulcetberg/chicagoland-food-pantry-transit-map).
- For each community area with a recorded 2026 heat death, measures the
  distance from the area's actual boundary (not its centroid — a centroid-
  based radius badly undercounts large or oddly-shaped areas) to the
  nearest cooling center, and checks how many of those centers sit within
  a half-mile walk of transit.

## Finding

Every one of the five affected Chicago community areas has at least one
cooling center inside its own boundary, and four of the five have *more*
cooling centers within a mile than the citywide average (6.1). Proximity to
a cooling center does not explain this year's pattern — worth knowing
before assuming a distance-based fix would help.

## Run it yourself

```
pip install -r requirements.txt
python build_cta_bus_lines.py   # requires CTA's GTFS zip, see script
python analyze.py
python build_map.py
```

`analyze.py` expects `heat_deaths_raw.json` — a Socrata pull filtered to
`heat_related=true` — which is intentionally not included in this repo.
Pull your own copy from the Cook County dataset linked above if you want to
reproduce the full run.
