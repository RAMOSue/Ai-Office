import * as THREE from 'three';
import { OrbitControls } from '../vendor/addons/OrbitControls.js';
import { CSS2DRenderer } from '../vendor/addons/CSS2DRenderer.js';
import { RoomEnvironment } from '../vendor/addons/RoomEnvironment.js';
import { World, ROOM } from './world.js';
import { Figurine as Chibi } from './figurine.js';
import { Nav } from './nav.js';
import { roundRect, heartSprite, starSprite } from './textures.js';
import { BRAND, DISPLAY, BODY, drawLogo, logoSVG } from './brand.js';

const $ = id => document.getElementById(id);
document.querySelectorAll('[data-logo]').forEach(el => (el.innerHTML = logoSVG()));
// signs and screens are drawn on canvas, so the brand fonts must be ready first
await Promise.allSettled(['40px Anton', '400 20px "DM Sans"', '700 20px "DM Sans"', 'italic 20px "Instrument Serif"'].map(f => document.fonts.load(f)));

// ---------------------------------------------------------------- the team
// Same ids as vagent/core.py. The steps come from vagent/status.py through /api/status.
const ROLES = [
  { id: 'manager', name: 'Ruru', title: 'Producer', steps: ['plan', 'report'], blurb: 'Agent 1 of 2. Claude Code in VS Code: runs each job from brief to delivery, one gate at a time. Give it instructions in VS Code.' },
  { id: 'strategist', name: 'Jeru', title: 'Helper: storytelling', steps: ['strategy'], blurb: 'Lights up when the Producer logs the storytelling or a method skill.' },
  { id: 'researcher', name: 'Researcher', title: 'Helper: references', steps: ['strategy'], blurb: 'Lights up for the references skill or a refs tool run.' },
  { id: 'hookwriter', name: 'Cutie', title: 'Helper: hooks', steps: ['hooks'], blurb: 'Lights up when the Producer logs the hooks or pacing skill.' },
  { id: 'scriptwriter', name: 'Mochi', title: 'Helper: claims-check', steps: ['scripts'], blurb: 'Lights up for the claims-check skill or a check tool run.' },
  { id: 'visual', name: 'Rujay', title: 'Helper: footage', steps: ['shots', 'clips'], blurb: 'Lights up for footage-logging, editing, generation or color, or a footage, frames or match run.' },
  { id: 'audio', name: 'JB', title: 'Helper: sound', steps: ['audio'], blurb: 'Lights up for the sound skill or a mix run.' },
  { id: 'editor', name: 'Kuma', title: 'Helper: captions and cut', steps: ['edit'], blurb: 'Lights up for the captions skill, or a captions, render, pack or kapecut run.' },
  { id: 'reviewer', name: 'Olli', title: 'Reviewer', steps: ['review'], blurb: 'Agent 2 of 2, independent. Checks the job at the script gate and at QA: Pass, Fix or Needs me. At most 2 fix rounds.' },
  { id: 'lover', name: 'Lover', title: 'The Lover', steps: [], extra: true, blurb: 'Romantic gentleman and hype man. No pipeline work: he hands out drinks, cheers whoever is working and spoils the boss.' },
  { id: 'webdev', name: 'Web Dev', title: 'Web Developer', steps: [], extra: true, blurb: 'Website Builder. Sleepy, caffeinated coder. Lives in the Code Cave, mostly between coffee and naps.' },
];
const STEPS = ['plan', 'strategy', 'hooks', 'scripts', 'shots', 'audio', 'clips', 'edit', 'review', 'report'];
const stepName = id => id[0].toUpperCase() + id.slice(1);
const isDone = st => st.state === 'done' || st.state === 'skipped';
const saved = await fetch('/api/team').then(r => r.json()).catch(() => ({}));

// ---------------------------------------------------------------- renderer & scene
const app = document.getElementById('app');
const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true });
renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
renderer.setSize(innerWidth, innerHeight);
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFShadowMap;
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1.0;
app.appendChild(renderer.domElement);

const labels = new CSS2DRenderer();
labels.setSize(innerWidth, innerHeight);
labels.domElement.className = 'labels';
app.appendChild(labels.domElement);

const scene = new THREE.Scene();
const pmrem = new THREE.PMREMGenerator(renderer);
scene.environment = pmrem.fromScene(new RoomEnvironment(), 0.04).texture;
scene.environmentIntensity = 0.35;

const camera = new THREE.PerspectiveCamera(30, innerWidth / innerHeight, 0.5, 200);
const HOME = { pos: new THREE.Vector3(13.6, 13.5, 13.7), target: new THREE.Vector3(-1.9, 0.6, -2.6) };
// pull back until the whole studio fits between the side panels
function fitHome() {
  const cam = camera.clone(), dir = HOME.pos.clone().sub(HOME.target), v = new THREE.Vector3();
  const side = innerWidth > 1100 && !document.body.classList.contains('hide-panels') ? 310 : 0;
  const limX = Math.max(0.35, 1 - (2 * side) / innerWidth) * 1.06;
  for (let k = 0.8; k < 2.2; k += 0.04) {
    cam.position.copy(HOME.target).addScaledVector(dir, k); cam.lookAt(HOME.target); cam.updateMatrixWorld(); cam.updateProjectionMatrix();
    const fits = [[ROOM.x0, 0, ROOM.z1], [ROOM.x1, 0, ROOM.z0], [ROOM.x1, 0, ROOM.z1], [ROOM.x0, 1.1, -7], [-9.4, 1.1, ROOM.z0], [ROOM.x1, ROOM.h, ROOM.z0], [ROOM.x0, ROOM.h, -7]]
      .every(p => { v.set(...p).project(cam); return Math.abs(v.x) < limX && Math.abs(v.y) < 0.84; });
    if (fits) return cam.position;
  }
  return cam.position;
}
camera.position.copy(fitHome());

const controls = new OrbitControls(camera, renderer.domElement);
controls.target.copy(HOME.target);
controls.enableDamping = true; controls.dampingFactor = 0.08;
controls.minDistance = 3.5; controls.maxDistance = 60;
controls.minPolarAngle = 0.25; controls.maxPolarAngle = 1.32;
controls.screenSpacePanning = true;
controls.mouseButtons = { LEFT: THREE.MOUSE.ROTATE, MIDDLE: THREE.MOUSE.DOLLY, RIGHT: THREE.MOUSE.PAN };
controls.touches = { ONE: THREE.TOUCH.ROTATE, TWO: THREE.TOUCH.DOLLY_PAN };
controls.zoomToCursor = true;

const world = new World(scene, renderer);
const nav = new Nav({ x0: ROOM.x0, x1: ROOM.x1 - 0.15, z0: ROOM.z0, z1: ROOM.z1 - 0.15 }, world.obstacles, 0.2, 0.2);

// ---------------------------------------------------------------- team
const team = ROLES.map((role, i) => {
  const c = new Chibi(role.id, saved[role.id] || role.name, scene);
  c.setRole(role);
  c.station = world.stations[role.id] || null;   // studio desk (the Lover and Web Dev have none)
  c.room = world.rooms[role.id] || null;          // private office
  c.home = role.id === 'manager' ? world.bossSeat : c.room && c.room.seat;
  c.mode = 'free';           // free | work
  c.task = null;             // current text for the HUD
  c.status = 'idle';         // active | waiting | idle | offline
  c.spot = null;
  c.nextDecision = 1 + i * 0.7;
  // spawn near the middle of the room
  // start everyone in their own room
  const h = c.home || { x: -2 + i * 0.4, z: 1 }, start = nav.center(...nav.nearestFree(...nav.toCell(h.x, h.z)));
  c.root.position.set(start.x, 0, start.z);
  // hit proxy for easy clicking
  const hit = new THREE.Mesh(new THREE.CapsuleGeometry(0.34, 0.6, 4, 8), new THREE.MeshBasicMaterial({ visible: false }));
  hit.position.y = 0.62; hit.userData.chibi = c; c.root.add(hit); c.hit = hit;
  c.onLanded = () => afterDrop(c);
  return c;
});
const manager = team[0], lover = byIdEarly('lover'), webdev = byIdEarly('webdev');
function byIdEarly(id) { return team.find(c => c.id === id); }
world.nameChair(manager.name);
const byId = id => team.find(c => c.id === id);
const byStage = s => team.find(c => c.role.steps.includes(s));

// little portraits for the team panel, shot with the real characters
{
  const studio = new THREE.Scene(), cam = new THREE.PerspectiveCamera(26, 1, 0.1, 10), size = renderer.getSize(new THREE.Vector2()), ratio = renderer.getPixelRatio();
  studio.environment = scene.environment; studio.environmentIntensity = 0.5;
  const key = new THREE.DirectionalLight(0xffffff, 2.6); key.position.set(1.5, 2, 3); studio.add(key, new THREE.HemisphereLight(0xffffff, 0x806060, 1.2));
  renderer.setPixelRatio(1); renderer.setSize(128, 128, false);
  for (const c of team) {
    if (c.portrait) continue; // cut-outs bring their own face picture
    const p = c.root.position.clone(), top = c.look.top * c.look.size; c.root.position.set(0, 0, 0); studio.add(c.root);
    const y = (0.45 * c.look.size + top) / 2 - 0.02; cam.position.set(0.55, y + 0.12, 2.25 + (top - 1.2) * 1.4); cam.lookAt(0, y, 0);
    renderer.render(studio, cam); c.portrait = renderer.domElement.toDataURL();
    scene.add(c.root); c.root.position.copy(p);
  }
  renderer.setPixelRatio(ratio); renderer.setSize(size.x, size.y);
}

// ---------------------------------------------------------------- behaviour
const occupied = new Map(); // spot id -> chibi
function goTo(c, x, z, done) {
  const pts = nav.path(c.root.position, { x, z });
  c.walkPath(pts, done);
}
function sitPos(c) {
  const st = c.station, dir = new THREE.Vector3(st.desk.x - st.seat.x, 0, st.desk.z - st.seat.z).normalize();
  return st.seat.clone().addScaledVector(dir, 0.14);
}
const atDesk = c => !!c.station && c.state === 'sit' && !c.spot && c.root.position.distanceTo(sitPos(c).setY(c.root.position.y)) < 0.05;
function goToDesk(c, activity, then) {
  if (!c.station) return goHome(c, then);
  releaseSpot(c);
  const p = sitPos(c);
  const sit = () => { c.sitAt(p.x, p.z, c.station.faceY, 0.42, activity); then && then(); };
  if (atDesk(c)) { c.activity = activity; then && then(); return; }
  goTo(c, c.station.seat.x, c.station.seat.z, sit);
}
function releaseSpot(c) { if (c.spot) { occupied.delete(c.spot.id); c.spot = null; } }

