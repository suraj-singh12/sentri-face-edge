"""Browser and focus qualification for the unchanged D3–D4 candidate."""
import argparse
from pathlib import Path
import re
from tempfile import TemporaryDirectory
import time

from qualify import AUDIT, BASE, TREE, audit, campaign_context, fixture, Recorder, running, resource, clock
import extra
from extra import BROWSER_INIT, auth, cdp_values, fresh_process, navigation, ui_case
from playwright.sync_api import sync_playwright, expect
from sentriface.secure_storage import store_master_key


VIEWPORT = {"width": 1440, "height": 1000}
FOCUS = """() => {
  const keys = new WeakMap(); let sequence = 0;
  const name = node => {
    if (!node) return null;
    if (!keys.has(node)) keys.set(node, ++sequence);
    return { id: keys.get(node), tag: node.tagName, name: node.getAttribute?.('aria-label') ||
      (node.tagName === 'BODY' ? '' : (node.textContent || '').trim().slice(0,75)),
      className: typeof node.className === 'string' ? node.className.slice(0,150) : '',
      connected: node.isConnected, visible: Boolean(node.getClientRects?.().length) };
  };
  const trace = [];
  const add = (kind, node, extra={}) => trace.push({kind, time:performance.now(), node:name(node),
    main:document.querySelector('main')?.getAttribute('aria-label'), ...extra});
  const original = HTMLElement.prototype.focus;
  HTMLElement.prototype.focus = function (...args) {
    if (window.focusProbe.enabled) add('script-focus',this);
    const result = original.apply(this,args);
    if (window.focusProbe.enabled) add('after-script-focus',document.activeElement);
    return result;
  };
  for (const kind of ['focusin','focusout','click']) document.addEventListener(kind, e => {
    if (window.focusProbe.enabled) add(kind,e.target);
  },true);
  window.focusProbe={enabled:false, trace, name, reset:()=>trace.splice(0), add};
}"""


def time_budget(seconds):
    audit.LIMIT=seconds
    extra.LIMIT=seconds


def page_context(browser, width=1440, timeout=15000):
    context=browser.new_context(viewport={"width":width,"height":1000})
    context.add_init_script("(" + BROWSER_INIT + ")()")
    context.add_init_script("(" + FOCUS + ")()")
    context.set_default_timeout(timeout)
    return context


def cdp_page(context):
    page=context.new_page()
    cdp=context.new_cdp_session(page)
    cdp.send("Performance.enable")
    return page,cdp


def sign_in(server,page,cdp,rec,label,j):
    auth(page,f"http://127.0.0.1:{server.server_port}/")
    ui_case(page,cdp,rec,label,"sign-in-shell",j,
            lambda:page.get_by_role("button",name="Sign in",exact=True).click(),
            "nav[aria-label='Main navigation']")
    navigation(page,"Events").wait_for()


def click_nav(page,cdp,rec,label,j,name,case,ready,*,feedback=None,finish=None):
    ui_case(page,cdp,rec,label,case,j,lambda:navigation(page,name).click(),ready,
            feedback=feedback,finish=finish)


def events(page,cdp,rec,label,j,details=True):
    click_nav(page,cdp,rec,label,j,"Events","events-first",".events-row:not([disabled])",
              feedback=".events-search-input")
    if not details: return
    loc=page.get_by_label("Search Events")
    loc.fill("Record 00001")
    ui_case(page,cdp,rec,label,"events-filter",j,lambda:loc.press("Enter"),
            ".events-row[data-event-id='E00001']",event="keydown")
    click=page.locator(".events-row[data-event-id='E00001']")
    ui_case(page,cdp,rec,label,"event-detail",j,lambda:click.click(),".events-detail")
    page.get_by_role("button",name="Back to Events",exact=True).click()


