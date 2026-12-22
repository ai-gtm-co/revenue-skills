"use strict";
const db = JSON.parse(document.getElementById("fixtures").textContent);
const panel = document.getElementById("panel");
const nav = document.getElementById("nav");
const find = document.getElementById("find");
const note = document.getElementById("announcement");
const skills = new Map(db.skills.map(s => [s.id, s]));
const plays = new Map(db.recipes.map(p => [p.id, p]));
const menu = [["review-presales", "Review desk", Object.keys(db.desks).length], ["operations", "CRM to forecast", ""], ["case", "Follow a deal", ""], ["campaigns", "Campaigns to cash", ""], ["plays", "Playbooks", db.recipes.length], ["skills", "Skills", db.skills.length]];
const corrections = [
  ["Order line", "Restore the missing $5 on the first order."],
  ["Billing", "Correct a $5 shortfall and a $5 excess."],
  ["Cash application", "Apply the remaining $10 to the second invoice."],
  ["Onboarding", "Verify setup, training and launch dates."]
];
let mask = 0, account = 0, alternate = false;
const esc = s => String(s).replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"})[c]);
const usd = n => (n < 0 ? "−" : "") + "$" + (Math.abs(n)/100).toLocaleString("en-US", {minimumFractionDigits:n%100 ? 2 : 0,maximumFractionDigits:2});
const mono = s => `<span class="inline">${esc(s)}</span>`;
const text = s => String(s).replaceAll("_", " ").toLowerCase();
const title = s => s.slice(0,1).toUpperCase() + s.slice(1);
const tag = s => `<span class="tag ${s.toLowerCase()}">${s}</span>`;
const link = (url, label) => `<a href="${esc(url)}">${esc(label)} ↗</a>`;
const code = s => `<div class="code"><code>${esc(s)}</code><button type="button" data-copy>Copy</button></div>`;
const heading = (label, action="") => `<div class="section-head"><h2>${esc(label)}</h2>${action}</div>`;
const intro = (label, name, body) => `<div class="overline">${esc(label)}</div><h1>${esc(name)}</h1><p class="intro">${esc(body)}</p>`;
const fmt = (key, x) => {
  if (x === null) return "Unavailable";
  if (key.endsWith("_minor")) return usd(x);
  if (key.endsWith("_bps")) return (x/100).toFixed(2) + "%";
  if (typeof x === "boolean") return x ? "Yes" : "No";
  if (Array.isArray(x)) return x.every(Number.isFinite) ?
    x.map(n => n.toFixed(3)).join(" – ") : JSON.stringify(x);
  if (typeof x === "number") return x.toLocaleString("en-US",{maximumFractionDigits:4});
  return String(x);
};
function enrichmentTable(plans){
  const rows = plans.flatMap(([plan,steps]) => steps.map(r =>
    `<tr><th scope="row">${esc(plan)} · ${esc(r.rank)}</th><td>${esc(r.attempts)}</td>` +
    `<td>${esc(r.verified)}</td><td>${esc(r.credits)}</td><td>${esc(r.blocked)}</td></tr>`));
  return `<div class="rank-table" tabindex="0" role="region" aria-label="Enrichment budget by position">
    <table class="money"><caption>Provider order and credit use</caption>
    <thead><tr><th scope="col">Plan · rank</th><th scope="col">Tries</th><th scope="col">Hits</th>
    <th scope="col">Credits</th><th scope="col">Blocked</th></tr></thead><tbody>${rows.join("")}</tbody></table>
    </div><p class="note">Baseline starts with the primary provider. The proposal tries the alternate first.
    Blocked steps need more credits than remained at that point.</p>`;
}
function facts(obj, id){
  let detail = "";
  if(id === "gtm-enrichment-plan"){
    const {baseline_ranks:baseline, proposed_ranks:proposal, ...totals} = obj;
    detail = enrichmentTable([["Baseline", baseline], ["Proposal", proposal]]);
    obj = totals;
  }
  if(id === "gtm-pipeline-bridge"){
    const flows = {unexplained_legs: obj.unexplained_legs};
    for(const [ccy, amounts] of Object.entries(obj.currency_flows)){
      for(const [name, value] of Object.entries(amounts)){
        flows[ccy + "_" + name] = (value/100).toLocaleString("en-US",{style:"currency",currency:ccy});
      }
    }
    obj = flows;
  } else if(id === "gtm-renewal-triage"){
    obj = {...Object.fromEntries(Object.entries(obj.amounts).map(([k,v])=>[k+"_minor",v])),
      service_and_measurement_minor:obj.service_and_measurement,contact_holds:obj.contact_holds,
      earliest_days_left:obj.earliest_days_left};
  } else if(id === "gtm-reopen-review"){
    const q = obj.locked_break_even;
    obj = {gain:usd(obj.gain.numerator*100/obj.gain.denominator),downside_at_zero:usd(obj.downside_at_zero*100),
      locked_break_even:q ? q.numerator + "/" + q.denominator : "Unavailable",displaced:obj.displaced,
      excluded:obj.excluded,free_units:obj.free_units};
  } else if(id === "gtm-forecast-audit"){
    obj = {...obj,win_range:obj.win_range.map(v=>(v*100).toFixed(1)+"%").join(" – "),
      range_width:(obj.range_width*100).toFixed(1)+" pp"};
  }
  const items = [];
  function flatten(data, prefix){
    for (const [k,v] of Object.entries(data)){
      if (v !== null && typeof v === "object" && !Array.isArray(v)) flatten(v, prefix + text(k) + " · ");
      else items.push(`<div><dt>${esc(prefix+text(k.replace(/_(minor|bps)$/, "")))}</dt><dd>${esc(fmt(k,v))}</dd></div>`);
    }
  }
  flatten(obj,"");
  return (items.length ? `<dl class="facts">${items.join("")}</dl>` : "") + detail;
}
const switcher = (kind, options, value) => `<div class="select">${options.map((name,i) =>
  `<button type="button" data-${kind}="${i}" aria-pressed="${i===value}">${esc(name)}</button>`).join("")}</div>`;
function bar(name, amount, max){
  const percent = Math.max(0, Math.min(100, amount*100 / max));
  return `<div class="bar-row"><span>${esc(name)}</span><span class="track" aria-hidden="true"><span style="width:${percent}%"></span></span><b>${usd(amount)}</b></div>`;
}
const creditKeys = ["first","equal","last"];
const periods = ["captured","restated"];
const creditNames = ["First touch","Equal credit","Last touch"];
const periodNames = ["At opening","Through the report"];
let credit = 1, timing = 0, win = 0;
const campaignCard = () => `<a href="#campaigns" class="tile"><h3>Campaigns to cash</h3>
  <p>Which marketing touches get credit for an invoice payment? Follow the same four wins through three attribution models.</p>
  <div class="meta"><span>Interactive case</span><span>Trace cash →</span></div></a>`;
