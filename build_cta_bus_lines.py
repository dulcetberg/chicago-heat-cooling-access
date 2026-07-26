import pandas as pd

routes = pd.read_csv("gtfs/routes.txt", dtype=str)
trips = pd.read_csv("gtfs/trips.txt", dtype=str)
shapes = pd.read_csv("gtfs/shapes.txt", dtype=str)
shapes["shape_pt_lat"] = shapes["shape_pt_lat"].astype(float)
shapes["shape_pt_lon"] = shapes["shape_pt_lon"].astype(float)
shapes["shape_pt_sequence"] = shapes["shape_pt_sequence"].astype(int)

bus_routes = routes[routes["route_type"] == "3"]

# One representative shape per route: the longest (most points) shape actually
# used by a trip on that route, so each bus line is drawn once, not once per
# direction/variant.
shape_lengths = shapes.groupby("shape_id").size().rename("n_points")
trip_shapes = trips[trips["route_id"].isin(bus_routes["route_id"])][["route_id", "shape_id"]].drop_duplicates()
trip_shapes = trip_shapes.merge(shape_lengths, on="shape_id")
best_shape = trip_shapes.sort_values("n_points", ascending=False).drop_duplicates("route_id")

features = []
for _, r in best_shape.iterrows():
    route = bus_routes[bus_routes["route_id"] == r["route_id"]].iloc[0]
    pts = shapes[shapes["shape_id"] == r["shape_id"]].sort_values("shape_pt_sequence")
    coords = list(zip(pts["shape_pt_lon"], pts["shape_pt_lat"]))
    if len(coords) < 2:
        continue
    features.append({
        "type": "Feature",
        "properties": {
            "route_id": route["route_id"],
            "route_short_name": route["route_short_name"],
            "route_long_name": route["route_long_name"],
        },
        "geometry": {"type": "LineString", "coordinates": coords},
    })

import json
with open("cta_bus_routes.geojson", "w") as f:
    json.dump({"type": "FeatureCollection", "features": features}, f)

print(f"{len(features)} CTA bus routes written")
