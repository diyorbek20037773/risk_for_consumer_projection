// Uzbekistan choropleth (Leaflet, no react-leaflet). Ported from map/reference/map.js without the HTMX parts:
// the map never manages filters itself, it only calls onSelect. Region shapes are local (/geo/uz-regions.json),
// so they render even when the tile server is unreachable; tiles are background only.
import { useEffect, useRef } from "react";
import L from "leaflet";
import "leaflet/dist/leaflet.css";
import { useTheme } from "../theme";
import { uz } from "../i18n/uz";

export interface RegionDatum {
  name: string;
  value: number;
  label: string;
}

export interface DistrictDatum {
  district: string;
  lat: number;
  lng: number;
  value: number;
  label: string;
}

const TILES = "https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png";
const ATTRIBUTION = "&copy; OpenStreetMap contributors · geoBoundaries";
const UZ_BOUNDS: L.LatLngBoundsExpression = [
  [37.1, 55.9],
  [45.6, 73.2],
];

type Feature = GeoJSON.Feature<GeoJSON.Polygon | GeoJSON.MultiPolygon, { code: string }>;
type FC = GeoJSON.FeatureCollection<GeoJSON.Polygon | GeoJSON.MultiPolygon, { code: string }>;

let geoPromise: Promise<FC> | null = null;
function loadGeo(): Promise<FC> {
  if (!geoPromise) geoPromise = fetch("/geo/uz-regions.json").then((r) => r.json() as Promise<FC>);
  return geoPromise;
}

