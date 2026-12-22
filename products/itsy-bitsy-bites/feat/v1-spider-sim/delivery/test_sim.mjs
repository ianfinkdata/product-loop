// Automated headless simulation test suite for Spider Simulator MVP
// Compatible with both GJS (`gjs -m products/itsy-bitsy-bites/feat/v1-spider-sim/delivery/test_sim.mjs`)
// and Node (`node products/itsy-bitsy-bites/feat/v1-spider-sim/delivery/test_sim.mjs`).

const isGjs = typeof imports !== 'undefined' ||
  (typeof globalThis.print === 'function' && typeof process === 'undefined');

function log(msg) {
  if (isGjs) {
    globalThis.print(msg);
  } else {
    console.log(msg);
  }
}

function exitProcess(code) {
  if (isGjs) {
    // Wait: imports.system.exit works in GJS ESM via `import System from 'system'`
    return code;
  } else {
    process.exit(code);
  }
}

async function readIndexHtml() {
  const relPath = 'products/itsy-bitsy-bites/feat/v1-spider-sim/delivery/index.html';
  if (isGjs) {
    const { default: GLib } = await import('gi://GLib');
    const { default: Gio } = await import('gi://Gio');
    const scriptDir = Gio.File.new_for_uri(import.meta.url).get_parent().get_path();
    const localPath = GLib.build_filenamev([scriptDir, 'index.html']);
    const pathToRead = GLib.file_test(localPath, GLib.FileTest.EXISTS) ? localPath : relPath;
    const [ok, bytes] = GLib.file_get_contents(pathToRead);
    if (!ok) throw new Error(`Failed to read ${pathToRead}`);
    return new TextDecoder('utf-8').decode(bytes);
  } else {
    const fs = await import('node:fs');
    const path = await import('node:path');
    const url = await import('node:url');
    const dir = path.dirname(url.fileURLToPath(import.meta.url));
    const localPath = path.join(dir, 'index.html');
    const target = fs.existsSync(localPath) ? localPath : relPath;
    return fs.readFileSync(target, 'utf8');
  }
}

function extractSimEngine(html) {
  const startMarker = '// === SIM_ENGINE_START ===';
  const endMarker = '// === SIM_ENGINE_END ===';
  const startIdx = html.indexOf(startMarker);
  const endIdx = html.indexOf(endMarker);
  if (startIdx === -1 || endIdx === -1 || endIdx <= startIdx) {
    throw new Error('Could not locate SIM_ENGINE_START / SIM_ENGINE_END markers in index.html');
  }
  const source = html.slice(startIdx + startMarker.length, endIdx);
  return new Function(source)();
}

let passed = 0;
let failed = 0;

function assert(cond, msg) {
  if (cond) {
    passed++;
  } else {
    failed++;
    log(`  [FAIL] ${msg}`);
  }
}

function assertApprox(actual, expected, tol, msg) {
  assert(Math.abs(actual - expected) <= tol, `${msg} (expected ${expected} ± ${tol}, got ${actual})`);
}

function runSteps(Sim, state, input, count, dt = 1 / 60) {
  for (let i = 0; i < count; i++) {
    Sim.stepGame(state, input, dt);
  }
}

function makeInput(Sim, overrides = {}) {
  return Object.assign(Sim.createEmptyInput(), overrides);
}