function campaignPage(){
  const a = db.cases[mask].attribution[timing], t = a.totals, m = creditKeys[credit];
  const chosen = a.wins[win], shares = Object.entries(chosen.allocations[m]);
  const keys = db.changes.filter((k,i) => mask & (1 << i));
  const rows = a.campaigns[credit].map(c => [c.campaign,c.applied_minor,c.won_minor,c.billed_minor]);
  rows.sort((x,y) => y[1]-x[1] || x[0].localeCompare(y[0]));
  const amounts = [["Won",t.won_minor],["Applied cash",t.applied_minor],["Unattributed value",a.missing.won_minor],
    ["Duplicate credit",t.duplicated_won_minor]];
  const notes = {BEFORE_WINDOW:"Outside 30 days", AFTER_OPEN:"After opening", INELIGIBLE:"Ineligible",
    INCLUDED:"Eligible",LATE_EXCLUDED:"Recorded later",LATE_INCLUDED:"Late record included"};
  const explain = [
    "Split credit among the campaigns on the earliest eligible day.",
    "Give each distinct eligible campaign one share per deal.",
    "Split credit among the campaigns on the latest eligible day."
  ];
  const command = "python -I -B -S workflows/campaign_cash.py --demo --basis "+periods[timing]+
    " --model "+m+(keys.length ? " --simulate "+keys.join(" ") : "");
  const receipt = chosen.applications.map(p=>`<li>${mono(p.receipt)} → ${mono(p.invoice)} · ${usd(p.amount_minor)}</li>`).join("");
  const current = a.state === "HOLD" ?
    "Review the account or missing campaign evidence before relying on the split." :
    "Ready for internal review. The model does not measure incremental lift.";
  return intro("Interactive case  /  30 Nov 2026  /  USD","Which campaign gets the cash?",
    "Give each campaign full credit and the same win can appear several times. Trace four deals to actual payments, then change the attribution rule.") +
    `<div class="score"><dl class="numbers">${amounts.map(([k,v],i)=>
      `<div><dt>${k}</dt><dd class="${i===3?'warm':''}">${usd(v)}</dd></div>`).join("")}</dl>
      <p class="explain">Full credit for every eligible campaign claims ${usd(t.full_credit_claims_minor)} against ${usd(t.attributed_won_minor)} of attributable wins. The extra ${usd(t.duplicated_won_minor)} is counted more than once.</p></div>` +
    heading("Which evidence was available?",switcher("timing",periodNames,timing)) +
    `<p class="note">${timing ? "Include late records through November 30 if the touch happened by the opening date." :
      "Only use touches already recorded at the end of the opening day. Inspect O2 to see why the partner touch is missing."}</p>` +
    heading("Cash by campaign",switcher("credit",creditNames,credit)) +
    `<div class="splits"><article class="box credits"><div class="bar-head"><h3>${creditNames[credit]}</h3>${tag(a.state)}</div>
      ${rows.map(r=>bar(r[0],r[1],t.applied_minor)).join("")}<div class="unassigned">${bar("Unattributed",a.missing.applied_minor,t.applied_minor)}</div>
      <p class="note">${esc(explain[credit])} Each bar uses ${usd(t.applied_minor)} of applied cash as its scale.</p>
      <div class="request"><b>${usd(a.shifted)} moves between campaigns</b><p>Switch from first to last touch. Total applied cash stays the same.</p></div>
      </article><article class="box">
      <div class="bar-head"><h3>From win to bill</h3>${mono("USD")}</div>
      <table class="money"><thead><tr><th scope="col">Campaign</th><th scope="col">Won</th><th scope="col">Billed</th></tr></thead>
      <tbody>${rows.map(r=>`<tr><th scope="row">${esc(r[0])}</th><td>${usd(r[2])}</td><td>${usd(r[3])}</td></tr>`).join("")}
      <tr><th scope="row">Unattributed</th><td>${usd(a.missing.won_minor)}</td><td>${usd(a.missing.billed_minor)}</td></tr></tbody></table>
      <p class="note">${usd(t.received_minor)} received, ${usd(t.unapplied_minor)} unapplied and ${usd(t.open_minor)} still open. Unapplied money gets no campaign credit.</p>
      <div class="request"><b>${usd(t.held_won_minor)} on account hold</b><p>${esc(current)}</p></div></article></div>
      <p class="note">Book corrections · ${keys.length ? esc(keys.join(", ")) : "None"}. <a href="#case">Change the order, billing, cash or onboarding</a></p>` +
    heading("Trace one win",switcher("win",a.wins.map(row=>row.deal),win)) +
    `<div class="splits"><article class="box">
      <div class="bar-head"><h3>${esc(chosen.deal)} · ${usd(chosen.amounts.won_minor)} won</h3>${mono(chosen.created)}</div>
      <p>${esc(chosen.account)} · ${esc(chosen.order)} · ${esc(chosen.schedule.join(", "))}</p>
      <ul class="events">${chosen.events.map(e=>`<li><div><b>${esc(e.campaign)}</b> · ${esc(e.at)}
      <small>${esc(e.id)} · Recorded ${esc(e.recorded)}</small></div><span>${esc(notes[e.decision])}</span></li>`).join("")}</ul>
      <p class="note">The 30-day window includes both endpoints. Repeated touches cannot buy extra shares. Same-day ties split evenly.</p></article>
      <article class="box"><div class="bar-head"><h3>Invoices and payments</h3>${tag(chosen.book_state)}</div>
      <ul>${chosen.postings.map(p=>`<li>${mono(p.schedule)} · ${mono(p.posting)} ${p.kind==="credit" ? "credit against "+mono(p.invoice) : "invoice"} · ${usd(p.amount_minor)}</li>`).join("")}${receipt}</ul>
      <div class="request"><b>${usd(chosen.amounts.applied_minor)} applied to ${esc(chosen.deal)}</b>
      ${shares.length ? `<ul>${shares.map(([key,v])=>`<li>${esc(key)} · ${usd(v.applied_minor)}</li>`).join("")}</ul>` : "<p>Keep this cash unattributed. No eligible evidence on this basis.</p>"}
      <p class="note">${chosen.book_state === "HOLD" ? "Account review with "+esc(chosen.book_owner)+"." : "No account exceptions."} The split describes payment credit only.</p></div></article></div>` +
    heading("Reproduce the result") + code(command) + code(command+" --deal "+chosen.deal) +
    `<div class="links">${link("../workflows/campaigns.md","Walkthrough")}${link("../schemas/campaign-paths.schema.json","Path schema")}${link("../schemas/campaign-register.schema.json","Register schema")}${link("../workflows/examples/campaigns.json","Touch data")}${link("../workflows/examples/register.json","Control")}</div>`;
}

