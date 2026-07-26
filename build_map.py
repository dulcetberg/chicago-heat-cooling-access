import json
import folium
import geopandas as gpd
import pandas as pd
from shapely.geometry import shape

WALK_MILES = 0.5

# ---- Community areas ----
raw = json.load(open("community_areas.geojson"))
areas = gpd.GeoDataFrame(
    [{"community": r["community"], "geometry": shape(r["the_geom"])} for r in raw],
    crs="EPSG:4326",
)

death_counts = pd.read_csv("heat_deaths_by_community_area.csv", index_col=0)["count"]
affected = set(death_counts.index.str.upper())

access = pd.read_csv("cooling_access_by_community_area.csv")
access_lookup = access.set_index(access["community"].str.upper())

cc = gpd.read_file("cooling_centers_analyzed.geojson")

m = folium.Map(location=[41.85, -87.68], zoom_start=11, tiles="cartodbpositron")

# ---- Community area layer: grey by default, red-tinted if a 2026 heat death was recorded there ----
def area_style(feature):
    name = feature["properties"]["community"].upper()
    if name in affected:
        return {"fillColor": "#c1440e", "color": "#8a3009", "weight": 1.5, "fillOpacity": 0.35}
    return {"fillColor": "#999999", "color": "#777777", "weight": 0.5, "fillOpacity": 0.05}

area_layer = folium.FeatureGroup(name="Community Areas", show=True)
for _, row in areas.iterrows():
    name = row["community"]
    name_u = name.upper()
    popup_lines = [f"<b>{name.title()}</b>"]
    if name_u in affected:
        n = int(death_counts[name_u])
        popup_lines.append(f"{n} heat-related death{'s' if n != 1 else ''} recorded here in 2026")
        if name_u in access_lookup.index:
            r = access_lookup.loc[name_u]
            popup_lines.append(f"{int(r['cooling_centers_within_1mi'])} cooling centers within 1 mi "
                                f"({int(r['near_transit_within_1mi'])} near transit)")
            popup_lines.append(f"Nearest cooling center: {r['nearest_cooling_center_mi']:.2f} mi away")
    popup_html = "<div style='font-family:-apple-system,Helvetica,Arial,sans-serif; font-size:0.85rem; max-width:240px;'>" \
                 + "<br>".join(popup_lines) + "</div>"
    folium.GeoJson(
        row["geometry"].__geo_interface__,
        style_function=lambda f, n=name_u: area_style({"properties": {"community": n}}),
        popup=folium.Popup(popup_html, max_width=260),
    ).add_to(area_layer)
area_layer.add_to(m)

# ---- Transit layers (toggleable) ----
transit_files = [
    ("cta_rail.geojson", "CTA Rail", "#c60c30", 4),
    ("cta_bus_routes.geojson", "CTA Bus", "#00a1de", 1.5),
    ("metra_rail.geojson", "Metra", "#0071bc", 3),
    ("pace_routes.geojson", "Pace", "#5a2d81", 1.5),
]
for path, label, color, weight in transit_files:
    g = gpd.read_file(path)
    fg = folium.FeatureGroup(name=label, show=(label in ("CTA Rail", "Metra")))
    for _, row in g.iterrows():
        if row.geometry is None:
            continue
        geoms = row.geometry.geoms if row.geometry.geom_type == "MultiLineString" else [row.geometry]
        for geom in geoms:
            coords = [[lat, lon] for lon, lat in geom.coords]
            folium.PolyLine(coords, color=color, weight=weight, opacity=0.55).add_to(fg)
    fg.add_to(m)

# ---- Cooling centers ----
cc_layer = folium.FeatureGroup(name="Cooling Centers", show=True)
for _, row in cc.iterrows():
    color = "#2f5233" if row["near_transit"] else "#b0413e"
    hours = row.get("hours_of_operation") or "Hours not listed"
    popup_html = f"""
    <div style="font-family:-apple-system, Helvetica, Arial, sans-serif; font-size:0.85rem; max-width:260px;">
        <div style="font-weight:600; margin-bottom:4px;">{row['site_name']}</div>
        <div style="margin-bottom:6px; color:#555;">{row['site_type']}</div>
        <div style="margin-bottom:6px;"><b>Hours:</b> {hours}</div>
        <div>{"Within a half-mile of transit" if row["near_transit"] else "Not within a half-mile of transit"}</div>
    </div>
    """
    folium.CircleMarker(
        location=[row.geometry.y, row.geometry.x],
        radius=5,
        color=color,
        fill=True,
        fill_color=color,
        fill_opacity=0.85,
        popup=folium.Popup(popup_html, max_width=280),
    ).add_to(cc_layer)
cc_layer.add_to(m)

folium.LayerControl(collapsed=False).add_to(m)

legend_html = """
<div style="position: fixed; bottom: 20px; left: 20px; z-index: 1000; background: white;
            padding: 10px 14px; border-radius: 6px; box-shadow: 0 1px 4px rgba(0,0,0,0.3);
            font-family:-apple-system, Helvetica, Arial, sans-serif; font-size: 0.8rem;">
  <div style="font-weight:600; margin-bottom:6px;">Legend</div>
  <div><span style="color:#c1440e;">&#9632;</span> Community area with a 2026 heat death</div>
  <div><span style="color:#2f5233;">&#9679;</span> Cooling center, near transit</div>
  <div><span style="color:#b0413e;">&#9679;</span> Cooling center, not near transit</div>
</div>
"""
m.get_root().html.add_child(folium.Element(legend_html))

m.save("heat_access_map.html")
print("Map saved to heat_access_map.html")
