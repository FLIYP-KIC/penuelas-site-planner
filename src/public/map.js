'use strict';

const model = JSON.parse(document.getElementById('geometry').textContent);
const map = document.getElementById('map');
const picker = document.getElementById('lot');
const detail = document.getElementById('detail');
const byId = id => document.getElementById(id);
let terrainState = {satellite:true,overlay:false,elevation:false};
const phaseFill = ['', '#a6dce2', '#f2cd83'];
const phaseEdge = ['', '#7dd3fc', '#e9bd78'];
const highlight = '#f98635';
const bounds = model.boundary.reduce((b, [x, z]) => ({
  minX: Math.min(x, b.minX), maxX: Math.max(x, b.maxX),
  minZ: Math.min(z, b.minZ), maxZ: Math.max(z, b.maxZ),
}), {minX: Infinity, maxX: -Infinity, minZ: Infinity, maxZ: -Infinity});
const centre = [(bounds.minX + bounds.maxX) / 2, (bounds.minZ + bounds.maxZ) / 2];
const ortho = document.getElementById('ortho');
const basemap = () => terrainSurface(terrainState);
const layers = [
  ['Lots','lots','Lot outlines','#7dd3fc',true],
  ['Lots','numbers','Lot numbers','#fff8e8',false],
  ['Lots','audit','Area discrepancy','#50a966',false],
  ['Streets & utilities','streets','Planned streets','#e2d3b7',true],
  ['Streets & utilities','sewer','Sanitary sewer','#f472b6',false],
  ['Streets & utilities','storm','Storm drainage','#38bdf8',false],
  ['Buildings & context','homes','Homes','#b7bec3',true],
  ['Buildings & context','phases','Phase labels','#abc6bc',false],
  ['Buildings & context','controls','Control markers','#ff9c50',false],
  ['Buildings & context','boundary','Survey boundary','#ffd845',true],
  ['Open space','park','Park','#79cb76',false],
  ['Open space','play','Play area','#ffd379',false],
  ['Open space','basin','Retention basin','#75d4ca',false],
];
const visible = Object.fromEntries(layers.map(([,id,,,initial]) => [id, initial]));
const colours = Object.fromEntries(layers.map(([,id,,colour]) => [id, colour]));
const networks = ['sewer', 'storm'].map(id => {
  const network = model[id], byId = new Map(network.nodes.map(p => [p.id, p.at]));
  return {id, nodes: network.nodes, paths: network.runs.map(r => [byId.get(r.start), byId.get(r.end)])};
});
const phaseLabels = [1,2].map(phase => {
  const lots = model.lots.filter(l => l.phase === phase);
  return {title: 'Phase ' + phase, at: [0,1].map(axis => lots.reduce((sum,l) => sum+l.label[axis],0)/lots.length)};
});
function areaColour(lot) {
  return Math.abs(lot.area / lot.reference - 1) <= .01 ? '#50a966' : '#f5a646';
}
function elevationImage() {
  const image=document.createElement('canvas'), t=model.terrain;
  image.width=t.cols;image.height=t.rows;
  const ctx=image.getContext('2d'), pixels=ctx.createImageData(t.cols,t.rows);
  const ramp=[[47,100,119],[124,170,126],[227,206,136],[153,95,78]];
  const min=Math.min(...t.heightDm),max=Math.max(...t.heightDm);
  t.heightDm.forEach((d,i)=>{
    const level=3*(d-min)/(max-min), k=Math.min(2,Math.floor(level)), f=level-k;
    for(let c=0;c<3;c++)pixels.data[4*i+c]=Math.round(ramp[k][c]*(1-f)+ramp[k+1][c]*f);
    pixels.data[4*i+3]=255;
  });
  ctx.putImageData(pixels,0,0);
  document.getElementById('elevKey').textContent='Low (blue) '+Math.round(t.base+min/10)+' m · High (rust) '+Math.round(t.base+max/10)+' m';
  return image;
}
const elevation = elevationImage();
let selected = 0;
for (const lot of model.lots) picker.add(new Option('Lot ' + lot.id, String(lot.id)));

