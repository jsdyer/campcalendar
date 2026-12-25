import {test} from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {groups, months, starter, race, state, link, surprise} from "../web/race-model.mjs";

const read=file=>JSON.parse(readFileSync(new URL("../web/data/"+file+".json", import.meta.url)));
const status=read("status");
const august=read("years-8");

test("The August weekend lead reverses without changing the calendar scale",()=>{
  const current=race(august,status.years,starter);
  assert.equal(current.diff,75);
  assert.deepEqual(current.pair,[{count:235,median:120},{count:149,median:45}]);
  assert.equal(current.winner,"Caribou Munroes");
  assert.equal(current.previous,2023);
  const prior=race(august,status.years,{...starter,year:2023});
  assert.equal(prior.diff,-115);
  assert.deepEqual(prior.pair,[{count:148,median:7},{count:131,median:122}]);
  assert.equal(prior.winner,"Rissers Beach");
  assert.equal(prior.next,2024);
  assert.equal(prior.scale,current.scale);
});

test("Shared games preserve the trip and hide the answer by default",()=>{
  for(const revealed of [true,false]) {
    const round={...starter,year:2016,day:"all",month:0,revealed,invalid:false};
    assert.deepEqual(state(status,new URLSearchParams(link(round))),round);
  }
  for(const bad of ["year=1970","type=Tent","day=bad","month=-1","park=unknown"]) {
    const parsed=state(status,new URLSearchParams("?race=answer&"+bad));
    assert.deepEqual(parsed,{...starter,invalid:true,revealed:false});
  }
});

test("Zero days, missing data and withheld cells are distinct",()=>{
  const years=[2019,2020,2021,2022];
  const row={park:"A",compare:"B",year:2019,day:"weekend"};
  const data={A:{"RV/weekend":{2019:[5,0],2020:null,2022:[15,1]}},
    B:{"RV/weekend":{2019:[5,0],2020:[30,14],2021:[6,10],2022:[8,0]}}};
  const result=race(data,years,row);
  assert.equal(result.winner,"tie");
  assert.equal(result.next,2022);
  assert.equal(race(data,years,{...row,year:2020}).pair[0],null);
  assert.equal(race(data,years,{...row,year:2021}).pair[0],undefined);
  assert.equal(race(data,years,{...row,year:2020}).winner,null);
  assert.equal(race(data,years,{...row,park:"B"}).playable,false);
  assert.equal(surprise({},status,starter),null);
});

test("Every race uses the same counts and median as the annual explorer",t=>{
  let count=0, ties=0;
  for(const month of months(status)) {
    const data=read("years-"+month);
    for(const day of Object.keys(groups)) {
      const sample=surprise(data,status,{...starter,month,day},()=>.8);
      if(sample) assert.ok(race(data,status.years,sample).playable);
      for(const year of status.years) {
        const cell=park=>data[park]?.["RV/"+day]?.[year];
        for(const [index,park] of status.parks.entries()) {
          for(const compare of status.parks.slice(index+1)) {
            const a=cell(park),b=cell(compare);
            const r=race(data,status.years,{year,day,park,compare,month});
            assert.equal(r.playable,Boolean(a && b));
            if(!r.playable) continue;
            count++;
            if(a[1]===b[1]) ties++;
            assert.ok(r.scale>=Math.max(a[1],b[1]) && r.scale%30===0);
            assert.equal(r.winner,a[1]===b[1] ? "tie" : a[1]>b[1] ? park : compare);
            assert.deepEqual(r.pair.map(p=>[p.count,p.median]),[a,b]);
          }
        }
      }
    }
  }
  t.diagnostic(count+" playable matchups, "+ties+" ties");
});
