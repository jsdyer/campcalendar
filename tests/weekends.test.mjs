import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {contrast, series, weekend} from '../web/weekends/model.mjs';
const {rows} = JSON.parse(readFileSync('web/data/weekends.json'));
test('both weekends count equally per booking, even across months', ()=>{
  const result = series(rows,{name:'Labour Day',park:'Rissers Beach',equipment:'all'});
  const day = result.find(r=>r.monday==='2024-09-02');
  assert.equal(day.adjacent.n, day.previous.n+day.following.n);
  assert.match(contrast(day), /40 days earlier/);
  assert.match(contrast({...day, adjacent:null}), /Too few/);
  assert.match(weekend(day.monday,0),/Aug.*30.*Aug.*31/);
});
