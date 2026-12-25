import {el,node,option,format} from "./shared.mjs";
import {days} from "./model.mjs";
import {groups,months,state,link,query,race,surprise} from "./race-model.mjs";

export function bookingRace(status,load) {
  const params = new URLSearchParams(location.search);
  if (!params.has("race") && (["park","compare","month","type","day"].some(k=>params.has(k)) || (location.hash && location.hash!=="#race"))) return;
  const root=el("race");
  const fields={park:"race-a",compare:"race-b",month:"race-month",year:"race-year",day:"race-day"};
  const lanes=root.querySelectorAll(".route");
  const monthLabel = month=>month===0 ? "All months" :
    new Date(Date.UTC(2020,month-1,15)).toLocaleDateString("en-CA",{month:"long",timeZone:"UTC"});
  for(const park of status.parks) for(const key of ["race-a","race-b"]) option(key,park,park);
  for(const m of months(status)) option("race-month",monthLabel(m),m);
  for(const y of status.years.slice().reverse()) option("race-year",y,y);
  for(const [value,label] of Object.entries(groups)) option("race-day",label,value);

  let last=0,round,cells;
  root.hidden=false;
  el("race-link").setAttribute("aria-current","page");
  el("race-link").href="#race";
  el("explorer-link").removeAttribute("aria-current");
  const put=(id,text)=>{el(id).textContent=text;};
  const settings=open=>{
    el("race-settings").hidden=!open;
    el("race-pick").setAttribute("aria-expanded",String(open));
    if(open) el("race-a").focus();
  };

  function animate(answer) {
    // Restart from arrival even for a change of year within the same set of parks.
    for (const lane of lanes) lane.classList.remove("reversing");
    if (answer) {
      void el("race-map").offsetWidth;
      for (const lane of lanes) lane.classList.add("reversing");
    }
  }

  function draw(guess) {
    const result=race(cells,status.years,round);
    const {parks,pair,winner,diff,playable,scale,previous,next}=result;
    const shown=playable && round.revealed;
    put("race-scope",monthLabel(round.month)+" "+round.year+" · "+groups[round.day]+" arrivals");
    el("race-prompt").hidden=shown || !playable;
    el("race-result").hidden=playable && !shown;
    el("race-again").hidden=!shown;
    el("race-again").onclick=()=>animate(true);
    el("race-more").hidden=!playable && !surprise(cells,status,round,()=>0);
    el("race-more").onclick=()=>{
      const nextRound=surprise(cells,status,round);
      if(nextRound) start(nextRound);
    };
    el("race-options").replaceChildren(...[...parks,"tie"].map(key=>{
      const btn=node("button",key==="tie"?"Same median":key);
      btn.type="button";
      btn.onclick=()=>{
        round.revealed=true;
        history.replaceState(null,"",link(round));
        draw(key);
        el("race-result").focus({preventScroll:true});
      };
      return btn;
    }));
    for(const [key,year,arrow] of [["race-previous",previous,"← "],["race-later",next,""]]) {
      const control=el(key);
      control.hidden=year==null;
      if(year==null) continue;
      control.textContent=arrow+year+(arrow?"":" →");
      control.setAttribute("aria-label","Compare "+year);
      control.onclick=()=>start({...round,year,invalid:false,revealed:true});
    }
    el("race-map").style.setProperty("--columns",scale/30);
    lanes.forEach((lane,i)=>{
      const row=pair[i];
      lane.querySelector("strong").textContent=parks[i];
      lane.querySelector("b").textContent=shown?days(row.median):playable?"? days":
        row===null?"Under 5 stays":row===undefined?"No records":result.same?"—":days(row.median);
      lane.style.setProperty("--lead",shown ? row.median/scale : 0);
    });
    put("race-scale","← Earlier · 30 days per box");
    if(shown) {
      const correct=guess===winner;
      const headline=winner==="tie"?"A tie at "+days(pair[0].median):winner+" by "+days(Math.abs(diff));
      const verdict=guess ? (correct?"Correct!":"You chose "+(guess==="tie"?"a tie":guess)+".")+" · " : "";
      put("race-verdict",verdict+"Median days ahead");
      put("race-winner",headline);
      put("race-totals",parks.map((park,i)=>park+" · "+days(pair[i].median)+" · "+format.format(pair[i].count)+" stays").join("\n"));
      const other=previous ?? next;
      if(other) {
        const prior=race(cells,status.years,{...round,year:other});
        const label=prior.winner==="tie"?"both parks had the same median":
          prior.winner+" led by "+days(Math.abs(prior.diff));
        put("race-notes","In "+other+", "+label+".");
      } else put("race-notes","Days from booking to arrival, at the median.");
    } else if(!playable) {
      put("race-verdict","Booking history");
      put("race-winner",result.same?"Choose two different parks":"No race for this trip");
      put("race-totals",result.same?"Use Change trip to pick another park.":
        "Each park needs at least five recorded RV stays for a median. Try a different year or widen the filters.");
      put("race-notes","");
    }
    animate(shown);
    if(round.invalid) put("race-shared","Unknown trip. Showing the opening race.");
    if(guess && matchMedia("(max-width:740px)").matches) el("race-map").scrollIntoView({block:"nearest"});
  }

  async function start(request, initial=false) {
    const id=++last;
    round=request;
    for(const [key,name] of Object.entries(fields)) el(name).value=round[key];
    if(!initial) history.replaceState(null,"",link(round));
    put("race-shared","");
    const source=new URLSearchParams(query(round));
    el("race-table").href="?"+source+"#annual";
    el("race-data").href="./data/years-"+round.month+".json";
    el("race-turn").hidden=el("race-prompt").hidden=el("race-map").hidden=true;
    el("race-result").hidden=false;
    put("race-verdict","");
    put("race-totals","");
    put("race-notes","");
    put("race-winner","Loading RV records…");
    try {
      const data=await load("years-"+round.month);
      if(id!==last)return;
      cells=data;
      draw();
      el("race-turn").hidden=el("race-map").hidden=false;
      if(!initial) {
        (el("race-prompt").hidden ? el("race-result") : el("race-question")).focus({preventScroll:true});
        if(matchMedia("(max-width:740px)").matches) el("race-map").scrollIntoView({block:"start"});
      }
    } catch {
      if(id!==last)return;
      put("race-winner","RV records unavailable");
      const retry=node("button","Retry this race");
      retry.onclick=()=>start(request);
      el("race-notes").replaceChildren(retry);
    }
  }
  el("race-settings").onsubmit=e=>{
    e.preventDefault();
    const params=new URLSearchParams();
    for(const [key,name] of Object.entries(fields)) params.set(key,el(name).value);
    settings(false);
    start(state(status,params));
  };
  el("race-pick").onclick=()=>settings(el("race-settings").hidden);
  el("race-copy").onclick=async()=>{
    const url=new URL(link(round),location.href).href;
    const id=last;
    try {
      await navigator.clipboard.writeText(url);
      if(last===id) put("race-shared","Link copied.");
    } catch {
      if(last!==id)return;
      const box=node("input");
      box.readOnly=true;
      box.value=url;
      box.setAttribute("aria-label","Race link to copy");
      el("race-shared").replaceChildren(box);
      box.select();
    }
  };
  start(state(status,params),true);
}
