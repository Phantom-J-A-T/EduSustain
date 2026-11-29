import countries from "i18n-iso-countries";
import { feature } from "topojson-client";
import type { FeatureCollection, Geometry } from "geojson";
import type { Topology, GeometryCollection } from "topojson-specification";
import world from "world-atlas/countries-110m.json";

export interface WorldFeature { type: "Feature"; id: string; iso3: string | null; geometry: Geometry; properties: { name: string } }

const topo = world as unknown as Topology<{ countries: GeometryCollection<{ name: string }> }>;
const fc = feature(topo, topo.objects.countries) as unknown as FeatureCollection<Geometry, { name: string }>;

// Kosovo and Northern Cyprus have no ISO numeric code in world-atlas; map the ones the World Bank uses.
const EXTRA: Record<string, string> = { Kosovo: "XKX" };

export const WORLD: WorldFeature[] = fc.features
  .filter((f) => f.properties.name !== "Antarctica")
  .map((f) => {
    const id = String(f.id ?? "");
    const iso3 = (id && countries.numericToAlpha3(id)) || EXTRA[f.properties.name] || null;
    return { type: "Feature", id, iso3, geometry: f.geometry, properties: f.properties };
  });