// sit or stand at a spot (a room desk, a sofa, the coffee machine...)
function settleAt(c, s, act = s.act) {
  if (s.seatY && !s.stand && act !== 'dance') c.sitAt(s.x, s.z, s.face, s.seatY, act === 'sit' ? 'sit' : act);
  else { c.targetFacing = s.face; c.activity = act; }
}
function goHome(c, then) {
  const s = c.home; if (!s) return wander(c);
  releaseSpot(c); occupied.set(s.id, c); c.spot = s;
  c.task = 'On the way to my office';
  goTo(c, s.x, s.z, () => { c.task = s.label; settleAt(c, s); then && then(); });
}
const sendHome = c => { c.nextDecision = 999; goHome(c, () => { c.nextDecision = 8 + Math.random() * 8; }); };
function wander(c) {
  releaseSpot(c);
  // my own office first: everyone spends a good part of their free time there
  const homeBias = c.id === 'webdev' ? 0.7 : c.id === 'manager' ? 0.4 : 0.5;
  if (c.home && Math.random() < homeBias * 0.6) return sendHome(c);
  let free = world.spots.filter(s => !occupied.has(s.id) && (!s.only || s.only === c.id) && !s.home && (!s.room || s.room === c.id || (c.id === 'lover' && s.room === 'manager')));
  const mine = free.filter(s => s.room === c.id), studio = free.filter(s => !s.room);
  if (!freeTime && !mine.length) return sendHome(c);
  if (!freeTime || (mine.length && Math.random() < homeBias)) free = mine;
  else if (studio.length) free = studio.filter(s => s.studio).length && Math.random() < 0.4 ? studio.filter(s => s.studio) : studio;
  if (freeTime && c.id === 'webdev' && Math.random() < 0.35) free = free.filter(s => s.coffee).length ? free.filter(s => s.coffee) : free; // coffee runs
  const s = free[Math.floor(Math.random() * free.length)];
  if (!s) { c.nextDecision = 3; return; }
  occupied.set(s.id, c); c.spot = s; c.task = 'On the way: ' + s.label;
  c.nextDecision = 999;
  goTo(c, s.x, s.z, () => {
    c.task = s.label;
    settleAt(c, s);
    c.nextDecision = 6 + Math.random() * 9;
    if (Math.random() < 0.35) c.say(idleLine(s, c), 2.6);
  });
}

// ---- the Lover: drinks, hype, and extra sweet to the boss
const LOVER_LINES = {
  serve: ['One latte, extra love ☕💕', 'Hydrate, superstar! 🥤', 'For my favourite genius 😘', 'You look thirsty, darling 🍹'],
  thanks: ['Aww thanks! 🥰', 'You spoil us!', 'My hero ☕', 'Bless you 🙏'],
  boss: ['For you, boss 🌹', 'Roses for my favourite person 💐', 'Have I told you you’re amazing? 💕', 'You run this place AND my heart 😳'],
  bossBack: ['Aww, stop it 😳', '…thanks, you 💕', 'Okay this is sweet 🥹', 'Get back to work, you 😊'],
  cheer: ['YOU GOT THIS! 🔥', 'Look at you go! 💪', 'Best team ever!! 🙌', 'That’s my star! ⭐'],
};
const pickLine = k => LOVER_LINES[k][Math.floor(Math.random() * LOVER_LINES[k].length)];
// walk up to someone and stand in front of them
function approach(c, target, act, then) {
  releaseSpot(c);
  const p = target.root.position, f = target.root.rotation.y;
  let x = p.x + Math.sin(f) * 0.75, z = p.z + Math.cos(f) * 0.75;
  const [i, j] = nav.nearestFree(...nav.toCell(x, z)), q = nav.center(i, j); x = q.x; z = q.z;
  goTo(c, x, z, () => {
    c.targetFacing = Math.atan2(p.x - c.root.position.x, p.z - c.root.position.z);
    c.activity = act; then && then();
  });
}
function loverTurn(c) {
  if (!freeTime) return wander(c);
  c.nextDecision = 999;
  const r = Math.random(), working = team.filter(o => o !== c && o.station && c !== o && statusOf(o)[0] === 'active');
  const others = team.filter(o => o !== c && o.state !== 'held' && o.state !== 'fall');
  if (r < 0.3) { // the boss gets roses
    c.task = 'bringing roses to ' + manager.name;
    approach(c, manager, 'gift', () => {
      c.say(pickLine('boss'), 3); burst(manager, 7); manager.setExpr('happy', 3);
      setTimeout(() => { manager.say(pickLine('bossBack'), 3); manager.giveDrink(6); }, 1300);
      c.task = 'spoiling the boss 💕'; setTimeout(() => { c.activity = 'stand'; c.nextDecision = 2 + Math.random() * 3; }, 3200);
    });
  } else if (r < 0.62 && others.length) { // drinks round
    const t = (working.length && Math.random() < 0.7 ? working : others)[Math.floor(Math.random() * (working.length && Math.random() < 0.7 ? working : others).length)];
    if (!t) { c.nextDecision = 2; return; }
    c.task = 'bringing a drink to ' + t.name;
    approach(c, t, 'serve', () => {
      c.say(pickLine('serve'), 2.8);
      setTimeout(() => { t.giveDrink(8); burst(t, 4); t.setExpr('happy', 2); t.say(t.id === 'reviewer' ? 'Hmph. …thank you.' : pickLine('thanks'), 2.4); }, 900);
      setTimeout(() => { c.activity = 'stand'; c.nextDecision = 1.5 + Math.random() * 3; }, 2600);
    });
  } else if (r < 0.78 && working.length) { // hype whoever is grinding
    const t = working[Math.floor(Math.random() * working.length)];
    c.task = 'cheering on ' + t.name;
    approach(c, t, 'cheer', () => { c.say(pickLine('cheer'), 2.6); burst(c, 5); setTimeout(() => { c.activity = 'stand'; c.nextDecision = 1.5 + Math.random() * 2; }, 3000); });
  } else if (r < 0.9) { // dance break on the studio floor
    const s = world.spots.find(q => q.id === 'dance'); if (occupied.has(s.id)) { wander(c); return; }
    occupied.set(s.id, c); c.spot = s; c.task = 'dancing to keep the vibe up';
    goTo(c, s.x, s.z, () => { c.activity = 'dance'; world.danceParty = 8; c.say(['💃 Dance break!', 'Who’s joining me? 🕺', 'Feel the vibe! 🎶'][Math.floor(Math.random() * 3)], 2.5); c.nextDecision = 7 + Math.random() * 4; });
  } else wander(c); // back to his bar, the loveseat, the mirror
}

// ---- in free time the Manager walks the floor and checks whoever is working
let inspectT = 0, inspecting = null;
function managerTurn(dt) {
  const c = manager;
  if (c.state === 'held' || c.state === 'fall') return;
  const workers = freeTime && isRunning() && c.mode === 'free' ? team.filter(o => o !== c && o.station && myStages(o).some(s => s.state === 'working')) : [];
  if (!workers.length) { if (inspecting) { inspecting = null; if (c.mode === 'free' && status.state !== 'waiting') c.nextDecision = 1; } return; }
  c.nextDecision = 999;
  inspectT -= dt;
  if (inspecting && workers.includes(inspecting) && inspectT > 0) return;
  const next = workers.length > 1 && inspecting ? workers[(workers.indexOf(inspecting) + 1) % workers.length] : workers[0];
  if (next === inspecting && c.state !== 'idle' && c.state !== 'walk') { /* still there */ }
  inspecting = next; inspectT = 8 + Math.random() * 3;
  const st = next.station; releaseSpot(c); c.task = 'checking ' + next.name + '’s work';
  goTo(c, st.inspect.x, st.inspect.z, () => {
    if (inspecting !== next) return;
    c.targetFacing = st.inspectFace; c.activity = 'inspect';
    c.say(['Let me see… 🧐', 'Hmm, show me that.', 'Looking good!', 'Is that on brand?', 'Nice. Keep going 👍', 'Check the hook again.'][Math.floor(Math.random() * 6)], 2.6);
    if (Math.random() < 0.5) setTimeout(() => next.say(['Yes boss!', 'On it!', 'Almost done!', '😅'][Math.floor(Math.random() * 4)], 2), 1400);
  });
}

const IDLE_LINES = {
  drink: ['☕ Coffee time', 'Just one popcorn 🍿', 'Snack break!'], browse: ['Hmm, where was that clip?', 'Found the raw footage!'],
  pose: ['How do I look? ✨', 'My good side!', 'Cheese! 📸'], shoot: ['Work it! 📸', 'Hold that pose!', 'One more!'],
  look: ['Camera-ready ✨', 'Hair and makeup!'], think: ['What if we cut faster?', '🤔 B-roll ideas...'],
  sit: ['And... action! 🎬', 'Scrolling Reels for ideas', 'Loving this take'], dance: ['🎶 Dance break!'], sleep: ['zzz…'],
  type: ['Just a quick fix…'],
};
const ROOM_LINES = {
  researcher: ['Fascinating source!', 'Citation needed 🔍', 'Just one more paper…'], strategist: ['Checkmate in 4.', 'The plan is coming together ♟'],
  hookwriter: ['WAIT. New hook! 💡', 'Stop the scroll!!'], scriptwriter: ['*types dramatically*', 'Act two needs work…'],
  visual: ['Lighting check! 💡', 'Frame it, frame it…'], audio: ['🎧 Ooh this beat', 'One more take…'], editor: ['Frame 214… perfect.', '✂️ Snip.'],
  reviewer: ['Rejected. Rejected. Fine.', 'Numbers don’t lie.'], lover: ['Looking good, me 😉', 'Who wants a mojito? 🍹'],
  webdev: ['zzz… npm install… zzz', 'It compiles! Ship it 🚀', 'Need. More. Coffee ☕'], manager: ['Corner office life 😎', 'Big decisions today.'],
};
function idleLine(s, c) {
  const l = (s.room && ROOM_LINES[s.room]) || IDLE_LINES[s.act] || ['...'];
  return l[Math.floor(Math.random() * l.length)];
}

function afterDrop(c) {
  const [i, j] = nav.nearestFree(...nav.toCell(c.root.position.x, c.root.position.z));
  const p = nav.center(i, j);
  c.root.position.x = p.x; c.root.position.z = p.z;
  releaseSpot(c);
  if (meetingActive) sendToMeeting(c);
  else if (c.mode === 'work') setTimeout(() => syncWork(c), 900);
  else c.nextDecision = 1.5;
}

