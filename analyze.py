import json
import geopandas as gpd
import pandas as pd
from shapely.geometry import shape, Point

WALK_METERS = 0.5 * 1609.34
PROJ = "EPSG:3435"  # Illinois State Plane East (feet-based but fine for meters via reproj), used for accurate buffers

# ---- Community areas ----
raw = json.load(open("community_areas.geojson"))
features = []
for row in raw:
    geom = shape(row["the_geom"])
    features.append({"community": row["community"], "area_num": row["area_numbe"], "geometry": geom})
areas = gpd.GeoDataFrame(features, crs="EPSG:4326")

# ---- Heat deaths (Chicago only, aggregated to community area — no addresses/points used) ----
deaths_raw = json.load(open("heat_deaths_raw.json"))
deaths = pd.DataFrame(deaths_raw)
chicago_deaths = deaths[deaths["incident_city"] == "CHICAGO"].copy()
death_counts = chicago_deaths["chi_commarea"].str.upper().value_counts()
print("Heat-related deaths recorded in Chicago, 2026 (by community area):")
for area, n in death_counts.items():
    print(f"  {area.title()}: {n}")
print(f"  (+ {len(deaths_raw) - len(chicago_deaths)} outside Chicago city limits, e.g. Evanston — excluded)")
print()

# ---- Cooling centers ----
cc_raw = json.load(open("cooling_centers_raw.json"))
cc = pd.DataFrame(cc_raw)
cc = cc[cc["location"].notna()].copy()
cc["lon"] = cc["location"].apply(lambda l: float(l["coordinates"][0]))
cc["lat"] = cc["location"].apply(lambda l: float(l["coordinates"][1]))
cc_gdf = gpd.GeoDataFrame(cc, geometry=gpd.points_from_xy(cc["lon"], cc["lat"]), crs="EPSG:4326")

# ---- Transit lines: CTA rail, CTA bus, Metra, Pace ----
transit_layers = []
for path in ["cta_rail.geojson", "cta_bus_routes.geojson", "metra_rail.geojson", "pace_routes.geojson"]:
    g = gpd.read_file(path)
    transit_layers.append(g.geometry)
transit_lines = gpd.GeoDataFrame(geometry=pd.concat(transit_layers, ignore_index=True), crs="EPSG:4326")

# Project to a metric CRS for accurate buffering, then build one big buffer union.
areas_m = areas.to_crs(PROJ)
cc_m = cc_gdf.to_crs(PROJ)
transit_m = transit_lines.to_crs(PROJ)
transit_buffer = transit_m.geometry.buffer(WALK_METERS).unary_union

cc_m["near_transit"] = cc_m.geometry.within(transit_buffer)
cc_gdf["near_transit"] = cc_m["near_transit"].values

print(f"Cooling centers within a half-mile of CTA rail, CTA bus, Metra, or Pace: "
      f"{cc_gdf['near_transit'].sum()} of {len(cc_gdf)} ({cc_gdf['near_transit'].mean():.0%})")
print()

# ---- Per-community-area cooling access ----
# Distance is measured to the community area's boundary (polygon), not its centroid —
# a centroid-based radius badly undercounts large or oddly-shaped areas where a
# cooling center might sit well inside the area but far from its geometric center.
ONE_MILE_M = 1609.34

results = []
for _, row in areas_m.iterrows():
    dists = cc_m.geometry.distance(row["geometry"])
    within_mile = cc_m[dists <= ONE_MILE_M]
    nearest_dist_mi = dists.min() / 1609.34
    results.append({
        "community": row["community"],
        "cooling_centers_within_1mi": len(within_mile),
        "near_transit_within_1mi": int(within_mile["near_transit"].sum()),
        "nearest_cooling_center_mi": round(nearest_dist_mi, 2),
    })
access = pd.DataFrame(results)
access["pct_near_transit"] = (access["near_transit_within_1mi"] / access["cooling_centers_within_1mi"]).fillna(0)

citywide_avg_centers = access["cooling_centers_within_1mi"].mean()
citywide_avg_near_transit = access["near_transit_within_1mi"].mean()

print(f"Citywide average: {citywide_avg_centers:.1f} cooling centers within 1 mile of a community "
      f"area's centroid, {citywide_avg_near_transit:.1f} of them near transit.")
print()

affected = [a.title() for a in death_counts.index]
print("The 6 community areas with a recorded 2026 heat death, compared to that citywide average:")
print(f"{'Community area':<20}{'Deaths':<8}{'Cooling ctrs <1mi':<20}{'...near transit':<18}")
for area in affected:
    match = access[access["community"].str.title() == area]
    if match.empty:
        continue
    r = match.iloc[0]
    print(f"{area:<20}{death_counts[area.upper()]:<8}{r['cooling_centers_within_1mi']:<20}{r['near_transit_within_1mi']:<18}")

access.to_csv("cooling_access_by_community_area.csv", index=False)
death_counts.to_csv("heat_deaths_by_community_area.csv")
cc_gdf.drop(columns=["location"]).to_file("cooling_centers_analyzed.geojson", driver="GeoJSON")

summary = {
    "citywide_avg_cooling_centers_within_1mi": round(citywide_avg_centers, 2),
    "citywide_avg_near_transit_within_1mi": round(citywide_avg_near_transit, 2),
    "citywide_pct_cooling_centers_near_transit": round(float(cc_gdf["near_transit"].mean()), 3),
    "affected_areas": access[access["community"].str.upper().isin(death_counts.index)].to_dict(orient="records"),
    "n_heat_deaths_chicago_2026": int(len(chicago_deaths)),
    "n_heat_deaths_total_2026": int(len(deaths_raw)),
}
json.dump(summary, open("summary.json", "w"), indent=2)
print("\nWrote cooling_access_by_community_area.csv, heat_deaths_by_community_area.csv, summary.json")
