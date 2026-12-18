import assert from "node:assert/strict";
import test from "node:test";
import {summarize, annualCells, difference} from "../web/model.mjs";
test("missing cells are distinct from a real distribution",()=>{
 const data={P:{"RV/weekend":[3,0,0,8,2,0,1,0,0]}};
 assert.equal(summarize(data,"P","Tent","weekend"),null);
 assert.equal(summarize(data,"P","RV","weekend").median,0);
 assert.equal(summarize(data,"P","RV","weekend").buckets[2].n,1);
});

test("annual groups preserve a zero, a withheld cell and an absent year", () => {
  const rows = annualCells({P:{"RV/weekday":{2018:[5,0],2019:null}}}, ["P","Q"], [2018,2019], "RV","weekday");
  assert.deepEqual(rows, [
    {year:2018, pair:[{count:5,median:0}, undefined]},
    {year:2019, pair:[null, undefined]}
  ]);
  for (const bad of [[4,1],[6,-1],[8,0.4],[8],[9,1,0],{}]) {
    assert.throws(() => annualCells({P:{"all/all":{2024:bad}}}, ["P"], [2024],"all","all"), /Invalid annual/);
  }
});

test("difference identifies the earlier park and handles ties, thin groups and missing parks", () => {
  const more = {count:25,median:1}, less = {count:30,median:0};
  const compare = (a,b) => difference(["North","South"],[a,b]);
  assert.match(compare(less,more), /1 day earlier at South/);
  assert.match(compare(more,less), /1 day earlier at North/);
  assert.match(compare(less,less), /same median/);
  assert.match(compare(null,less), /Only South/);
  assert.match(compare(null,null), /No recorded/);
  assert.match(compare(more,{count:4,median:123}), /Very few/);
  assert.match(difference(["North","North"],[more,more]), /Same park/);
});
