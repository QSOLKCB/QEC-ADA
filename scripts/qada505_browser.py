"""Optional Chromium acceptance, isolated local HTTP origin; no external requests."""
import argparse
import functools
import http.server
import json
from pathlib import Path
import threading
from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parents[1]
def require(ok,why):
    if not ok: raise RuntimeError(why)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--receipt",type=Path,required=True)
    p.add_argument("--executable",type=Path)
    args=p.parse_args()
    server=http.server.ThreadingHTTPServer(("127.0.0.1",0),functools.partial(http.server.SimpleHTTPRequestHandler,directory=str(ROOT)))
    thread=threading.Thread(target=server.serve_forever,daemon=True)
    thread.start()
    origin=f"http://127.0.0.1:{server.server_port}"
    try:
        with sync_playwright() as pw:
            browser=pw.chromium.launch(**({"executable_path":str(args.executable)} if args.executable else {}))
            page=browser.new_page()
            errors=[]; external=[]
            page.on("pageerror",lambda e: errors.append(str(e)))
            def route(r):
                if r.request.url.startswith(origin+"/"): r.continue_()
                else: external.append(r.request.url);r.abort()
            page.route("**/*",route)
            page.goto(origin+"/gui/qada505/",wait_until="load")
            matrices=0
            def fm(a,b):
                raw=0
                for i in range(2):
                    if b>>i&1: raw^=a<<i
                return raw^7 if raw&4 else raw
            for model in ("gf4","cyclic","pauli"):
                page.select_option("#model",model)
                for a in range(4):
                    page.fill("#x",str(a))
                    for b in range(4):
                        page.fill("#z",str(b))
                        expected=[["0"]*4 for _ in range(4)]
                        for k in range(4):
                            target=(a+k)%4 if model=="cyclic" else a^k
                            f=fm(b,k)
                            phase=b*k%4 if model=="cyclic" else 2*(f^fm(f,f)) if model=="gf4" else 2*((b&k).bit_count()%2)
                            expected[target][k]=("1","i","-1","-i")[phase]
                        actual=[line.split() for line in page.locator("#matrix").inner_text().splitlines()]
                        require(actual==expected,"matrix mismatch")
                        matrices+=1
            for pval,expected in ((0,"0 / 1"),(10000,"215345537 / 219726562500"),(1000000,"5522 / 5625")):
                page.fill("#p",str(pval))
                require(expected in page.locator("#fer").inner_text(),"FER mismatch")
            page.locator("#file").set_input_files(str(args.receipt.resolve()))
            page.wait_for_function("document.getElementById('status').textContent.includes('NOT VERIFIED')")
            require("original" in page.locator("#details").inner_text(),"receipt not rendered")
            page.fill("#index","519")
            require("substitution" in page.locator("#details").inner_text(),"fault record missing")
            page.locator("#file").set_input_files({"name":"untrusted.json","mimeType":"application/json",
                "buffer":json.dumps({"schema":"qada505.observer.v1","rows":[{"label":"<img src=x onerror=alert(1)>"}]}).encode()})
            page.wait_for_function("document.getElementById('details').textContent.includes('<img')")
            require(page.locator("#details img").count()==0,"executable import")
            require(not errors and not external,f"browser errors={errors}; external={external}")
            print(json.dumps({"status":"PASS","browser":browser.version,"operator_matrices":matrices,"fer_cases":3,"external_requests":len(external),"page_errors":len(errors),"receipt_import":"inert_unverified"}))
            browser.close()
    finally:
        server.shutdown();server.server_close();thread.join()
if __name__=="__main__": main()
