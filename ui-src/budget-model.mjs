export const methods={random:'Uniform random',stratified:'Balanced random','pooled-cat':'Pooled CAT','task-cat':'Balanced task CAT','weighted-cat':'Mixture-quota CAT','coverage-cat':'Coverage CAT'};
export const mixtures={uniform:'Equal task weights','focus-0':'BoolQ 70%','focus-1':'IMDB 70%','focus-2':'TruthfulQA 70%','focus-3':'Wikifact 70%'};
export function plan(summary,criteria){
 if(!Object.hasOwn(mixtures,criteria.mixture)||![criteria.mae,criteria.worst].every(v=>Number.isFinite(v)&&v>=0&&v<=100))throw Error('Choose a saved mixture and error limits from 0 to 100 points.');
 return Object.entries(methods).map(([method,name])=>{
 const budgets=[26,52,103].map(budget=>{
  const row=summary.comparisons.find(r=>r.method===method&&r.mixture===criteria.mixture&&r.budget===budget);
  if(!row)throw Error('A required saved comparison is missing.');
  const checks={aggregate:row.mae*100<=criteria.mae,worst_task:row.mean_worst_task_error*100<=criteria.worst};
  return {budget,mae:row.mae*100,mean_worst_task_error:row.mean_worst_task_error*100,mean_task_queries:row.mean_task_queries,interval_coverage:row.interval_coverage,observations:row.rows,checks,meets:checks.aggregate&&checks.worst_task};
 });
 return {method,name,smallest_qualifying_saved_budget:budgets.find(r=>r.meets)?.budget??null,budgets};
 });
}