function selectLot(id) {
  selected = id;
  picker.value = id ? String(id) : '';
  const lot = model.lots.find(row => row.id === id);
  const card = byId('lotcard');
  card.style.display = lot ? 'block' : 'none';
  detail.replaceChildren();
  if (lot) {
    if(matchMedia('(max-width: 550px)').matches && !document.body.classList.contains('panelClosed') && !byId('overview').hidden)byId('togglePanel').click();
    const eyebrow = document.createElement('div'), heading = document.createElement('h3');
    eyebrow.className='eyebrow';eyebrow.textContent='DRAWING-ALIGNED CANDIDATE · PHASE '+lot.phase;
    heading.textContent='Lot '+lot.id+(model.streetNames[lot.street]?' / '+model.streetNames[lot.street]:'');
    const stats=document.createElement('div');stats.className='lotStats';
    const values=[
      ['Plan reference',lot.reference,'m²'],['Recovered shape',lot.area,'m²'],
      ['Design pad',lot.pad,'m'],['Existing ground',lot.existing,'m'],
      ['Estimated cut',lot.cut,'m³'],['Estimated fill',lot.fill,'m³'],
      ['Street frontage',lot.frontage,'m'],['Side clearance',lot.clearance,'m']
    ];
    for(const [label,value,unit] of values){
      const cell=document.createElement('div'), number=document.createElement('strong');
      number.textContent=value==null?'—':value.toLocaleString('en-US',{maximumFractionDigits:2})+' '+unit;
      cell.append(label,number);stats.append(cell);
    }
    detail.append(eyebrow,heading,stats);
  }
  display.draw();
}
picker.addEventListener('change', () => selectLot(Number(picker.value)));

const terrain = model.terrain;
let measuring=false, measurePoints=[];
const overlayDrawing=planDrawing('lots',true);
const blended=document.createElement('canvas');
let blendedOpacity = -1;
function overlayImage() {
  const opacity=Number(byId('alignedPlanOpacity').value)/100;
  if(opacity===blendedOpacity && blended.width===ortho.naturalWidth) return blended;
  blended.width=ortho.naturalWidth||overlayDrawing.width;
  blended.height=ortho.naturalHeight||overlayDrawing.height;
  const ctx=blended.getContext('2d');
  if(ortho.naturalWidth)ctx.drawImage(ortho,0,0,blended.width,blended.height);
  ctx.globalAlpha=opacity;ctx.drawImage(overlayDrawing,0,0,blended.width,blended.height);
  blendedOpacity=opacity;return blended;
}
function measureAt(x,z) {
  if(measurePoints.length===2)measurePoints=[];
  measurePoints.push([x,z]);
  const [a,b]=measurePoints;
  byId('gesture').textContent=b?'Horizontal distance · '+Math.hypot(b[0]-a[0],b[1]-a[1]).toFixed(1)+' m · click to measure again':'Select the second point.';
  display.draw();
}

function heightAt(x, z) {
  const gx = Math.max(0, Math.min(terrain.cols - 1, (x / terrain.width + .5) * (terrain.cols - 1)));
  const gz = Math.max(0, Math.min(terrain.rows - 1, (z / terrain.depth + .5) * (terrain.rows - 1)));
  const i = Math.min(Math.floor(gx), terrain.cols - 2), j = Math.min(Math.floor(gz), terrain.rows - 2);
  const u = gx - i, v = gz - j, k = j * terrain.cols + i, h = terrain.heightDm;
  return ((1 - v) * ((1 - u) * h[k] + u * h[k + 1]) +
    v * ((1 - u) * h[k + terrain.cols] + u * h[k + terrain.cols + 1])) / 10;
}

function scaleKey(mpp, visible) {
  byId('planKey').hidden = !visible;
  document.body.classList.toggle('planMode',visible);
  if (!visible) return;
  const bar = planScaleBar(mpp, map.clientWidth < 500 ? 82 : 125);
  const label = byId('planScaleLabel');
  label.textContent = bar.label;
  byId('planScaleBar').style.width = bar.px + 'px';
}