def find(page,cdp,rec,label,j):
    ui_case(page,cdp,rec,label,"find-open",j,lambda:page.get_by_role("button",name="Find",exact=True).click(),
            "input[aria-label='Find a person, Event or place']")
    search=page.get_by_role("combobox",name="Find a person, Event or place")
    ui_case(page,cdp,rec,label,"find-search",j,lambda:search.fill("Record 00001"),
            ".find-results [role='option']",feedback=".find-status",event="input")
    page.keyboard.press("Escape")


def people(page,cdp,rec,label,j,details=True):
    click_nav(page,cdp,rec,label,j,"People","people-first",".people-card-main",
              feedback="input[placeholder^='Search name']")
    if not details:return
    field=page.get_by_placeholder(re.compile("^Search name"))
    card=page.locator('.people-card-main[aria-label="Open Record 00123"]')
    ui_case(page,cdp,rec,label,"people-filter",j,lambda:field.fill("Record 00123"),
            '.people-card-main[aria-label="Open Record 00123"]',event="input",
            finish=lambda:expect(page.locator(".people-card-main")).to_have_count(1))
    ui_case(page,cdp,rec,label,"person-detail",j,lambda:card.click(),
            ".people-profile-hero .people-profile-heading h2",
            finish=lambda:page.locator(".people-profile-hero .people-profile-heading h2",
                                      has_text="Record 00123").wait_for())


def world(page,cdp,rec,label,j):
    click_nav(page,cdp,rec,label,j,"World","world-explore",
              "svg[aria-label='World relationship canvas'] .explore-edge")
    toggle=page.locator(".mantine-SegmentedControl-label",has_text="Connections")
    ui_case(page,cdp,rec,label,"world-connections",j,lambda:toggle.click(),
            ".world-person-row")
    zoom=page.get_by_role("button",name="Zoom in",exact=True)
    explore=page.locator(".mantine-SegmentedControl-label",has_text="Explore")
    explore.click()
    graph=page.locator("svg[aria-label='World relationship canvas']")
    old=graph.get_attribute("viewBox")
    ui_case(page,cdp,rec,label,"world-zoom",j,lambda:zoom.click(),
            "svg[aria-label='World relationship canvas'] .explore-edge",
            finish=lambda:expect(graph).not_to_have_attribute("viewBox",old))


def review(page,cdp,rec,label,j):
    click_nav(page,cdp,rec,label,j,"Review photos","review-library",
              ".batch-library-row, [data-review-face][aria-pressed='true']")
    picked=page.locator("[data-review-face][aria-pressed='true']")
    if not picked.is_visible():
        draft=page.locator(".batch-library-row:has([role='progressbar'])")
        resume=draft.get_by_role("button",name="Continue",exact=True).first
        if resume.count():
            ui_case(page,cdp,rec,label,"review-resume",j,lambda:resume.click(),
                    "[data-review-face][aria-pressed='true']")


def breadth(args,rec,browser,n):
    label=f"mixed-{n}"
    sizes={250:6,1000:4,5000:2,10000:2}
    time_budget(48 if n>=5000 else 40)
    with campaign_context(rec,args,label,n) as (server,client,_,_):
        for j in range(sizes[n]):
            with page_context(browser,timeout=audit.LIMIT*1000) as context:
                page,cdp=cdp_page(context)
                try:
                    sign_in(server,page,cdp,rec,label,j)
                except Exception as exc:
                    print("sign-in prerequisite",j,str(exc)[:250],flush=True)
                    continue
                for operation in (events,find,world,review):
                    try:
                        operation(page,cdp,rec,label,j)
                    except Exception as exc:
                        rec.add(kind="browser",fixture=label,case=operation.__name__+"-prerequisite",
                                phase="setup",i=j,ok=False,error=type(exc).__name__,detail=str(exc)[:160])
                        print(label,j,operation.__name__,str(exc)[:210],flush=True)
                if n<5000:
                    try:
                        people(page,cdp,rec,label,j)
                    except Exception as exc:
                        rec.add(kind="browser",fixture=label,case="people-prerequisite",phase="setup",
                                i=j,ok=False,error=type(exc).__name__,detail=str(exc)[:200])