async function main() {
  const html = await readIndexHtml();
  const Sim = extractSimEngine(html);
  const { SurfaceType, Instinct, GameState, CONFIG, LEVELS } = Sim;

  log('=== Itsy-Bitsy Bites Automated Test Suite ===');

  // -------------------------------------------------------------------------
  // GROUP 0: Level Maps & Surface Architecture Integrity
  // -------------------------------------------------------------------------
  log('Group 0: Level Maps & Surface Architecture');
  assert(SurfaceType.EMPTY === 0, 'SurfaceType.EMPTY === 0');
  assert(SurfaceType.GREEN_STICKY === 1, 'SurfaceType.GREEN_STICKY === 1');
  assert(LEVELS.length === 3, 'Exactly 3 handcrafted levels');

  const expectedSpawns = [
    { col: 8, row: 26, quota: 3, bugs: 3, drain: 1.5 },
    { col: 31, row: 26, quota: 5, bugs: 4, drain: 1.8 },
    { col: 11, row: 14, quota: 7, bugs: 5, drain: 2.0 },
  ];

  LEVELS.forEach((lvl, idx) => {
    assert(lvl.ascii.length === 28, `Level ${lvl.id} has 28 rows`);
    let spawnCount = 0;
    let spawnC = -1, spawnR = -1;
    let allWidth64 = true;
    let outerFrameSolid = true;

    for (let r = 0; r < lvl.ascii.length; r++) {
      if (lvl.ascii[r].length !== 64) allWidth64 = false;
      for (let c = 0; c < lvl.ascii[r].length; c++) {
        const ch = lvl.ascii[r][c];
        if ((r === 0 || r === 27 || c === 0 || c === 63) && ch !== '#') {
          outerFrameSolid = false;
        }
        if (ch === 'S') {
          spawnCount++;
          spawnC = c;
          spawnR = r;
        }
      }
    }
    assert(allWidth64, `Level ${lvl.id} every row is 64 cols`);
    assert(outerFrameSolid, `Level ${lvl.id} outer frame is 100% solid GREEN_STICKY`);
    assert(spawnCount === 1, `Level ${lvl.id} has exactly 1 spawn S`);
    assert(
      spawnC === expectedSpawns[idx].col && spawnR === expectedSpawns[idx].row,
      `Level ${lvl.id} spawn at (${expectedSpawns[idx].col},${expectedSpawns[idx].row})`
    );
    assert(lvl.quota === expectedSpawns[idx].quota, `Level ${lvl.id} quota === ${expectedSpawns[idx].quota}`);
    assert(lvl.bugCount === expectedSpawns[idx].bugs, `Level ${lvl.id} bugCount === ${expectedSpawns[idx].bugs}`);
    assert(lvl.hungerDrain === expectedSpawns[idx].drain, `Level ${lvl.id} hungerDrain === ${expectedSpawns[idx].drain}`);
  });

  // -------------------------------------------------------------------------
  // GROUP 1: Spider Movement, Gravity, Jump, Wall-Climb & Sticky Collision
  // -------------------------------------------------------------------------
  log('Group 1: Spider Movement, Gravity, Jump & Sticky Collision');
  {
    const st = Sim.createGame({ seed: 42, startState: GameState.PLAYING, levelIndex: 0 });
    const startX = st.spider.x;

    // Move right
    runSteps(Sim, st, makeInput(Sim, { right: true }), 20);
    assert(st.spider.x > startX + 2.0, 'Spider moves right when holding Right');
    assert(st.spider.onSolidGround, 'Spider remains on solid ground while walking');

    // Jump + short-hop cut
    const groundY = st.spider.y;
    Sim.stepGame(st, makeInput(Sim, { a: true }), 1 / 60);
    assert(st.spider.vy < -15, 'Pressing A launches spider upward');
    const vyBeforeCut = st.spider.vy;
    Sim.stepGame(st, makeInput(Sim, { a: false }), 1 / 60);
    assert(st.spider.vy > vyBeforeCut * 0.65, 'Releasing A early applies short-hop jump cut');

    // Gravity brings spider back down to floor
    runSteps(Sim, st, makeInput(Sim), 90);
    assert(st.spider.onSolidGround, 'Gravity pulls spider back onto solid floor');
    assertApprox(st.spider.y, groundY, 0.15, 'Spider returns to floor height');

    // Wall collision & vertical wall climbing on left outer GREEN_STICKY wall (col 0)
    runSteps(Sim, st, makeInput(Sim, { left: true }), 80);
    assert(st.spider.x >= 1.0 + CONFIG.SPIDER_RADIUS - 0.05, 'Spider cannot tunnel through left GREEN_STICKY wall');
    assert(st.spider.touchingWallLeft, 'Spider detects left GREEN_STICKY wall contact');

    const yBeforeClimb = st.spider.y;
    runSteps(Sim, st, makeInput(Sim, { up: true }), 40);
    assert(st.spider.y < yBeforeClimb - 3.0, 'Spider climbs upward along vertical GREEN_STICKY wall');
    assert(st.spider.clinging, 'Spider is clinging to vertical wall');

    // Wall jump pushes spider right and up
    Sim.stepGame(st, makeInput(Sim, { a: true }), 1 / 60);
    assert(st.spider.vx > 8 && st.spider.vy < -15, 'Wall-jump launches spider away from wall and upward');
  }

  // -------------------------------------------------------------------------
  // GROUP 2: One-Way Web Platform (Pass-Through, Landing, Drop-Through)
  // -------------------------------------------------------------------------
  log('Group 2: One-Way Web Platform (Upward Pass, Landing, Drop-Through)');
  {
    const st = Sim.createGame({ seed: 99, startState: GameState.PLAYING, levelIndex: 0 });
    // Place a horizontal web at y = 24.0 spanning x = 4..16
    const web = Sim.addWebStrand(st, 4, 24.0, 16, 24.0);
    assert(web !== null, 'Horizontal test web added');

    // Spider starts at (8.5, 26.5) below the web; jump upward through it
    st.spider.x = 8.5;
    st.spider.y = 26.58;
    st.spider.onGround = true;
    st.spider.onSolidGround = true;
    st.spider.coyoteTimer = CONFIG.COYOTE_TIME;

    // Hold A to jump high above y = 24.0
    runSteps(Sim, st, makeInput(Sim, { a: true }), 20);
    assert(st.spider.y < 23.0, 'Spider passes freely upward through web platform from underneath');

    // Release A and let spider fall onto web
    runSteps(Sim, st, makeInput(Sim), 45);
    assert(st.spider.onWeb, 'Spider lands on top of web when falling downward');
    assertApprox(st.spider.y + CONFIG.SPIDER_RADIUS, 24.0, 0.12, 'Spider feet rest on web surface');

    // Press Down while on web -> drop-through (EC-1)
    runSteps(Sim, st, makeInput(Sim, { down: true }), 20);
    assert(st.spider.y > 24.8, 'Pressing Down drops spider cleanly below web platform');

    // Continue holding Down on solid floor -> must NEVER tunnel through GREEN_STICKY floor
    runSteps(Sim, st, makeInput(Sim, { down: true }), 60);
    assert(st.spider.y + CONFIG.SPIDER_RADIUS <= 27.05, 'Holding Down never tunnels through GREEN_STICKY floor');
    assert(st.spider.onSolidGround, 'Spider lands solidly on floor after dropping through web');

    // Vertical web strand: climbable up/down AND jumpable/perchable on top!
    const stVert = Sim.createGame({ seed: 99, startState: GameState.PLAYING, levelIndex: 0 });
    Sim.addWebStrand(stVert, 30, 18, 30, 27); // pure vertical strand from y=18 to floor y=27
    stVert.spider.x = 30.0;
    stVert.spider.y = 26.58;
    runSteps(Sim, stVert, makeInput(Sim, { up: true }), 30); // climb up ~4.7 cells
    assert(stVert.spider.y < 23.0 && stVert.spider.clinging, 'Spider climbs pure vertical web strand upward');
    const yMidClimb = stVert.spider.y;
    runSteps(Sim, stVert, makeInput(Sim), 15); // release Up -> holds steady on vertical web
    assertApprox(stVert.spider.y, yMidClimb, 0.05, 'Spider clings steadily on vertical web when neutral');
    runSteps(Sim, stVert, makeInput(Sim, { down: true }), 15); // climb downward
    assert(stVert.spider.y > yMidClimb + 1.0, 'Spider climbs downward along vertical web strand');

    // Jump/fall onto top of vertical strand (top at x=30, y=18) -> perches on top
    stVert.spider.climbingWebId = null;
    stVert.spider.clinging = false;
    stVert.spider.x = 30.0;
    stVert.spider.y = 16.5;
    stVert.spider.vy = 0;
    runSteps(Sim, stVert, makeInput(Sim), 30);
    assert(stVert.spider.onWeb, 'Spider lands and perches on top of a vertical web strand');
    assertApprox(stVert.spider.y + CONFIG.SPIDER_RADIUS, 18.0, 0.15, 'Spider feet rest cleanly on top endpoint of vertical strand');
  }

  // -------------------------------------------------------------------------
  // GROUP 3: Freeze & Aim Web Shot, Charge Scaling, Diagonal Grace & Web-to-Web
  // -------------------------------------------------------------------------
  log('Group 3: Freeze & Aim Web Shot, Charge Scaling, Diagonal Grace & Web-to-Web');
  {
    // Linear charge length scaling
    assertApprox(Sim.chargeDurationToLength(0.0), 3.0, 0.01, 'Charge 0.0s -> 3.0 cells');
    assertApprox(Sim.chargeDurationToLength(0.6), 12.5, 0.01, 'Charge 0.6s -> 12.5 cells');
    assertApprox(Sim.chargeDurationToLength(1.2), 22.0, 0.01, 'Charge 1.2s -> 22.0 cells');
    assertApprox(Sim.chargeDurationToLength(2.0), 22.0, 0.01, 'Charge >1.2s clamps to 22.0 cells');

    const st = Sim.createGame({ seed: 7, startState: GameState.PLAYING, levelIndex: 0 });
    assert(Sim.getActiveInstinct(st) === Instinct.SHOT, 'Active web mechanic is Freeze & Aim SHOT');
    assert(Sim.INSTINCT_ORDER.length === 1, 'Streamlined to single SHOT web mechanic');

    // SHOT: Short hold aiming left from x=8.5 toward wall at x=1.0 (dist 7.5) -> misses wall & launches traveling silk bolt
    st.spider.x = 8.5;
    st.spider.y = 26.58;
    Sim.stepGame(st, makeInput(Sim, { b: true, left: true }), 1 / 60);
    Sim.stepGame(st, makeInput(Sim, { b: false, left: true }), 1 / 60);
    assert(st.webs.length === 0, 'Short SHOT charge (<7.5 cells) does not reach distant wall');
    assert(st.silkBolts.length > 0, 'Unanchored SHOT launches traveling silk bolt projectile');

    // Reweb cooldown prevents spam-shooting immediately after firing
    assert(st.spider.rewebCooldown > 0.3, 'Firing sets rewebCooldown to prevent spam');
    Sim.stepGame(st, makeInput(Sim, { b: true, left: true }), 1 / 60);
    assert(st.webAction.charging === false, 'Pressing B during rewebCooldown does not start a new charge');
    runSteps(Sim, st, makeInput(Sim), 30); // let 0.45s rewebCooldown expire
    assertApprox(st.spider.rewebCooldown, 0, 0.01, 'rewebCooldown clears cleanly after 0.45s');

    // SHOT: Hold B for ~0.6s (~12.5 cells) aiming left -> movement pauses while aiming, hits left wall
    st.spider.x = 12.0;
    st.spider.y = 26.58;
    runSteps(Sim, st, makeInput(Sim, { b: true, left: true }), 36);
    assertApprox(st.spider.x, 12.0, 0.01, 'SHOT pauses spider horizontal movement while holding B');
    assertApprox(st.spider.y, 26.58, 0.01, 'SHOT pauses spider vertical movement while holding B');
    Sim.stepGame(st, makeInput(Sim, { b: false, left: true }), 1 / 60);
    assert(st.webs.length === 1, 'Charged SHOT hits GREEN_STICKY wall and locks persistent web');

    // Almost-Analog Smooth Sweep Aiming: tapping Up while facing Right holds intermediate angle (~20-35 deg)
    const stAim = Sim.createGame({ seed: 102, startState: GameState.PLAYING, levelIndex: 0 });
    stAim.spider.x = 20.0;
    stAim.spider.y = 26.58;
    stAim.spider.facing = 1;
    Sim.stepGame(stAim, makeInput(Sim, { b: true }), 1 / 60); // start aiming right (0 rad)
    runSteps(Sim, stAim, makeInput(Sim, { b: true, up: true }), 8); // sweep up ~0.133s (~29 deg)
    const sweptAngle = stAim.spider.aimAngle;
    assert(sweptAngle < -0.2 && sweptAngle > -0.7, 'Smooth sweep aiming reaches non-45/90 intermediate angles');
    runSteps(Sim, stAim, makeInput(Sim, { b: true }), 10); // neutral D-Pad holds exact swept angle
    assertApprox(stAim.spider.aimAngle, sweptAngle, 0.01, 'Releasing D-Pad while holding B locks exact intermediate angle');
    Sim.stepGame(stAim, makeInput(Sim, { b: false }), 1 / 60);

    // Web Time 0.5s expiration: midair aim breaks after 0.5s and spider drops under gravity
    const stWT = Sim.createGame({ seed: 101, startState: GameState.PLAYING, levelIndex: 0 });
    stWT.spider.x = 30.0;
    stWT.spider.y = 12.0;
    stWT.spider.onGround = false;
    stWT.spider.onSolidGround = false;
    stWT.spider.onWeb = false;
    stWT.spider.clinging = false;
    stWT.spider.touchingWallLeft = false;
    stWT.spider.touchingWallRight = false;
    stWT.spider.touchingCeiling = false;
    stWT.spider.webTimeRemaining = CONFIG.WEB_TIME_MAX;
    // Hold B for 0.3s (18 ticks < 0.5s) -> still frozen in Web Time
    runSteps(Sim, stWT, makeInput(Sim, { b: true, right: true }), 18);
    assertApprox(stWT.spider.y, 12.0, 0.01, 'Spider stays suspended in Web Time before 0.5s expires');
    assert(stWT.webAction.charging === true && stWT.spider.webTimeActive, 'Aim remains active during 0.5s Web Time');
    // Hold B for another 0.4s (24 ticks, total 0.7s > 0.5s) -> aim breaks and spider falls!
    runSteps(Sim, stWT, makeInput(Sim, { b: true, right: true }), 24);
    assert(stWT.webAction.charging === false, 'Midair Web Time breaks aim cleanly at 0.5s');
    assert(stWT.spider.y > 12.3, 'Spider drops under gravity after 0.5s Web Time expires');

    // Anchored on green floor: unlimited aim (does NOT break after 1.0s)
    stWT.spider.x = 10.0;
    stWT.spider.y = 26.58;
    stWT.spider.onGround = true;
    stWT.spider.onSolidGround = true;
    Sim.stepGame(stWT, makeInput(Sim, { b: false }), 1 / 60);
    runSteps(Sim, stWT, makeInput(Sim, { b: true, right: true }), 60); // 1.0s while grounded
    assert(stWT.webAction.charging === true, 'Anchored spider on green surface has unlimited aim time');
    assertApprox(stWT.spider.webTimeRemaining, CONFIG.WEB_TIME_MAX, 0.01, 'Web Time stays full while anchored');

    // Unanchored Silk Bolt Projectile travels mid-flight, stuns bug & drops it to the ground for eating
    const stStun = Sim.createGame({ seed: 103, startState: GameState.PLAYING, levelIndex: 0 });
    stStun.spider.x = 20.0;
    stStun.spider.y = 26.58;
    stStun.spider.onGround = true;
    stStun.spider.onSolidGround = true;
    stStun.spider.facing = 1;
    runSteps(Sim, stStun, makeInput(Sim, { b: true, up: true }), 35); // ~12 cells straight up
    stStun.bugs[0].trapped = false;
    stStun.bugs[0].stunned = false;
    stStun.bugs[0].x = 20.0;
    stStun.bugs[0].y = 19.0; // 7 cells straight above spider in open air
    Sim.stepGame(stStun, makeInput(Sim, { b: false, up: true }), 1 / 60);
    assert(stStun.webs.length === 0, 'Unanchored shot does not attach a persistent web to open air');
    assert(stStun.silkBolts.length === 1, 'Unanchored shot launches a traveling silk bolt projectile');
    // Step ~12 ticks (~0.20s @ 42 cells/s = ~8.4 cells) so projectile travels up and hits bug at y=19
    stStun.bugs[0].x = 20.0;
    stStun.bugs[0].y = 19.0;
    stStun.spider.x = 10.0; // step aside so spider doesn't immediately eat the falling bug
    for (let t = 0; t < 15 && !stStun.bugs[0].stunned; t++) {
      stStun.bugs[0].x = 20.0;
      stStun.bugs[0].y = 19.0;
      Sim.stepGame(stStun, makeInput(Sim), 1 / 60);
    }
    assert(stStun.bugs[0].trapped && stStun.bugs[0].stunned, 'Traveling silk bolt stuns bug mid-flight');
    const yAtStun = stStun.bugs[0].y;
    runSteps(Sim, stStun, makeInput(Sim), 45); // let webbed bug drop under gravity
    assert(stStun.bugs[0].y > yAtStun + 3.0, 'Stunned/webbed bug drops toward the ground under gravity');

    st.spider.y = 26.58;

    // Web-to-web attachment via SHOT
    const stW2W = Sim.createGame({ seed: 88, startState: GameState.PLAYING, levelIndex: 0 });
    Sim.addWebStrand(stW2W, 25, 18, 25, 27); // vertical web at x=25 in open air
    stW2W.spider.x = 18.0;
    stW2W.spider.y = 26.58;
    runSteps(Sim, stW2W, makeInput(Sim, { b: true, right: true }), 25); // charge ~10 cells right toward web at x=25
    Sim.stepGame(stW2W, makeInput(Sim, { b: false, right: true }), 1 / 60);
    assert(stW2W.webs.length === 2, 'SHOT attaches persistently onto an existing web strand (web-to-web)');

    // Degenerate strand (<1.5 cells) rejected & MAX_WEBS_PER_LEVEL=40 FIFO cap
    const deg = Sim.addWebStrand(st, 10, 10, 10.5, 10.5);
    assert(deg === null, 'Degenerate web strand (< 1.5 cells) is rejected');
    for (let i = 0; i < 45; i++) {
      Sim.addWebStrand(st, 5, 5 + (i % 10) * 0.5, 15, 5 + (i % 10) * 0.5);
    }
    assert(st.webs.length === CONFIG.MAX_WEBS_PER_LEVEL, 'Web count enforces FIFO cap of 40');
  }

  // -------------------------------------------------------------------------
  // GROUP 4: Bugs, Trapping, Escape Grace & Meal Collection
  // -------------------------------------------------------------------------
  log('Group 4: Bugs, Trapping, Escape & Meal Collection');
  {
    const st = Sim.createGame({ seed: 123, startState: GameState.PLAYING, levelIndex: 0 });
    assert(st.bugs.length === LEVELS[0].bugCount, 'Level 1 spawns exact bug count (3)');

    // Place a free bug directly on spider -> must NOT be eaten until trapped!
    st.bugs[0].trapped = false;
    st.bugs[0].x = st.spider.x;
    st.bugs[0].y = st.spider.y;
    const mealsBefore = st.meals;
    Sim.stepGame(st, makeInput(Sim), 1 / 60);
    assert(st.meals === mealsBefore, 'Free (untrapped) bug overlapping spider is NOT eaten');

    // Place a web right through bug[0] -> transitions to TRAPPED
    Sim.addWebStrand(st, 20, 15, 35, 15);
    st.bugs[0].x = 27.5;
    st.bugs[0].y = 15.2;
    st.bugs[0].escapeGraceTimer = 0;
    st.bugs[0].trapped = false;
    Sim.stepGame(st, makeInput(Sim), 1 / 60);
    assert(st.bugs[0].trapped === true, 'Bug touching persistent web transitions to TRAPPED');
    assertApprox(st.bugs[0].trapTimer, CONFIG.BUG_TRAP_DURATION, 0.1, 'Trapped bug starts with 12.0s timer');

    // Simulate >12s without spider eating it -> bug escapes with 1.0s grace timer
    st.hunger = 100;
    st.bugs[0].trapTimer = 0.05;
    runSteps(Sim, st, makeInput(Sim), 5);
    assert(st.bugs[0].trapped === false, 'Trapped bug escapes when trapTimer expires');
    assert(st.bugs[0].escapeGraceTimer > 0.5, 'Escaped bug receives 1.0s escapeGraceTimer');

    // Re-trap bug[0], drain hunger to 60%, move spider onto trapped bug -> eats it
    st.bugs[0].trapped = true;
    st.bugs[0].trapTimer = 10;
    st.bugs[0].trappedWebId = st.webs[0].id;
    st.bugs[0].x = st.spider.x + 0.3;
    st.bugs[0].y = st.spider.y;
    st.hunger = 60;
    Sim.stepGame(st, makeInput(Sim), 1 / 60);
    assert(st.meals === 1, 'Touching TRAPPED bug increments meals');
    assertApprox(st.hunger, 80, 0.2, 'Eating trapped bug restores +20% hunger');
    assert(st.hitStopTimer > 0, 'Eating trapped bug triggers brief hit-stop');
    assert(st.popups.some((p) => p.text === '+1 MEAL'), 'Eating trapped bug spawns +1 MEAL popup');
  }

  // -------------------------------------------------------------------------
  // GROUP 5: State Machine, Hunger Game Over & 3-Level Victory Progression
  // -------------------------------------------------------------------------
  log('Group 5: Hunger Game Over, Pause & 3-Level Victory Progression');
  {
    const st = Sim.createGame({ seed: 555, startState: GameState.TITLE });
    assert(st.mode === GameState.TITLE, 'Game starts in TITLE mode');

    // Start -> PLAYING
    Sim.stepGame(st, makeInput(Sim, { start: true }), 1 / 60);
    Sim.stepGame(st, makeInput(Sim, { start: false }), 1 / 60);
    assert(st.mode === GameState.PLAYING, 'Pressing Start on TITLE enters PLAYING');

    // Pause & Resume
    Sim.stepGame(st, makeInput(Sim, { start: true }), 1 / 60);
    Sim.stepGame(st, makeInput(Sim, { start: false }), 1 / 60);
    assert(st.mode === GameState.PAUSED, 'Pressing Start during PLAYING enters PAUSED');
    Sim.stepGame(st, makeInput(Sim, { start: true }), 1 / 60);
    Sim.stepGame(st, makeInput(Sim, { start: false }), 1 / 60);
    assert(st.mode === GameState.PLAYING, 'Pressing Start during PAUSED resumes PLAYING');

    // Hunger reaching 0 -> GAME_OVER -> Start retries current level
    st.hunger = 0.01;
    runSteps(Sim, st, makeInput(Sim), 2);
    assert(st.mode === GameState.GAME_OVER, 'Hunger <= 0 transitions to GAME_OVER');
    Sim.stepGame(st, makeInput(Sim, { start: true }), 1 / 60);
    assert(st.mode === GameState.PLAYING && st.levelIndex === 0 && st.hunger === 100, 'Start on GAME_OVER retries current level');
    Sim.stepGame(st, makeInput(Sim, { start: false }), 1 / 60);

    // Helper to eat 1 trapped bug right at spider
    function eatOneBug(state) {
      const w = Sim.addWebStrand(state, 5, 5, 15, 5);
      state.bugs[0].trapped = true;
      state.bugs[0].trapTimer = 10;
      state.bugs[0].trappedWebId = w.id;
      state.bugs[0].x = state.spider.x;
      state.bugs[0].y = state.spider.y;
      state.hitStopTimer = 0;
      Sim.stepGame(state, makeInput(Sim), 1 / 60);
    }

    // Complete Level 1 (quota 3) -> LEVEL_CLEAR -> Level 2
    // P2 (EC-8): Verify same-tick final meal beats hunger=0 starvation (player-favorable tick order)
    st.meals = 2;
    st.hunger = 0.001;
    eatOneBug(st);
    assert(st.mode === GameState.LEVEL_CLEAR, 'Same-tick final meal vs hunger=0 resolves player-favorably to LEVEL_CLEAR');
    Sim.stepGame(st, makeInput(Sim, { start: true }), 1 / 60);
    Sim.stepGame(st, makeInput(Sim, { start: false }), 1 / 60);
    assert(st.mode === GameState.PLAYING && st.levelIndex === 1, 'Advancing from Level 1 loads Level 2');

    // Complete Level 2 (quota 5) -> LEVEL_CLEAR -> Level 3
    st.meals = 4;
    eatOneBug(st);
    assert(st.mode === GameState.LEVEL_CLEAR, 'Meeting Level 2 quota transitions to LEVEL_CLEAR');
    Sim.stepGame(st, makeInput(Sim, { start: true }), 1 / 60);
    Sim.stepGame(st, makeInput(Sim, { start: false }), 1 / 60);
    assert(st.mode === GameState.PLAYING && st.levelIndex === 2, 'Advancing from Level 2 loads Level 3');

    // Complete Level 3 (quota 7) -> VICTORY
    st.meals = 6;
    eatOneBug(st);
    assert(st.mode === GameState.VICTORY, 'Meeting Level 3 quota transitions to VICTORY');

    // Start on VICTORY restarts Level 1
    Sim.stepGame(st, makeInput(Sim, { start: true }), 1 / 60);
    Sim.stepGame(st, makeInput(Sim, { start: false }), 1 / 60);
    assert(st.mode === GameState.PLAYING && st.levelIndex === 0, 'Start on VICTORY restarts at Level 1');
  }

  // Group 6: Static Client-Side Escaping Hygiene
  log('Group 6: Static Client-Side Escaping Hygiene');
  {
    assert(html.includes('function escHtml(value)'), 'Defines escHtml() helper for dynamic UI strings');
    assert(html.includes('${escHtml(getActiveProfileName())}'), 'Profile name is HTML-escaped in HUD');
    assert(html.includes('${escHtml(connectedPadName)}'), 'Gamepad ID string is HTML-escaped in mapper UI');
    assert(html.includes('${escHtml(slot.name)}'), 'Saved slot name is HTML-escaped in input attribute');
  }

  log(`=== Results: ${passed} passed, ${failed} failed ===`);
  if (failed > 0) {
    if (isGjs) {
      const { default: System } = await import('system');
      System.exit(1);
    } else {
      exitProcess(1);
    }
  }
}

main().catch(async (err) => {
  log(`FATAL ERROR: ${err && err.stack ? err.stack : err}`);
  if (isGjs) {
    const { default: System } = await import('system');
    System.exit(1);
  } else {
    process.exit(1);
  }
});
