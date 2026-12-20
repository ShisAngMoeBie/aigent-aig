import json, threading, http.server, functools, socketserver, sys
from playwright.sync_api import sync_playwright
PORT=8949
handler=functools.partial(http.server.SimpleHTTPRequestHandler, directory='public')
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*a): pass
handler=functools.partial(Q, directory='public')
socketserver.TCPServer.allow_reuse_address=True
srv=socketserver.TCPServer(('127.0.0.1',PORT),handler)
threading.Thread(target=srv.serve_forever,daemon=True).start()
out={}
def chk(r,name,cond,detail=''):
    r[name]={'pass':bool(cond),'detail':str(detail)[:300]}
with sync_playwright() as p:
    b=p.chromium.launch()
    for name,w,h in [('desktop1280',1280,900),('desktopmode980',980,800),('mobile390',390,844)]:
        ctx=b.new_context(viewport={'width':w,'height':h},permissions=['clipboard-read','clipboard-write'])
        pg=ctx.new_page()
        errs=[]; pg.on('pageerror',lambda e:errs.append(str(e)))
        pg.on('console',lambda m:errs.append(m.text) if m.type=='error' else None)
        pg.goto(f'http://127.0.0.1:{PORT}/'); pg.wait_for_timeout(500)
        r={}
        chk(r,'no_overflow',pg.evaluate('document.documentElement.scrollWidth')<=w,pg.evaluate('document.documentElement.scrollWidth'))
        chk(r,'title','SambFun' in pg.title(),pg.title())
        chk(r,'testnet2_pill',pg.locator('.pill').inner_text()=='TESTNET2')
        chk(r,'price_human','nano-UCT' in pg.inner_text('#price'),pg.inner_text('#price'))
        chk(r,'progress','0.0% to graduation' in pg.inner_text('#progress'),pg.inner_text('#progress'))
        chk(r,'estimate_buy','SAMB' in pg.inner_text('#estimate'),pg.inner_text('#estimate'))
        chk(r,'tabs_3',pg.locator('nav.tabs button').count()==3)
        chk(r,'open_sphere_href','sphere.unicity.network/agents/custom' in (pg.get_attribute('#openSphere','href') or ''),pg.get_attribute('#openSphere','href'))
        # chips buy
        for c in ['0.5','1','5']:
            pg.click(f'[data-chip="{c}"]')
            chk(r,f'chip_{c}',pg.input_value('#amt')==c,pg.input_value('#amt'))
        chk(r,'est_5uct','SAMB' in pg.inner_text('#estimate'),pg.inner_text('#estimate'))
        # invalid amount
        pg.fill('#amt','0'); pg.wait_for_timeout(100)
        chk(r,'invalid_amt_msg','Enter an amount' in pg.inner_text('#estimate'),pg.inner_text('#estimate'))
        pg.click('#trade'); pg.wait_for_timeout(200)
        chk(r,'trade_invalid_log','Enter amount > 0' in pg.inner_text('#log'))
        # sell mode disabled at 0
        pg.click('#modeSell')
        chk(r,'sell_disabled_0bal',pg.is_disabled('#trade'))
        chk(r,'sell_chips',pg.locator('[data-chip]').count()==3,pg.locator('#chips').inner_text())
        pg.click('#modeBuy')
        # details
        pg.click('details summary'); chk(r,'details_open',pg.evaluate("document.querySelector('details').open"))
        # launch modal open/close/validation
        pg.click('#openLaunch'); chk(r,'launch_modal',pg.is_visible('#launchModal .sheet'))
        pg.fill('#lname',''); pg.click('#launchBtn'); pg.wait_for_timeout(200)
        chk(r,'launch_validation','Enter token name' in pg.inner_text('#log'))
        pg.fill('#lname','Samb Lobster')
        pg.click('#launchModal [data-close]'); chk(r,'launch_modal_close',not pg.is_visible('#launchModal .sheet'))
        # popup capture stub
        pg.evaluate("""()=>{window.__opened=[];window.open=(u,n,f)=>{window.__opened.push(String(u));return window.open2?null:{closed:false,focus(){},postMessage(){},close(){}}}}""")
        # sign -> popup attempt (fresh connect in click)
        pg.click('#sign'); pg.wait_for_timeout(1200)
        opened=pg.evaluate('window.__opened')
        chk(r,'sign_popup_open',len(opened)>=1 and 'sphere.unicity.network' in opened[0],opened)
        chk(r,'sign_log_guidance','Sphere tab opening' in pg.inner_text('#log') or 'Opening Sphere' in pg.inner_text('#log'),pg.inner_text('#log')[-200:])
        chk(r,'stepper_step1',pg.evaluate("document.querySelector('#stepper span[data-s=\"1\"]').className") in ('on','done'))
        # NFTs tab
        pg.click('[data-tab="nfts"]')
        chk(r,'nfts_visible',pg.is_visible('#tab-nfts'))
        chk(r,'nft_cards_2',pg.locator('.nft-card').count()==2)
        chk(r,'genesis_truncated','a8706de' in pg.inner_text('#genesisIdShort'))
        pg.click('#copyGenesis'); pg.wait_for_timeout(300)
        chk(r,'copy_genesis_log','Genesis NFT ID' in pg.inner_text('#log'))
        # mint modal + validation
        pg.click('#openMint'); chk(r,'mint_modal',pg.is_visible('#mintModal .sheet'))
        pg.fill('#nftName',''); pg.click('#mintNft'); pg.wait_for_timeout(200)
        chk(r,'mint_validation','Enter NFT name' in pg.inner_text('#log'))
        pg.fill('#nftName','Samb Lobster #2'); pg.click('#mintModal [data-close]')
        pg.click('#openMint2'); chk(r,'mint_modal2',pg.is_visible('#mintModal .sheet')); pg.click('#mintModal [data-close]')
        # sheets buy/offer/list
        chk(r,'nft_buy_card_disabled',pg.is_disabled('[data-sheet="buy"]') and 'settlement pending' in pg.inner_text('[data-sheet="buy"]'),pg.inner_text('[data-sheet="buy"]'))
        for sheet,title in [('offer','Make offer'),('list','List / Transfer')]:
            pg.click(f'[data-sheet="{sheet}"]')
            chk(r,f'sheet_{sheet}',pg.is_visible('#nftSheet .sheet') and title in pg.inner_text('#sheetTitle'),pg.inner_text('#sheetTitle'))
            if sheet!='list':
                chk(r,f'sheet_{sheet}_prefill',pg.input_value('#nftId').startswith('a8706de'),pg.input_value('#nftId')[:12])
            pg.click('#nftSheet [data-close]')
        # sheet validations
        pg.click('[data-sheet="offer"]')
        chk(r,'banner_visible',pg.is_visible('#nftBanner') and 'disabled' in pg.inner_text('#nftBanner'),pg.inner_text('#nftBanner'))
        chk(r,'buy_nft_disabled',pg.is_disabled('#buyNft') and 'disabled' in pg.inner_text('#buyNft'),pg.inner_text('#buyNft'))
        pg.fill('#seller','')
        pg.click('#offer'); pg.wait_for_timeout(200)
        chk(r,'offer_validation_seller','Enter seller' in pg.inner_text('#log'))
        pg.fill('#nftId',''); pg.click('#listNft'); pg.wait_for_timeout(200)
        chk(r,'list_validation_id','Enter NFT tokenId to list' in pg.inner_text('#log'))
        pg.click('#dismissBanner'); chk(r,'banner_dismissed',not pg.is_visible('#nftBanner'))
        # backdrop close
        pg.mouse.click(5,5); pg.wait_for_timeout(200)
        chk(r,'backdrop_close',not pg.is_visible('#nftSheet .sheet'))
        # portfolio
        pg.click('[data-tab="portfolio"]')
        chk(r,'portfolio_visible',pg.is_visible('#tab-portfolio'))
        chk(r,'caveat_32601','-32601' in pg.inner_text('#tab-portfolio'))
        pg.click('#copyWho'); pg.wait_for_timeout(300)
        chk(r,'copy_who_log','Wallet id' in pg.inner_text('#log'))
        # referrals footer
        foot=pg.inner_text('footer')
        for code in ['4FYQ09','SG2O70GM','ORB-LX55UZ','2li1au','aicryptoagents','ShisAngMoeBie']:
            chk(r,f'referral_{code}',code in foot)
        hrefs=pg.evaluate("Array.from(document.querySelectorAll('footer a')).map(a=>a.href)")
        chk(r,'referral_links',any('quest.unicity.network/?ref=SG2O70GM' in x for x in hrefs) and any(x.rstrip('/')=='https://muse.ai' for x in hrefs),hrefs)
        chk(r,'meta_referral','SG2O70GM' in (pg.get_attribute('meta[name="referral"]','content') or ''))
        # back to launchpad, screenshot each tab state final launchpad + nfts
        pg.click('[data-tab="launchpad"]'); pg.wait_for_timeout(200)
        pg.screenshot(path=f'fulltest-{name}.png')
        pg.click('[data-tab="nfts"]'); pg.wait_for_timeout(200)
        pg.screenshot(path=f'fulltest-{name}-nfts.png')
        chk(r,'no_page_errors',len(errs)==0,errs)
        chk(r,'no_overflow_final',pg.evaluate('document.documentElement.scrollWidth')<=w)
        out[name]=r; ctx.close()
    b.close()
srv.shutdown()
fails=[]
for vp,checks in out.items():
    for k,v in checks.items():
        if not v['pass']: fails.append(f"{vp}:{k} {v['detail']}")
print(json.dumps(out,indent=1))
print('FULL UI TEST','PASS' if not fails else 'FAIL '+str(fails))
sys.exit(0 if not fails else 1)
