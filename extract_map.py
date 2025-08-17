import requests
import geojson
import os
import geopandas as gpd
from shapely.geometry import shape
import matplotlib.pyplot as plt
from osmtogeojson import osmtogeojson
import json
import osmnx as ox
import pyproj







CITY = 'Lodz'



def get_tag_val(row, key):
    tags = row.get("tags", {})
    return tags.get(key, None)




cities_coords = {'Genova_big':(44.380, 8.743, 44.480, 9.070),'Genova_middle':(44.388,8.868,44.424,8.982),'Genova_historic_center': (44.4011, 8.9171, 44.4189, 8.9450), 'Lodz':(51.696, 19.393, 51.849, 19.547),'Bergamo':(45.662, 9.626, 45.733, 9.749), 'Barcelona':(41.345, 2.071, 41.455, 2.260)}

bbox = cities_coords[CITY]


project = pyproj.Transformer.from_crs("epsg:4326", "epsg:3857", always_xy=True)
minx, miny = project.transform(bbox[1], bbox[0])  
maxx, maxy = project.transform(bbox[3], bbox[2]) 


query = f"""
[out:json][timeout:50];
(
  way["building"]{bbox};
  way["leisure"="park"]{bbox};
  way["natural"="water"]{bbox};
  way["highway"]{bbox};
  way["elevation"]{bbox};
  way["railway"]{bbox};
  way["natural"="coastline"]{bbox};
  relation["building"]{bbox};
  relation["boundary"="administrative"]["admin_level"="8"]{bbox};
);
out body;
>;
out skel qt;
"""

response = requests.post(
    "https://overpass-api.de/api/interpreter",
    data={'data': query}
)

data = response.json()

with open("osm_data.geojson", "w") as f:
    geojson.dump(data, f)


with open("osm_data.geojson") as f:
    overpass_data = json.load(f)

geojson_data = osmtogeojson.process_osm_json(overpass_data)

# Now you can load it with geopandas

# Extract features
features = geojson_data["features"]

# Convert to GeoDataFrame
gdf = gpd.GeoDataFrame.from_features(features)
gdf = gdf[~gdf.geometry.is_empty & gdf.geometry.notnull()]
gdf.set_crs(epsg=4326, inplace=True)
gdf = gdf.to_crs(epsg=3857)

for col in gdf.columns:
    print(col)


buildings = gdf[gdf["building"].notnull()]
water = gdf[gdf["water"].notnull()]
coastline = gdf[gdf["natural"].notnull()]
named_roads = gdf[gdf["highway"].notnull() & gdf["name"].notnull()]
railways = gdf[(gdf.get("railway") == "rail") & (gdf.get("railway") != "subway")]
admin = gdf[gdf.get("boundary") == "administrative"]
admin = admin[admin["admin_level"].isin(["6", "8"])]






fig, ax = plt.subplots(figsize=(16, 9))

named_roads.plot(ax=ax, linewidth=0.5, edgecolor='#F7F3CD', color='#F7F3CD',zorder=2)
buildings.plot(ax=ax, linewidth=0.0, edgecolor="black",color='#736F4E',zorder=4)
water.plot(ax=ax, linewidth=0.7,color='#B5DCDF',zorder=1)
railways.plot(ax=ax, color="#46432F", linewidth=0.35, linestyle="--",zorder=3)
coastline.plot(ax=ax, edgecolor="black", facecolor="#F7F3CD75", linewidth=0.02,zorder=4)
# admin.plot(ax=ax, edgecolor="darkred", facecolor="white",color='white', linewidth=0.05,zorder=0)



#PRINTING STREET NAMES
# for _, row in named_roads.iterrows():
#     geom = row.geometry
#     if geom.geom_type == "LineString":
#         x, y = geom.interpolate(0.5, normalized=True).xy
#     elif geom.geom_type == "MultiLineString":
#         part = max(geom.geoms, key=lambda g: g.length)
#         x, y = part.interpolate(0.5, normalized=True).xy
#     else:
#         continue
#     ax.text(x[0], y[0], row["name"], fontsize=0.5, color="black", ha="center", va="center")

ax.set_aspect('equal')  
ax.set_xlim(minx, maxx)
ax.set_ylim(miny, maxy)
plt.axis("off")
plt.savefig(f"{CITY.lower()}.pdf", format="pdf", bbox_inches="tight")
plt.show()
print("Saving to PDF...")
print("✅ Done! Saved to osm_vector_map.pdf")