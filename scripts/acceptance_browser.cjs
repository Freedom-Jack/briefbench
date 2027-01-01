// Optional local renderer for the page and diagram task types. No browsing.
const fs = require('node:fs')
const path = require('node:path')
const { chromium } = require(process.env.BRIEFBENCH_PLAYWRIGHT || 'playwright')
const folder = process.cwd()
const job = JSON.parse(fs.readFileSync('input.json', 'utf8'))
const image = name => path.join(folder, name + '.png')

async function diagram(browser, task, size, tag) {
  const spec = task.diagram
  const ctx = await browser.newContext({ viewport: {width:spec.width, height:spec.height},
    offline:true,deviceScaleFactor:size,serviceWorkers:'block' })
  try {
    const page = await ctx.newPage()
    await page.evaluate(data => {
      const v = document.createElement('canvas')
      v.width=data.width*2
      v.height=data.height*2
      v.style.width=data.width+'px'
      v.style.height=data.height+'px'
      document.body.style.margin='0'
      document.body.append(v)
      const g=v.getContext('2d')
      g.scale(2,2)
      g.fillStyle='#fff'
      g.fillRect(0,0,data.width,data.height)
      g.font='bold 15px sans-serif'
      g.fillStyle='#162437'
      g.fillText(data.title,12,22)
      g.font='12px monospace'
      data.rows.forEach((row,i)=>{
        const y=40+i*18
        g.fillStyle=i%2?'#eef3f5':'#fff'
        g.fillRect(0,y-12,data.width,18)
        g.fillStyle='#172734'
        g.fillText(row,10,y)
      })
      for(const [x,y,w] of data.bars) {
        g.fillStyle='#126356'
        g.fillRect(x,y,w,6)
      }
    },spec)
    await page.screenshot({path:image(tag)})
    if(tag==='high')await page.screenshot({path:image('crop'),clip:task.region})
    if(tag==='high')return await page.evaluate(ys=>{
      const canvas=document.querySelector("canvas")
      const g=canvas.getContext("2d")
      return ys.map(y=>{
        const data=g.getImageData(0,Math.round(2*y+3),canvas.width,1).data
        let width=0
        for(let i=0;i<data.length;i+=4)if(data[i]===18&&data[i+1]===99&&data[i+2]===86)width++
        return width/2
      })
    },spec.bars.map(b=>b[1]))
  }finally{await ctx.close()}
}

async function operate(browser, task, content, width) {
  const ctx=await browser.newContext({viewport:{width,height:850},javaScriptEnabled:false,
    offline:true,serviceWorkers:'block',acceptDownloads:false,locale:'zh-CN'})
  const output={width,pass:false}
  try {
    await ctx.route('**/*', route=>route.abort())
    const page=await ctx.newPage()
    page.setDefaultTimeout(2200)
    if(content.length>60000||/<(?:script|iframe|object|embed|base|link|meta[^>]+http-equiv|audio|video)\b|@import|\bon[a-z]+\s*=|(?:https?|file|data):|url\s*\(/i.test(content)){
      output.error='not self-contained'
      return output
    }
    await page.setContent('<meta http-equiv="Content-Security-Policy" content="default-src \'none\'; style-src \'unsafe-inline\'; form-action \'none\'; base-uri \'none\'">'+content)
    await page.screenshot({path:image(String(width))})
    const text=(await page.locator('body').innerText()).replace(/\s+/g,' ')
    output.missing=task.visible.filter(s=>!text.includes(s))
    const a=page.locator('select[name="'+task.select+'"]')
    const b=page.locator('input[name="'+task.input+'"]')
    const c=page.getByRole('button',{name:task.submit,exact:true})
    output.horizontalScroll=await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth+2)
    output.buttonTop=(await c.boundingBox())?.y??null
    const dims=await Promise.all([a,b,c].map(s=>s.boundingBox()))
    output.minControlHeight=Math.min(...dims.map(d=>d?.height||0))
    output.labels=await a.evaluate(e=>!!e.labels?.length)&&await b.evaluate(e=>!!e.labels?.length)
    await a.focus()
    await page.keyboard.press('Tab')
    const next=await b.evaluate(e=>e===document.activeElement)
    await page.keyboard.press('Tab')
    output.tabOrder=next&&await c.evaluate(e=>e===document.activeElement)
    if(task.disabled){
      output.disabled=await a.evaluate((el,v)=>Array.from(el.options).some(o=>o.value===v&&o.disabled),task.disabled)
    }
    await a.selectOption({value:task.value})
    await b.fill(task.fill)
    await c.click({trial:true})
    output.pass=output.disabled!==false&&!output.missing.length&&await c.evaluate((el,t)=>{
      if(!el.form||el.type!=='submit'||!el.form.checkValidity())return false
      const v=new FormData(el.form)
      return v.get(t.select)===t.value&&v.get(t.input)===t.fill
    },task)
  }catch(e){output.error=e.message.split('\n')[0].slice(0,100)}
  finally{await ctx.close()}
  return output
}

;(async()=>{
  const browser=await chromium.launch({executablePath:process.env.BRIEFBENCH_BROWSER,
    headless:true,args:['--disable-background-networking','--disable-extensions','--no-first-run']})
  try{
    const out={version:browser.version()}
    if(job.kind==='image'){
      await diagram(browser,job.case,0.65,'low')
      out.measurements=await diagram(browser,job.case,2,'high')
    }else{
      out.views=[]
      for(const w of [390,1280])out.views.push(await operate(browser,job.case,job.content,w))
    }
    fs.writeFileSync('result.json',JSON.stringify(out))
  }finally{await browser.close()}
})().catch(e=>{console.error(e.message);process.exitCode=1})