def people_cold(args,rec,browser,n):
    label=f"mixed-{n}-cold"
    time_budget(35 if n>=5000 else 45)
    with campaign_context(rec,args,label,n,staged=False) as (server,_,_,_):
        n_trials=5 if n==250 else 4 if n==1000 else 1
        if n<=1000:
            with page_context(browser) as context:
                page,cdp=cdp_page(context)
                sign_in(server,page,cdp,rec,label,0)
                people(page,cdp,rec,label,0)
        for j in range(1,n_trials+1):
            with page_context(browser,timeout=audit.LIMIT*1000) as context:
                page,cdp=cdp_page(context)
                requests=[]
                from urllib.parse import urlsplit, parse_qs
                def requested(request):
                    url=urlsplit(request.url)
                    if url.path=="/api/persons":
                        requests.append("counts" if parse_qs(url.query).get("view")==["counts"] else "full")
                page.on("request",requested)
                sign_in(server,page,cdp,rec,label,j)
                before=requests.count("full")
                try:
                    people(page,cdp,rec,label,j,details=n<5000)
                except Exception as exc:
                    rec.add(kind="browser",fixture=label,case="cold-people-prerequisite",
                            phase="setup",i=j,ok=False,error=type(exc).__name__,detail=str(exc)[:160])
                rec.add(kind="browser-detail",fixture=label,case="people-request-order",i=j,
                        before_full_count=before,after_full_count=requests.count("full"), requests=requests)


def review_draft(args,rec,browser,n):
    label=f"mixed-review-{n}"
    time_budget(20)
    with campaign_context(rec,args,label,n) as (server,_,_,_):
        for j in range(5):
            with page_context(browser) as context:
                page,cdp=cdp_page(context)
                sign_in(server,page,cdp,rec,label,j)
                review(page,cdp,rec,label,j)


def event_enrichment(args,rec,browser):
    time_budget(25)
    for n in (250,1000):
        label=f"events-enrichment-{n}"
        with campaign_context(rec,args,label,n,staged=False) as (server,client,_,_):
            for j in range(1,4):
                with page_context(browser) as context:
                    page,cdp=cdp_page(context)
                    sign_in(server,page,cdp,rec,label,j)
                    start=clock()
                    click_nav(page,cdp,rec,label,j,"Events","events-first",".events-row:not([disabled])")
                    page.get_by_role("button",name="Filters",exact=True).click()
                    picker=page.get_by_role("combobox",name="Participant",exact=True)
                    picker.wait_for()
                    initially_enabled=picker.is_enabled()
                    expect(picker).to_be_enabled(timeout=25000)
                    rec.add(kind="interaction",fixture=label,case="event-participant-picker-enabled",
                            phase="sample",i=j,ok=True,initially_enabled=initially_enabled,
                            ms=(clock()-start)*1000)


def archive_ui(args,rec,browser):
    label="archive-ui-mixed-250"
    time_budget(25)
    with campaign_context(rec,args,label,250,staged=False) as (server,client,_,_):
        with page_context(browser) as context:
            page,cdp=cdp_page(context)
            sign_in(server,page,cdp,rec,label,0)
            navigation(page,"Settings").click()
            settings=page.get_by_role("navigation",name="Settings sections")
            settings.get_by_role("button",name="Backups & restore",exact=True).click()
            backups=page.get_by_role("region",name="Backups & restore")
            button=backups.get_by_role("button",name="Create Backup",exact=True)
            for j in range(1,3):
                before=backups.locator("button[aria-label^='Actions for the backup made']").count()
                ui_case(page,cdp,rec,label,"backup-ui-create",j,lambda:button.click(),
                        "button[aria-label^='Actions for the backup made']",
                        feedback="button[data-loading]",
                        finish=lambda:expect(backups.locator("button[aria-label^='Actions for the backup made']")).to_have_count(before+1))


