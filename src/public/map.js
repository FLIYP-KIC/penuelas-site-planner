'use strict';

const model = JSON.parse(document.getElementById('geometry').textContent);
const map = document.getElementById('map');
const picker = document.getElementById('lot');
const detail = document.getElementById('detail');
const phaseFill = ['', '#a6dce2', '#f2cd83'];
const phaseEdge = ['', '#286877', '#8a642d'];
const highlight = '#f98635';
const bounds = model.boundary.reduce((b, [x, z]) => ({
  minX: Math.min(x, b.minX), maxX: Math.max(x, b.maxX),
  minZ: Math.min(z, b.minZ), maxZ: Math.max(z, b.maxZ),
}), {minX: Infinity, maxX: -Infinity, minZ: Infinity, maxZ: -Infinity});
const centre = [(bounds.minX + bounds.maxX) / 2, (bounds.minZ + bounds.maxZ) / 2];
let selected = 0;
for (const lot of model.lots) picker.add(new Option('Lot ' + lot.id, String(lot.id)));

function selectLot(id) {
  selected = id;
  picker.value = id ? String(id) : '';
  const lot = model.lots.find(row => row.id === id);
  detail.textContent = lot ? 'Lot ' + id + ' · Phase ' + lot.phase + ' · ' +
    lot.area.toLocaleString('en-US', {maximumFractionDigits: 2}) + ' m² recovered area' :
    'Select a lot on the map to see its area.';
  display.draw();
}
picker.addEventListener('change', () => selectLot(Number(picker.value)));

const terrain = model.terrain;
function heightAt(x, z) {
  const gx = Math.max(0, Math.min(terrain.cols - 1, (x / terrain.width + .5) * (terrain.cols - 1)));
  const gz = Math.max(0, Math.min(terrain.rows - 1, (z / terrain.depth + .5) * (terrain.rows - 1)));
  const i = Math.min(Math.floor(gx), terrain.cols - 2), j = Math.min(Math.floor(gz), terrain.rows - 2);
  const u = gx - i, v = gz - j, k = j * terrain.cols + i, h = terrain.heightDm;
  return ((1 - v) * ((1 - u) * h[k] + u * h[k + 1]) +
    v * ((1 - u) * h[k + terrain.cols] + u * h[k + terrain.cols + 1])) / 10;
}

function scaleKey(mpp, visible) {
  document.getElementById('mapKey').hidden = !visible;
  if (!visible) return;
  const bar = planScaleBar(mpp, map.clientWidth < 500 ? 82 : 125);
  const label = document.getElementById('scale');
  label.textContent = bar.label;
  label.style.width = bar.px + 'px';
}