let flashIn = 2;
let meetingActive = false, meetingView = null;
const MEETING_POSITIONS = [
  { x: 7.55, z: 2.65 },
  { x: 6.45, z: 1.3 }, { x: 7.0, z: 1.3 }, { x: 7.55, z: 1.3 }, { x: 8.1, z: 1.3 }, { x: 8.65, z: 1.3 },
  { x: 6.45, z: 1.95 }, { x: 7.0, z: 1.95 }, { x: 7.55, z: 1.95 }, { x: 8.1, z: 1.95 }, { x: 8.65, z: 1.95 },
];
const MEETING_LINES = {
  manager: "All right, team. Let’s talk it through.",
  strategist: "What do we want the customer to take away?",
  researcher: "I’ll bring the customer evidence.",
  hookwriter: "I’ve got a few hook options to share.",
  scriptwriter: "I’ll keep the words natural and clear.",
  visual: "I’ll check what footage we can reuse first.",
  audio: "I’ll see what audio assets we already have.",
  editor: "I’ll keep the cuts tight and captions clear.",
  reviewer: "Let’s agree on the checks before export.",
  lover: "I brought coffee for the meeting! ☕",
  webdev: "I’ll just bring my coffee... found it.",
};
function sendToMeeting(c) {
  const index = team.indexOf(c), spot = MEETING_POSITIONS[index];
  if (!spot || c.state === 'held' || c.state === 'fall') return;
  releaseSpot(c);
  c.nextDecision = 999;
  c._toDesk = false;
  c.task = 'Heading to the team meeting';
  goTo(c, spot.x, spot.z, () => {
    if (!meetingActive) return;
    const host = MEETING_POSITIONS[0];
    c.targetFacing = c === manager ? Math.PI : Math.atan2(host.x - spot.x, host.z - spot.z);
    c.activity = 'stand';
    c.task = 'In the team meeting';
    c.say(MEETING_LINES[c.id] || 'I’m here for the meeting.', 4);
  });
}
function setMeeting(on) {
  const button = $('meetingBtn');
  meetingActive = on;
  button.textContent = on ? 'End meeting' : 'Let’s have a meeting';
  button.classList.toggle('active', on);
  button.setAttribute('aria-pressed', String(on));
  if (on) {
    meetingView = { pos: camera.position.clone(), target: controls.target.clone() };
    inspecting = null;
    focusOn({ x: 7.55, z: 2.0 }, 7.5);
    team.forEach(sendToMeeting);
    toast('Meeting started in the Boss Office');
    return;
  }
  team.forEach(c => {
    if (c.state === 'held' || c.state === 'fall') return;
    c.task = 'Leaving the team meeting';
    if (c === manager && status && status.state === 'waiting') waitForYou();
    else if (c.mode === 'work' && c.station) {
      c._toDesk = false;
      syncWork(c);
    } else c.nextDecision = 0.1;
  });
  if (meetingView) {
    following = null;
    camAnim = {
      t: 0, fromT: controls.target.clone(), toT: meetingView.target,
      fromP: camera.position.clone(), toP: meetingView.pos,
    };
    meetingView = null;
  }
  toast('Meeting ended');
}

function updateBehaviour(dt) {
  flashIn -= dt;
  if (flashIn <= 0) { flashIn = 2.4 + Math.random() * 1.6; if (team.some(c => c.state === 'idle' && (c.activity === 'shoot' || c.activity === 'pose'))) world.flash(); }
  if (!meetingActive) updateTurns(dt);
  for (const c of team) {
    if (!meetingActive && c.state !== 'held' && c.state !== 'fall' && c.mode === 'free') {
      c.nextDecision -= dt;
      if (c.nextDecision <= 0 && c.state !== 'walk') { c.nextDecision = 999; c === lover ? loverTurn(c) : wander(c); }
    }
    // the PC lights up while its agent works
    if (c.station) {
      const mine = myStages(c), on = c.mode === 'work' && mine.some(s => s.state === 'working');
      c.station.setPower(on ? 1 : c.mode === 'work' ? 0.4 : 0.12);
    }
  }
  if (!meetingActive) managerTurn(dt);
}

// ---------------------------------------------------------------- status from the agent
let status = null, offline = false, lastRunKey = null, prevStages = {}, freeTimer = null;
let claudeSeen = 0, claudeBusyUntil = 0;

function myStages(c) { return status ? status.stages.filter(s => c.role.steps.includes(s.id)) : []; }

function syncWork(c) {
  if (meetingActive || c.mode !== 'work' || c.state === 'held' || c.state === 'fall' || !c.station) return;
  if (c.activity === 'celebrate') return;
  const mine = myStages(c);
  const active = mine.find(s => s.state === 'working');
  const err = mine.find(s => s.state === 'error');
  const act = err ? 'sad' : active ? 'type' : 'wait';
  if (atDesk(c)) c.activity = act;
  else if (c.state !== 'walk' || !c._toDesk) { c._toDesk = true; goToDesk(c, act, () => { c._toDesk = false; syncWork(c); }); }
}

// ---- turns: only the role whose step is running sits at the working tables. Everyone else is in their office, or anywhere in free time.
let freeTime = localStorage.getItem('office.freeTime') === '1';
const isRunning = () => !offline && stateOf(status) === 'running';
const WALK = 8;      // seconds it takes to walk from an office to the tables
const MIN_STAY = 2.5; // demo steps are shorter than the walk, so everyone at least sits down for a moment
const took = JSON.parse(localStorage.getItem('office.took') || '{}'); // seconds each step took last time, to leave the office just before your turn
// the stage that is about to start, or null
function nextUp() {
  const i = status.stages.findIndex(s => s.state === 'working'), now = status.stages[i], next = status.stages[i + 1];
  if (!now || !next || next.state !== 'idle') return null;
  return now.progress >= 85 || (took[now.id] && Date.now() / 1000 - now.started > took[now.id] - WALK) ? next : null;
}
function updateTurns(dt) {
  const running = isRunning(), soon = running ? nextUp() : null;
  const working = c => running && myStages(c).some(s => s.state === 'working');
  const onTheWay = team.some(c => c.station && working(c) && !atDesk(c));
  for (const c of team) {
    if (!c.station || c.state === 'held' || c.state === 'fall') continue;
    if (working(c) || (soon && c.role.steps.includes(soon.id))) {
      c.stay = Math.max(c.stay || 0, MIN_STAY);
      if (c.mode !== 'work') { c.mode = 'work'; c.nextDecision = 999; c._toDesk = false; syncWork(c); }
    } else if (c.mode === 'work') {
      if (atDesk(c)) c.stay -= dt;
      if (offline || (c.stay <= 0 && !onTheWay)) { // the next one has sat down: my turn is over
        c.mode = 'free';
        if (freeTime) c.nextDecision = 1 + Math.random() * 2; else sendHome(c);
      }
    }
  }
}
// the Manager needs your call: at the command desk in free time, otherwise in the boss office
function waitForYou() {
  const c = manager, then = () => { c.task = 'waiting for your call'; };
  c.mode = 'free'; c.nextDecision = 999; c.task = 'waiting for your call';
  freeTime ? goToDesk(c, 'wait', then) : goHome(c, then);
}
function showFreeTime() { $('freeBtn').textContent = freeTime ? 'Crew: free time' : 'Crew: stay in your offices'; }
function toggleFreeTime() {
  freeTime = !freeTime; localStorage.setItem('office.freeTime', freeTime ? '1' : ''); showFreeTime();
  toast(freeTime ? 'Free time! The crew can walk around' : 'Everyone back to their office. They come out when it is their turn');
  if (meetingActive) return;
  team.forEach(c => {
    if (c.mode !== 'free' || c.claudeWork || c.state === 'held' || c.state === 'fall') return;
    if (c === manager && status && status.state === 'waiting') waitForYou();
    else if (freeTime) c.nextDecision = Math.random() * 4;
    else sendHome(c);
  });
}

const fresh = s => s.busy || Date.now() / 1000 - (s.updated || 0) < 900; // long Claude and Higgsfield steps are quiet
const stateOf = s => !s || (s.state === 'running' && !fresh(s)) ? 'idle' : s.state;

function applyStatus(s, first = false) {
  const prev = status; status = s;
  const running = stateOf(s) === 'running', waiting = s.state === 'waiting';
  if (first) world.renderBusy = 0;
  const runKey = s.started ? `${s.project || ''}:${s.started}` : null;
  // new run?
  if (runKey && (runKey !== lastRunKey || first)) {
    const isNew = lastRunKey !== null && !first && running;
    lastRunKey = runKey; prevStages = {};
    if (isNew) {
      team.forEach((c, i) => setTimeout(() => c.say(c.lines.start), i * 250));
      setTimeout(() => lover.nextDecision = 0, 1500);
    }
  }
  // stage transitions
  let lastOwner = null;
  for (const st of s.stages) {
    const was = prevStages[st.id];
    const owner = byStage(st.id);
    if (!owner) continue;
    if (was !== st.state && !first) {
      if (st.state === 'working') {
        const from = lastWorkingOwner || owner;
        if (from !== owner) flyPacket(from, owner);
        owner.say(`${stepName(st.id)}: ${shorten(st.message, 40)}`, 3);
        world.renderBusy = st.id === 'clips' || st.id === 'edit' ? 1 : 0;
      }
      const secs = st.ended - st.started;
      if (st.state === 'done' && secs > 15) { took[st.id] = secs; localStorage.setItem('office.took', JSON.stringify(took)); } // under 15s is a demo step, no use for real runs
      if (st.state === 'error') { owner.stay = 12; owner.say('Something broke 😢', 5); owner.setExpr('sad', 6); world.renderBusy = 0; }
    }
    if (st.state === 'working') lastOwner = owner;
    prevStages[st.id] = st.state;
  }
  if (lastOwner) lastWorkingOwner = lastOwner;
  // whole run finished
  if (prev && prev.state === 'running' && s.state === 'done' && prev.started === s.started && !first) celebrate();
  // the Manager needs you: everyone relaxes, the boss waits
  if (waiting && (first || !(prev && prev.state === 'waiting'))) {
    world.renderBusy = 0;
    if (!meetingActive) waitForYou();
  }
  if (!waiting && prev && prev.state === 'waiting' && manager.mode === 'free') manager.nextDecision = 1;
  team.forEach(syncWork);
  // claude events
  const ce = s.claude_events || [];
  const newOnes = ce.filter(e => e.t > claudeSeen);
  if (newOnes.length) {
    claudeSeen = Math.max(...ce.map(e => e.t));
    if (!first) onClaude(newOnes);
  }
  world.onAir = running;
  drawAllScreens(); drawTV(); renderTeamPanel(); renderActivity(); renderRec(running); renderDecisions();
}
let lastWorkingOwner = null;

function onClaude(events) {
  const c = manager;
  const e = events[events.length - 1];
  claudeBusyUntil = performance.now() + 9000;
  c.say(`${toolIcon(e.kind)} ${shorten(e.detail || e.tool, 34)}`, 3);
  if (c.mode === 'free' && !inspecting && !meetingActive && status.state !== 'waiting') { c.claudeWork = true; c.nextDecision = 999; c.task = 'helping Claude: ' + e.tool; goToDesk(c, 'type'); }
}

function celebrate() {
  world.renderBusy = 0;
  confetti();
  team.forEach((c, i) => setTimeout(() => { c.stay = 6; c.activity = 'celebrate'; c.say(c.lines.wrap, 3.5); }, i * 180));
  refreshProjects(); showChat(true);
  clearTimeout(freeTimer);
  freeTimer = setTimeout(() => { team.forEach(c => { if (c.activity === 'celebrate') c.activity = c.spot ? c.spot.act : 'type'; }); }, 6500);
}