function scenario(){
  const item = db.cases[mask], m = item.metrics, a = item.accounts[account], base = db.cases[0].metrics;
  const keys = db.changes.filter((k,i) => mask & (1 << i));
  const status = m.held ? `${m.held} of ${m.accounts} accounts still need attention.${m.expansion_reviews < m.expansion_signals ? " High usage alone cannot clear a hold." : ""}` :
    "All accounts can be reviewed. The remaining $5 is still within its payment terms.";
  const labels = {
    ORDER_VALUE:"Order lines disagree with the won amount", UNBILLED:"The invoice is short", EXCESS:"The posted amount exceeds the schedule",
    OVERDUE:"The task is overdue", PREREQUISITE:"A required task is incomplete", UNAPPLIED:"Cash remains unapplied", DISPUTE:"An open balance is disputed"
  };
  const findings = a.findings.flatMap(f => f.issues.map(k => `<li>${mono(f.record)} · ${esc(labels[k] || text(k))}</li>`)).join("");
  const summary = [
    ["Won value", usd(m.won_minor), ""], ["Billed", usd(m.billed_minor), ""],
    ["Open findings", item.count, item.count ? "warm" : "cool"],
    ["Expansion review", m.expansion_reviews + " of " + m.expansion_signals, "cool"]
  ];
  return intro("Interactive case  /  30 Nov 2026  /  USD", "When matching totals hide a problem",
    "Four won deals, three accounts and two high-usage signals. Try each correction and see what still blocks the next decision.") +
    `<div class="score"><dl class="numbers">${summary.map(([label,value,cls]) =>
      `<div><dt>${label}</dt><dd class="${cls}">${value}</dd></div>`).join("")}</dl><p class="explain">${status}</p></div>` +
    heading("Test a correction", `<div class="select"><button type="button" data-set="0">Reset</button><button type="button" data-set="15">Apply all four</button></div>`) +
    `<div class="grid">${corrections.map(([name,body],i) => {
      const on = Boolean(mask & (1<<i));
      return `<button type="button" class="choice" data-fix="${i}" aria-pressed="${on}"><span class="check" aria-hidden="true">${on ? "✓" : ""}</span><span><b>${esc(name)}</b><small>${esc(body)}</small></span></button>`;
    }).join("")}</div>` +
    heading("Inspect an account", switcher("account",["A1","A2","A3"],account)) +
    `<div class="splits"><article class="box">
      <div class="bar-head"><h3>${a.account} · ${usd(a.amounts.won_minor)} won</h3>${tag(a.state)}</div>
      <p>${a.signal ? "High usage" : "Within seat capacity"} · ${esc(title(text(a.expansion)))}</p>
      ${findings ? `<ul>${findings}</ul>` : '<p class="note">No exceptions in the linked checks.</p>'}
      <div class="request"><h3>${esc(title(a.owner))}</h3><p>${esc(a.next)}</p></div></article>
      <article class="box"><div class="bar-head"><h3>Across all accounts</h3>${mono("USD · $0–$15")}</div>
      ${bar("Order gap", Math.abs(m.won_minor-m.ordered_minor),1500)}
      ${bar("Billing gaps", item.billing.gross_gap_minor,1500)}
      ${bar("Open balance",m.open_minor,1500)}
      ${bar("Disputed",m.disputed_minor,1500)}
      ${bar("Unapplied",m.unapplied_minor,1500)}
      <p class="note">Billing gaps use absolute differences. Disputed amounts are part of the open balance. These bars overlap and should stay separate.</p>
      <div class="request"><b>${usd(base.held_won_minor-m.held_won_minor)} of ${usd(base.held_won_minor)}</b><p>Won value cleared for review since the first cut.</p></div></article></div>` +
    heading("Follow the money") + campaignCard() +
    heading("Reproduce this state") +
    code("python -I -B -S workflows/book.py --demo" + (keys.length ? " --simulate " + keys.join(" ") : "")) +
    `<p class="note">Each combination is computed in advance from the supplied fictional book. No input is uploaded or changed.</p>
    <div class="links">${link("../workflows/README.md","Runbook")}${link("../schemas/revenue-book.schema.json","Book schema")}${link("../schemas/revenue-control.schema.json","Control schema")}${link("../warehouse/revenue.sql","SQL views")}${link("../workflows/examples/book.json","Input data")}</div>`;
}