function webglView(renderer) {
  map.append(renderer.domElement);
  renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
  const scene = new THREE.Scene();
  scene.background = new THREE.Color(0x0b0e11);
  const ground = new THREE.BufferGeometry();
  const pos = [], col = [], uv = [], faces = [];
  const groups = Object.fromEntries(layers.map(([,id]) => [id, new THREE.Group()]));
  for (const group of Object.values(groups)) scene.add(group);
  const low = new THREE.Color(0x758d76), high = new THREE.Color(0x415d51);
  for (let j = 0; j < terrain.rows; j++) {
    for (let i = 0; i < terrain.cols; i++) {
      const k = j * terrain.cols + i, y = terrain.heightDm[k] / 10;
      pos.push((i / (terrain.cols - 1) - .5) * terrain.width, y, (j / (terrain.rows - 1) - .5) * terrain.depth);
      uv.push(i / (terrain.cols - 1), 1 - j / (terrain.rows - 1));
      const c = low.clone().lerp(high, Math.min(1, y / 180));
      col.push(c.r, c.g, c.b);
      if (j + 1 < terrain.rows && i + 1 < terrain.cols) {
        faces.push(k, k + terrain.cols, k + 1, k + 1, k + terrain.cols, k + terrain.cols + 1);
      }
    }
  }
  ground.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  ground.setAttribute('color', new THREE.Float32BufferAttribute(col, 3));
  ground.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2));
  ground.setIndex(faces);
  ground.computeVertexNormals();
  const terrainMaterial = new THREE.MeshLambertMaterial({vertexColors: true});
  const surface = new THREE.Mesh(ground, terrainMaterial);
  const photo = new THREE.Texture(ortho);
  photo.minFilter = THREE.LinearFilter;
  photo.generateMipmaps = false;
  const elevationMaterial = new THREE.MeshBasicMaterial({map: new THREE.CanvasTexture(elevation)});
  const overlayMap = new THREE.Texture(blended);
  overlayMap.minFilter=THREE.LinearFilter;overlayMap.generateMipmaps=false;
  const overlayMaterial=new THREE.MeshBasicMaterial({map:overlayMap});
  const measurement=new THREE.Group();scene.add(measurement);
  const measureDot=new THREE.SphereGeometry(2.8,8,6);
  const measureInk=new THREE.MeshBasicMaterial({color:0xffe64c,depthTest:false});
  const measureLine=new THREE.LineBasicMaterial({color:0xffe64c,depthTest:false});
  const photoMaterial = new THREE.MeshBasicMaterial({map: photo});
  scene.add(surface);
  scene.add(new THREE.HemisphereLight(0xfffcf0, 0x687c71, .82));
  const sun = new THREE.DirectionalLight(0xfff5df, .57);
  sun.position.set(-350, 620, -200);
  scene.add(sun);

  function line(group, points, colour, loop, lift) {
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
    group.add(new THREE.Line(new THREE.BufferGeometry().setFromPoints(path), new THREE.LineBasicMaterial({color:colour})));
  }
  line(groups.boundary, model.boundary, colours.boundary, true, 2.2);
  // Tessellate symbolic line widths so long runs follow the terrain.
  function ribbons(group, paths, colour, halfWidth, lift, opacity=1) {
    const vertices = [], indices = [];
    for (const path of paths) {
      for (let i = 1; i < path.length; i++) {
        const [ax, az] = path[i-1], [bx, bz] = path[i];
        const length = Math.hypot(bx-ax, bz-az);
        if (!length) continue;
        const steps = Math.ceil(length/6), ox = halfWidth*(bz-az)/length, oz = -halfWidth*(bx-ax)/length;
        for (let j = 0; j <= steps; j++) {
          const x=ax+(bx-ax)*j/steps, z=az+(bz-az)*j/steps, k=vertices.length/3;
          vertices.push(x+ox,heightAt(x+ox,z+oz)+lift,z+oz,x-ox,heightAt(x-ox,z-oz)+lift,z-oz);
          if(j) indices.push(k-2,k-1,k,k,k-1,k+1);
        }
      }
    }
    const geometry = new THREE.BufferGeometry();
    geometry.setAttribute('position',new THREE.Float32BufferAttribute(vertices,3));
    geometry.setIndex(indices);
    group.add(new THREE.Mesh(geometry,new THREE.MeshBasicMaterial({color:colour,side:THREE.DoubleSide,transparent:opacity<1,opacity,depthWrite:opacity===1})));
  }
  ribbons(groups.streets,model.streets,'#b7a586',2.4,1.3,.62);
  for(const street of model.streets)line(groups.streets,street,colours.streets,false,1.8);
  for (const [id, ring] of Object.entries(model.areas)) {
    ribbons(groups[id], [[...ring, ring[0]]], colours[id], 1.8, 2.3);
  }
  const pin = new THREE.SphereGeometry(3.1,8,6);
  const pinMaterial = new THREE.MeshBasicMaterial({color:colours.controls});
  for (const control of model.controls) {
    const [x,z]=model.boundary[control.index], marker=new THREE.Mesh(pin,pinMaterial);
    marker.position.set(x,heightAt(x,z)+3,z);groups.controls.add(marker);
  }
  for (const network of networks) {
    ribbons(groups[network.id], network.paths, colours[network.id], 1.4, 3);
    const dot = new THREE.SphereGeometry(2.6,8,6);
    const marker = new THREE.MeshBasicMaterial({color:colours[network.id]});
    for (const node of network.nodes) {
      const [x,z] = node.at, mesh = new THREE.Mesh(dot,marker);
      mesh.position.set(x,heightAt(x,z)+3,z);
      if (node.kind === 2) mesh.scale.setScalar(1.7);
      groups[network.id].add(mesh);
    }
  }
  function mapLabel(title, at, width, group) {
    const label = document.createElement('canvas');
    label.width = 128; label.height = 40;
    const ink = label.getContext('2d');
    ink.fillStyle='#203c35'; ink.fillRect(0,0,128,40);
    ink.fillStyle='white'; ink.font='bold 29px sans-serif'; ink.textAlign='center';
    ink.fillText(title,64,30);
    const sprite = new THREE.Sprite(new THREE.SpriteMaterial({map:new THREE.CanvasTexture(label),depthTest:false}));
    const [x,z] = at;
    sprite.position.set(x,heightAt(x,z)+8,z); sprite.scale.set(width,width*40/128,1); sprite.renderOrder=5;
    group.add(sprite);
  }
  for (const phase of phaseLabels) mapLabel(phase.title,phase.at,54,groups.phases);
  const tiles = [];
  // Same Kahlua roof, body, carport and posts as the main survey-aligned view.
  // Each public envelope starts at the front-right corner and runs toward the rear.
  const house = new THREE.Group();
  function box(w,h,d,colour,x,y,z) {
    const mesh=new THREE.Mesh(new THREE.BoxGeometry(w,h,d),new THREE.MeshLambertMaterial({color:colour}));
    mesh.position.set(x,y,z);house.add(mesh);
  }
  box(7.70,2.75,10.52,0xf3ede2,0,1.55,3.05);
  box(8.14,.28,10.96,0x707578,0,3.06,3.05);
  box(5.91,.22,6.50,0x8f9599,0,2.62,-5.26);
  for(const x of [-2.65,2.65])for(const z of [-8.21,-2.31])box(.18,2.45,.18,0x595d60,x,1.40,z);
  for (const lot of model.lots) {
    const ring = lot.ring.slice();
    if (ring.length > 1 && ring[0][0] === ring.at(-1)[0] && ring[0][1] === ring.at(-1)[1]) ring.pop();
    const tile = new THREE.BufferGeometry();
    const coords = ring.map(([x,z]) => new THREE.Vector2(x,z));
    tile.setAttribute('position',new THREE.Float32BufferAttribute(ring.flatMap(([x,z])=>[x,heightAt(x,z)+1.1,z]),3));
    tile.setIndex(THREE.ShapeUtils.triangulateShape(coords,[]).flat());
    const mesh = new THREE.Mesh(tile,new THREE.MeshBasicMaterial({color:phaseFill[lot.phase], side:THREE.DoubleSide, transparent:true,depthWrite:false,opacity:.14}));
    mesh.userData.lot = lot;
    tiles.push(mesh);
    groups.lots.add(mesh);
    mapLabel(String(lot.id),lot.label,13,groups.numbers);
    line(groups.lots,ring,phaseEdge[lot.phase],true,1.8);
    if (lot.home.length < 4) continue;
    const corners = lot.home.slice(0,4);
    const [x,z]=[0,1].map(axis=>corners.reduce((sum,p)=>sum+p[axis],0)/4);
    const placed=house.clone();
    placed.position.set(x,Math.max(heightAt(x,z),...corners.map(p=>heightAt(...p)))+3.2,z);
    placed.rotation.y=Math.atan2(corners[1][0]-corners[0][0],corners[1][1]-corners[0][1]);
    groups.homes.add(placed);
  }

  const camera = new THREE.PerspectiveCamera(55,1,1,8000);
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
  let mode='aerial', spinning=false, animation=0;
  function render() {
    scene.scale.y=Number(byId('ex').value);
    renderer.render(scene,mode==='plan'?plan:camera);
    scaleKey((plan.top-plan.bottom)/(plan.zoom*map.clientHeight),mode==='plan');
  }
  function draw() {
    for(const [id,group] of Object.entries(groups)) group.visible=visible[id];
    if(visible.audit) groups.lots.visible=true;
    const base=basemap();
    if(base==='overlay'){overlayImage();overlayMap.needsUpdate=true;}
    surface.material=base==='overlay'?overlayMaterial:base==='elevation'?elevationMaterial:
      base==='satellite'&&ortho.naturalWidth?photoMaterial:terrainMaterial;
    for(const mesh of tiles){
      const lot=mesh.userData.lot;
      mesh.material.color.set(lot.id===selected?highlight:visible.audit?areaColour(lot):phaseFill[lot.phase]);
      mesh.material.opacity=(lot.id===selected || visible.audit) ? .65 : .14;
      mesh.visible=visible.lots||visible.audit;
    }
    for(const object of [...measurement.children]){
      measurement.remove(object);if(object.isLine)object.geometry.dispose();
    }
    const points=measurePoints.map(([x,z])=>new THREE.Vector3(x,heightAt(x,z)+3,z));
    for(const p of points){const dot=new THREE.Mesh(measureDot,measureInk);dot.position.copy(p);dot.renderOrder=8;measurement.add(dot);}
    if(points.length===2){
      const line=new THREE.Line(new THREE.BufferGeometry().setFromPoints(points),measureLine);
      line.renderOrder=8;measurement.add(line);
    }
    render();
  }
  function fit() {
    const width=map.clientWidth, height=map.clientHeight, aspect=width/height;
    renderer.setSize(width,height,false);
    camera.aspect=aspect;camera.updateProjectionMatrix();
    target.y=heightAt(...centre)*Number(byId('ex').value);
    orbit.target.set(80,0,-60);
    camera.position.set(80,950,360);
    if(mode==='entrance'){camera.position.set(240,Math.max(40,heightAt(240,760)*scene.scale.y+6),760);orbit.target.set(60,45,-260);}
    if(mode==='street'){camera.position.set(216.7,heightAt(216.7,-33.8)*scene.scale.y+4,-33.8);orbit.target.set(190.7,heightAt(190.7,-443.8)*scene.scale.y+7,-443.8);}
    orbit.update();
    const half=Math.max((bounds.maxZ-bounds.minZ)/2,(bounds.maxX-bounds.minX)/(2*aspect))*1.06;
    aimPlanCamera(plan,target,half,aspect);pan.target.copy(target);pan.update();
    render();
  }
  function spin() {
    if(!spinning)return;
    orbit.update();animation=requestAnimationFrame(spin);
  }
  function stopSpin() {
    spinning=false;orbit.autoRotate=false;cancelAnimationFrame(animation);
    document.querySelector('[data-v="orbit"]').setAttribute('aria-pressed','false');
  }
  function change(next) {
    stopSpin();mode=next;pan.enabled=mode==='plan';orbit.enabled=!pan.enabled;
    byId('planCamera').setAttribute('aria-pressed',String(pan.enabled));
    byId('gesture').textContent='Drawing-aligned review · click a lot to inspect its recovered shape.';
    fit();
  }
  byId('planCamera').onclick=()=>change(mode==='plan'?'aerial':'plan');
  for(const button of document.querySelectorAll('[data-v]')){
    const next=button.dataset.v;
    if(next==='utilities')continue;
    button.onclick=()=>{
      if(next!=='orbit'){change(next);return;}
      if(spinning){stopSpin();return;}
      if(mode==='plan')change('aerial');
      spinning=true;orbit.autoRotate=true;orbit.autoRotateSpeed=.7;
      button.setAttribute('aria-pressed','true');spin();
    };
  }
  orbit.addEventListener('change',render);
  pan.addEventListener('change',render);

  let down;
  const canvas=renderer.domElement;
  canvas.addEventListener('pointerdown',event=>{down=[event.clientX,event.clientY];});
  canvas.addEventListener('click',event=>{
    if (!down || Math.hypot(event.clientX-down[0],event.clientY-down[1])>5) return;
    const box=canvas.getBoundingClientRect();
    const mouse=new THREE.Vector2(2*(event.clientX-box.left)/box.width-1,1-2*(event.clientY-box.top)/box.height);
    const ray=new THREE.Raycaster();
    ray.setFromCamera(mouse,mode==='plan'?plan:camera);
    if(measuring){
      const groundHit=ray.intersectObject(surface)[0];
      if(groundHit)measureAt(groundHit.point.x,groundHit.point.z);
      return;
    }
    const hit=(visible.lots || visible.audit) && ray.intersectObjects(tiles)[0];
    if(hit) selectLot(hit.object.userData.lot.id);
  });
  function loadPhoto() { photo.needsUpdate = true; draw(); }
  if (ortho.complete && ortho.naturalWidth) loadPhoto();
  else ortho.addEventListener('load',loadPhoto,{once:true});
  draw();
  change('aerial');
  return {draw,fit};
}