function webglView(renderer) {
  map.append(renderer.domElement);
  renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
  const scene = new THREE.Scene();
  scene.background = new THREE.Color(0xdce7dc);
  const ground = new THREE.BufferGeometry();
  const pos = [], col = [], faces = [];
  const low = new THREE.Color(0x758d76), high = new THREE.Color(0x415d51);
  for (let j = 0; j < terrain.rows; j++) {
    for (let i = 0; i < terrain.cols; i++) {
      const k = j * terrain.cols + i, y = terrain.heightDm[k] / 10;
      pos.push((i / (terrain.cols - 1) - .5) * terrain.width, y, (j / (terrain.rows - 1) - .5) * terrain.depth);
      const c = low.clone().lerp(high, Math.min(1, y / 180));
      col.push(c.r, c.g, c.b);
      if (j + 1 < terrain.rows && i + 1 < terrain.cols) {
        faces.push(k, k + terrain.cols, k + 1, k + 1, k + terrain.cols, k + terrain.cols + 1);
      }
    }
  }
  ground.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  ground.setAttribute('color', new THREE.Float32BufferAttribute(col, 3));
  ground.setIndex(faces);
  ground.computeVertexNormals();
  scene.add(new THREE.Mesh(ground, new THREE.MeshLambertMaterial({vertexColors: true})));
  scene.add(new THREE.HemisphereLight(0xfffcf0, 0x687c71, .82));
  const sun = new THREE.DirectionalLight(0xfff5df, .57);
  sun.position.set(-350, 620, -200);
  scene.add(sun);

  function line(points, colour, loop, lift) {
    const path = [];
    const n = loop ? points.length : points.length - 1;
    for (let i = 0; i < n; i++) {
      const a = points[i], b = points[(i + 1) % points.length];
      const steps = Math.max(1, Math.ceil(Math.hypot(b[0] - a[0], b[1] - a[1]) / 6));
      for (let j = 0; j < steps; j++) {
        const t = j / steps, x = a[0] + t * (b[0] - a[0]), z = a[1] + t * (b[1] - a[1]);
        path.push(new THREE.Vector3(x, heightAt(x, z) + lift, z));
      }
    }
    const [x,z] = loop ? points[0] : points[points.length - 1];
    path.push(new THREE.Vector3(x, heightAt(x,z) + lift, z));
    scene.add(new THREE.Line(new THREE.BufferGeometry().setFromPoints(path), new THREE.LineBasicMaterial({color:colour})));
  }
  line(model.boundary, '#27574b', true, 1.9);
  // Give the traced street centreline a symbolic width so it is readable at site scale.
  const roadVertices = [];
  const roadFaces = [];
  for (const street of model.streets) {
    for (let i=1; i<street.length; i++) {
      const [ax,az]=street[i-1], [bx,bz]=street[i];
      const length=Math.hypot(bx-ax,bz-az);
      if (!length) continue;
      const steps=Math.ceil(length/6), ox=1.8*(bz-az)/length, oz=-1.8*(bx-ax)/length;
      for (let j=0; j<=steps; j++) {
        const x=ax+(bx-ax)*j/steps, z=az+(bz-az)*j/steps, k=roadVertices.length/3;
        roadVertices.push(x+ox,heightAt(x+ox,z+oz)+1.3,z+oz,x-ox,heightAt(x-ox,z-oz)+1.3,z-oz);
        if(j) roadFaces.push(k-2,k-1,k,k,k-1,k+1);
      }
    }
  }
  const roadGeometry=new THREE.BufferGeometry();
  roadGeometry.setAttribute('position',new THREE.Float32BufferAttribute(roadVertices,3));
  roadGeometry.setIndex(roadFaces);
  scene.add(new THREE.Mesh(roadGeometry,new THREE.MeshBasicMaterial({color:0x6d786b,side:THREE.DoubleSide})));
  const tiles = [];
  const walls = new THREE.MeshLambertMaterial({color:0xe3ded0, side:THREE.DoubleSide});
  const roof = new THREE.MeshLambertMaterial({color:0xfff6dd, side:THREE.DoubleSide});
  for (const lot of model.lots) {
    const ring = lot.ring.slice();
    if (ring.length > 1 && ring[0][0] === ring.at(-1)[0] && ring[0][1] === ring.at(-1)[1]) ring.pop();
    const tile = new THREE.BufferGeometry();
    const coords = ring.map(([x,z]) => new THREE.Vector2(x,z));
    tile.setAttribute('position',new THREE.Float32BufferAttribute(ring.flatMap(([x,z])=>[x,heightAt(x,z)+1.1,z]),3));
    tile.setIndex(THREE.ShapeUtils.triangulateShape(coords,[]).flat());
    const mesh = new THREE.Mesh(tile,new THREE.MeshBasicMaterial({color:phaseFill[lot.phase], side:THREE.DoubleSide}));
    mesh.userData.lot = lot;
    tiles.push(mesh);
    scene.add(mesh);
    line(ring,phaseEdge[lot.phase],true,1.8);
    if (lot.home.length < 4) continue;
    const corners = lot.home.slice(0,4);
    const top = Math.max(...corners.map(([x,z])=>heightAt(x,z))) + 4.8;
    const points = corners.flatMap(([x,z]) => [x,heightAt(x,z)+.6,z]);
    for (const [x,z] of corners) points.push(x,top,z);
    const building = new THREE.BufferGeometry();
    building.setAttribute('position',new THREE.Float32BufferAttribute(points,3));
    const idx = [];
    for (let i=0; i<4; i++) {
      const next=(i+1)%4;
      idx.push(i,i+4,next,next,i+4,next+4);
    }
    building.setIndex(idx.concat([4,5,6,4,6,7]));
    building.addGroup(0,24,0);
    building.addGroup(24,6,1);
    building.computeVertexNormals();
    scene.add(new THREE.Mesh(building,[walls,roof]));
  }

  const camera = new THREE.PerspectiveCamera(43,1,.5,6000);
  const plan = new THREE.OrthographicCamera(-1,1,1,-1,1,10000);
  plan.up.set(0,0,-1);
  const orbit = new THREE.OrbitControls(camera,renderer.domElement);
  const pan = new THREE.OrbitControls(plan,renderer.domElement);
  const target = new THREE.Vector3(centre[0],heightAt(...centre),centre[1]);
  orbit.maxPolarAngle = Math.PI * .48;
  orbit.minDistance = 30;
  orbit.maxDistance = 2500;
  pan.enableRotate = false;
  pan.minZoom = .35;
  pan.maxZoom = 18;
  pan.mouseButtons.LEFT = THREE.MOUSE.PAN;
  pan.touches.ONE = THREE.TOUCH.PAN;
  let mode = 'orbit';
  function render() {
    renderer.render(scene,mode==='plan' ? plan : camera);
    scaleKey((plan.top-plan.bottom)/(plan.zoom*map.clientHeight),mode==='plan');
  }
  function draw() {
    for (const mesh of tiles) {
      const lot = mesh.userData.lot;
      mesh.material.color.set(lot.id===selected ? highlight : phaseFill[lot.phase]);
    }
    render();
  }
  function fit() {
    const width=map.clientWidth, height=map.clientHeight, aspect=width/height;
    renderer.setSize(width,height,false);
    camera.aspect=aspect;
    camera.updateProjectionMatrix();
    const distance=planFitDistance(bounds,aspect,camera.fov,.22);
    camera.position.copy(target).add(new THREE.Vector3(-.20,.82,.64).normalize().multiplyScalar(distance));
    orbit.target.copy(target);
    orbit.update();
    const half=Math.max((bounds.maxZ-bounds.minZ)/2,(bounds.maxX-bounds.minX)/(2*aspect))*1.12;
    aimPlanCamera(plan,target,half,aspect);
    pan.target.copy(target);
    pan.update();
    render();
  }
  function change(next) {
    mode=next;
    orbit.enabled=mode==='orbit';
    pan.enabled=mode==='plan';
    document.getElementById('orbit').setAttribute('aria-pressed',String(orbit.enabled));
    document.getElementById('plan').setAttribute('aria-pressed',String(pan.enabled));
    document.getElementById('gesture').textContent=pan.enabled?'Drag to pan · scroll or pinch to zoom':'Drag to rotate · scroll or pinch to zoom';
    fit();
  }
  orbit.addEventListener('change',render);
  pan.addEventListener('change',render);
  document.getElementById('orbit').onclick=()=>change('orbit');
  document.getElementById('plan').onclick=()=>change('plan');
  let down;
  const canvas=renderer.domElement;
  canvas.addEventListener('pointerdown',event=>{down=[event.clientX,event.clientY];});
  canvas.addEventListener('click',event=>{
    if (!down || Math.hypot(event.clientX-down[0],event.clientY-down[1])>5) return;
    const box=canvas.getBoundingClientRect();
    const mouse=new THREE.Vector2(2*(event.clientX-box.left)/box.width-1,1-2*(event.clientY-box.top)/box.height);
    const ray=new THREE.Raycaster();
    ray.setFromCamera(mouse,mode==='plan'?plan:camera);
    const hit=ray.intersectObjects(tiles)[0];
    if(hit) selectLot(hit.object.userData.lot.id);
  });
  change('orbit');
  return {draw,fit};
}

