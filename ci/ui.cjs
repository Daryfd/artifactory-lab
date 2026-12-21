// Standard OSS browser controls. Only stage names and numeric counts go to CI.
const { chromium } = require('playwright-core');
const assert = require('node:assert/strict');
const base = 'http://localhost:18082/ui/';
const [action, name, source] = process.argv.slice(2);
let stage = 'launch';
function mark(label) {
  stage = label;
  console.log('UI:', label);
}
async function main() {
  assert.equal(process.env.LAB_HOST, 'github-hosted');
  const browser = await chromium.launch({ channel: 'chrome' });
  try {
    const p = await browser.newPage({ viewport: { width: 1500, height: 960 } });
    p.setDefaultTimeout(20000);
    p.on('response', r => {
      if (r.url().startsWith(base) && r.request().method()==='POST')
        console.log('UI POST status',r.status());
    });
    const exact = label => p.getByText(label, { exact: true }).filter({ visible: true }).last();
    const go = async label => {
      mark(String(label));
      await exact(label).click();
      await p.waitForTimeout(950);
    };
    async function login(password, page=p) {
      mark('login');
      await page.goto(base);
      const field = page.locator('input[type=password]:visible').first();
      mark('login form');
      await field.waitFor();
      await page.locator('input:visible').first().fill('admin');
      await field.fill(password);
      mark('submit login');
      await page.keyboard.press('Enter');
      await field.waitFor({state:'hidden'});
      // On first sign-in the wizard hides the administration menu.
      mark('authenticated landing page');
      await page.waitForFunction(() => /Get Started|All Projects|Reset Admin Password/i.test(document.body.innerText));
      await page.waitForTimeout(2500);
    }
    if (action === 'onboard') {
      await login(process.env.FIRST_LOGIN);
      await go(/^Get Started$/i);
      mark('change administrator password');
      const fields = p.locator('input[type=password]:visible');
      await fields.nth(1).waitFor();
      if (await fields.count() === 3) await fields.first().fill(process.env.FIRST_LOGIN);
      await fields.nth(-2).fill(process.env.ART_PASSWORD);
      await fields.last().fill(process.env.ART_PASSWORD);
      await p.waitForTimeout(800);
      await go('Next');
      await fields.last().waitFor({state:'hidden'});
      // Leave optional proxy and repository setup untouched. Use an independent
      // session so password rotation cannot pass on a cached admin session.
      await p.waitForTimeout(3000);
      await p.close();
      const fresh = await browser.newPage({viewport:{width:1500,height:960}});
      await login(process.env.ART_PASSWORD, fresh);
      mark('new password accepted');
      return;
    }
    await login(process.env.ART_PASSWORD);
    const reminder = p.getByText(/show me again/i).filter({visible:true}).first();
    if (await reminder.isVisible()) {
      await reminder.click();
      await p.waitForTimeout(900);
      await p.keyboard.press('Escape');
      await p.waitForTimeout(700);
    }
    if (action === 'permissions') {
      mark('user management');
      await p.goto(base+'admin/management/users');
      await go(/New User|Create a User|Create User/i);
      const values = ['developer','dev@example.com',process.env.DEV_PASSWORD,process.env.DEV_PASSWORD];
      for (const [i,value] of values.entries())
        await p.locator('input:visible').nth(i+1).fill(value);
      await go('Save');
      await p.waitForTimeout(2500);
      await p.goto(base+'admin/management/permissions');
      await go(/New Permission|Create a Permission/i);
      await p.getByPlaceholder('Enter a unique name').fill('grant-'+name);
      await go('Add Repositories');
      await go(name);
      // The enabled right-arrow moves only the selected item, not the whole list.
      await p.locator('button.el-button--icon:visible:not([disabled])').last().click();
      await p.getByText(/1 Selected Repository/i).first().waitFor();
      await go('OK');
      await p.locator('button').filter({hasText:'Select the users'}).click();
      await p.locator('button.el-button--icon:visible').first().click();
      await go('developer');
      await p.locator('button.el-button--icon:visible:not([disabled])').last().click();
      await p.getByText(/1 Selected user/i).first().waitFor();
      await go('OK');
      await go('developer');
      const label = text => p.locator('label').filter({hasText:text}).first();
      for (const text of ['Read','Deploy/Cache']) {
        if (!await label(text).locator('input').isChecked()) await label(text).click();
        assert(await label(text).locator('input').isChecked());
      }
      assert(!await label('Delete/Overwrite').locator('input').isChecked());
      await go('Create');
      await p.getByText('grant-'+name,{exact:true}).first().waitFor();
      return;
    }
    assert(['Local','Remote','Virtual'].includes(action));
    mark('repositories');
    await p.goto(base+'admin/repositories/local');
    await go(/^Create a Repository/i);
    await go(action);
    await go(action==='Local'?'Generic':'Maven');
    await p.waitForTimeout(1300);
    const field = async label => (await p.evaluateHandle(label =>
      Array.from(document.querySelectorAll('input')).find(x => {
        let parent=x;
        while (parent && parent.querySelectorAll('input').length<=1) {
          if (parent.innerText?.split('\n').some(s=>s.trim()===label)) return true;
          parent=parent.parentElement;
        }
        return false;
      }),label)).asElement();
    mark('repository key');
    await (await field('Repository Key')).fill(name);
    if (action==='Remote') {
      const url=(await field('URL')) || p.locator('input:visible').nth(1);
      assert(/^https?:/.test(await url.inputValue()));
      await url.fill('https://repo.maven.apache.org/maven2');
    }
    if (action==='Virtual') {
      await go(source);
      await p.locator('button.el-button--icon:visible:not([disabled])').last().click();
      await p.getByText(/1 Selected/i).first().waitFor();
    }
    await go('Create '+action+' Repository');
    await exact(name).waitFor();
    mark('repository listed');
  } finally {
    await browser.close();
  }
}
main().catch(error => {
  const reason = ['intercepts pointer events','not enabled','not visible','strict mode violation',
                  'waiting for locator','net::ERR'].find(label=>error.message.includes(label));
  console.error('UI failed at',stage,error.name,reason);
  // Only controlled stage labels are recorded. Never include DOM, input or browser state.
  require('node:fs').writeFileSync(process.env.WORK+'/ui-error.json',
    JSON.stringify({stage, error:error.name, reason}));
  process.exitCode = 1;
});