function flatView() {
  // Keep the same lot shapes and inspection available on devices without WebGL.
  const canvas=document.createElement('canvas');
  map.append(canvas);
  const ctx=canvas.getContext('2d');
  const paths=new Map();
  for(const b of document.querySelectorAll('[data-v]:not([data-v="utilities"]), #ex')) b.disabled=true;
  byId('ex').value=1;byId('exv').textContent='1';
  byId('planCamera').setAttribute('aria-pressed','true');byId('planCamera').disabled=true;
  byId('gesture').textContent='North-up plan · select a lot to inspect.';
  let mpp=1;
  function draw() {
    const w=canvas.width=map.clientWidth,h=canvas.height=map.clientHeight;
    mpp=1.06*Math.max((bounds.maxX-bounds.minX)/w,(bounds.maxZ-bounds.minZ)/h);
    function path(ring,close) {
      const p=new Path2D();
      ring.forEach(([x,z],i)=>p[i?'lineTo':'moveTo']((x-centre[0])/mpp+w/2,(z-centre[1])/mpp+h/2));
      if(close)p.closePath();
      return p;
    }
    ctx.fillStyle='#dce7dc';ctx.fillRect(0,0,w,h);
    const backdrop = basemap()==='overlay' ? overlayImage() : basemap()==='elevation' ? elevation : basemap()==='satellite' && ortho.naturalWidth ? ortho : null;
    if (backdrop) {
      ctx.drawImage(backdrop,(-terrain.width/2-centre[0])/mpp+w/2,(-terrain.depth/2-centre[1])/mpp+h/2,terrain.width/mpp,terrain.depth/mpp);
    }
    if (visible.boundary) {ctx.strokeStyle=colours.boundary;ctx.stroke(path(model.boundary,true));}
    paths.clear();
    for(const lot of model.lots){
      const p=path(lot.ring,true);
      if (visible.lots || visible.audit) { paths.set(lot.id,p);
      ctx.fillStyle=lot.id===selected?highlight:visible.audit?areaColour(lot):phaseFill[lot.phase];ctx.globalAlpha=(lot.id===selected||visible.audit) ? .65 : .14;ctx.fill(p);ctx.globalAlpha=1;
      ctx.strokeStyle=phaseEdge[lot.phase];ctx.stroke(p); }
      if (visible.homes) {ctx.fillStyle='#b6bdc1';ctx.fill(path(lot.home,true));}
    }
    function strokes(id, lines, closed, width) {
      if (!visible[id]) return;
      ctx.strokeStyle=colours[id];ctx.lineWidth=Math.max(1.3,width/mpp);
      for(const ring of lines) ctx.stroke(path(ring,closed));
    }
    strokes('streets',model.streets,false,4);
    for(const [id,ring] of Object.entries(model.areas)) strokes(id,[ring],true,3);
    for(const network of networks) {
      if (!visible[network.id]) continue;
      strokes(network.id,network.paths,false,2.8);
      ctx.fillStyle=colours[network.id];
      for (const node of network.nodes) {
        const [x,z]=node.at;
        ctx.beginPath();ctx.arc((x-centre[0])/mpp+w/2,(z-centre[1])/mpp+h/2,Math.max(2,(node.kind===2?4.4:2.6)/mpp),0,Math.PI*2);ctx.fill();
      }
    }
    if (visible.controls) {
      ctx.fillStyle=colours.controls;
      for(const control of model.controls) {
        const [x,z]=model.boundary[control.index]; ctx.beginPath();
        ctx.arc((x-centre[0])/mpp+w/2,(z-centre[1])/mpp+h/2,Math.max(2,3.1/mpp),0,Math.PI*2);ctx.fill();
      }
    }
    if (visible.phases) {
      ctx.font='bold 15px sans-serif';ctx.textAlign='center';ctx.fillStyle='white';ctx.lineWidth=4;ctx.strokeStyle='#203c35';
      for(const {title,at:[x,z]} of phaseLabels) {
        const px=(x-centre[0])/mpp+w/2,py=(z-centre[1])/mpp+h/2;
        ctx.strokeText(title,px,py);ctx.fillText(title,px,py);
      }
    }
    if (visible.numbers) {
      ctx.font='bold 10px sans-serif';ctx.textAlign='center';ctx.lineWidth=2.5;ctx.strokeStyle='#203c35';ctx.fillStyle='white';
      for(const lot of model.lots) {
        const [x,z]=lot.label, px=(x-centre[0])/mpp+w/2, py=(z-centre[1])/mpp+h/2;
        ctx.strokeText(lot.id,px,py);ctx.fillText(lot.id,px,py);
      }
    }
    if(measurePoints.length){
      ctx.strokeStyle='#ffe64c';ctx.lineWidth=2;ctx.stroke(path(measurePoints,false));ctx.fillStyle='#ffe64c';
      for(const [x,z] of measurePoints){ctx.beginPath();ctx.arc((x-centre[0])/mpp+w/2,(z-centre[1])/mpp+h/2,3,0,Math.PI*2);ctx.fill();}
    }
    scaleKey(mpp,true);
  }
  canvas.onclick=event=>{
    const box=canvas.getBoundingClientRect();
    if(measuring){measureAt((event.clientX-box.left-box.width/2)*mpp+centre[0],(event.clientY-box.top-box.height/2)*mpp+centre[1]);return;}
    for(const [id,p] of paths)if(ctx.isPointInPath(p,event.clientX-box.left,event.clientY-box.top)){selectLot(id);break;}
  };
  ortho.addEventListener('load',draw,{once:true});
  draw();
  return {draw,fit:draw};
}

let renderer;
try { renderer=new THREE.WebGLRenderer({antialias:true}); } catch { /* Use the north-up canvas plan. */ }
const display=renderer?webglView(renderer):flatView();
byId('closeLot').onclick=()=>selectLot(0);
new ResizeObserver(()=>document.documentElement.style.setProperty('--lotcard-height',byId('lotcard').offsetHeight+'px')).observe(byId('lotcard'));
new ResizeObserver(display.fit).observe(map);
