import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import test from "node:test";
import {entrance} from "../web/entrances.mjs";

const {parks} = JSON.parse(readFileSync(new URL("../web/data/status.json", import.meta.url)));

test("all booking parks have Nova Scotia entrance coordinates", () => {
  for (const park of parks) {
    const pin = new URL(entrance(park, park, parks).url);
    assert.equal(pin.origin, "https://www.openstreetmap.org");
    const lat = Number(pin.searchParams.get("mlat"));
    const lon = Number(pin.searchParams.get("mlon"));
    assert.ok(lat > 43 && lat < 48 && lon > -67 && lon < -59);
  }
});

test("recommendations exclude both selected parks and allow missing coordinates", () => {
  const {nearby, url} = entrance("Rissers Beach", "Graves Island", parks);
  assert.match(url, /mlat=44.232366&mlon=-64.423938/);
  assert.equal(nearby.name, "Thomas Raddall");
  assert.equal(Math.round(nearby.km), 59);
  assert.equal(entrance("Rissers Beach", "Rissers Beach", parks).nearby.name, "Graves Island");
  assert.equal(entrance("Battery", "Laurie", ["Battery","Laurie","Unknown"]).nearby, undefined);
  assert.equal(entrance("Unknown", "Battery", parks), null);
});
