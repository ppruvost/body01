import sys, json, threading, http.server, socketserver, functools
from playwright.sync_api import sync_playwright

SRC = "/home/claude/body01/src"
W, H = 355, 354

def serve():
    h = functools.partial(http.server.SimpleHTTPRequestHandler, directory=SRC)
    h.log_message = lambda *a, **k: None
    srv = socketserver.TCPServer(("127.0.0.1", 0), h)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv

JS = """
([base, label, opts]) => {
  const bn = n => String(n).replace(/-r$/, '').toLowerCase();
  clickableObjects.forEach(m => { m.material.color.setHex(m.originalColor); m.scale.set(1,1,1); });
  const twins = clickableObjects.filter(o => bn(o.name) === base);
  if (!twins.length) return 'NOPOINT';
  // petit style du libellé (identique à P1)
  document.querySelectorAll('style.lbl').forEach(e=>e.remove());
  const st = document.createElement('style'); st.className='lbl';
  st.textContent = '#pointLabel{top:'+opts.ltop+'px;left:'+opts.lleft+'px} .copyright{font-size:'+opts.cfs+'px;font-weight:normal;margin-left:'+opts.cml+'px}';
  document.head.appendChild(st);
  updatePointLabel(twins[0], label);
  // point cible : celui du côté +x (comme P1)
  const t = twins.reduce((a,b)=> (b.position.x > a.position.x ? b : a));
  scene.traverse(o => { if (o instanceof THREE.Line) o.visible = false; });
  clickableObjects.forEach(m => m.scale.set(opts.dot,opts.dot,opts.dot));
  twins.forEach(m => { m.material.color.setHex(0xff0000); m.scale.set(opts.scale,opts.scale,opts.scale); });
  // face visible : on lance un rayon selon z depuis l'avant et l'arrière, on garde le côté où la peau est la plus proche du point
  const meshes = []; bodyMesh.traverse(o => { if (o.isMesh || o.type==='Mesh') meshes.push(o); });
  bodyMesh.updateMatrixWorld(true);
  const rc = new THREE.Raycaster();
  function hitZ(sgn){
    rc.set(new THREE.Vector3(t.position.x, t.position.y, sgn*400), new THREE.Vector3(0,0,-sgn));
    const h = rc.intersectObjects(meshes, false);
    return h.length ? h[0].point.z : null;
  }
  const zf = hitZ(1), zb = hitZ(-1);
  let side = (opts.side !== null && opts.side !== undefined) ? opts.side : null;
  if (side === null) {
    if (zf === null && zb === null) side = (t.position.z > 0 ? 1 : -1);
    else if (zb === null) side = 1; else if (zf === null) side = -1;
    else side = (Math.abs(zf - t.position.z) <= Math.abs(zb - t.position.z)) ? 1 : -1;
  }
  window.__dbg = {zf, zb, side};
  const dist = opts.dist;
  const target = t.position.clone();
  // décalage écran (px -> unités) pour placer le point comme sur P1
  const unit = 2*dist*Math.tan(22.5*Math.PI/180)/%H%;
  const ox = opts.offx*unit*(-side);   // vers la gauche de l'écran
  const oy = opts.offy*unit;
  target.x += ox*(-1); target.y += oy;
  camera.position.set(target.x, target.y, target.z + side*dist);
  controls.target.copy(target);
  camera.up.set(0,1,0);
  camera.lookAt(target);
  controls.enableDamping = false;
  controls.minDistance = 1; controls.maxDistance = 1000;
  controls.update();
  renderer.render(scene, camera);
  return 'OK ' + t.name + ' ' + JSON.stringify(t.position) + ' ' + JSON.stringify(window.__dbg);
}
""".replace("%H%", str(H))

DEFAULTS = dict(scale=3.1, dot=1.0, dist=40, offx=82, offy=10, side=None, ltop=276, lleft=22, cfs=14, cml=18)

def render(points, outdir, opts_default, dbg=False):
    srv = serve(); port = srv.server_address[1]
    with sync_playwright() as p:
        b = p.chromium.launch(args=["--use-gl=angle","--use-angle=swiftshader","--enable-unsafe-swiftshader","--ignore-gpu-blocklist"])
        pg = b.new_page(viewport={"width": W, "height": H}, device_scale_factor=1)
        pg.on("pageerror", lambda e: print("PAGEERR", e))
        pg.goto(f"http://127.0.0.1:{port}/acu.html")
        pg.wait_for_function("typeof bodyMesh!=='undefined' && bodyMesh!==null && typeof clickableObjects!=='undefined' && clickableObjects.length>0", timeout=60000)
        pg.wait_for_timeout(800)
        for name, label, o in points:
            opts = dict(opts_default); opts.update(o or {})
            r = pg.evaluate(JS, [name, label, opts])
            pg.wait_for_timeout(250)
            if dbg: print(name, r)
            pg.screenshot(path=f"{outdir}/{label}.png")
        b.close()
    srv.shutdown()

if __name__ == "__main__":
    import os
    out = sys.argv[1]; os.makedirs(out, exist_ok=True)
    pts = [(n, n.upper(), None) for n in sys.argv[2:]]
    render(pts, out, DEFAULTS, dbg=True)
