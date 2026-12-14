// Read-only public-site checks: actual ordinary URLs, fresh URLs, JS and mobile.
import {chromium} from 'playwright';
import {readFileSync,writeFileSync,mkdirSync} from 'node:fs';
import {createHash} from 'node:crypto';
import assert from 'node:assert/strict';
const origin='https://adeebnoor.github.io';
const json=p=>JSON.parse(readFileSync(p,'utf8'));
const navigation=json('data/site-navigation.json');
const identity=json('data/site_identity.json');
const projects=json('data/featured-projects.json');
const focusIds=json('data/homepage-focus.json').projects;
const homeProjects=focusIds.map(id=>projects.find(p=>p.id===id));
const articles=json('data/ideas-content.json').articles;
const dates=json('data/essay-dates.json');
const paths=['/','/index.html','/ar/','/ar/index.html','/ventures.html','/ar/ventures.html','/contact.html','/ar/contact.html','/writing/','/ar/writing/','/ideas/','/ar/ideas/','/healthx/','/ar/healthx/',
 ...['linkedin.html','publications.html','impact.html','research.html','academic-cv.html','executive-cv.html'].flatMap(file=>['/'+file,'/ar/'+file])];
const filename=path=>(path.endsWith('/')?path+'index.html':path).slice(1);
const publicPath=(page,ar)=>(ar?'/ar/':'/')+page.replace(/index\.html$/,'');
mkdirSync('live-critical',{recursive:true});
const evidence={checkedAt:new Date().toISOString(),revision:process.env.GITHUB_SHA,pages:[],errors:[]};
// Allow GitHub Pages to publish this revision before comparing its normal URLs.
let ready=false;
for(let attempt=0;attempt<24;attempt++){
  const matches=await Promise.all(paths.map(async path=>{
    try{const response=await fetch(origin+path+'?release='+process.env.GITHUB_SHA,{headers:{'Cache-Control':'no-cache',DNT:'1'},signal:AbortSignal.timeout(20000)});return response.ok&&(await response.text())===readFileSync(filename(path),'utf8');}catch{return false;}
  }));
  if(matches.every(Boolean)){ready=true;break;}
  console.log('Checking publication of the requested revision:',attempt+1);
  await new Promise(resolve=>setTimeout(resolve,10000));
}
assert.ok(ready,'New source is not yet served by GitHub Pages');
const browser=await chromium.launch();
try{
 for(const mode of ['ordinary','fresh','no-js','mobile']){
  const mobile=mode==='mobile';
  const context=await browser.newContext({viewport:{width:mobile?390:1440,height:1000},javaScriptEnabled:mode!=='no-js',extraHTTPHeaders:{DNT:'1'},serviceWorkers:'block'});
  await context.addInitScript(()=>Object.defineProperty(navigator,'doNotTrack',{value:'1',configurable:true}));
  const page=await context.newPage();page.on('pageerror',error=>evidence.errors.push(error.message));
  for(const path of paths){
   const url=origin+path+(mode==='fresh'?'?audit_check='+process.env.GITHUB_SHA:'');
   // A browser discards the original response body when a client-side redirect fires.
   // Check the original payload separately, then exercise the redirect in the page.
   const original=path.endsWith('/writing/') ? await context.request.get(url) : null;
   const response=await page.goto(url,{waitUntil:'domcontentloaded',timeout:30000});
   if (path.endsWith('/writing/')) {
     const destination = path.replace('/writing/', '/ideas/');
     await page.waitForURL(url=>url.pathname===destination && url.hash==='#essays');
     await page.waitForLoadState('domcontentloaded');
   }
   await page.evaluate(()=>document.fonts.ready);
   const html=await (original||response).text();
   if(original) assert.equal(original.status(),200,path+' redirect source');
   const ar=path.startsWith('/ar/'),lang=ar?'ar':'en';
   const view=await page.evaluate(()=>({
    nav:[...document.querySelectorAll('.site-links a:not(.site-language)')].map(a=>({label:a.textContent.trim(),path:new URL(a.href).pathname})),
    gateway:document.querySelector('#work-and-ideas')?.innerText||null,
    projects:[...document.querySelectorAll('[data-project]')].map(c=>({id:c.dataset.project,name:c.querySelector('h3')?.textContent,visible:!!c.getBoundingClientRect().height,links:[...c.querySelectorAll('.project-actions a')].map(a=>({text:a.textContent.trim(),href:a.getAttribute('href')}))})),
    forms:[...document.querySelectorAll('form[data-inquiry-form]')].map(f=>({kind:f.dataset.kind,fields:[...f.querySelectorAll('input,textarea,select')].map(i=>i.name),visible:!!f.getBoundingClientRect().height})),
    heroAction:document.querySelector('.page-hero .hero-actions .primary')?.getAttribute('href'),
    dates:[...document.querySelectorAll('[data-essay-date]')].map(p=>({slug:p.dataset.essayDate,date:p.querySelector('time')?.dateTime,text:p.innerText,visible:!!p.getBoundingClientRect().height})),
    oldDatingPromise:document.body.innerText.includes('I will date new essays')||document.body.innerText.includes('سأؤرّخ المقالات الجديدة'),
    overflow:document.documentElement.scrollWidth>innerWidth+1
   }));
   const result={path,mode,status:response.status(),sameAsRepository:html===readFileSync(filename(path),'utf8'),sha256:createHash('sha256').update(html).digest('hex'),...view};
   evidence.pages.push(result);
   assert.equal(result.status,200,path);assert.ok(result.sameAsRepository,'Live file differs: '+path+' '+mode);
   assert.deepEqual(view.nav,navigation.map(item=>({label:item.identity_label?identity[item.identity_label][lang]:item[lang],path:item.href?new URL(item.href[lang],'https://adeebnoor.github.io').pathname:publicPath(item.page,ar)})),path+' navigation');
   assert.equal(view.overflow,false,path+' overflow');assert.equal(view.oldDatingPromise,false,path+' obsolete dating promise');
   if(['/','/index.html','/ar/','/ar/index.html'].includes(path)){
    assert.ok(view.gateway,path+' two entry paths');
    assert.equal(await page.locator('.polish-quote').count(),4,path+' leadership references');
    assert.equal(await page.locator('.t-post').count(),3,path+' curated posts');
    assert.equal(await page.locator('#posts-archive').count(),0,path+' no archive on home');
    assert.equal(await page.locator('.field-paper').count(),3,path+' research highlights');
   }
   if (path.endsWith('/linkedin.html') || path.endsWith('/publications.html')) {
    const isWriting=path.endsWith('/linkedin.html');
    const expected=isWriting?json('data/linkedin-posts.json').posts.length:json('data/public-works.json').works.length;
    assert.equal(await page.locator('[data-catalog] [data-entry]').count(),expected,path+' complete records');
    if(mode!=='no-js'){
      const query=page.locator('[data-catalog] input[type=search]');
      await query.fill(isWriting?'الأسبوع الأول':'10.1038/s41598-026-67997-7');
      assert.ok(await page.locator('[data-catalog] [data-entry]:visible').count()>0,path+' search match');
      await query.fill('');
    }
   }
   if(['/','/index.html','/ar/','/ar/index.html','/ventures.html','/ar/ventures.html'].includes(path)){
    const expectedProjects=path.endsWith('/ventures.html')?projects:homeProjects;
    assert.deepEqual(view.projects.map(p=>p.id),expectedProjects.map(p=>p.id),path+' project grid');
    assert.ok(view.projects.every(p=>p.visible),path+' hidden project');
    for(const item of expectedProjects){
     const card=view.projects.find(p=>p.id===item.id);
     const visual=page.locator('[data-project="'+item.id+'"] .project-image');
     assert.equal(await visual.count(),1,path+' original project visual');
     if(item.image){
      assert.equal(await visual.getAttribute('src'),item['image_'+lang]||item.image,path+' original image');
      await visual.scrollIntoViewIfNeeded();
      await visual.evaluate(img=>img.decode());
      assert.ok(await visual.evaluate(img=>img.naturalWidth>0),path+' broken project image');
     }else{
      assert.equal(await visual.getAttribute('viewBox'),item.viewBox,path+' original illustration crop');
     }
     if(item.reviewUrl)assert.ok(card.links.some(link=>link.href===item.reviewUrl),path+' MIYAR request link');
     if(item.ideaUrl)assert.ok(card.links.some(link=>link.href===(ar?'/ar':'')+item.ideaUrl),path+' RIDI essay link');
    }
   }
   if(path.endsWith('/healthx/')){
    assert.equal(await page.locator('.hx-track').count(),5,path+' contribution tracks');
    const pictures=page.locator('.hx-pillar-image');
    assert.equal(await pictures.count(),5,path+' pillar illustrations');
    for(const picture of await pictures.all()){
     assert.ok(await picture.getAttribute('alt'),path+' illustration description');
     await picture.scrollIntoViewIfNeeded();
     await picture.evaluate(img=>img.decode());
     assert.ok(await picture.evaluate(img=>img.naturalWidth>0),path+' broken illustration');
    }
    assert.equal(await page.locator('.hx-benefit').count(),20,path+' problem value impact and assessment');
    await page.evaluate(()=>window.scrollTo(0,0));
    assert.equal(await page.locator('.hx-hub h1').count(),1,path+' main heading');
    assert.equal(new URL(await page.locator('.site-links .site-language').getAttribute('href'),origin).pathname,ar?'/healthx/':'/ar/healthx/',path+' language pair');
    assert.ok((await page.locator('#research').innerText()).includes(ar?'سجل المتطلبات':'Requirement Ledger'),path+' current research focus');
    const researchText=await page.locator('#research').innerText();
    assert.ok(researchText.includes(ar?'إفصاح عن الاختراع لدى جامعة الملك عبدالعزيز':'Invention disclosed to King Abdulaziz University'),path+' patent status');
    assert.ok(!/granted patent|patent granted|براءة ممنوحة/i.test(researchText) && researchText.includes(ar?'اتفاقية سرية':'confidentiality agreement'),path+' pending patent, mechanisms confidential');
    assert.ok(researchText.includes(ar?'المنصة حاليًا في مرحلة البحث والتطوير. النتائج السريرية والتجارية تعتمد على الأدلة والشراكات المستقبلية.':'HEALTHx is currently in research and development. Clinical and commercial outcomes depend on evidence and future partnerships.'),path+' mandatory research-and-development statement');
    const conceptText=await page.locator('.hx-hub').innerText();
    assert.ok(conceptText.includes(ar?'نطاق التطوير والتقييم المقترح، وليست وظائف منتج مكتمل':'proposed development and evaluation scope, not a finished product') && conceptText.includes(ar?'لا يَعِد بنتائج قبل قياسها':'outcomes are not promised before measurement'),path+' planned versus measured results');
    assert.ok((await page.locator('.hx-hub').innerText()).includes(ar?'مسار مقترح من المعرفة السريرية إلى أصول قابلة للتتبع والمراجعة':'A proposed path from clinical knowledge to traceable, reviewable assets'),path+' original concept');
    assert.equal(await page.locator('#participate a.hx-text-link').getAttribute('href'),(ar?'/ar':'')+'/contact.html#inquiry-form',path+' contribution form');
   }
   if(path.endsWith('/contact.html')){
    for(const option of ['executive_search','search_firm']) assert.equal(await page.locator('option[value="'+option+'"]').count(),1,path+' '+option);
    assert.equal(view.heroAction,'#inquiry-form',path+' primary action');
    assert.equal(view.forms.length,1);assert.equal(view.forms[0].kind,'inquiry');assert.ok(view.forms[0].visible);
    for(const field of ['name','email','audience','engagement','timeline','authority','problem','consent'])assert.ok(view.forms[0].fields.includes(field),path+' '+field);
   }
   if(path.endsWith('/writing/')||path.endsWith('/ideas/')){
    assert.deepEqual(view.dates.map(d=>({slug:d.slug,date:d.date})),articles.map(a=>({slug:a.slug,date:dates[(ar?'ar/':'')+a.path.slice(1)].published})),path+' card dates');
    assert.ok(view.dates.every(d=>d.visible),path+' hidden date');
   }
   if(mode==='ordinary'||mobile){
    const name=mode+'-'+path.replaceAll('/','_');
    if(mobile){await page.locator('.site-mobile summary').click();result.mobileNav=await page.locator('.site-mobile nav a').evaluateAll(links=>links.map(a=>({label:a.textContent.trim(),path:new URL(a.href).pathname})));}
    await page.screenshot({path:'live-critical/'+name+'.png'});
    if(mode==='ordinary'){
     if(view.gateway)await page.locator('#work-and-ideas').screenshot({path:'live-critical/'+name+'-gateway.png'});
     if(view.projects.length)await page.locator('#projects').screenshot({path:'live-critical/'+name+'-projects.png'});
     if(view.forms.length)await page.locator('form[data-inquiry-form]').first().screenshot({path:'live-critical/'+name+'-form.png'});
     if(view.dates.length)await page.locator('.ideas-grid').first().screenshot({path:'live-critical/'+name+'-dates.png'});
    }
   }
  }
  await context.close();
 }
 assert.deepEqual(evidence.errors,[],'Page JavaScript errors');
 evidence.passed=true;
}finally{
 evidence.completedAt=new Date().toISOString();
 writeFileSync('live-critical/evidence.json',JSON.stringify(evidence,null,2));
 console.log(JSON.stringify({passed:evidence.passed||false,revision:evidence.revision,views:evidence.pages.length,errors:evidence.errors}));
 await browser.close();
}
