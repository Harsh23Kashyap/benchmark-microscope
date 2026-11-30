import fs from 'node:fs';import assert from 'node:assert/strict';import {plan,methods,mixtures} from './budget-model.mjs';
const s=JSON.parse(fs.readFileSync(new URL('../results/summary.json',import.meta.url)));let count=0;
for(const mixture of Object.keys(mixtures))for(const mae of [0,1,2,5,100])for(const worst of [0,5,10,100]){
 const rows=plan(s,{mixture,mae,worst});assert.equal(rows.length,6);
 for(const r of rows){const expected=s.comparisons.filter(x=>x.method===r.method&&x.mixture===mixture).sort((a,b)=>a.budget-b.budget);assert.deepEqual(r.budgets.map(x=>x.budget),[26,52,103]);assert.equal(r.smallest_qualifying_saved_budget,expected.find(x=>x.mae*100<=mae&&x.mean_worst_task_error*100<=worst)?.budget??null);r.budgets.forEach((x,i)=>{assert.equal(x.mae,100*expected[i].mae);assert.equal(x.mean_worst_task_error,100*expected[i].mean_worst_task_error);assert.deepEqual(x.mean_task_queries,expected[i].mean_task_queries);assert.equal(x.interval_coverage,expected[i].interval_coverage);assert.equal(x.meets,x.checks.aggregate&&x.checks.worst_task);});count++;}
}
for(const c of [{mixture:'unknown'},{mae:NaN},{worst:-1},{mae:101}])assert.throws(()=>plan(s,{mixture:'uniform',mae:2,worst:10,...c}));
const missing={...s,comparisons:s.comparisons.slice(1)};assert.throws(()=>plan(missing,{mixture:'uniform',mae:2,worst:10}));
console.log(count,'budget plans verified across all90 saved comparisons; invalid/missing evidence rejected.');