function playCard(p){
  return `<a class="tile" href="#${p.id}"><h3>${esc(p.title)}</h3><p>${esc(p.when)}</p><div class="meta"><span>${p.steps.length} checks</span><span>Open →</span></div></a>`;
}
function skillCard(s){
  return `<a class="tile" href="#${s.id}"><h3>${esc(s.title)}</h3><p>${esc(s.short)}</p><div class="meta"><span>${s.engine === "node" ? "Node.js" : "Python"}${s.typed ? " · JSON Schema" : " · Handoff"}</span><span>Inspect →</span></div></a>`;
}
function playPage(p){
  const steps = alternate ? p.other : p.first;
  return intro("Playbook  /  "+p.title, p.question, p.when) +
    (db.desks[p.id] ? '<p><a href="#review-'+p.id+'">Follow these records through the review desk →</a></p>' : "") +
    heading("Review order",switcher("exercise",["Exception case","Practice case"],Number(alternate))) +
    `<p class="note">${alternate ? "A separate fictional exercise with its own scope, evidence and dates. Preserve the original record for comparison." :
      "A held dependency pauses the next check. Unrelated work can proceed. Use the skill links to inspect the original cases."}</p>` +
    steps.map((s,i) => {
      const details = s.state === "WAIT" ? `<p class="next">Waiting for ${s.waiting_for.map(name =>
        `<a href="#${name}">${esc(skills.get(name).title)}</a>`).join(", ")}. No calculation performed.</p>` :
        `<p class="note">${esc(title(s.owner))}${s.total ? " · " + s.held + " of " + s.total + " held" : ""}</p><p class="next">${esc(s.next)}</p>`;
      return `<article class="step"><span class="stepnum">0${i+1}</span><div>
        <div class="row-head"><h3><a href="#${s.skill}">${esc(skills.get(s.skill).title)}</a></h3>${tag(s.state)}</div>
        <p>${esc(s.question)}</p>${details}</div></article>`;
    }).join("") +
    `<div class="decision"><b>Decision boundary</b><p>${esc(p.decision)}</p></div>` +
    heading("Reproduce this play") + code("python -I -B -S workflows/play.py " + p.id + (alternate ? " --practice" : " --demo")) +
    heading("Prepare an agenda for your own files") + code("python -I -B -S workflows/play.py " + p.id + " --plan") +
    `<div class="links">${link("../workflows/README.md","Agenda instructions")}${link("../workflows/plays.json","Step definitions")}</div>`;
}
function skillPage(s){
  const p = db.recipes.find(x => x.steps.some(t => t.skill === s.id));
  const step = p.steps.find(t => t.skill === s.id);
  const base = "../skills/" + s.id + "/";
  const sample = s.sample;
  const run = s.typed ? "python -I -B -S skills/" + s.id + "/scripts/run.py --demo" :
    "python -I -B -S skills/" + s.id + "/scripts/handoff.py --demo";
  const env = s.engine === "node" ? "Python 3.11+ and Node.js 22.13+" : "Python 3.11+";
  return intro("Skill  /  "+p.title,s.title,step.ask) +
    `<div class="links">${link(base+"SKILL.md","Guide")}${link(base+"references/input.md","Input contract")}
    ${s.typed ? link(base+"references/input.schema.json","JSON Schema") : link(base+"references/review.md","Second review")}
    ${link("../checks/"+s.id+".json","Full demo result")}</div>` +
    heading("Try the local example") + code(run) +
    `<p class="note">${env} · Local inputs ${mono(s.input)}</p>` +
    `<article class="box"><div class="row-head"><h3>${esc(title(sample.owner))}</h3>${tag(sample.state)}</div>
    ${sample.issues ? `<p class="note">${Object.entries(sample.issues).map(([k,v])=>esc(title(text(k)))+" × "+v).join(" · ")}</p>` : ""}
    ${facts(sample.metrics,s.id)}<p class="request">${esc(sample.next)}</p></article>` +
    heading("Check the source inputs") +
    `<p>${esc(s.short)}. Use the original input contract to confirm the observation window and unit of measure.</p>` +
    `<div class="links">${s.input.split(" ").map(name=>link(base+"examples/"+name, name)).join("")}
    ${s.typed ? link(base+"examples/hold.json","Missing record")+link(base+"examples/repaired.json","Repaired input") :
     link(base+"examples/handoff.expected.json","Expected handoff")}</div>` +
    heading(s.decision.ask) +
    `<article class="box"><p>${esc(s.decision.verify)}</p><p class="request">${esc(s.decision.protect)}</p>
    <p class="note">Compare ${s.decision.metrics.map(k=>esc(text(k))).join(" · ")}</p>
    ${code("python -I -B -S skills/"+s.id+"/scripts/compare.py --demo")}
    <a href="#${esc(s.decision.related)}">Related review · ${esc(skills.get(s.decision.related).title)}</a></article>` +
    (s.typed ? heading("Start with CSVs") + code("python -I -B -S workflows/exports.py --skill "+s.id+" --templates "+s.id+"-example") : "") +
    heading("Use it in a playbook") + playCard(p);
}
const normalize = s => s.toLowerCase().replace(/[^a-z0-9]+/g," ").trim();
function results(query){
  const words = normalize(query).split(" ").filter(Boolean);
  const matches = value => {
    const haystack = normalize(value);
    return words.every(term => haystack.includes(term) ||
      (term.length > 4 && term.endsWith("s") && haystack.includes(term.slice(0,-1))));
  };
  const items = db.skills.filter(s => matches([s.title,s.id,s.terms,s.short,s.prompt,s.sample.owner].join(" ")));
  const agenda = db.recipes.filter(p => matches([p.id,p.title,p.question,p.when,...p.steps.map(s=>s.ask)].join(" ")));
  const campaign = matches("campaigns to cash credit attribution multiple touches first last multi touch applied invoices receipts payments CRM spend");
  const operating = matches("crm migration data quality routing simulation coverage booking grain SQL forecast model cutoff readback rollback pipeline territory slippage outbox");
  const desks=Object.keys(deskTopics).filter(k=>matches("review desk "+k+" "+deskTopics[k].head+" "+plays.get(k).title));
  const count = items.length + agenda.length + Number(campaign) + Number(operating) + desks.length;
  note.textContent = count + " matches";
  return intro("Search",count === 1 ? "1 match" : count+" matches",count ? "Choose a skill for one check or a playbook for an ordered review." :
    "Try a shorter term such as renewal, discount, SLA or cash.") +
    (desks.length ? heading("Linked reviews") + `<div class="grid">${desks.map(k=>`<a class="tile" href="#review-${k}"><h3>${esc(deskTopics[k].tab)}</h3><p>${esc(deskTopics[k].head)}</p></a>`).join("")}</div>` : "") +
    (operating ? '<a class="tile" href="#operations"><h3>CRM to forecast</h3><p>Change the staffing plan and follow a deal through the cutover.</p></a>' : "") +
    (campaign ? heading("Interactive case") + campaignCard() : "") +
    (items.length ? heading("Skills · "+items.length) + `<div class="grid">${items.map(skillCard).join("")}</div>` : "") +
    (agenda.length ? heading("Playbooks · "+agenda.length) + `<div class="grid">${agenda.map(playCard).join("")}</div>` : "");
}
let assumptions = 0, accountIndex = 4;
const levers = [
  ["Use corrected evidence", "Resolve disputed identities, receipts, buyer evidence and history."],
  ["Restore South", "Let R3 take the South mid-market request."],
  ["Remove R5", "Test the loss of one flexible East slot."],
  ["Move P4 to January", "Push the largest open deal past the period."],
  ["Double the rate shock", "Widen stage assumptions from 10 to 20 percentage points."]
];
function opsPage(){
  const c = db.operations[assumptions], a = c.accounts[accountIndex], f = c.rate;
  const at = x => x.rep ? esc(x.rep) + " at " + Math.floor(x.minute/60) + ":" +
    String(x.minute%60).padStart(2,"0") : esc(title(text(x.status)));
  const field = (term, value) => `<div><dt>${esc(term)}</dt><dd>${value}</dd></div>`;
  const list = items => items.length ? items.join(" · ") : "None";
  const far = Math.max(f.target_minor, f.upside_minor);
  const marker = n => (n * 100 / far).toFixed(3) + "%";
  const command = "python -I -B -S workflows/operations.py --demo" + ((assumptions & 1) ? " --repaired" : "");
  const flags = Object.entries(a.flags);
  const blocked = c.accounts.filter(x => Object.keys(x.flags).length);
  return intro("Revenue operations  /  30 Nov 2026","What changes at cutover?",
    "Follow eight accounts from the import to a proposed territory map and a December forecast. Try a different plan without changing the source.") +
    `<section class="op-band" aria-label="Operating summary">
      <div class="row-head"><span>Projected bookings</span>${tag(c.state)}</div>
      <div class="op-value">${usd(f.base_minor)} <small>of ${usd(f.target_minor)}</small></div>
      <div class="op-range" aria-hidden="true"><i style="width:${marker(f.booked_minor)}"></i>
        <b style="left:${marker(f.downside_minor)};width:${marker(f.upside_minor-f.downside_minor)}"></b>
        <em style="left:${marker(f.base_minor)}"></em><span style="left:${marker(f.target_minor)}"></span></div>
      <div class="op-legend"><span>Booked <strong>${usd(f.booked_minor)}</strong></span>
        <span>Range <strong>${usd(f.downside_minor)} – ${usd(f.upside_minor)}</strong></span>
        <span>Gap <strong>${usd(f.gap_minor)}</strong></span></div>
      <p>${f.unknown_labels ? f.unknown_labels+" mature outcomes remain unknown." : "Both stage cohorts have complete outcomes."}
      These are planning scenarios. The shaded range has no assigned confidence level.</p>
    </section>` +
    heading("Change the assumptions",`<div class="select"><button data-preset="0">Reset</button><button data-preset="3">Resolve example</button></div>`) +
    `<div class="op-levers">${levers.map(([name,note],i)=>
      `<button data-lever="${i}" aria-pressed="${Boolean(assumptions & (1<<i))}"><span>${esc(name)}</span><small>${esc(note)}</small></button>`).join("")}</div>` +
    heading("Inspect the four decisions") +
    `<div class="grid">${[
      ["stage","Migration",usd(c.crm.quarantined_minor)+" quarantined",c.crm.creates+" creates · "+c.crm.updates+" updates · "+c.crm.protected+" retained restrictions","crm-migration"],
      ["cutover","Delivery","Confirmed through "+c.sync.safe_through,usd(c.receipt.absolute_gap_minor)+" gross discrepancy · "+usd(c.receipt.net_gap_minor)+" net","event-delivery"],
      ["assignments","Territories",c.route.baseline_placed+" → "+c.route.proposed_placed+" leads placed",c.route.displaced+" displaced · "+c.route.newly_placed+" gained · "+c.route.excluded+" excluded","routing-simulation"],
      ["pipeline","Booking grain",usd(c.grain.unique_minor)+" matched once",usd(c.grain.inflation_minor)+" duplicated · "+usd(c.grain.missing_minor)+" missing","warehouse-grain"]
    ].map(([key,label,metric,why,slug])=>`<article class="box"><div class="row-head"><h3><a href="#gtm-${slug}">${label}</a></h3>${tag(c.gates[key].state)}</div>
      <div class="op-big">${metric}</div><p class="note">${why}</p>${c.gates[key].blockers.length?
      `<p class="op-block">Resolve ${c.gates[key].blockers.map(x=>esc(x.replaceAll("-"," "))).join(" · ")}</p>`:""}</article>`).join("")}</div>` +
    heading("Trace one destination",switcher("target",c.accounts.map(x=>x.key),accountIndex)) +
    `<article class="box"><div class="row-head"><h3>${esc(a.key)} · ${esc(title(text(a.action)))}</h3>
        <small>${blocked.length} of ${c.accounts.length} accounts have findings</small></div>
      <dl class="op-detail">${field("Proposed fields",list(a.fields.map(x=>esc(text(x)))))}
        ${field("Delivery",list(a.delivery.map(x=>esc(title(text(x))))))}
        ${field("Original assignment",at(a.old))}${field("Proposed assignment",at(a.new))}
        ${field("Booking matches",list(a.bookings.map(x=>esc(x.id)+" × "+x.matches)))}
        ${field("Weighted pipeline",list(a.deals.map(x=>esc(x.id)+" "+usd(x.weight)+" of "+usd(x.value)+" · "+esc(text(x.status)))))}</dl>
      ${flags.length ? flags.map(([id,issues])=>`<p class="request"><a href="#gtm-${esc(id)}">${esc(skills.get("gtm-"+id).title)}</a> · ${issues.map(x=>esc(text(x))).join(", ")}</p>`).join("") :
      '<p class="request">No row findings for this account. The four decisions above still apply.</p>'}
    </article>` + heading("Reproduce this plan") +
    '<p>Save this local overlay as '+mono("plan.json")+' at the repository root. Each change affects only the simulated plan.</p>' +
    code(JSON.stringify(c.change)) + code(command+" --overlay plan.json --account "+a.key) +
    `<div class="links">${link("../workflows/operations.md","Workflow guide")}${link("../warehouse/operations.sql","SQL models")}
    ${link("../warehouse/recipes.sql","Queries")}<a href="#planning">Planning playbook</a></div>`;
}

