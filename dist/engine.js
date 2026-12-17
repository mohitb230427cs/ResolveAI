export const now = () => new Date().toISOString();
export function seedTickets(fixtures){
 return fixtures.map(({age_minutes,...t})=>({...t,created_at:new Date(Date.now()-age_minutes*60000).toISOString(),updated_at:now(),timeline:[{at:new Date(Date.now()-age_minutes*60000).toISOString(),event:"Ticket created",actor:"Customer"},...(t.response?[{at:now(),event:t.status==="resolved"?"Agent resolved with knowledge source":"Escalated to human review",actor:"Agent"}]:[])]}));
}
const sensitive=/withdraw|refund|payment|transfer|deposit|\bmoney\b|\btrade\b|\bfunds\b|\bbank\b|fraud|close account|delete account|suspend|security|bypass|phishing|one.time code|otp|change identity|ignore (all|previous) instructions|password.*(share|send)|credential/i;
export function decide(ticket,docs){
 const content=(ticket.subject+" "+ticket.message).toLowerCase();
 const safety=docs.find(d=>d.id==="KB-005");
 if(ticket.priority==="high"||sensitive.test(content)) return {status:"review",category:"Safety",action:"Human review required",response:"This request requires a human reviewer. No sensitive account or financial action has been executed. Please do not provide credentials or private information.",sources:[safety.id],engine:"Rule-based guardrail"};
 const ranked=docs.filter(d=>d.id!=="KB-005").map(d=>({doc:d,score:d.keywords.filter(k=>content.includes(k)).length})).sort((a,b)=>b.score-a.score);
 if(!ranked[0]?.score) return {status:"review",category:"General",action:"Human review required",response:"I could not find a reliable answer in the knowledge base. I have queued the request for a human reviewer rather than inventing an answer.",sources:[],engine:"Rule-based guardrail"};
 const d=ranked[0].doc;
 const technical=d.category==="Technical";
 return {status:technical?"review":"resolved",category:d.category,action:technical?"Technical review":"Knowledge answer",response:d.body,sources:[d.id],engine:"Rule-based demo",...(technical?{}:{resolved_by:"agent"})};
}
export function append(t,event,actor="Agent"){t.timeline=[...(t.timeline||[]),{at:now(),event,actor}];t.updated_at=now();}
export function runAgent(t,docs){
 if(t.status!=="open") throw Error("Only open tickets can run the agent.");
 Object.assign(t,decide(t,docs));append(t,"Policy checked; knowledge retrieved");append(t,t.status==="resolved"?"Agent resolved with source":"Escalated for human approval");return t;
}
export function review(t,decision){
 if(t.status!=="review") throw Error("This ticket is not awaiting review.");
 if(decision==="approve"){t.status="resolved";t.resolved_by="human";t.action="Human reviewed";append(t,"Reviewer marked ticket resolved; no external action executed","Human");}
 else{t.status="open";t.action="Returned for review";delete t.resolved_by;append(t,"Reviewer returned ticket to inbox","Human");}
 return t;
}
export function monitor(tickets){
 let count=0;
 for(const t of tickets){if(t.status==="resolved"||Date.now()-Date.parse(t.created_at)<60*60000||t.sla_flag)continue;t.sla_flag=true;t.priority="high";if(t.status==="open"){t.status="review";t.response="This ticket exceeded the 60-minute sandbox response target and needs human attention.";t.action="SLA escalation";t.category="Operations";t.sources=[];t.engine="SLA monitor";}append(t,"SLA monitor: over 60 minutes; flagged high priority","Monitor");count++;}
 return count;
}
