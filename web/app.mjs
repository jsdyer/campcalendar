import {el,node,read,option,format} from "./shared.mjs";
import {bands,summarize} from "./model.mjs";
const cache=new Map();
const guideRoutes=JSON.parse(el("guide-routes").textContent);
let change=0;
function panel(park,month,s){
  const box=node("article");box.append(node("h2",park));
  if(!s){box.append(node("p","No matching recorded stays."));return box;}
  box.append(node("span","Median booking lead"),node("p",s.median+" days","large"),node("p","Middle half of bookings · "+s.lower+"–"+s.upper+" days ahead"),node("h3",format.format(s.count)+" reservations"));
  for(const [i,b] of s.buckets.entries()){
    const row=node("div",undefined,"barrow"),track=node("div",undefined,"track"),bar=node("i");
    bar.style.width=b.pct+"%"; track.append(bar); row.append(node("span",bands[i]),track,node("span",b.pct.toFixed(1)+"%","number"));row.title=format.format(b.n)+" reservations";box.append(row);
  }
  const guide=guideRoutes[park]?.[month] || guideRoutes[park]?.[0];
  if(guide){
    const nav=node("p"), anchor=node("a","Read the park booking guide");
    anchor.href=guide;nav.append(anchor);box.append(nav);
  }
  return box;
}
async function render(){
  const selected=++change,month=el("month").value;
  el("result").replaceChildren();
  el("result").setAttribute("aria-busy","true");
  el("notice").textContent="Loading the selected arrival month…";
  try{
    if(!cache.has(month))cache.set(month,read("month-"+month).catch(error=>{cache.delete(month);throw error;}));
    const cells=await cache.get(month);
    if(selected!==change)return;
    const type=el("type").value, day=el("day").value;
    el("result").replaceChildren(...["left","right"].map(id=>panel(el(id).value,month,summarize(cells,el(id).value,type,day))));
    const same=el("left").value===el("right").value;
    el("notice").textContent=(same?"Both columns show the same park. Choose another park to compare. ":"")+"Arrival years "+years+" · Percentages are calculated within each selection. Copy the page address to share these filters.";
  }catch{
    if(selected===change){el("result").replaceChildren();el("notice").textContent="Could not load this month. Choose another month or reload.";}
  }finally{
    if(selected===change)el("result").removeAttribute("aria-busy");
  }
}
function changeSelection(){
  const url=new URL(location.href);
  for(const [key,id] of [["park","left"],["compare","right"],["month","month"],["type","type"],["day","day"]]){
    url.searchParams.set(key,el(id).value);
  }
  history.replaceState(null,"",url);
  render();
}
let years="";
try{
 const status=await read("status"); years=status.years[0]+"–"+status.years.at(-1);
 el("count").textContent=format.format(status.count);el("stamp").textContent="Data retrieved "+status.retrieved;
 for(const p of status.parks){option("left",p,p);option("right",p,p);}
 el("left").value="Rissers Beach";el("right").value="Graves Island";option("month","All months","0");
 for(const m of status.months)option("month",new Intl.DateTimeFormat("en-CA",{month:"long",timeZone:"UTC"}).format(Date.UTC(2000,m-1,15)),m);
 const query=new URLSearchParams(location.search);
 if(status.parks.includes(query.get("park"))){
   el("left").value=query.get("park");
   if(el("left").value===el("right").value)el("right").value=status.parks.find(p=>p!==el("left").value) || el("left").value;
 }
 const comparison = query.get("compare");
 if(status.parks.includes(comparison)) el("right").value = comparison;
 for (const id of ["month","type","day"]) {
   const value = query.get(id);
   if ([...el(id).options].some(option => option.value === value)) el(id).value = value;
 }
 document.querySelector("form").addEventListener("change",changeSelection);await render();
}catch{el("notice").textContent="The reservation snapshot is unavailable. See Sources & method.";}