async function poll(projectChanged = false) {
  const selected = $('project').value;
  try {
    const url = selected ? `/api/status?project=${encodeURIComponent(selected)}` : '/api/status';
    const r = await fetch(url, { cache: 'no-store' });
    if (!r.ok) throw new Error(`Status request failed: ${r.status}`);
    const s = await r.json();
    if (selected === $('project').value) {
      offline = false;
      applyStatus(s, status === null || projectChanged || (status && status.project !== s.project));
    }
  } catch (e) {
    if (selected === $('project').value && !offline) { console.warn(e); offline = true; renderTeamPanel(); }
  }
  setTimeout(poll, 700);
}

// ---------------------------------------------------------------- screens
function drawScreen(c) {
  if (!c.station) return;
  const tex = c.station.screenTex, g = tex.userData.ctx, W = 384, H = 224;
  const mine = myStages(c), active = mine.find(s => s.state === 'working'), err = mine.find(s => s.state === 'error');
  const t = performance.now() / 1000;
  g.fillStyle = BRAND.black; g.fillRect(0, 0, W, H);
  if (!err && !active && !(stateOf(status) === 'running' && c.mode === 'work')) { // screensaver
    drawLogo(g, W / 2 + Math.sin(t * 0.5 + c.station.index) * 70, H / 2 + Math.cos(t * 0.7 + c.station.index) * 34, 170);
    tex.needsUpdate = true; return;
  }
  g.fillStyle = err ? BRAND.amber : active ? BRAND.red : '#2a2a2b'; g.fillRect(0, 0, W, 38);
  g.fillStyle = err ? BRAND.black : '#fff'; g.font = `700 18px ${BODY}`; g.fillText(`${c.name} · ${c.role.title}`, 12, 25, W - 24);
  if (err) {
    g.fillStyle = BRAND.amber; g.font = `30px ${DISPLAY}`; g.fillText('ERROR', 14, 80);
    g.fillStyle = '#ffe6b8'; g.font = '15px Consolas, monospace'; wrap(g, err.message || '', 14, 106, W - 28, 19, 5);
  } else if (active) {
    g.fillStyle = '#fff'; g.font = `32px ${DISPLAY}`; g.fillText(active.id.toUpperCase(), 14, 82);
    g.fillStyle = BRAND.muted; g.font = `15px ${BODY}`; wrap(g, active.message || '', 14, 106, W - 28, 18, 1);
    g.fillStyle = '#2a2a2b'; g.fillRect(14, 120, W - 28, 8); g.fillStyle = BRAND.red; g.fillRect(14, 120, (W - 28) * (active.progress || 5) / 100, 8);
    drawTimeline(g, 14, 142, W - 28, 70, t);
  } else {
    const done = mine.every(isDone);
    g.fillStyle = done ? BRAND.green : '#fff'; g.font = `34px ${DISPLAY}`; g.fillText(done ? 'PART DONE' : 'STANDING BY', 14, 96);
    g.font = `16px ${BODY}`; g.fillStyle = BRAND.muted; wrap(g, 'Steps: ' + c.role.steps.map(stepName).join(', '), 14, 126, W - 28, 20, 2);
  }
  tex.needsUpdate = true;
}
// editing timeline with a moving playhead
function drawTimeline(g, x, y, w, h, t) {
  const rows = 4, rh = h / rows;
  for (let r = 0; r < rows; r++) {
    let px = x, i = r * 3;
    while (px < x + w - 6) { const cw = Math.min(x + w - px, 26 + ((i * 37) % 54)); g.fillStyle = [BRAND.red, '#8d8d92', '#f1eee8', '#55555a'][(i + r) % 4]; g.fillRect(px, y + r * rh, cw - 3, rh - 4); px += cw; i++; }
  }
  g.fillStyle = '#fff'; g.fillRect(x + ((t * 30) % w), y - 4, 2, h + 4);
}
// the Manager's second monitor: preview window and the timeline
function drawBossTimeline() {
  const tex = world.stations.manager.timelineTex, g = tex.userData.ctx;
  g.fillStyle = BRAND.black; g.fillRect(0, 0, 384, 224);
  g.fillStyle = '#1c1c1e'; g.fillRect(14, 12, 170, 100); drawLogo(g, 99, 62, 110);
  g.fillStyle = '#fff'; g.font = `24px ${DISPLAY}`; g.fillText(shorten((status && status.project) || 'NO PROJECT', 16).toUpperCase(), 200, 44);
  g.fillStyle = BRAND.muted; g.font = `14px ${BODY}`; wrap(g, (status && status.prompt) || 'Waiting for a brief', 200, 68, 170, 17, 3);
  drawTimeline(g, 14, 128, 356, 84, performance.now() / 1000);
  tex.needsUpdate = true;
}
function drawAllScreens() { team.forEach(drawScreen); drawBossTimeline(); }

function drawTV() {
  const tex = world.tvTex, g = tex.userData.ctx, W = 1024, H = 576, s = status;
  g.fillStyle = BRAND.black; g.fillRect(0, 0, W, H);
  drawLogo(g, 140, 74, 190);
  const state = stateOf(s);
  const [pc, pt, label] = { running: [BRAND.red, '#fff', 'ROLLING'], done: [BRAND.green, BRAND.black, "THAT'S A WRAP"], waiting: ['#fff', BRAND.black, 'YOUR CALL'], error: [BRAND.amber, BRAND.black, 'CUT! ERROR'] }[state] || ['#2a2a2b', '#fff', 'READY'];
  g.font = `34px ${DISPLAY}`; const pw = g.measureText(label).width + 48;
  g.fillStyle = pc; roundRect(g, W - 40 - pw, 44, pw, 60, 10); g.fill(); g.fillStyle = pt; g.fillText(label, W - 16 - pw, 88);
  g.fillStyle = '#fff'; g.font = `700 30px ${BODY}`; g.fillText(shorten((s && s.project) || 'Waiting for a brief', 40), 40, 166);
  const stages = s ? s.stages : STEPS.map(id => ({ id, state: 'idle', progress: 0 }));
  const bw = (W - 80 + 10) / stages.length;
  stages.forEach((st, i) => {
    const x = 40 + i * bw, y = 200, w = bw - 10, h = 220, owner = byStage(st.id), on = st.state === 'working';
    g.fillStyle = on ? BRAND.deepRed : st.state === 'error' ? BRAND.amber : '#1c1c1e'; g.fillRect(x, y, w, h);
    if (on) { const k = h * (st.progress || 5) / 100; g.fillStyle = BRAND.red; g.fillRect(x, y + h - k, w, k); }
    if (isDone(st)) { g.fillStyle = BRAND.green; g.fillRect(x, y + h - 8, w, 8); }
    g.textAlign = 'center';
    g.fillStyle = st.state === 'error' ? BRAND.black : st.state === 'idle' ? '#77777c' : '#fff';
    g.font = `60px ${DISPLAY}`; g.fillText(i + 1, x + w / 2, y + 88);
    g.font = `700 21px ${BODY}`; g.fillText(stepName(st.id), x + w / 2, y + 138, w - 8); g.font = `20px ${BODY}`; g.fillText(owner ? owner.name : '', x + w / 2, y + 172, w - 8);
    g.textAlign = 'left';
  });
  const done = stages.filter(isDone).length;
  g.fillStyle = '#2a2a2b'; g.fillRect(40, 450, W - 80, 10); g.fillStyle = BRAND.red; g.fillRect(40, 450, (W - 80) * done / stages.length, 10);
  g.fillStyle = BRAND.muted; g.font = `26px ${BODY}`;
  g.fillText(state === 'done' ? `${s.ads.length} ads ready to review in KapeCut` : state === 'waiting' ? `${manager.name} needs your OK before spending credits` : `${done} of ${stages.length} steps done`, 40, 514, W - 80);
  tex.needsUpdate = true;
}

function wrap(g, text, x, y, maxW, lh, maxLines) {
  const words = String(text).split(' '); let line = '', n = 0;
  for (const w of words) {
    const t = line ? line + ' ' + w : w;
    if (g.measureText(t).width > maxW && line) { g.fillText(line, x, y + n * lh); line = w; if (++n >= maxLines) return; }
    else line = t;
  }
  if (line) g.fillText(line, x, y + n * lh);
}
const shorten = (t, n) => { t = String(t || ''); return t.length > n ? t.slice(0, n - 1) + '…' : t; };

// ---------------------------------------------------------------- effects
const heartTex = heartSprite(), starTex = starSprite();
const sprites = [];
function burst(c, n = 4) {
  for (let i = 0; i < n; i++) {
    const sp = new THREE.Sprite(new THREE.SpriteMaterial({ map: Math.random() < 0.6 ? heartTex : starTex, transparent: true, depthWrite: false }));
    sp.scale.setScalar(0.18 + Math.random() * 0.1);
    sp.position.copy(c.root.position).add(new THREE.Vector3((Math.random() - 0.5) * 0.5, 1.15 + Math.random() * 0.2, (Math.random() - 0.5) * 0.5));
    sp.userData = { v: new THREE.Vector3((Math.random() - 0.5) * 0.6, 1 + Math.random() * 0.6, (Math.random() - 0.5) * 0.6), life: 1.2 };
    scene.add(sp); sprites.push(sp);
  }
}
let confettiMesh = null, confettiT = 0;
const confettiData = [];
function confetti() {
  if (!confettiMesh) {
    confettiMesh = new THREE.InstancedMesh(new THREE.PlaneGeometry(0.07, 0.12), new THREE.MeshBasicMaterial({ side: THREE.DoubleSide }), 320);
    const col = new THREE.Color(), pal = [0xec3927, 0xffffff, 0xb3141c, 0xfff3dc, 0xff7a6b, 0xd8d4cc];
    for (let i = 0; i < 320; i++) { confettiMesh.setColorAt(i, col.setHex(pal[i % pal.length])); confettiData.push({}); }
    scene.add(confettiMesh);
  }
  confettiData.forEach(d => {
    d.p = new THREE.Vector3(-4 + Math.random() * 9, 3.5 + Math.random() * 2.5, -4 + Math.random() * 8);
    d.v = new THREE.Vector3((Math.random() - 0.5) * 0.6, -0.8 - Math.random() * 0.8, (Math.random() - 0.5) * 0.6);
    d.r = new THREE.Euler(Math.random() * 6, Math.random() * 6, 0); d.w = (Math.random() - 0.5) * 12;
  });
  confettiT = 5; confettiMesh.visible = true;
}
const packets = [];
function flyPacket(from, to) {
  const m = new THREE.Mesh(new THREE.BoxGeometry(0.2, 0.14, 0.03), new THREE.MeshBasicMaterial({ color: 0xff4a36, toneMapped: false }));
  const glow = new THREE.Sprite(new THREE.SpriteMaterial({ map: starTex, color: 0xff4a36, transparent: true, depthWrite: false, opacity: 0.7 }));
  glow.scale.setScalar(0.32); m.add(glow);
  const a = from.root.position.clone().setY(1.2), b = to.root.position.clone().setY(1.2);
  scene.add(m); packets.push({ m, a, b, t: 0 });
}
function updateEffects(dt) {
  for (let i = sprites.length - 1; i >= 0; i--) {
    const s = sprites[i], u = s.userData; u.life -= dt;
    s.position.addScaledVector(u.v, dt); u.v.y -= 0.6 * dt; s.material.opacity = Math.max(0, u.life / 1.2);
    if (u.life <= 0) { scene.remove(s); s.material.dispose(); sprites.splice(i, 1); }
  }
  if (confettiT > 0 && confettiMesh) {
    confettiT -= dt;
    const m4 = new THREE.Matrix4(), q = new THREE.Quaternion();
    confettiData.forEach((d, i) => {
      d.p.addScaledVector(d.v, dt); if (d.p.y < 0.01) { d.p.y = 0.01; d.v.set(0, 0, 0); }
      else { d.r.x += d.w * dt; d.r.y += d.w * 0.7 * dt; }
      m4.compose(d.p, q.setFromEuler(d.r), new THREE.Vector3(1, 1, 1)); confettiMesh.setMatrixAt(i, m4);
    });
    confettiMesh.instanceMatrix.needsUpdate = true;
    if (confettiT <= 0) confettiMesh.visible = false;
  }
  for (let i = packets.length - 1; i >= 0; i--) {
    const p = packets[i]; p.t += dt / 0.9;
    const k = Math.min(1, p.t);
    p.m.position.lerpVectors(p.a, p.b, k); p.m.position.y += Math.sin(k * Math.PI) * 1.4;
    p.m.rotation.y += dt * 6;
    if (k >= 1) { scene.remove(p.m); packets.splice(i, 1); }
  }
}