def startup(args,rec,browser,n):
    time_budget(30)
    for scale in (0,n):
        label=f"startup-{scale}"
        with TemporaryDirectory(prefix="sf127-start-",dir=args.scratch) as folder:
            data=Path(folder)
            if scale:
                store_master_key(data,bytes.fromhex("a5"*32))
                with running(data,rec,label) as (server,client,_):
                    fixture(server,client,scale,staged=False)
            for j in range(4):
                current=data if scale else data/f"empty-{j}"
                with page_context(browser) as context:
                    page,cdp=cdp_page(context)
                    with fresh_process(current) as (port,start,listen,index):
                        page.goto(f"http://127.0.0.1:{port}/",wait_until="domcontentloaded")
                        page.get_by_label("Account name").wait_for()
                        page.evaluate("() => new Promise(done=>requestAnimationFrame(done))")
                        current_time=clock()
                        rec.add(kind="startup",fixture=label,case="fresh-process-auth-usable",
                                phase="warmup" if j==0 else "sample",i=j,ok=True,
                                listen_ms=(listen-start)*1000,html_ms=(index-start)*1000,
                                ms=(current_time-start)*1000)
                        if scale:
                            page.get_by_label("Account name").fill("audit-owner")
                            page.get_by_label("Password",exact=True).fill(audit.PASSWORD)
                            ui_case(page,cdp,rec,label,"post-launch-sign-in",j,
                                    lambda:page.get_by_role("button",name="Sign in",exact=True).click(),
                                    "main .identify-choose:not([disabled]), main .queue-session-card button:not([disabled])")


def tree_rss():
    root=Path("/proc")
    entries={}
    for path in root.glob("[0-9]*"):
        try:
            stat=(path/"stat").read_text().rsplit(")",1)[1].split()
            parent=int(stat[1])
            entries.setdefault(parent,[]).append(path)
        except (OSError,ValueError,IndexError):
            pass
    import os
    paths=list(entries.get(os.getpid(),()))
    rss=0
    for path in paths:
        paths.extend(entries.get(int(path.name),()))
        try:
            for line in (path/"status").read_text().splitlines():
                if line.startswith("VmRSS:"):
                    rss+=int(line.split()[1])
                    break
        except OSError:
            pass
    return len(paths),rss


def sample_session(rec,label,server,cdp,index,start):
    resource_value=resource()
    cdp_metric={item["name"]:item["value"] for item in cdp.send("Performance.getMetrics")["metrics"]}
    dom=cdp.send("Memory.getDOMCounters")
    processes,browser_rss=tree_rss()
    rec.add(kind="stability",fixture=label,case="session-sample",i=index,elapsed_s=clock()-start,
            process_tree=processes,browser_rss_sum_kib=browser_rss,
            js_used_bytes=cdp_metric.get("JSHeapUsedSize"),js_total_bytes=cdp_metric.get("JSHeapTotalSize"),
            dom=dom,app=resource_value,data_bytes=audit.check_limits(server.config.data_dir))


def sustained(args,rec,browser):
    label="sustained-mixed-250"
    time_budget(18)
    with campaign_context(rec,args,label,250) as (server,client,_,_):
        with page_context(browser) as context:
            page,cdp=cdp_page(context)
            sign_in(server,page,cdp,rec,label,0)
            navigation(page,"People").click()
            page.locator(".people-card-main").first.wait_for()
            start=clock()
            for j in range(1,25):
                for tab,selector in (("Events",".events-row"),("World","svg[aria-label='World relationship canvas'] .explore-edge"),
                                     ("People",".people-card-main"),("Review photos",".batch-library-row, [data-review-face]")):
                    target=navigation(page,tab)
                    ui_case(page,cdp,rec,label,"warm-"+tab.lower().replace(" ","-"),j,lambda:target.click(),selector)
                find(page,cdp,rec,label,j)
                sample_session(rec,label,server,cdp,j,start)
                # Fixed 15-second cadence between rounds, including UI work.
                page.wait_for_timeout(max(0,(start+j*15-clock())*1000))
            page.wait_for_timeout(10000)
            sample_session(rec,label,server,cdp,25,start)
            cdp.send("HeapProfiler.collectGarbage")
            sample_session(rec,label,server,cdp,26,start)