// Only the static, fictional states compiled by the local review engine are available here.
const timingTopics = new Set(["intake","adjustments","vintages","dispatches"]);
const deskTopics = {
  intake: {
    tab:"Inbound", head:"Can two reviews beat the highest-scoring request?", main:"points", label:"Priority points covered before the deadline",
    lesson:"A uses all twelve minutes for eleven points. Restore the submission, calendar, acceptance and effort evidence. See why B must go before C and why F is still invisible at 10:00.",
    changes:["Verify A’s original submission.","Sign off the East calendar for B.","Verify the transfer receipt for C.","Confirm ten minutes for D."],
    metrics:["Reviews proposed","Points covered","Minutes used","Minutes left","Waiting","Slow intake","Unseen"],
    stress:"Change staffed minutes", plan:"Internal review order", focus:["points","used_min","waiting"],
    explain:"At eleven minutes D wins. At twelve B then C finish on time for fourteen points. More time can replace an earlier choice. Suppression and ownership stay fixed."
  },
  adjustments: {
    tab:"Conversions", head:"Why does a flat order count hide two corrections?", main:"net_minor", label:"Signed change across attributed events",
    lesson:"One order disappears and another arrives late. A restatement replaces the full amount. Read B beside D to see why retracting an event differs from keeping a conversion at zero.",
    changes:["Reconcile the duplicate payload for A.","Verify B’s subject match.","Verify C’s replacement receipt.","Tie D to the frozen version."],
    metrics:["Proposed corrections","Proposed change","Attributed conversions","All attributed changes","Net count change","Count corrections","Expired differences"],
    stress:"Change the attribution or reopening rule", plan:"Corrections for review", focus:["proposed","proposed_minor","exceptions"],
    explain:"At a lookback of 119 minutes B loses credit. A floor of 200 includes C. At 201 it drops out. An expired difference still needs escalation."
  },
  vintages: {
    tab:"Forecast", head:"Could the forecast team have known that number?", main:"open_weighted_minor", label:"Reproducible weighted open pipeline",
    lesson:"Advance the warehouse receipt cutoff without moving the forecast meeting. A late version changes A. Opposing twenty-cent differences cancel in the total but still affect the individual lines.",
    changes:["Confirm A’s meeting version.","Verify the published GBP rate.","Confirm C’s stage and date.","Check D’s cited report."],
    metrics:["Included lines","Weighted open","Won separately","Later evidence","No usable rate","Other disputes"],
    stress:"Check the forecast assumptions", plan:"Supported lines", focus:["open_weighted_minor","won_minor","unpriced"],
    explain:"At 50 minutes the GBP quote expires. At 51 it fits. Raise the tolerance to twenty cents and C returns. Later evidence still disqualifies A."
  },
  dispatches: {
    tab:"Fulfillment", head:"Can a flat queue hide a real reduction?", main:"comparable", label:"Lanes supporting a comparable result",
    lesson:"A uses two shipments for one obligation. B covers two obligations with one. Review the definition bridge before quoting a rate. A recent check can still leave F’s feed incomplete.",
    changes:["Confirm A’s second dispatch.","Tie B’s EUR reversal to its receipt.","Check both counts for C.","Verify D’s queue watermark."],
    metrics:["Comparable lanes","Shipments","Completed jobs","Open jobs","Definition breaks","Waiting for feed","Currencies kept apart"],
    stress:"Adjust the close requirements", plan:"Comparable lanes", focus:["comparable","waiting","completed"],
    explain:"The 50% fill boundary admits B. D reaches the coverage cutoff exactly and fails a one-minute buffer. Each balance keeps its own currency."
  },
  research: {
    tab:"Research", head:"Where should thirty research minutes go?", main:"points", label:"Priority points in the queue",
    lesson:"A domain names two sites. Two copies of a story have one original publisher. Settle those differences before choosing which accounts deserve time.",
    changes:["Confirm the East site for A.","Validate the unchanged page and new parser.","Verify A’s second independent publisher.","Obtain the twenty-minute estimate."],
    metrics:["Investigations","Priority points","Minutes used","Minutes left","Confirmed and eligible","Syndicated copies"],
    stress:"Change the research budget", plan:"Research queue", focus:["points","prioritized","used_min"],
    explain:"Try 25, 30 and 35 minutes. Watch B leave and reenter. Change the freshness or corroboration rule separately. Research is the only proposed action."
  },
  positioning: {
    tab:"Product claims", head:"Which claims survive a rollout change?", main:"live_inspection", label:"Live placements to check",
    lesson:"A shift from 20% to 25% is five points or 25% relative growth. Follow one incorrect unit from its approved source through a translated page to an email.",
    changes:["Verify the rollout for A.","Correct the unit to percentage points.","Restore the Spanish pilot warning.","Trace the corrected page through the email."],
    metrics:["Within audience","Pilot only","Withheld","Narrow the claim","Live to check","Unresolved assets"],
    stress:"Move the rollout boundary", plan:"Placements to review", focus:["limited","rescope","live_inspection"],
    explain:"The pilot reader is in bucket 2400. A cap of 2400 basis points still excludes that bucket. A cap of 2401 includes it. Other assets may need narrower wording."
  },
  enablement: {
    tab:"Enablement", head:"Can an earlier answer be used again?", main:"reuse", label:"Drafts eligible for reuse review",
    lesson:"A stored answer can have the right wording and still be unusable. Recheck the document, reader and exact range. Follow A through a parser change and D through a revoked grant.",
    changes:["Verify A’s effective edition.","Move the anchor to code point 19.","Confirm A’s reader and purpose.","Verify the earlier review record."],
    metrics:["Reuse candidates","Refresh citation","Parse again","Rewrite","Access denied","No current edition"],
    stress:"Vary access and citation windows", plan:"Eligible reviews", focus:["reuse","recite","denied"],
    explain:"B has three days of access left and a four-day-old review. See why a new citation can solve one problem while a shorter grant still blocks the answer."
  },
  references: {
    tab:"References", head:"Can three deals share a shortlist?", main:"matched", label:"Distinct proposed matches",
    lesson:"Two teams want the same advocate. Verify rights and customer outcomes before comparing fit. An old unanswered invitation still blocks a new request.",
    changes:["Verify A’s reference call grant.","Check A’s customer outcome.","Complete the first conflict screen.","Reconcile A’s contact history."],
    metrics:["Covered deals","Unfilled","Fit points","Eligible pairs","Rights exclusions","Capacity exclusions"],
    stress:"Protect advocate capacity", plan:"Deal / advocate", focus:["matched","feasible","points"],
    explain:"Compare the current assignment with a one-request cap. Choosing the highest score for the first deal can strand the second. Each proposal uses an advocate at most once."
  },
  presales: {
    tab:"Demos", head:"Which demo gets the last specialist?", main:"greedy_gap_minor", label:"Value lost by taking the largest route first",
    lesson:"A second slot pays just one cent more for A. It is worth $284 more to B. Protect outstanding bookings first, then see which route clears for C.",
    changes:["Open S3 five minutes earlier.","Confirm the matching release for S3.","Verify the current C3 price.","Reconcile the review revision on A2."],
    metrics:["Flexible value","Margin-first gap","Cost to keep prior","Proposed demos","Protected requests","Best assignments"],
    stress:"Withdraw a slot", plan:"Proposed routes", focus:["flexible_minor","greedy_gap_minor","proposed"],
    explain:"Close one available slot at a time. The fourth slot remains committed. A move between slots can leave the request count unchanged."
  },
  placements: {
    tab:"Media plan", head:"Which campaigns fit without over-contacting anyone?", main:"net_minor", label:"Modeled contribution after package spend",
    lesson:"B and C fit the budget but compete for P3’s last contact. Compare complete packages and keep the individual opt-out and timing checks in force.",
    changes:["Extend D through December 3.","Check the revised landing page for B.","Confirm A’s audience through the flight.","Verify E’s package economics."],
    metrics:["Net contribution","Planned spend","Next budget step","Contact limit cost","Gap to proposal","People over limit in proposal","Unique reach","Touches","Packages"],
    stress:"Change the budget", plan:"Selected campaigns", focus:["net_minor","spend_minor","reach"],
    explain:"The recipient limits stay fixed. Find the first cent that changes the result. HOLD on a lower ceiling means the submitted plan no longer fits."
  },
  concessions: {
    tab:"Renewals", head:"Which renewals protect the downside together?", main:"protected_floor_minor", label:"Lower of the two portfolio gains",
    lesson:"R1 and R2 move in opposite directions. Sum their gains in each shared demand scenario before comparing the weaker outcome. Keep forecast exposure separate.",
    changes:["Match the phase for R1.","Refresh the rate evidence for R2.","Reconcile R3’s expiring amount.","Verify the scenarios for R4."],
    metrics:["Eligible offers","Protected low","Weighted plan low","Protected mean","Weighted mean","Cost of protection","Protected spend","Open base","Expected discount · protected","Expected discount · weighted","Gross retention ceiling"],
    stress:"Change demand, capacity or a renewal outcome", plan:"Highest weighted mean", focus:["weighted_mean_minor","weighted_floor_minor","protected_floor_minor","open_minor","gross_ceiling_bps","protected_expected_discount_minor"],
    explain:"A and B describe the entire cohort. Compare the choices for the highest weighted mean with the choices for the highest lower outcome."
  },
  clarifications: {
    tab:"Discovery", head:"What happens if the buyer stays silent?", main:"review_premium", label:"Simulated replies ready for premium review",
    lesson:"Follow Q6, Q10 and Q12 across the two expiry boundaries. Compare the immediate choice with silence. A withdrawn permission closes the reply even when its terms match.",
    changes:["Refresh Q6’s clock evidence.","Verify the original grant.","Complete the silence weight.","Match the response to the current terms."],
    metrics:["Premium review","Standard review","Denied","Reply closed","Keep now","Decline","Unresolved"],
    stress:"Change the question policy", plan:"Internal reply reviews", focus:["review_premium","review_standard","keep_now"],
    explain:"The first alternative protects the entire immediate fallback. The other removes every weight. Neither can restore a denied right. No question is sent."
  },
  economics: {
    tab:"Workload", head:"What will the automation really save?", main:"known_minor", label:"Cost recorded so far",
    lesson:"Setup is shared across six requests. Follow-up adds active work. Waiting is separate, and the planning assumptions require their own evidence.",
    changes:["Close the missing and open duties.","Shift the break and extend verification.","Confirm E2 and its ticket closure.","Verify the exception path and its repair time."],
    metrics:["Cost so far","Missing or open","Unplaced minutes","Payback · months","Downside · months"]
  },
  journeys: {
    tab:"Campaigns", head:"Who stays out of the next wave?", main:"shortlist", label:"People shortlisted for review",
    lesson:"P5 can qualify for the list and still belong in the holdout. Keep exposure history and today’s preferences separate. The margin range covers missing data only.",
    changes:["Reconcile audience membership and P2’s score.","Set the step order and confirm P7’s opt-out.","Correct the cross-account link and exposure tags.","Confirm the last control outcome."],
    metrics:["Shortlist","Holdout members","Mixed groups","Lower margin","Upper margin","Reviewed contrast"]
  },
  subscriptions: {
    tab:"Subscriptions", head:"Which balances deserve a second look?", main:"accounted_open_minor", label:"Open balance on the recorded invoices",
    lesson:"C1 changed plans and had two overlapping incidents. Its second payment can still settle. Credit, cash and disputed balance each have separate evidence.",
    changes:["Rebuild the mid-month charges.","Count overlapping downtime once.","Resolve A2 and reconcile the balances.","Complete the missing cohort month."],
    metrics:["Settled cash","Unknown receipts","Open balance","Manual review","Payback reversals"]
  },
  backfills: {
    tab:"Warehouse", head:"What is hiding inside a balanced load?", main:"gross_gap_minor", label:"Gross gap to the restatement",
    lesson:"D3 and D4 offset each other. Compare business days before summing. An updated plan only shows the sequence, and a readback still has to prove each change.",
    changes:["Restore types, units and required fields.","Reconcile weekday totals and keys.","Read back the two restated days.","Confirm B2 and reserve the full window."],
    metrics:["Affected outputs","Row differences","Revenue gap","Blocked jobs","Planned minutes"]
  }
};
let revision = 0, selectedRow = 0;
const activeDesk = () => location.hash.startsWith("#review-") &&
  Object.hasOwn(deskTopics,location.hash.slice(8)) ? location.hash.slice(8) : "";