// ---------------------------------------------------------------- pointer interaction
const ray = new THREE.Raycaster(), ndc = new THREE.Vector2();
const floorPlane = new THREE.Plane(new THREE.Vector3(0, 1, 0), 0);
let press = null, hovered = null;
const hits = team.map(c => c.hit);
function pick(e) {
  const r = renderer.domElement.getBoundingClientRect();
  ndc.set(((e.clientX - r.left) / r.width) * 2 - 1, -((e.clientY - r.top) / r.height) * 2 + 1);
  ray.setFromCamera(ndc, camera);
  const h = ray.intersectObjects(hits, false)[0];
  return h ? h.object.userData.chibi : null;
}
renderer.domElement.addEventListener('pointerdown', e => {
  const c = pick(e);
  if (!c) return;
  controls.enabled = false;
  press = { c, x: e.clientX, y: e.clientY, id: e.pointerId, held: false };
  renderer.domElement.setPointerCapture(e.pointerId);
}, { capture: true });
renderer.domElement.addEventListener('pointermove', e => {
  if (press) {
    if (!press.held && Math.hypot(e.clientX - press.x, e.clientY - press.y) > 7) { press.held = true; releaseSpot(press.c); press.c.pickUp(); document.body.style.cursor = 'grabbing'; }
    if (press.held) {
      const r = renderer.domElement.getBoundingClientRect();
      ndc.set(((e.clientX - r.left) / r.width) * 2 - 1, -((e.clientY - r.top) / r.height) * 2 + 1);
      ray.setFromCamera(ndc, camera);
      const p = new THREE.Vector3();
      floorPlane.constant = -0.6;
      if (ray.ray.intersectPlane(floorPlane, p)) {
        press.c.root.position.set(THREE.MathUtils.clamp(p.x, ROOM.x0 + 0.3, ROOM.x1 - 0.3), 0.6, THREE.MathUtils.clamp(p.z, ROOM.z0 + 0.3, ROOM.z1 - 0.3));
      }
    }
    return;
  }
  const c = pick(e);
  if (hovered && hovered !== c) { hovered.hover = false; hovered.tagEl.classList.remove('hover'); }
  hovered = c;
  if (c) { c.hover = true; c.tagEl.classList.add('hover'); }
  document.body.style.cursor = c ? 'grab' : '';
});
function endPress(e) {
  if (!press) return;
  const { c, held } = press;
  if (held) { c.drop(); } else { c.poke(); burst(c); selectAgent(c.id); }
  press = null; controls.enabled = true; document.body.style.cursor = '';
  try { renderer.domElement.releasePointerCapture(e.pointerId); } catch (err) { /* ignore */ }
}
renderer.domElement.addEventListener('pointerup', endPress);
renderer.domElement.addEventListener('pointercancel', endPress);
renderer.domElement.addEventListener('dblclick', e => { const c = pick(e); if (c) focusOn(c.root.position); });

let camAnim = null, following = null; // following: the crew member the camera stays on
function focusOn(p, dist = 7) {
  following = null;
  const dir = camera.position.clone().sub(controls.target).normalize();
  camAnim = { t: 0, fromT: controls.target.clone(), toT: new THREE.Vector3(p.x, 0.7, p.z), fromP: camera.position.clone(), toP: new THREE.Vector3(p.x, 0.7, p.z).addScaledVector(dir, dist) };
}
function follow(c) { focusOn(c.root.position); following = c; }
function followCamera(dt) {
  if (!following || following.state === 'held') return;
  const p = following.root.position, to = camAnim ? camAnim.toT : controls.target, cam = camAnim ? camAnim.toP : camera.position;
  const k = camAnim ? 1 : Math.min(1, dt * 6), dx = (p.x - to.x) * k, dz = (p.z - to.z) * k;
  to.x += dx; to.z += dz; cam.x += dx; cam.z += dz;
}
function resetView() {
  following = null;
  camAnim = { t: 0, fromT: controls.target.clone(), toT: HOME.target.clone(), fromP: camera.position.clone(), toP: fitHome() };
}