def dense_world(args,rec,browser):
    """One denser projection workload with generated evidence and preserved triggers."""
    from sentriface.graph_service import GlobalIdentityGraphService
    from sentriface.storage.sqlite_helpers import _insert_relationship_evidence
    label="world-1000-200-pair-edges"
    time_budget(25)
    with campaign_context(rec,args,label,1000,staged=False) as (server,client,_,_):
        store=server.engine.store
        # 20 independent chains, 10 distinct adjacent pairs and two finalized
        # observations per pair. Groups are disconnected and each pair has strength two.
        cases=[(f"W{i:04}-{t}",f"P{(i//10)*40+(i%10):05}",f"P{(i//10)*40+(i%10)+1:05}")
               for i in range(200) for t in range(2)]
        with store._connect() as conn:
            conn.executemany("""INSERT INTO observations(observation_id,status,observed_at,location,context,source,
                created_operation_id,created_at,updated_at) VALUES(?,'DRAFT',?,'Synthetic field','{}',
                'synthetic-world','J00000',?,?)""",
                [(event,audit.STAMP,audit.STAMP,audit.STAMP) for event,_,_ in cases])
            conn.executemany("""INSERT INTO observation_participants(observation_id,person_id,source,operation_id,created_at)
                VALUES(?,?,'synthetic-world','J00000',?)""",
                [(event,pid,audit.STAMP) for event,left,right in cases for pid in (left,right)])
            conn.execute("UPDATE observations SET status='FINALIZED',finalized_at=? WHERE observation_id LIKE 'W%'",
                         (audit.STAMP,))
            for event,left,right in cases:
                _insert_relationship_evidence(conn,evidence_type="CO_OBSERVED",source_entity_type="OBSERVATION",
                    source_entity_id=event,source_person_id=left,target_person_id=right,
                    relationship_type="CO_OBSERVED_WITH",directionality="UNDIRECTED",source="synthetic-world",
                    created_operation_id="J00000",created_at=audit.STAMP)
        graph=GlobalIdentityGraphService(store)
        graph.rebuild_projection(audit.op(),source="synthetic-world",reason="Synthetic qualification fixture")
        with store._connect() as conn:
            counts={table:conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0] for table in
                    ("persons","observations","relationship_evidence","graph_connections")}
        rec.add(kind="graph-fixture",fixture=label,counts=counts)
        for mode in ("EXPLORE","CURRENT"):
            filt={"evidence_type":"CO_OBSERVED","min_relationship_strength":2} if mode=="EXPLORE" else {}
            client.repeat("world-"+("explore" if mode=="EXPLORE" else "connections"),"GET",
                          audit.endpoint("world-graph",version=2,view=mode,collection="CLUSTERS",**filt),11,warm=2)
        for j in range(4):
            with page_context(browser) as context:
                page,cdp=cdp_page(context)
                sign_in(server,page,cdp,rec,label,j)
                world(page,cdp,rec,label,j)
                audit_graph=page.locator("svg[aria-label='World relationship canvas']")
                rec.add(kind="graph-render",fixture=label,case="rendered-edges",i=j,
                        rendered_edges=audit_graph.locator(".explore-edge").count())