let stressChoice = 0;
function sensitivity(name, topic) {
  const series = db.stress[name];
  if (!series) return "";
  if (revision!==15) return '<p class="stress-note">Select <strong>All corrections</strong> to compare planning assumptions against the checked example.</p>';
  const current=series[stressChoice], base=series[0];
  const label=r=>r.setting==="ceiling_minor" ? "Budget "+usd(r.value) : r.label;
  const ids=xs=>xs.length ? xs.map(esc).join(" · ") : "None";
  const pretty=key=>topic.metrics[Object.keys(base.metrics).indexOf(key)];
  const fields=topic.focus.map(k=>{
    const metric=current.metrics[k], old=base.metrics[k], gap=metric-old;
    const change=metric===null || old===null ? "Withheld" : gap ? (gap>0?"+":"")+fmt(k,gap) : "No change";
    return `<div><dt>${esc(pretty(k))}</dt><dd>${esc(fmt(k,metric))}</dd><small>${esc(change)}</small></div>`;
  }).join("");
  const moves=current.changes.map(row=>{
    const prior=row.from_route||title(text(row.was)), now=row.to_route||title(text(row.now));
    return `<li><strong>${esc(row.id)}</strong> ${esc(prior)} <span aria-label="to">→</span> ${esc(now)}</li>`;
  }).join("");
  return heading(topic.stress)+
    `<section class="box stress"><p>${esc(topic.explain)}</p><div class="stress-options">`+
    series.map((r,i)=>`<button data-stress="${i}" aria-pressed="${i===stressChoice}">${esc(label(r))}</button>`).join("")+
    `</div><div class="stress-compare"><div><span>${esc(topic.plan)}</span><strong>${ids(current.plan)}</strong></div>`+
    (name==="concessions"?`<div><span>Best downside</span><strong>${ids(current.downside)}</strong></div>`:"")+
    `<div><span>Changes from current</span><strong>${current.changes.length} records</strong></div></div>`+
    (current.state==="HOLD" ? `<p class="stress-warning">${tag("HOLD")} The original proposal exceeds this ceiling. The selected alternative fits.</p>` : "")+
    `<dl class="facts desk-metrics">${fields}</dl>`+
    (moves?`<ul class="stress-list">${moves}</ul>`:"")+
    code("python -I -B -S workflows/tradeoffs.py "+name+" --demo --memo")+
    `<div class="links">${link(timingTopics.has(name)?"../workflows/timing.md":"../workflows/allocation.md","Planning guide")}${link("../warehouse/scenarios.sql","Scenario tables")}</div></section>`;
}
function linkedReview(name){
  const topic=deskTopics[name], recipe=plays.get(name), series=db.desks[name], base=series[0], now=series[revision];
  const picked=now.trace[selectedRow], old=base.trace[selectedRow], next=now.next;
  const flags=recipe.steps.filter((s,i)=>revision & (1<<i)).map(s=>s.skill.slice(4));
  const cli="python -I -B -S workflows/desk.py "+name+" --demo"+
    (revision===15 ? " --corrected" : (revision ? " --replace "+flags.join(" ") : ""));
  const display=(k,v)=>v===null?"Withheld":typeof v==="object" ?
    Object.entries(v).map(([a,b])=>a+" · "+text(b)).join(", ")||"None" : fmt(k,v);
  const items=Object.entries(now.metrics).map(([k,v],i)=>
    `<div><dt>${esc(topic.metrics[i])}</dt><dd>${esc(display(k,v))}</dd>`+
    `<small>Original · ${esc(display(k,base.metrics[k]))}</small></div>`);
  const choices=series.flatMap((cut,i)=>cut.trace[selectedRow].hold ? [] :
    [{i,labels:recipe.steps.filter((s,j)=>i & (1<<j)).map(s=>skills.get(s.skill).title),cut}]);
  const fewest=Math.min(...choices.map(d=>d.labels.length));
  const options=choices.filter(d=>d.labels.length===fewest).map(d=>
    `<button class="desk-min" data-proof="${d.i}" aria-pressed="${revision===d.i}">`+
    `<strong>${d.labels.length ? "Try "+esc(d.labels.join(" + ")) : "See original evidence"}</strong>`+
    `<small>${esc(picked.id)} · ${esc(title(text(d.cut.trace[selectedRow].action)))} / Whole review · ${esc(d.cut.state)}</small></button>`);
  const diagnostic=`<h3>What clears the exception for ${esc(picked.id)}?</h3>`+
    `<p class="note">${!choices.length?"None of these alternatives clear this record.":fewest ?
      "Fewest input changes from the original across 16 combinations. Compare the record with the whole review." :
      "The original record has no linked exception."} Suppression, holdout and dispute rules still apply.</p>`+
    options.join("");
  const labels={due_min:"Due · minute from start",finish_work_min:"Completion · staffed minutes from now",
    remaining_min:"Remaining staffed minutes",age_min:"Rate age · minutes",basis_effect:"Effect of definition · jobs",
    same_basis:"Comparable change · jobs",open_jobs:"Open obligations",active_s:"Active seconds",repair_s:"Repair seconds",wait_minutes:"Calendar wait · min",late_min:"Minutes late",
    threshold_n:"Yes threshold numerator",threshold_d:"Yes threshold denominator",
    planned_wait_min:"Planned wait · min",gap_rows:"Row difference",gap_minor:"Gross gap",excluded:name==="references"?"Excluded candidates":"Deferred steps"};
  const evidence=Object.keys(picked.values).map(k=>{
    const a=old.values[k],b=picked.values[k], show=x=>x===null?"—":
      name==="dispatches" && k==="net_minor" ? esc(picked.values.currency+" "+(x/100).toFixed(2)) : esc(display(k,x));
    return `<tr><th scope="row">${esc(labels[k]||title(text(k.replace(/_minor$/,""))))}</th><td>${show(a)}</td>`+
      `<td class="${JSON.stringify(a)===JSON.stringify(b)?"":"changed"}">${show(b)}</td></tr>`;
  });
  return `<nav class="desk-tabs" aria-label="Linked reviews">${Object.entries(deskTopics).map(([k,c])=>
    `<a href="#review-${k}"${k===name?' aria-current="page"':""}>${esc(c.tab)}</a>`).join("")}</nav>`+
    intro("Review desk  /  "+recipe.title,topic.head,topic.lesson)+
    `<section class="op-band" aria-label="Current review"><div class="row-head"><span>${esc(topic.label)}</span>${tag(now.state)}</div>`+
    `<div class="op-value">${esc(display(topic.main,now.metrics[topic.main]))} <small>${now.trace.filter(x=>x.hold).length} of ${now.trace.length} records to inspect</small></div>`+
    `<p><strong>${esc(title(next.owner))}</strong> · ${esc(next.task)}</p></section>`+
    heading("Change the evidence",'<div class="select"><button data-edition="0">Original</button><button data-edition="15">All corrections</button></div>')+
    `<div class="op-levers">${recipe.steps.map((s,i)=>
      `<button type="button" data-revise="${i}" aria-pressed="${Boolean(revision & (1<<i))}"><span>${esc(skills.get(s.skill).title)}</span>`+
      `<small>${esc(topic.changes[i])}</small>${tag(now.steps[i])}</button>`).join("")}</div>`+
    `<dl class="facts desk-metrics">${items.join("")}</dl>`+
    sensitivity(name,topic)+heading("Follow a record")+
    `<div class="desk-ids">${now.trace.map((t,i)=>
      `<button type="button" data-person="${i}" aria-pressed="${selectedRow===i}">${esc(t.id)}<small>${esc(title(text(t.action)))}</small></button>`).join("")}</div>`+
    `<article class="box desk-row"><div class="row-head"><h3>${esc(picked.id)} · ${esc(title(text(picked.action)))}</h3>${tag(picked.hold?"HOLD":"REVIEW")}</div>`+
    `<p class="note">${picked.reasons.length ? esc(picked.reasons.map(k=>title(text(k))).join(" · ")):"No linked exception in this record. Check the remaining batch before acting."}</p>`+
    `<table class="money"><thead><tr><th scope="col">Evidence</th><th scope="col">Original</th><th scope="col">Selected</th></tr></thead><tbody>${evidence.join("")}</tbody></table>${diagnostic}</article>`+
    heading("Reproduce the review") + code(cli+" --trace "+picked.id) + code(cli+" --memo")+
    code("python -I -B -S workflows/changes.py "+name+" --demo --record "+picked.id+" --memo")+
    `<div class="links">${link("#"+name,"Open playbook")}${link(timingTopics.has(name)?"../workflows/timing.md":["research","positioning","enablement","references"].includes(name)?"../workflows/evidence.md":"../workflows/reviews.md","CSV workflow")}${link("../warehouse/reviews.sql","Warehouse model")}</div>`+
    `<p class="note">Fictional examples only. An empty cell has no available value. REVIEW means a human decision is still needed.</p>`;
}