// ---------------------------------------------------------------- HUD
let selected = null;
let editing = null; // agent being renamed
function selectAgent(id) { selected = id; renderTeamPanel(); }
// step 8: what the Producer workflow says about each crew member (from /api/office)
let officeState = null;
const helperOf = c => officeState && officeState.helpers[c.id];
function statusOf(c) {
  if (offline) return ['offline', 'Offline'];
  if (c.id === 'lover') return ['idle', c.activity === 'dance' ? 'Dancing' : 'Hyping'];
  if (c.id === 'webdev') return ['idle', c.activity === 'sleep' ? 'Napping' : c.activity === 'drink' ? 'Coffee' : 'Coding'];
  if (helperOf(c) && helperOf(c).lit) return ['active', 'In use']; // only a real start line in the job's activity log
  if (c === manager && status && status.state === 'waiting') return ['error', 'Needs you'];
  const mine = myStages(c);
  if (c.mode === 'work' && mine.some(s => s.state === 'error')) return ['error', 'Error'];
  if (isRunning() && mine.some(s => s.state === 'working')) return ['active', 'Active'];
  if (c.claudeWork && performance.now() < claudeBusyUntil) return ['active', 'Active'];
  if (isRunning()) return mine.every(isDone) ? ['done', 'Done'] : ['waiting', 'Waiting'];
  return ['idle', 'Idle'];
}
function doingText(c) {
  const mine = myStages(c), a = mine.find(s => s.state === 'working'), er = mine.find(s => s.state === 'error'), next = mine.find(s => s.state === 'idle');
  if (c.state === 'held' || c.state === 'fall') return 'Being carried around 😳';
  if (c === manager && inspecting) return c.task;
  const h = helperOf(c);
  if (h && h.lit) return h.label;
  if (c.mode !== 'work' && officeState) {
    if (h) return 'Idle';
    if (c === manager) return producerText();
    if (c.id === 'reviewer') return reviewerText();
  }
  if (c.mode === 'work') return er ? er.message : a ? `${stepName(a.id)}: ${a.message}` : next ? 'Next up: ' + stepName(next.id) : 'Finished my part';
  return c.task || 'Hanging out';
}
const setHTML = (el, html) => { if (el._html !== html) { el._html = html; el.innerHTML = html; } }; // keep clicks and focus alive between refreshes
function renderTeamPanel() {
  const counts = { active: 0, waiting: 0, idle: 0, offline: 0, done: 0, error: 0 };
  const rows = team.map(c => {
    const [k, label] = statusOf(c); counts[k]++;
    c.setStatus(k);
    const h = helperOf(c), lit = !!(h && h.lit), dim = !!h && !lit && k === 'idle';
    return `<div class="agent ${selected === c.id ? 'sel' : ''}${lit ? ' lit' : ''}${dim ? ' dim' : ''}" data-id="${c.id}">
      <div class="av" style="--c:${c.look.color}"><img src="${c.portrait}" alt=""></div>
      <div class="info"><div class="nm"><span>${esc(c.name)}</span><button class="pen" title="Rename ${esc(c.name)}" aria-label="Rename ${esc(c.name)}">✎</button></div>
      <div class="rl">${c.role.title}</div><div class="doing${lit ? ' lit' : ''}">${esc(lit ? doingText(c) : shorten(doingText(c), 64))}</div></div>
      <span class="st ${k}">${label}</span></div>`;
  }).join('');
  if (!editing) setHTML($('teamList'), rows);
  const desk = team.filter(atDesk).length;
  setHTML($('teamSummary'), offline ? '<span class="st offline">Agent server offline</span>' :
    `<span class="st ${counts.active ? 'active' : ''}">${counts.active} active</span><span class="st waiting">${desk} at desk</span><span class="st idle">${team.length - desk} resting</span>`);
  const sel = byId(selected);
  setHTML($('agentCard'), sel ? `<b>${esc(sel.name)}</b> · ${sel.look.what}<br><span>${sel.role.blurb}</span><br>${helperOf(sel) ? `<span>Watches: ${esc(helperOf(sel).items.join(', '))}</span><br>` : ''}<span>${sel.role.steps.length ? 'Steps: ' + sel.role.steps.map(stepName).join(', ') : 'No pipeline steps, just good vibes'}</span>${sel.room ? `<br><button class="roomBtn" data-room="${sel.id}">Visit the ${sel.room.name.toLowerCase().replace(/(^|\s)\S/g, m => m.toUpperCase())}</button>` : sel === manager ? '<br><button class="roomBtn" data-room="manager">Visit the Boss Office</button>' : ''}` : '');
  $('agentCard').style.display = sel ? 'block' : 'none';
}
function producerText() {
  const j = officeState.job;
  if (!j) return 'No active job';
  const step = officeState.steps.find(s => s.n === j.step);
  return [`Step ${j.step ?? '?'}${step ? ': ' + step.name : ''} on ${j.job}`, ...officeState.producer].join(' · ');
}
function reviewerText() {
  const r = officeState.reviewer;
  if (!r) return 'No active job';
  return `Last verdict: ${r.verdict} · fix round ${r.fix_round}/${r.allowed}`;
}
function renderWorkflow() {
  const o = officeState; if (!o) return;
  const j = o.job, now = j && o.steps.find(s => s.n === j.step);
  const steps = o.steps.map(s => `<li class="${j && j.step != null ? (s.n < j.step ? 'done' : s.n === j.step ? 'now' : '') : ''}"><b>${s.n}</b><span>${esc(s.name)}</span>${s.gate ? `<span class="wf-gate" title="${esc(s.gate)}">GATE</span>` : ''}</li>`).join('');
  const card = j ? ['Done', 'Missing', 'Next', 'Then'].map(k => `${k}: ${j.status[k] ? esc(j.status[k]) : '<span>(empty in JOB.md)</span>'}`).join('\n') : 'No active job';
  const r = o.reviewer, names = { manager: manager.name, reviewer: byId('reviewer').name };
  setHTML($('workflow'), `<div class="wf-job">${j ? `${esc(j.client)} / ${esc(j.job)} <span>· step ${j.step ?? '?'} of 8</span>` : 'No active job'}</div>
    <ol class="wf-steps">${steps}</ol>
    ${now && now.gate ? `<div class="wf-gatenow">Gate now: ${esc(now.gate)}</div>` : ''}
    <div class="wf-card">${card}</div>
    <div class="tracked"><b>Agents:</b> Producer = ${esc(names.manager)} · Reviewer = ${esc(names.reviewer)}${r ? ` (last verdict: <b>${esc(r.verdict)}</b>, fix round ${r.fix_round}/${r.allowed})` : ''}</div>`);
  setHTML($('tracked'), `Helpers light up only from real signals: a tool run writes start and end lines to the job's activity.jsonl; a skill counts when the Producer runs <code>python agent.py using &lt;job&gt; &lt;skill&gt;</code>. Not tracked: ${esc(o.not_tracked.join('; '))}.`);
}
function renderWaiting() {
  const o = officeState, items = (o && o.waiting) || [];
  $('waitingCount').textContent = items.length ? `${items.length} items` : '';
  if (!o || !o.job) { setHTML($('waiting'), '<div class="empty">No active job</div>'); return; }
  if (!items.length) { setHTML($('waiting'), `<div class="empty">Nothing waiting for you on ${esc(o.job.client)} / ${esc(o.job.job)}.</div>`); return; }
  const groups = {};
  items.forEach(x => (groups[x.where] = groups[x.where] || []).push(x));
  setHTML($('waiting'), '<div class="empty">Read-only. Approve in VS Code or with the command shown.</div>' + Object.entries(groups).map(([where, xs]) => `<div class="wait-group">${esc(where)}</div>` +
    xs.map(x => `<div class="wait"><span class="kind">${esc(x.kind)}</span>${esc(x.what)}<code>${esc(x.how)}</code></div>`).join('')).join(''));
}
async function pollOffice() {
  try {
    const r = await fetch('/api/office', { cache: 'no-store' });
    if (r.ok) { officeState = await r.json(); renderWorkflow(); renderWaiting(); renderTeamPanel(); }
  } catch (e) { console.warn('Office status failed.', e); }
  setTimeout(pollOffice, 1500);
}
$('teamList').addEventListener('click', e => {
  const row = e.target.closest('.agent'); if (!row || e.target.closest('input')) return;
  const c = byId(row.dataset.id);
  if (e.target.closest('.pen')) return rename(c, row);
  if (following === c) { selectAgent(null); resetView(); } else { selectAgent(c.id); follow(c); } // click again to stop following
});
function rename(c, row) {
  editing = c;
  const box = row.querySelector('.nm');
  box.innerHTML = '<input maxlength="20" aria-label="Name">';
  const input = box.firstChild; input.value = c.name; input.focus(); input.select();
  let closed = false;
  const close = async keep => {
    if (closed) return; closed = true; editing = null; $('teamList')._html = null;
    const name = input.value.trim();
    if (keep && name !== c.name) {
      const names = await post('/api/team', { [c.id]: name });
      if (names) { applyNames(names); c.say(`Call me ${c.name}!`); c.sqV -= 4; toast('Name saved'); }
    }
    renderTeamPanel();
  };
  input.onkeydown = e => { if (e.key === 'Enter') close(true); if (e.key === 'Escape') close(false); };
  input.onblur = () => close(true);
}
function applyNames(names) {
  team.forEach(c => names[c.id] && c.setName(names[c.id]));
  world.nameChair(manager.name); lastActivityKey = '';
  $('prompt').placeholder = 'Type status (status only, instructions go in VS Code)';
  drawAllScreens(); drawTV(); renderActivity(); renderDecisions(); renderChat();
}
const esc = s => String(s ?? '').replace(/[&<>"]/g, ch => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[ch]));
const toolIcon = k => ({ bash: '⌘', read: '📄', write: '✏️', glob: '🗂', grep: '🔍', api: '☁️', tool: '🛠' }[k] || '•');

// camera-style status in the top bar: READY, or REC with the run time
function renderRec(running) {
  const el = $('rec'), sec = running ? Math.max(0, Math.floor(Date.now() / 1000 - status.started)) : 0;
  el.classList.toggle('on', running);
  $('stopBtn').style.display = status.busy ? '' : 'none';
  el.textContent = status.state === 'waiting' ? 'YOUR CALL' : running ? `REC ${String((sec / 60) | 0).padStart(2, '0')}:${String(sec % 60).padStart(2, '0')}` : 'READY';
}

let lastActivityKey = '';
function activityFile(detail) {
  const path = String(detail || '').trim().replace(/\\/g, '/');
  if (!/(?:^|\/)[^/]+\.[a-z\d]{1,8}$/i.test(path)) return null;
  return { key: path.toLowerCase(), name: path.split('/').pop() };
}
function activityLine(e, file, writer, stage, isLastForStage) {
  const detail = String(e.detail || '').trim();
  const target = file ? file.name : shorten(detail, 90);
  const step = stage ? `the ${stage.id} step` : 'the next step';
  let line;
  if (e.claude) {
    const action = { read: 'look at', write: 'update', grep: 'search for', glob: 'find files for', bash: 'run', api: 'check', tool: 'check' }[e.kind] || 'check';
    line = `I’m using Claude to ${action} ${target || 'this'}.`;
  } else if (e.kind === 'read') {
    line = writer && writer !== e.who
      ? `Thanks, ${writer.name}! I’m picking up ${target} for ${step}.`
      : `I’m looking through ${target || 'the latest notes'} to keep ${step} moving.`;
  } else if (e.kind === 'write') {
    line = `I’ve saved ${target || 'my update'}.`;
  } else if (e.kind === 'bash') {
    line = `I’m running a command for ${stage ? stage.job.toLowerCase() : 'this step'}.`;
  } else if (e.kind === 'api') {
    line = `I’m checking in about ${target || 'the next step'}.`;
  } else if (e.kind === 'glob') {
    line = `I’m gathering files for ${stage ? stage.job.toLowerCase() : 'the next step'}.`;
  } else if (e.kind === 'grep') {
    line = `I’m searching for ${target || 'the detail we need'}.`;
  } else {
    line = `I’m working on ${target || (stage ? stage.job.toLowerCase() : 'the next step')}.`;
  }
  if (isLastForStage && stage && stage.state === 'done' && stage.message && stage.message !== 'Done') {
    line += ` All set: ${stage.message}.`;
  } else if (isLastForStage && stage && stage.state === 'error' && stage.message) {
    line += ` I hit a snag: ${stage.message}.`;
  }
  return line;
}
function renderActivity() {
  const s = status;
  const evs = [...((s && s.events) || []).map(e => ({ ...e, who: e.stage ? byStage(e.stage) : null })),
               ...((s && s.claude_events) || []).map(e => ({ ...e, who: manager, claude: true }))]
    .sort((a, b) => a.t - b.t).slice(-80);
  const stageKey = s && s.stages ? s.stages.map(st => `${st.id}:${st.state}:${st.message}:${st.progress}`).join('|') : '';
  const key = (s ? s.project : '') + ':' + evs.length + ':' + (evs.length ? evs[evs.length - 1].t : 0) + ':' + (s ? s.state : '') + ':' + stageKey;
  const c = s && s.concept;
  setHTML($('concept'), c ? `<b>${esc(c.number || 'No concept number')}</b> ${esc(c.title)}<br><span>${esc(c.stage || 'Stage not set')}${c.suggested ? ' (suggested)' : ''} · Credits used: ${c.higgsfield} Higgsfield, ${Math.round(c.elevenlabs)} ElevenLabs</span>` : '');
  $('conceptPreview').textContent = c ? c.title : 'No concept selected';
  renderCreditQuote(s);
  if (key === lastActivityKey) return; lastActivityKey = key;
  // usage per agent for this run
  const per = team.map(c => {
    const st = myStages(c); const sum = k => st.reduce((a, x) => a + (x[k] || 0), 0);
    const cl = c === manager ? (s && s.claude_events || []).length : 0;
    return `<div class="u"><span class="dot" style="background:${c.look.color}"></span><b>${esc(c.name)}</b><span>${sum('bash')}</span><span>${sum('read') + sum('glob')}</span><span>${sum('write')}</span><span>${sum('api') + cl}</span></div>`;
  }).join('');
  $('usage').innerHTML = '<div class="u head"><i></i><i></i><span>Cmds</span><span>Reads</span><span>Writes</span><span>API</span></div>' + per;
  const lastByStage = new Map();
  evs.forEach(e => { if (e.stage && !e.claude) lastByStage.set(e.stage, e); });
  const writers = new Map();
  const eventCards = evs.map(e => {
    const agent = e.who || manager, stage = !e.claude && s.stages.find(st => st.id === e.stage);
    const file = activityFile(e.detail), writer = file && writers.get(file.key);
    const line = activityLine(e, file, writer, stage, lastByStage.get(e.stage) === e);
    if (e.kind === 'write' && file) writers.set(file.key, agent);
    const time = new Date(e.t * 1000).toLocaleTimeString([], { hour: 'numeric', minute: '2-digit' });
    const kind = ['bash', 'read', 'write', 'glob', 'grep', 'api', 'tool'].includes(e.kind) ? e.kind : 'tool';
    const label = e.claude ? `With Claude · ${e.tool || e.kind}` : agent.role.title;
    return `<article class="ev" style="--agent-color:${esc(agent.look.color)}">
      <div class="ev-avatar"><img src="${agent.portrait}" alt=""></div>
      <div class="ev-body">
        <div class="ev-head"><b>${esc(agent.name)}</b><span>${esc(label)}</span><time>${esc(time)}</time></div>
        <div class="ev-text">${esc(line)}</div>
        <div class="ev-meta"><span class="k ${kind}">${esc(e.kind.toUpperCase())}</span><code>${esc(e.detail)}</code></div>
      </div>
    </article>`;
  }).join('');
  const working = (s && s.stages || []).filter(st => st.state === 'working').map(st => {
    const agent = byStage(st.id) || manager;
    const message = String(st.message || '').trim();
    const line = message ? `I’m ${message.charAt(0).toLowerCase() + message.slice(1)}.` : `I’m working on the ${st.id} step.`;
    return `<article class="ev ev-current" style="--agent-color:${esc(agent.look.color)}">
      <div class="ev-avatar"><img src="${agent.portrait}" alt=""></div>
      <div class="ev-body">
        <div class="ev-head"><b>${esc(agent.name)}</b><span>${esc(agent.role.title)}</span><time>NOW</time></div>
        <div class="ev-text">${esc(line)}</div>
        <div class="ev-meta"><span class="k working">WORKING</span><code>${esc(stepName(st.id))} · ${esc(st.progress || 0)}%</code></div>
      </div>
    </article>`;
  }).join('');
  $('feed').innerHTML = eventCards || working ? `${eventCards}${working}` : '<div class="empty">When the crew starts, you’ll see who’s doing what and how work is being handed off.</div>';
  $('feed').scrollTop = 1e6;
  renderResult();
}

function renderCreditQuote(s) {
  const q = s && s.credit_quote;
  if (!q) { setHTML($('creditQuote'), ''); return; }
  const formatCredits = n => Number(n || 0).toLocaleString(undefined, { maximumFractionDigits: 1 });
  const totals = Object.entries(q.totals || {}).filter(([, amount]) => amount > 0);
  const totalText = totals.map(([service, amount]) => `${formatCredits(amount)} ${service === 'higgsfield' ? 'Higgsfield' : 'ElevenLabs'} credits`).join(' + ');
  const items = (q.items || []).map(item => `<div class="credit-item">
    <span>${formatCredits(item.count)} × ${esc(item.what)} @ ${formatCredits(item.unit_price)}</span>
    <span>${formatCredits(item.total)} ${esc(item.name)} credits</span>
  </div>`).join('');
  const conceptLimits = (q.carlos_limits || []).map(item =>
    `${formatCredits(item.total)} ${esc(item.name)} credits for the concept (limit ${formatCredits(item.limit)})`
  ).join('; ');
  const pending = s.state === 'waiting' && q.decision === 'pending';
  const declined = q.decision === 'declined';
  let note = '';
  let actions = '';
  if (declined) {
    note = 'Declined. No items from this quote will be bought.';
  } else if (pending && q.stale) {
    note = `This quote is out of date. Don’t approve it; in VS Code run python agent.py continue ${s.project} to get a fresh quote.`;
    actions = '<button type="button" class="small" data-credit-action="decline">No, don’t spend</button>';
  } else if (pending && q.carlos_required) {
    note = `Carlos’s OK is required first: ${conceptLimits}. His approval is separate from yours.`;
    actions = '<button type="button" class="small" data-credit-action="decline">No, don’t spend</button>';
  } else if (pending) {
    note = q.carlos_approved ? 'Carlos’s OK is recorded. You still need to approve this spend separately.' : 'This approval covers only the items and prices shown here.';
    note = `${note} To approve, say yes in VS Code, or run: python agent.py approve ${s.project}`; // status only: no approve button in the office
    actions = '<button type="button" class="small" data-credit-action="decline">No, don’t spend</button>';
  }
  const usd = q.estimated_usd == null ? '' : `<div class="credit-note">Estimated Higgsfield API charge: about $${Number(q.estimated_usd).toFixed(2)} USD.</div>`;
  const staleClass = pending && q.stale ? ' stale' : '';
  const stateClass = declined ? ' declined' : q.carlos_required ? ' needs-carlos' : '';
  const title = declined ? 'Quote declined' : q.scope === 'concept' ? 'Concept spend plan' : 'Credit quote';
  const badge = declined ? 'DECLINED' : pending ? q.stale ? 'QUOTE CHANGED' : q.carlos_required ? 'CARLOS OK NEEDED' : 'YOUR APPROVAL NEEDED' : '';
  setHTML($('creditQuote'), `<section class="credit-quote${stateClass}${staleClass}">
    <div class="credit-head"><div><b>${title}</b><div class="credit-badge">${badge}</div></div><b>${totalText}</b></div>
    <div class="credit-items">${items}</div>
    ${q.scope === 'concept' ? `<div class="credit-total">Planned AI work: <b>${totalText}</b></div>` : `<div class="credit-total">Total for these next steps: <b>${totalText}</b></div>`}
    ${usd}${note ? `<div class="${pending && (q.stale || q.carlos_required) ? 'credit-warning' : 'credit-note'}">${esc(note)}</div>` : ''}
    ${actions ? `<div class="credit-actions">${actions}</div>` : ''}
  </section>`);
}

// finished ads, one tab per hook
let ad = 'A';
function renderResult() {
  const s = status, ads = (s && s.state === 'done' && s.ads) || [], v = ads.find(a => a.id === ad) || ads[0];
  setHTML($('result'), v ? `<div class="tabs">${ads.map(a => `<button class="small ${a === v ? 'on' : ''}" data-ad="${esc(a.id)}">Ad ${esc(a.id)}</button>`).join('')}<span class="sp"></span><button class="small" data-open="${esc(v.id)}">Open folder</button></div>
    <div class="hook">"${esc(v.hook)}" <span>${v.en ? esc(v.en) + ' · ' : ''}${esc(v.hook_type)}, ${Math.round(v.seconds)}s${v.placeholders ? ', placeholders' : ''}</span></div>
    <video controls src="/api/video?project=${encodeURIComponent(s.project)}&file=${encodeURIComponent(`${v.dir}/${v.files['9:16'] || Object.values(v.files)[0]}`)}&t=${s.started}"></video>` : '');
}
$('result').addEventListener('click', e => {
  const d = e.target.dataset;
  if (d.ad) { ad = d.ad; renderResult(); }
  if (d.open) openFolder(status.project, d.open);
});

// talking to the Manager
const talk = [];
function showChat(on) {
  $('chat').classList.toggle('open', on);
  $('callBtn').setAttribute('aria-expanded', on);
}
function renderDecisions() {
  const list = (status && ['waiting', 'done', 'error', 'stopped'].includes(status.state) && status.decisions) || [], wait = status && status.state === 'waiting';
  const callBtn = $('callBtn'), badge = callBtn.querySelector('.call-badge');
  badge.textContent = list.length > 99 ? '99+' : String(list.length);
  badge.hidden = !list.length;
  callBtn.classList.toggle('has-calls', !!list.length);
  $('callBtn').classList.toggle('primary', !!wait);
  callBtn.setAttribute('aria-label', list.length
    ? `Open Your call, ${list.length} pending ${list.length === 1 ? 'item' : 'items'}`
    : 'Open chat with the Manager');
  const actionSpecific = list.some(d => d.kind);
  const legacyApprove = wait && !(status && status.credit_quote) && !actionSpecific ? `<span class="fold-preview">Approve in VS Code: python agent.py approve ${esc(status.project)}</span>` : '';
  setHTML($('decisions'), list.length ? `<h3>Your call<span class="sp"></span>${legacyApprove}</h3>` + list.map(d => {
    const c = byId(d.agent) || manager;
    return `<div class="call"><span class="dot" style="background:${c.look.color}"></span><div><b>${esc(d.what)}</b><br><span>Talk to ${esc(c.name)} (${c.role.title}).${d.how ? ' ' + esc(d.how) : ''}</span></div></div>`;
  }).join('') : '');
}
function renderChat() {
  setHTML($('talk'), talk.map(([me, text]) => `<div class="msg ${me ? 'me' : ''}"><b>${me ? 'You' : 'Office'}</b> ${esc(text)}</div>`).join('') || `<div class="empty">Status only. Type status to see where the active job is. Give instructions in VS Code (Claude Code).</div>`);
  $('chat').scrollTop = 1e6;
}
let sending = false;
// status only (step 8): the server answers, it never runs, starts or approves anything
async function send(text) {
  if (!text.trim() || sending) return false;
  sending = true; talk.push([true, text], [false, '...']); showChat(true); renderChat();
  const r = await post('/api/chat', { text });
  sending = false;
  talk[talk.length - 1] = [false, r ? r.reply : 'The office server is offline.']; renderChat();
  return !!r;
}
async function pickProject(name) {
  await loadProjects();
  const sel = $('project');
  if ([...sel.options].some(o => o.value === name) && sel.value !== name) {
    sel.value = name;
    await poll(true);
  }
}
async function openFolder(project, adId) {
  if (!project) return toast('No ads yet');
  if (await post('/api/open', { project, ad: adId })) toast(adId ? 'Folder opened. In KapeCut, press Open folder and pick this one' : 'Folder opened');
}

// connections + weekly usage notch
const CONNECTION_LOGOS = {
  Claude: '<svg viewBox="0 0 24 24" aria-hidden="true"><path fill="#D97757" d="m4.7144 15.9555 4.7174-2.6471.079-.2307-.079-.1275h-.2307l-.7893-.0486-2.6956-.0729-2.3375-.0971-2.2646-.1214-.5707-.1215-.5343-.7042.0546-.3522.4797-.3218.686.0608 1.5179.1032 2.2767.1578 1.6514.0972 2.4468.255h.3886l.0546-.1579-.1336-.0971-.1032-.0972L6.973 9.8356l-2.55-1.6879-1.3356-.9714-.7225-.4918-.3643-.4614-.1578-1.0078.6557-.7225.8803.0607.2246.0607.8925.686 1.9064 1.4754 2.4893 1.8336.3643.3035.1457-.1032.0182-.0728-.164-.2733-1.3539-2.4467-1.445-2.4893-.6435-1.032-.17-.6194c-.0607-.255-.1032-.4674-.1032-.7285L6.287.1335 6.6997 0l.9957.1336.419.3642.6192 1.4147 1.0018 2.2282 1.5543 3.0296.4553.8985.2429.8318.091.255h.1579v-.1457l.1275-1.706.2368-2.0947.2307-2.6957.0789-.7589.3764-.9107.7468-.4918.5828.2793.4797.686-.0668.4433-.2853 1.8517-.5586 2.9021-.3643 1.9429h.2125l.2429-.2429.9835-1.3053 1.6514-2.0643.7286-.8196.85-.9046.5464-.4311h1.0321l.759 1.1293-.34 1.1657-1.0625 1.3478-.8804 1.1414-1.2628 1.7-.7893 1.36.0729.1093.1882-.0183 2.8535-.607 1.5421-.2794 1.8396-.3157.8318.3886.091.3946-.3278.8075-1.967.4857-2.3072.4614-3.4364.8136-.0425.0304.0486.0607 1.5482.1457.6618.0364h1.621l3.0175.2247.7892.522.4736.6376-.079.4857-1.2142.6193-1.6393-.3886-3.825-.9107-1.3113-.3279h-.1822v.1093l1.0929 1.0686 2.0035 1.8092 2.5075 2.3314.1275.5768-.3218.4554-.34-.0486-2.2039-1.6575-.85-.7468-1.9246-1.621h-.1275v.17l.4432.6496 2.3436 3.5214.1214 1.0807-.17.3521-.6071.2125-.6679-.1214-1.3721-1.9246L14.38 17.959l-1.1414-1.9428-.1397.079-.674 7.2552-.3156.3703-.7286.2793-.6071-.4614-.3218-.7468.3218-1.4753.3886-1.9246.3157-1.53.2853-1.9004.17-.6314-.0121-.0425-.1397.0182-1.4328 1.9672-2.1796 2.9446-1.7243 1.8456-.4128.164-.7164-.3704.0667-.6618.4008-.5889 2.386-3.0357 1.4389-1.882.929-1.0868-.0062-.1579h-.0546l-6.3385 4.1164-1.1293.1457-.4857-.4554.0608-.7467.2307-.2429 1.9064-1.3114Z"/></svg>',
  ElevenLabs: '<svg viewBox="0 0 24 24" aria-hidden="true"><path fill="#F5F7F4" d="M4.6035 0v24h4.9317V0zm9.8613 0v24h4.9317V0z"/></svg>',
  Higgsfield: '<img src="./higgsfield-icon.png" alt="">',
  'Free AI voice': '<svg viewBox="0 0 24 24" aria-hidden="true"><path fill="currentColor" d="M3 9h2v6H3zm4-3h2v12H7zm4-3h2v18h-2zm4 5h2v8h-2zm4-4h2v16h-2z"/></svg>',
  ffmpeg: '<svg viewBox="0 0 24 24" aria-hidden="true"><path fill="#007808" d="M21.72 17.91V6.5l-.53-.49L9.05 18.52l-1.29-.06L24 1.53l-.33-.95-11.93 1-5.75 6.6v-.23l4.7-5.39-1.38-.77-9.11.77v2.85l1.91.46v.01l.19-.01-.56.66v10.6c.609-.126 1.22-.241 1.83-.36L14.12 5.22l.83-.04L0 21.44l9.67.82 1.35-.77 6.82-6.74v2.15l-5.72 5.57 11.26.95.35-.94v-3.16l-3.29-.18c.434-.403.858-.816 1.28-1.23z"/></svg>',
  KapeCut: '<img src="./kapecut-icon.png" alt="">',
  default: '<svg viewBox="0 0 24 24" aria-hidden="true"><path fill="currentColor" d="M4 4h16v16H4zm2 3v10h12V7zm2 2h2v2H8zm4 0h4v2h-4zm-4 4h8v2H8z"/></svg>',
};

async function loadNotch() {
  try {
    const [conn, use] = await Promise.all([fetch('/api/connections').then(r => r.json()), fetch('/api/usage').then(r => r.json())]);
    $('conns').innerHTML = conn.map(c => `<span class="conn ${c.state.replace(' ', '-')}" title="${esc(c.name)}: ${esc(c.detail)}">
      <span class="conn-logo" aria-hidden="true">${CONNECTION_LOGOS[c.name] || CONNECTION_LOGOS.default}</span>
      <span>${esc(c.name)}</span>${c.limit ? ` <small>${Math.round(100 * c.used / c.limit)}%</small>` : ''}${c.link ? ` <a href="${c.link}" target="_blank" rel="noopener noreferrer" title="Claude usage">↗</a>` : ''}</span>`).join('');
    const w = use.week, max = Math.max(1, ...use.per_day);
    const el = conn.find(c => c.name === 'ElevenLabs');
    $('weekly').innerHTML = `<b>This week</b> ${w.renders} runs · ${w.video_minutes} min of ads · ${w.clips} Higgsfield clips · ${w.claude_calls} Claude calls
      ${el && el.limit ? ` · ElevenLabs ${el.used.toLocaleString()}/${el.limit.toLocaleString()} chars` : w.tts_chars ? ` · ${w.tts_chars.toLocaleString()} ElevenLabs chars` : ''}
      <span class="spark">${use.per_day.map(n => `<i style="height:${4 + 18 * n / max}px" title="${n} runs"></i>`).join('')}</span>`;
  } catch (e) {
    $('conns').innerHTML = `<span class="conn not-found" title="Agent server offline">
      <span class="conn-logo" aria-hidden="true">${CONNECTION_LOGOS.default}</span><span>Agent server offline</span></span>`;
    $('weekly').innerHTML = 'Start it with <code>python agent.py office</code>';
  }
}

async function loadProjects() {
  try {
    const ps = await (await fetch('/api/projects')).json();
    const sel = $('project'), keep = sel.value;
    let selected = ps.some(p => p.name === keep) ? keep : '';
    if (!selected && ps.length) {
      try {
        const r = await fetch('/api/status', { cache: 'no-store' });
        const current = r.ok ? await r.json() : null;
        selected = current && ps.some(p => p.name === current.project) ? current.project : ps[0].name;
      } catch (e) { console.warn('Could not read the active project; selecting the newest project.', e); selected = ps[0].name; }
    }
    sel.innerHTML = ps.length ? ps.map(p => `<option value="${esc(p.name)}">${esc(p.name)}</option>`).join('') : '<option value="">No ads yet</option>';
    sel.value = selected;
    return sel.value !== keep;
  } catch (e) { console.warn('Failed to load projects.', e); return false; }
}
async function refreshProjects() { if (await loadProjects()) await poll(true); }
function toast(t) { const el = $('toast'); el.textContent = t; el.classList.add('show'); clearTimeout(toast.t); toast.t = setTimeout(() => el.classList.remove('show'), 3500); }
async function post(url, body) {
  try {
    const r = await fetch(url, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) });
    const j = await r.json(); if (!r.ok) toast(j.error || 'Something went wrong'); return r.ok ? j : null;
  } catch (e) { toast('The agent server is offline. Run: python agent.py office'); return null; }
}
$('bar').onsubmit = async e => {
  e.preventDefault();
  const text = $('prompt').value; if (sending || !text.trim()) return;
  $('prompt').value = '';
  if (!await send(text)) $('prompt').value = text;
};
$('callBtn').onclick = () => { showChat(!$('chat').classList.contains('open')); renderChat(); };
$('freeBtn').onclick = toggleFreeTime; showFreeTime();
$('meetingBtn').onclick = () => setMeeting(!meetingActive);
$('project').addEventListener('change', () => poll(true));
$('creditQuote').addEventListener('click', async e => {
  const button = e.target.closest('[data-credit-action]');
  if (!button || button.disabled || !status || !status.project) return;
  button.disabled = true;
  const r = await post('/api/spend/decline', { project: status.project });
  if (!r) { button.disabled = false; return; }
  talk.push([true, 'Don’t proceed with this quote.'], [false, r.reply]);
  showChat(true); renderChat(); manager.say(shorten(r.reply, 46), 4);
  await poll(true);
});
$('stopBtn').onclick = async () => { const r = await post('/api/stop', {}); if (r) toast(r.stopped ? 'Stopped. Say continue to pick it up again' : 'Nothing was running'); };
$('openBtn').onclick = () => openFolder($('project').value);
$('demoBtn').onclick = async () => { const r = await post('/api/demo', {}); if (r) { if (r.project) pickProject(r.project); toast('Demo run: a real ad with stand-in voice and clips. Takes 2 to 3 minutes'); } };
$('resetBtn').onclick = resetView;
['waitingSection', 'conceptSection', 'usageSection'].forEach(id => {
  const section = $(id), key = `office.${id}`, savedOpen = localStorage.getItem(key);
  if (savedOpen !== null) section.open = savedOpen === '1';
  section.addEventListener('toggle', () => localStorage.setItem(key, section.open ? '1' : '0'));
});
$('nightBtn').onclick = () => { const n = !world.night; world.setNight(n); document.body.classList.toggle('night', n); $('nightBtn').textContent = n ? 'House lights' : 'Shoot mode'; localStorage.setItem('office.night', n ? '1' : ''); };
$('panelsBtn').onclick = () => { $('panelsBtn').textContent = document.body.classList.toggle('hide-panels') ? 'Show panels' : 'Hide panels'; resetView(); };
if (localStorage.getItem('office.night')) $('nightBtn').onclick();