def interactions(args,rec,browser):
    label="interactions-mixed-250"
    time_budget(15)
    with campaign_context(rec,args,label,250) as (server,_,_,_):
        with page_context(browser) as context:
            page,cdp=cdp_page(context)
            sign_in(server,page,cdp,rec,label,0)
            navigation(page,"Events").click()
            page.locator(".events-row").first.wait_for()
            library=page.locator(".events-library")
            search=page.get_by_label("Search Events")
            matcher=re.compile(r"/api/encounters\?.*events_mode=1")
            for j in range(5):
                pending=[]
                page.route(matcher, lambda route:pending.append(route))
                search.fill("No synthetic occasion")
                with page.expect_request(matcher):
                    search.press("Enter")
                expect(library).to_have_attribute("aria-busy","true")
                search.fill(f"Record {101+j:05}")
                start=clock()
                with page.expect_request(matcher):
                    search.press("Enter")
                assert len(pending)==2
                pending[0].fulfill(status=503,json={"error":"Synthetic superseded response"})
                expect(library).to_have_attribute("aria-busy","true")
                assert library.get_by_role("alert").count()==0
                pending[1].continue_()
                row=library.locator(f".events-row[data-event-id='E{101+j:05}']")
                row.wait_for()
                expect(library).to_have_attribute("aria-busy","false")
                assert library.get_by_role("alert").count()==0
                rec.add(kind="interaction",fixture=label,case="events-rapid-supersession",phase="sample",
                        i=j,ok=True,ms=(clock()-start)*1000,stale_http_status=503)
                page.unroute(matcher)

            failed=[]
            page.on("requestfailed",lambda request:failed.append(request.failure)
                    if "/api/find?" in request.url else None)
            find_route=re.compile(r"/api/find\?")
            for j in range(5):
                pending=[]
                page.get_by_role("button",name="Find",exact=True).click()
                about=page.get_by_role("combobox",name="Find a person, Event or place")
                page.route(find_route,lambda route:pending.append(route),times=1)
                with page.expect_request(find_route):
                    about.fill("Record 00001")
                start=clock()
                old_fails=len(failed)
                page.keyboard.press("Escape")
                about.wait_for(state="hidden")
                latency=(clock()-start)*1000
                page.wait_for_timeout(175)
                if pending:
                    try: pending[0].continue_()
                    except Exception: pass  # Browser may have cancelled the held route.
                page.get_by_role("button",name="Find",exact=True).click()
                about.fill("Record 00123")
                page.locator(".find-results [role='option']",has_text="Record 00123").first.wait_for()
                assert not page.locator(".find-results [role='option']",has_text="Record 00001").count()
                rec.add(kind="interaction",fixture=label,case="find-cancel-and-reopen",phase="sample",
                        i=j,ok=True,ms=latency,request_failed=failed[old_fails:])
                page.keyboard.press("Escape")


def setup_focus(page):
    navigation(page,"World").click()
    page.locator(".mantine-SegmentedControl-label",has_text="Connections").click()
    page.locator(".world-person-row",has_text="Record 00000").first.click()
    proof=page.locator(".world-proof-body:visible")
    proof.locator(".world-person-collection-bar label",has_text="Events").click()
    proof.locator(".world-person-event-row",has_text="Benchmark Source").click()
    proof.locator(".world-person-shell").get_by_role("button",name="Open Event",exact=True).click()
    source=proof.locator(".world-proof-event-action").get_by_role("button",name="Open Event",exact=True)
    source.wait_for()
    return source