function escapeHtml(text: string) {
  return String(text || "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]!);
}

/** Mix two hex colours (t in 0..1). */
function mix(a: string, b: string, t: number) {
  const p = (h: string) => {
    const m = /^#?([0-9a-f]{6})$/i.exec(h.trim());
    const n = m ? parseInt(m[1], 16) : 0;
    return [(n >> 16) & 255, (n >> 8) & 255, n & 255];
  };
  const [x, y] = [p(a), p(b)];
  const c = x.map((v, i) => Math.round(v + (y[i] - v) * t));
  return `#${c.map((v) => v.toString(16).padStart(2, "0")).join("")}`;
}

export default function UzMap({
  regions,
  districts,
  selected,
  onSelect,
  tone = "risk",
  height = 420,
}: {
  regions: Record<string, RegionDatum>;
  districts?: DistrictDatum[];
  selected: string | null;
  onSelect: (code: string | null) => void;
  tone?: "risk" | "neutral";
  height?: number;
}) {
  const { colors, theme } = useTheme();
  const box = useRef<HTMLDivElement>(null);
  const map = useRef<L.Map | null>(null);
  const regionsLayer = useRef<L.GeoJSON | null>(null);
  const maskLayer = useRef<L.LayerGroup | null>(null);
  const districtLayer = useRef<L.LayerGroup | null>(null);
  const geo = useRef<FC | null>(null);
  const props = useRef({ regions, selected, onSelect, tone });
  props.current = { regions, selected, onSelect, tone };

  // 5-step scale from the surface colour to the theme's risk red (or accent for neutral metrics)
  const ramp = (() => {
    const end = tone === "risk" ? colors.riskRed : colors.accentSolid;
    const start = /^#/.test(colors.surface) ? colors.surface : "#ffffff";
    const safeEnd = /^#/.test(end) ? end : "#ef4444";
    return [0.14, 0.32, 0.5, 0.7, 0.92].map((t) => mix(start, safeEnd, t));
  })();

  const styleFor = (code: string): L.PathOptions => {
    const { regions: R, selected: sel } = props.current;
    const vals = Object.values(R).map((r) => r.value || 0);
    const max = Math.max(...vals, 0);
    const v = R[code]?.value || 0;
    const step = max > 0 ? Math.min(4, Math.floor((v / max) * 5 - 1e-9)) : -1;
    const fill = v <= 0 ? colors.surface : ramp[Math.max(0, step)];
    const isSel = sel === code;
    return {
      color: isSel ? colors.ink : colors.surface,
      weight: isSel ? 3 : sel ? 1 : 1.5,
      fillColor: fill,
      fillOpacity: !sel ? 0.88 : isSel ? 0.9 : 0.35,
    };
  };

  // create once
  useEffect(() => {
    if (!box.current || map.current) return;
    const m = L.map(box.current, { scrollWheelZoom: false, zoomSnap: 0.25, minZoom: 5, maxZoom: 14, attributionControl: true });
    m.fitBounds(UZ_BOUNDS);
    L.tileLayer(TILES, { attribution: ATTRIBUTION, maxZoom: 18, className: "map-tiles" }).addTo(m);
    maskLayer.current = L.layerGroup().addTo(m);
    districtLayer.current = L.layerGroup().addTo(m);
    map.current = m;
    let alive = true;
    loadGeo()
      .then((fc) => {
        if (!alive) return;
        geo.current = fc;
        draw();
      })
      .catch(() => {
        /* shapes unavailable: the side list still works */
      });
    return () => {
      alive = false;
      m.remove();
      map.current = null;
      regionsLayer.current = null;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  function draw() {
    const m = map.current;
    const fc = geo.current;
    if (!m || !fc) return;
    // neighbours fade into the page colour: a world polygon with Uzbekistan cut out
    maskLayer.current?.clearLayers();
    const outline = fc.features.find((f) => f.properties.code === "UZ") as Feature | undefined;
    if (outline) {
      const polys = outline.geometry.type === "Polygon" ? [outline.geometry.coordinates] : outline.geometry.coordinates;
      const holes = polys.map((poly) => poly[0].map(([lng, lat]) => [lat, lng] as [number, number]));
      L.polygon([[[-89, -179], [-89, 179], [89, 179], [89, -179]], ...holes], {
        stroke: false, fillColor: colors.canvas, fillOpacity: 0.78, interactive: false,
      }).addTo(maskLayer.current!);
      L.geoJSON(outline, { style: { color: colors.ink2, weight: 1.5, fill: false }, interactive: false }).addTo(maskLayer.current!);
    }
    regionsLayer.current?.remove();
    const shapes: FC = { type: "FeatureCollection", features: fc.features.filter((f) => f.properties.code !== "UZ") };
    regionsLayer.current = L.geoJSON(shapes, {
      style: (f) => styleFor((f as Feature).properties.code),
      onEachFeature: (f, layer) => {
        const code = (f as Feature).properties.code;
        const path = layer as L.Path;
        const info = props.current.regions[code];
        path.bindTooltip(`<strong>${escapeHtml(info?.name ?? code)}</strong><br>${escapeHtml(info?.label ?? "")}`, {
          sticky: true, className: "map-tip",
        });
        path.on({
          mouseover: () => path.setStyle({ weight: 3, color: colors.accentSolid }),
          mouseout: () => path.setStyle(styleFor(code)),
          click: () => props.current.onSelect(props.current.selected === code ? null : code),
        });
      },
    }).addTo(m);
    fit();
  }

  function fit() {
    const m = map.current;
    if (!m) return;
    let target: L.LatLngBounds | null = null;
    const sel = props.current.selected;
    if (sel && regionsLayer.current) {
      regionsLayer.current.eachLayer((l) => {
        const f = (l as L.Polygon & { feature?: Feature }).feature;
        if (f?.properties.code === sel) target = (l as L.Polygon).getBounds();
      });
    }
    m.fitBounds(target ?? UZ_BOUNDS, { padding: [12, 12] });
  }

  // data / selection / theme changes: restyle without recreating the map
  useEffect(() => {
    if (!geo.current) return;
    draw();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [regions, selected, theme, tone]);

  // district discs (only for the selected region)
  useEffect(() => {
    const layer = districtLayer.current;
    const m = map.current;
    if (!layer || !m) return;
    layer.clearLayers();
    if (!selected || !districts?.length) return;
    const max = Math.max(...districts.map((d) => d.value), 1);
    const narrow = m.getSize().x < 600;
    for (const d of districts) {
      const size = Math.round(narrow ? Math.min(30, 18 + Math.sqrt(d.value / max) * 12) : Math.min(44, 22 + Math.sqrt(d.value / max) * 22));
      const icon = L.divIcon({ className: "map-count", html: `<span>${d.value}</span>`, iconSize: [size, size] });
      L.marker([d.lat, d.lng], { icon, keyboard: false, title: `${d.district}: ${d.label}` })
        .bindTooltip(`<strong>${escapeHtml(d.district)}</strong><br>${escapeHtml(d.label)}`, { direction: "top", offset: [0, -size / 2], className: "map-tip" })
        .addTo(layer);
    }
  }, [districts, selected]);

  return (
    <div
      ref={box}
      role="region"
      aria-label={uz.xarita.mapAria}
      className="uz-map w-full overflow-hidden rounded-lg"
      style={{ height }}
    />
  );
}