// ---------------------------------------------------------------- loop
addEventListener('resize', () => {
  camera.aspect = innerWidth / innerHeight; camera.updateProjectionMatrix();
  renderer.setSize(innerWidth, innerHeight); labels.setSize(innerWidth, innerHeight);
});
const timer = new THREE.Timer(); timer.connect(document);
let screenT = 0, panelT = 0;
const SPEED = Math.min(8, +new URLSearchParams(location.search).get('speed') || 1); // ?speed=4 fast-forwards the crew (for testing)
const perf = { n: 0, t: 0 };
function frame() {
  timer.update(); const dt = Math.min(timer.getDelta(), 0.05) * SPEED, t = timer.getElapsed();
  followCamera(dt);
  if (camAnim) {
    camAnim.t = Math.min(1, camAnim.t + dt / 0.8); const k = 1 - Math.pow(1 - camAnim.t, 3);
    controls.target.lerpVectors(camAnim.fromT, camAnim.toT, k); camera.position.lerpVectors(camAnim.fromP, camAnim.toP, k);
    if (camAnim.t >= 1) camAnim = null;
  }
  controls.target.x = THREE.MathUtils.clamp(controls.target.x, ROOM.x0 - 2, ROOM.x1 + 2);
  controls.target.z = THREE.MathUtils.clamp(controls.target.z, ROOM.z0 - 2, ROOM.z1 + 2);
  controls.target.y = THREE.MathUtils.clamp(controls.target.y, 0, 3);
  controls.update();
  // cutaway: hide a wall when the camera is behind it
  world.cutaway(camera);
  document.body.classList.toggle('far', camera.position.distanceTo(controls.target) > 17);

  updateBehaviour(dt);
  team.forEach(c => {
    c.update(dt, t, camera);
    if (c.claudeWork && performance.now() > claudeBusyUntil) { c.claudeWork = false; if (c.mode === 'free') c.nextDecision = 2; }
  });
  world.update(dt, t);
  updateEffects(dt);
  screenT -= dt; if (screenT <= 0) { screenT = 0.25; team.forEach(c => { if (c.station && (myStages(c).some(s => s.state === 'working') || c.mode === 'free')) drawScreen(c); }); }
  panelT -= dt; if (panelT <= 0) { panelT = 0.5; renderTeamPanel(); }
  renderer.render(scene, camera);
  labels.render(scene, camera);
  // adaptive quality: drop resolution on slow laptops
  perf.n++; perf.t += dt;
  if (perf.t > 3) { const fps = perf.n / perf.t; perf.n = 0; perf.t = 0;
    if (fps < 28 && renderer.getPixelRatio() > 1) { renderer.setPixelRatio(1); labels.setSize(innerWidth, innerHeight); } }
  requestAnimationFrame(frame);
}

applyNames({});
renderTeamPanel();
loadNotch(); setInterval(loadNotch, 30000);
async function bootOffice() {
  await loadProjects();
  await poll(true);
  pollOffice();
  setInterval(refreshProjects, 30000);
}
bootOffice();
frame();
$('agentCard').addEventListener('click', e => {
  const id = e.target.dataset && e.target.dataset.room; if (!id) return;
  const r = world.rooms[id]; focusOn(r ? { x: r.cx, z: r.cz } : { x: 7.3, z: 2.9 }, 6.5);
});
window.office = { team, world, nav, scene, camera, controls, applyStatus, focusOn }; // handy for debugging in the console