def focus(args,rec,browser):
    time_budget(15)
    label="connections-return"
    with campaign_context(rec,args,label,250,staged=False) as (server,_,_,_):
        for width in (1440,620,390):
            with page_context(browser,width) as ctx:
                page,cdp=cdp_page(ctx)
                sign_in(server,page,cdp,rec,label,0)
                try:
                    source=setup_focus(page)
                except Exception as exc:
                    rec.add(kind="focus",fixture=label,case="focus-setup",width=width,ok=False,
                            error=type(exc).__name__,detail=str(exc)[:350])
                    print(f"focus setup {width}: {exc}",flush=True)
                    continue
                for j in range(10):
                    paired=args.phase=="focus-hold"
                    changed=j==8 and not paired
                    hold=paired or j==9
                    move_focus=(j%2==1) if paired else j==9
                    try:
                        page.evaluate("() => { focusProbe.enabled=true; focusProbe.reset(); }")
                        source.focus()
                        identity=source.evaluate("el => focusProbe.name(el)")
                        delay=[]
                        def expose_next(route):
                            delay.append(route)
                        if hold:
                            page.route(re.compile("/api/encounter\\?observation_id="),expose_next,times=1)
                        source.press("Enter")
                        if hold:
                            deadline=clock()+5
                            while not delay and clock()<deadline: page.wait_for_timeout(25)
                            assert delay
                            page.wait_for_timeout(120)
                            if move_focus:
                                page.keyboard.press("Tab")
                            moved=page.evaluate("() => focusProbe.name(document.activeElement)")
                            delay[0].continue_()
                        else:
                            moved=None
                        page.get_by_role("main",name="Events",exact=True).get_by_role("heading",name="Benchmark Source").wait_for()
                        if changed:
                            server.engine.store.create_person(f"Synthetic revision {width}")
                        start=clock()
                        page.locator("header.shell-toolbar").get_by_role("button",name="Back to World",exact=True).click()
                        page.get_by_role("main",name="World",exact=True).wait_for()
                        source.wait_for()
                        proof_ms=(clock()-start)*1000
                        page.wait_for_timeout(600)
                        observed=page.evaluate("() => focusProbe.name(document.activeElement)")
                        current=source.evaluate("el => focusProbe.name(el)")
                        trace=page.evaluate("() => { focusProbe.enabled=false; return focusProbe.trace; }")
                        rec.add(kind="focus",fixture=label,case="source-event-return",phase="sample",i=j,width=width,
                                mode="changed-revision" if changed else "focus-moved-during-detail" if move_focus else "held-detail-no-input" if hold else "natural",
                                ok=observed["id"]==current["id"],original=identity,current=current,active=observed,
                                moved=moved,proof_ms=proof_ms,trace=trace)
                    except Exception as exc:
                        rec.add(kind="focus",fixture=label,case="source-event-return",phase="error",i=j,width=width,
                                ok=False,error=type(exc).__name__,detail=str(exc)[:350])
                        print(f"focus attempt {width} {j}: {exc}",flush=True)
                        break


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("phase",choices=("breadth","startup","sustained","focus","people-cold","review-draft","focus-hold","interactions","dense-world","archive-ui","event-enrichment"))
    parser.add_argument("--scale",type=int,default=250)
    parser.add_argument("--out",type=Path,required=True)
    parser.add_argument("--scratch",type=Path,required=True)
    args=parser.parse_args()
    if audit.git("rev-parse","HEAD")!=BASE or audit.git("rev-parse","HEAD^{tree}")!=TREE or audit.git("status","--porcelain"):
        raise SystemExit("Use the clean pinned checkout")
    file=args.out/(f"{args.phase}-{args.scale}.jsonl" if args.phase in {"breadth","people-cold","review-draft"} else f"{args.phase}.jsonl")
    file.touch(exist_ok=False)
    rec=Recorder(file)
    with sync_playwright() as playwright:
        browser=playwright.chromium.launch(executable_path="/usr/bin/chromium",args=["--no-sandbox"])
        if args.phase=="breadth": breadth(args,rec,browser,args.scale)
        elif args.phase=="startup": startup(args,rec,browser,args.scale)
        elif args.phase=="sustained": sustained(args,rec,browser)
        elif args.phase=="people-cold": people_cold(args,rec,browser,args.scale)
        elif args.phase=="review-draft": review_draft(args,rec,browser,args.scale)
        elif args.phase=="interactions": interactions(args,rec,browser)
        elif args.phase=="dense-world": dense_world(args,rec,browser)
        elif args.phase=="archive-ui": archive_ui(args,rec,browser)
        elif args.phase=="event-enrichment": event_enrichment(args,rec,browser)
        else: focus(args,rec,browser)
        browser.close()


if __name__=="__main__":main()
