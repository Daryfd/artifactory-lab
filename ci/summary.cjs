const fs = require('node:fs');

module.exports = async ({github,context,core}) => {
  const jobs = await github.paginate(github.rest.actions.listJobsForWorkflowRun,
    {...context.repo, run_id:context.runId, per_page:100, filter:'latest'});
  const matrix = jobs.filter(j => /\[(Auto|Evidence)\]$/.test(j.name));
  const live = jobs.find(j => j.name === 'JFrog OSS [Integration]');
  const status = item => ({
    success:'PASS', failure:'FAIL', skipped:'SKIPPED', timed_out:'FAIL'
  }[item?.conclusion] ?? 'BLOCKED');
  const worst = outcomes => ['FAIL','BLOCKED','SKIPPED','PASS'].find(x => outcomes.includes(x));
  const rows = [];
  for (const [type, count] of [['Task',15],['Pro',10]]) {
    for (let i=1; i<=count; i++) {
      const key = type+' '+String(i).padStart(2,'0');
      const job = matrix.find(j=>j.name.startsWith(key+' —'));
      const step = live?.steps.find(s=>s.name.startsWith(key+' —'));
      const ui = job?.steps.find(s=>s.name.includes('UI evidence'));
      const title = job?.name.split(' [')[0] ?? key;
      const category = job?.name.endsWith('[Auto]') ? 'Auto' : 'Evidence';
      const result = {task:title, Auto:'N/A', Integration:'N/A', Evidence:'N/A'};
      result[category] = status(job?.steps.find(s=>s.number===3));
      if (['Task 03','Task 04','Task 08','Task 11','Pro 06'].includes(key))
        result.Evidence = worst([result.Evidence,status(ui)]);
      if (key==='Task 06') result.Auto = worst([result.Auto,status(step)]);
      else result.Integration = status(step);
      result.result = worst([result.Auto,result.Integration,result.Evidence,status(job)]);
      rows.push(result);
    }
  }
  const publication = rows.at(-1).Integration;
  const markdown = [
    '# Test Summary', '', 'Commit `'+context.sha+'`', '',
    '| Задание | Auto | Integration | Evidence | Результат |',
    '|---|---|---|---|---|',
    ...rows.map(row=>'| '+Object.values(row).join(' | ')+' |'), '',
    '**Pro 10 · publish.yml → временный JFrog** — '+publication, '',
    'Auto — исполнение без JFrog. Integration — запросы к временному OSS. Evidence — архив repeat25.',
    'SKIPPED — зависимый шаг пропущен. BLOCKED — результат недоступен. N/A — тип проверки не применяется.',
    'Отдельный push-workflow publish не использует этот временный стенд.'
  ].join('\n');
  fs.writeFileSync('test-results.json',JSON.stringify({sha:context.sha,run:context.runId,publication,rows},null,2));
  fs.writeFileSync('test-summary.md',markdown+'\n');
  await core.summary.addRaw(markdown).write();
  if (matrix.length!==25 || status(live)!=='PASS' || rows.some(row=>row.result!=='PASS'))
    core.setFailed('Required test or infrastructure step did not succeed.');
};