function flatView() {
  // Keep the same lot shapes and inspection available on devices without WebGL.
  const canvas=document.createElement('canvas');
  map.append(canvas);
  const ctx=canvas.getContext('2d');
  const paths=new Map();
  document.getElementById('orbit').disabled=true;
  document.getElementById('orbit').setAttribute('aria-pressed','false');
  document.getElementById('plan').setAttribute('aria-pressed','true');
  document.getElementById('gesture').textContent='North-up plan · select a lot to inspect';
  function draw() {
    const w=canvas.width=map.clientWidth,h=canvas.height=map.clientHeight;
    const mpp=1.14*Math.max((bounds.maxX-bounds.minX)/w,(bounds.maxZ-bounds.minZ)/h);
    function path(ring,close) {
      const p=new Path2D();
      ring.forEach(([x,z],i)=>p[i?'lineTo':'moveTo']((x-centre[0])/mpp+w/2,(z-centre[1])/mpp+h/2));
      if(close)p.closePath();
      return p;
    }
    ctx.fillStyle='#dce7dc';ctx.fillRect(0,0,w,h);
    ctx.strokeStyle='#28594f';ctx.stroke(path(model.boundary,true));
    for(const lot of model.lots){
      const p=path(lot.ring,true);paths.set(lot.id,p);
      ctx.fillStyle=lot.id===selected?highlight:phaseFill[lot.phase];ctx.fill(p);
      ctx.strokeStyle=phaseEdge[lot.phase];ctx.stroke(p);
      ctx.fillStyle='#fff7e9';ctx.fill(path(lot.home,true));
    }
    ctx.strokeStyle='#758475';model.streets.forEach(s=>ctx.stroke(path(s,false)));
    scaleKey(mpp,true);
  }
  canvas.onclick=event=>{
    const box=canvas.getBoundingClientRect();
    for(const [id,p] of paths)if(ctx.isPointInPath(p,event.clientX-box.left,event.clientY-box.top)){selectLot(id);break;}
  };
  draw();
  return {draw,fit:draw};
}

let renderer;
try { renderer=new THREE.WebGLRenderer({antialias:true}); } catch { /* Use the north-up canvas plan. */ }
const display=renderer?webglView(renderer):flatView();
document.getElementById('reset').onclick=()=>{selectLot(0);display.fit();};
new ResizeObserver(display.fit).observe(map);
