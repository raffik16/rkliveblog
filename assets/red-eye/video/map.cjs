// Queso's world map: Natural Earth countries (the world-atlas package, 1:110m), drawn with d3-geo's Natural Earth
// projection to fit the video's map box, and the pin of every cheese, with the country it lights up.
// usage: NODE_PATH=<folder with d3-geo, topojson-client and world-atlas installed> node map.cjs <out dir>
const fs = require('fs');
const path = require('path');
const d3 = require('d3-geo');
const topo = require('topojson-client');
const world = require('world-atlas/countries-110m.json');
const { DATA } = require('./cheeses.js');

const W = 1000, H = 520;
const countries = topo.feature(world, world.objects.countries).features.filter(f => f.properties.name !== 'Antarctica');
const proj = d3.geoNaturalEarth1().fitExtent([[6, 6], [W - 6, H - 6]], { type: 'FeatureCollection', features: countries });
const geo = d3.geoPath(proj);
const NAME = { England: 'United Kingdom', California: 'United States of America' };   // where Natural Earth differs
const names = new Set(countries.map(f => f.properties.name));
const out = { W, H, countries: countries.map(f => ({ name: f.properties.name, d: geo(f) })), pins: {} };
for (const [k, c] of Object.entries(DATA)) {
  const [x, y] = proj([c.lon, c.lat]), country = NAME[c.place] || c.place;
  if (!names.has(country)) throw new Error(`${k}: no country called ${country}`);
  out.pins[k] = { x: +x.toFixed(1), y: +y.toFixed(1), country };
}
fs.writeFileSync(path.join(process.argv[2], 'map.json'), JSON.stringify(out));
console.log(out.countries.length, 'countries,', Object.keys(out.pins).length, 'pins,', new Set(Object.values(out.pins).map(p => p.country)).size, 'countries with cheese');
