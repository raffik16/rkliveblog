// Italy for Burrata's video: Natural Earth's 1:50m countries (the world-atlas package), d3-geo's Mercator
// fitted to a 600 x 700 box, and a pin on Andria, where burrata was born.
// usage: NODE_PATH=<folder with d3-geo, topojson-client, world-atlas> node italy.cjs <data dir>   -> italy.json
const fs = require('fs'), path = require('path');
const d3 = require('d3-geo'), topo = require('topojson-client');
const world = require('world-atlas/countries-50m.json');
const countries = topo.feature(world, world.objects.countries).features;
const italy = countries.find(f => f.properties.name === 'Italy');
const proj = d3.geoMercator().fitExtent([[20, 20], [580, 680]], italy);
const pathOf = d3.geoPath(proj);
const [ax, ay] = proj([16.2965, 41.2273]);                 // Andria
const out = { d: pathOf(italy), w: 600, h: 700, andria: { x: +ax.toFixed(1), y: +ay.toFixed(1) } };
fs.writeFileSync(path.join(process.argv[2], 'italy.json'), JSON.stringify(out));
console.log('italy.json', out.d.length, 'chars, Andria at', out.andria);