function draw(){
  const page = location.hash.slice(1) || "case";
  const q = find.value.trim();
  const selected = q ? "" : activeDesk() ? "review-presales" : skills.has(page) ? "skills" : plays.has(page) ? "plays" : page;
  const current = id => id === selected ? ' aria-current="page"' : "";
  nav.innerHTML = menu.map(([id,name,n]) => `<a href="#${id}"${current(id)}>${name}<small>${n}</small></a>`).join("") +
    '<div class="section-label">By workflow</div>' + db.recipes.map(p =>
      `<a class="chapter" href="#${p.id}"${!q && page === p.id ? ' aria-current="page"' : ""}>${esc(p.title)}</a>`).join("");
  if(q) panel.innerHTML = results(q);
  else if(activeDesk()) panel.innerHTML = linkedReview(activeDesk());
  else if(page === "operations") panel.innerHTML = opsPage();
  else if(page === "campaigns") panel.innerHTML = campaignPage();
  else if(page === "plays") panel.innerHTML = intro(db.recipes.length + " playbooks","Start with an operating question",
    "Preview an exception, trace its dependencies, then try a separate practice case.") +
    heading("Choose a workflow") + `<div class="grid">${db.recipes.map(playCard).join("")}</div>`;
  else if(page === "skills") panel.innerHTML = intro(db.skills.length + " local reviews","Find a check for your export",
    "Search a symptom or follow a workflow. Each skill includes an input contract, a local calculation and an example you can reproduce.") +
    db.recipes.map(p=>heading(p.title) + `<div class="grid">${p.steps.map(s=>skillCard(skills.get(s.skill))).join("")}</div>`).join("");
  else if(plays.has(page)) panel.innerHTML = playPage(plays.get(page));
  else if(skills.has(page)) panel.innerHTML = skillPage(skills.get(page));
  else panel.innerHTML = scenario();
}
function go(){
  find.value = "";
  alternate = false;
  revision = selectedRow = stressChoice = 0;
  draw();
  panel.focus({preventScroll:true});
  window.scrollTo(0,0);
}
document.addEventListener("click", async e => {
  const anchor = e.target.closest('a[href^="#"]');
  if(anchor && anchor.hash === location.hash){
    e.preventDefault();
    go();
    return;
  }
  const button = e.target.closest("button");
  if(!button) return;
  const d = button.dataset;
  if("copy" in d){
    const source = button.previousElementSibling;
    try {
      await navigator.clipboard.writeText(source.textContent);
      button.textContent = "Copied";
      setTimeout(()=>button.textContent = "Copy",1500);
    } catch {
      const selection = window.getSelection();
      selection.removeAllRanges();
      const range = document.createRange();
      range.selectNodeContents(source);
      selection.addRange(range);
      note.textContent = "Command selected. Use your copy shortcut.";
    }
    return;
  }
  const key = Object.keys(d)[0];
  if(key === "stress") stressChoice = Number(d.stress);
  else if(key === "revise") revision ^= 1 << Number(d.revise);
  else if(key === "edition") revision = Number(d.edition);
  else if(key === "proof") revision = Number(d.proof);
  else if(key === "person") selectedRow = Number(d.person);
  else if(key === "lever") assumptions ^= 1 << Number(d.lever);
  else if(key === "preset") assumptions = Number(d.preset);
  else if(key === "target") accountIndex = Number(d.target);
  else if(key === "fix") mask ^= 1 << Number(d.fix);
  else if(key === "set") mask = Number(d.set);
  else if(key === "account") account = Number(d.account);
  else if(key === "win") win = Number(d.win);
  else if(key === "timing") timing = Number(d.timing);
  else if(key === "credit") credit = Number(d.credit);
  else if(key === "exercise") alternate = Boolean(Number(d.exercise));
  else return;
  draw();
  panel.querySelector('[data-'+key+'="'+d[key]+'"]').focus({preventScroll:true});
  note.textContent = key === "stress" ? db.stress[activeDesk()][stressChoice].label+" selected." : activeDesk() ? db.desks[activeDesk()][revision].state+" · "+db.desks[activeDesk()][revision].trace[selectedRow].id+" selected." :
    ["preset","lever","target"].includes(key) ?
    db.operations[assumptions].state+". "+usd(db.operations[assumptions].rate.base_minor)+" forecast. "+db.operations[assumptions].accounts[accountIndex].key+" selected." :
    ["win","timing","credit"].includes(key) ?
    periodNames[timing]+". "+creditNames[credit]+". "+db.cases[mask].attribution[timing].wins[win].deal+" selected." :
    key === "exercise" ? (alternate ? "Practice case" : "Exception case") :
    db.cases[mask].count+" open findings. Account "+db.cases[mask].accounts[account].account+" selected.";
});
find.addEventListener("input",draw);
document.addEventListener("keydown",e=>{
  if(e.key === "/" && document.activeElement !== find && !e.ctrlKey && !e.metaKey && !e.altKey){
    e.preventDefault();
    find.focus();
  } else if(e.key === "Escape" && document.activeElement === find){
    find.value = "";
    draw();
    find.blur();
  }
});
window.addEventListener("hashchange",go);
draw();
