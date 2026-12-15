// Dual-runtime ESM test suite: runs identically on `node test_game.mjs` and `gjs -m test_game.mjs`

const isNode = typeof process !== 'undefined' && Boolean(process.versions?.node);

const assert = {
  ok(val, msg) {
    if (!val) throw new Error(msg || `Expected truthy value, got ${JSON.stringify(val)}`);
  },
  equal(actual, expected, msg) {
    if (!Object.is(actual, expected)) {
      throw new Error(
        `${msg ? msg + ': ' : ''}expected ${JSON.stringify(expected)}, got ${JSON.stringify(actual)}`
      );
    }
  },
  deepEqual(actual, expected, msg) {
    const a = JSON.stringify(actual);
    const b = JSON.stringify(expected);
    if (a !== b) {
      throw new Error(`${msg ? msg + ': ' : ''}expected ${b}, got ${a}`);
    }
  },
  doesNotThrow(fn, msg) {
    try {
      fn();
    } catch (err) {
      throw new Error(`${msg ? msg + ': ' : ''}unexpected error: ${err?.message || err}`);
    }
  }
};

async function loadIndexHtml() {
  if (isNode) {
    const fs = await import('node:fs');
    const path = await import('node:path');
    const { fileURLToPath } = await import('node:url');
    const __dirname = path.dirname(fileURLToPath(import.meta.url));
    return fs.readFileSync(path.join(__dirname, 'index.html'), 'utf8');
  }
  const Gio = (await import('gi://Gio')).default;
  const scriptFile = Gio.File.new_for_uri(import.meta.url);
  const file = scriptFile.get_parent().get_child('index.html');
  const [ok, bytes] = file.load_contents(null);
  assert.ok(ok, `Failed to load ${file.get_uri()}`);
  return new TextDecoder().decode(bytes);
}

async function exitWithCode(code) {
  if (isNode) {
    process.exit(code);
  } else {
    const system = (await import('system')).default;
    system.exit(code);
  }
}

const html = await loadIndexHtml();

// Extract exact simulation engine from index.html
const startMarker = '// === ENGINE_START ===';
const endMarker = '// === ENGINE_END ===';
const startIdx = html.indexOf(startMarker);
const endIdx = html.indexOf(endMarker);

assert.ok(startIdx !== -1, 'index.html must contain // === ENGINE_START === marker');
assert.ok(endIdx !== -1 && endIdx > startIdx, 'index.html must contain // === ENGINE_END === marker');

const engineSource = html.slice(startIdx + startMarker.length, endIdx);
const ENGINE = new Function(`'use strict';\n${engineSource}\nreturn ENGINE;`)();

const {
  CONSTANTS,
  CAR_TYPES,
  createGameState,
  classifyTargetDepth,
  getWaveForTime,
  getMultiplier,
  getRank,
  getCarWeakSpotBox,
  spawnTrain,
  throwRock,
  stepSimulation,
  getRockPosition,
  formatScoreCard
} = ENGINE;

let passed = 0;
let failed = 0;

function test(group, name, fn) {
  try {
    fn();
    passed += 1;
    console.log(`  PASS [${group}] ${name}`);
  } catch (err) {
    failed += 1;
    console.error(`  FAIL [${group}] ${name}`);
    console.error(`       ${err?.message || err}`);
  }
}

function makeSeededRng(seed = 42) {
  let s = seed >>> 0;
  return () => {
    s = (s * 1664525 + 1013904223) >>> 0;
    return s / 0x100000000;
  };
}

function stepForSeconds(state, totalSeconds, stepDt = 0.02, options = {}) {
  const allEvents = [];
  let remaining = totalSeconds;
  while (remaining > 1e-9) {
    const dt = Math.min(stepDt, remaining);
    const evs = stepSimulation(state, dt, options);
    for (let i = 0; i < evs.length; i++) allEvents.push(evs[i]);
    remaining -= dt;
  }
  return allEvents;
}

console.log(`Running Rocks @ Trains Automated Test Suite (${isNode ? 'Node' : 'GJS'} runtime, TG-1 through TG-6)...\n`);

// =========================================================================
// TG-1: Wave & Difficulty Escalation
// =========================================================================
test('TG-1', 'Wave boundaries & names across 0-75s', () => {
  assert.equal(getWaveForTime(0).number, 1);
  assert.equal(getWaveForTime(0).name, 'Early Morning Freight');
  assert.equal(getWaveForTime(24.99).number, 1);
  assert.equal(getWaveForTime(25).number, 2);
  assert.equal(getWaveForTime(25).name, 'Mid-Morning Commuter Rush');
  assert.equal(getWaveForTime(49.99).number, 2);
  assert.equal(getWaveForTime(50).number, 3);
  assert.equal(getWaveForTime(50).name, 'Holiday Express Finale');
  assert.equal(getWaveForTime(75).number, 3);
});

test('TG-1', 'Speed ranges escalate monotonically across waves', () => {
  const w1 = getWaveForTime(0);
  const w2 = getWaveForTime(30);
  const w3 = getWaveForTime(60);
  assert.deepEqual([w1.minSpeed, w1.maxSpeed], [130, 185]);
  assert.deepEqual([w2.minSpeed, w2.maxSpeed], [190, 265]);
  assert.deepEqual([w3.minSpeed, w3.maxSpeed], [250, 340]);
  assert.ok(w1.maxSpeed < w2.minSpeed && w2.maxSpeed > w2.minSpeed && w3.minSpeed > w2.minSpeed);
});

test('TG-1', 'stepSimulation emits wave_change events at 25s and 50s', () => {
  const state = createGameState();
  state.phase = 'PLAYING';
  const rng = makeSeededRng(101);
  const events = stepForSeconds(state, 52, 0.05, { rng, autoSpawn: false });
  const waveEvents = events.filter((e) => e.type === 'wave_change');
  assert.equal(waveEvents.length, 2);
  assert.equal(waveEvents[0].wave, 2);
  assert.equal(waveEvents[1].wave, 3);
  assert.equal(state.wave, 3);
});

// =========================================================================
// TG-2: Parabolic Rock Physics & Depth Planes
// =========================================================================
test('TG-2', 'classifyTargetDepth maps Near, Far, and Off-track zones accurately', () => {
  const near = classifyTargetDepth(355);
  assert.equal(near.track, 'near');
  assert.equal(near.flightDuration, 0.28);
  assert.equal(near.arcHeight, 95);
  assert.equal(near.endScale, 0.42);
  assert.equal(classifyTargetDepth(285).track, 'near');
  assert.equal(classifyTargetDepth(415).track, 'near');

  const far = classifyTargetDepth(265);
  assert.equal(far.track, 'far');
  assert.equal(far.flightDuration, 0.42);
  assert.equal(far.arcHeight, 135);
  assert.equal(far.endScale, 0.26);
  assert.equal(classifyTargetDepth(200).track, 'far');
  assert.equal(classifyTargetDepth(284.9).track, 'far');

  const sky = classifyTargetDepth(199);
  assert.equal(sky.track, 'none');
  assert.equal(sky.flightDuration, 0.34);
  assert.equal(sky.arcHeight, 110);
  assert.equal(sky.endScale, 0.32);

  const berm = classifyTargetDepth(416);
  assert.equal(berm.track, 'none');
});

test('TG-2', 'getRockPosition computes exact parabolic arc apex and scale', () => {
  const state = createGameState();
  state.phase = 'PLAYING';
  const { accepted, rock } = throwRock(state, 600, 355);
  assert.equal(accepted, true);

  rock.t = 0;
  const p0 = getRockPosition(rock);
  assert.equal(p0.x, CONSTANTS.ROCK_ORIGIN_X);
  assert.equal(p0.y, CONSTANTS.ROCK_ORIGIN_Y);
  assert.equal(p0.scale, 1.0);

  rock.t = 0.5;
  const pMid = getRockPosition(rock);
  const expectedMidY = (CONSTANTS.ROCK_ORIGIN_Y + 355) * 0.5 - 95;
  assert.ok(Math.abs(pMid.x - 540) < 1e-6);
  assert.ok(Math.abs(pMid.y - expectedMidY) < 1e-6);
  assert.ok(Math.abs(pMid.scale - (1.0 + 0.42) * 0.5) < 1e-6);

  rock.t = 1;
  const p1 = getRockPosition(rock);
  assert.equal(p1.x, 600);
  assert.equal(p1.y, 355);
  assert.equal(p1.scale, 0.42);
});

test('TG-2', 'Throw cooldown (0.22s) blocks rapid clicks and allows next throw after decay', () => {
  const state = createGameState();
  assert.equal(throwRock(state, 400, 340).accepted, false);

  state.phase = 'PLAYING';
  const r1 = throwRock(state, 400, 340);
  assert.equal(r1.accepted, true);
  assert.equal(state.throws, 1);

  const r2 = throwRock(state, 420, 340);
  assert.equal(r2.accepted, false);
  assert.equal(r2.reason, 'cooldown');
  assert.equal(state.throws, 1);

  stepForSeconds(state, 0.22, 0.02, { autoSpawn: false });
  const r3 = throwRock(state, 420, 340);
  assert.equal(r3.accepted, true);
  assert.equal(state.throws, 2);
});

// =========================================================================
// TG-3: Hit Detection, Weak Spots & Track-Plane Isolation
// =========================================================================
test('TG-3', 'All 6 car types award exact base points and weak-spot bullseye bonuses', () => {
  const expected = [
    ['LOCOMOTIVE', 50, 200],
    ['BOXCAR', 100, 50],
    ['COAL', 150, 50],
    ['PASSENGER', 200, 100],
    ['FESTIVE', 350, 150],
    ['CABOOSE', 500, 250]
  ];

  for (const [typeKey, basePts, weakBonus] of expected) {
    const sWeak = createGameState();
    sWeak.phase = 'PLAYING';
    const trW = spawnTrain(sWeak, {
      track: 'near',
      dir: 1,
      speed: 0,
      startX: 300,
      carTypes: [typeKey]
    });
    const carW = trW.cars[0];
    const ws = getCarWeakSpotBox(carW, trW.trackY, trW.dir);
    const tx = ws.x + ws.w * 0.5;
    const ty = ws.y + ws.h * 0.5;
    assert.ok(ty >= CONSTANTS.NEAR_ZONE_MIN_Y && ty <= CONSTANTS.NEAR_ZONE_MAX_Y, `${typeKey} weak spot Y=${ty} must be inside Near zone`);

    throwRock(sWeak, tx, ty);
    const evsW = stepForSeconds(sWeak, 0.30, 0.02, { autoSpawn: false });
    const hitW = evsW.find((e) => e.type === 'hit');
    assert.ok(hitW, `${typeKey} weak spot should register hit`);
    assert.equal(hitW.isWeakSpot, true, `${typeKey} should register isWeakSpot=true`);
    assert.equal(hitW.points, basePts + weakBonus, `${typeKey} bullseye points mismatch`);

    if (typeKey === 'PASSENGER') {
      assert.ok(carW.brokenWindows.some(Boolean), 'PASSENGER weak spot hit must shatter a window');
    }

    const sBody = createGameState();
    sBody.phase = 'PLAYING';
    const trB = spawnTrain(sBody, {
      track: 'near',
      dir: 1,
      speed: 0,
      startX: 300,
      carTypes: [typeKey]
    });
    const carB = trB.cars[0];
    throwRock(sBody, carB.x + 4, trB.trackY - 4);
    const evsB = stepForSeconds(sBody, 0.30, 0.02, { autoSpawn: false });
    const hitB = evsB.find((e) => e.type === 'hit');
    assert.ok(hitB, `${typeKey} body should register hit`);
    assert.equal(hitB.isWeakSpot, false, `${typeKey} body hit should not be weak spot`);
    assert.equal(hitB.points, basePts, `${typeKey} body points mismatch`);
  }
});

test('TG-3', 'Strict track-plane isolation (Near rock cannot hit Far train and vice versa)', () => {
  const state = createGameState();
  state.phase = 'PLAYING';
  spawnTrain(state, { track: 'far', dir: 1, speed: 0, startX: 360, carTypes: ['BOXCAR'] });

  throwRock(state, 410, 330);
  const evsNear = stepForSeconds(state, 0.30, 0.02, { autoSpawn: false });
  assert.equal(evsNear.filter((e) => e.type === 'hit').length, 0);
  assert.equal(evsNear.filter((e) => e.type === 'miss').length, 1);

  throwRock(state, 410, 245);
  const evsFar = stepForSeconds(state, 0.44, 0.02, { autoSpawn: false });
  assert.equal(evsFar.filter((e) => e.type === 'hit').length, 1);
  assert.equal(evsFar.find((e) => e.type === 'hit').track, 'far');
});

test('TG-3', 'Off-track throws always resolve as offTrack misses', () => {
  const state = createGameState();
  state.phase = 'PLAYING';
  spawnTrain(state, { track: 'near', dir: 1, speed: 0, startX: 300, carTypes: ['CABOOSE'] });

  throwRock(state, 350, 120);
  const evs = stepForSeconds(state, 0.36, 0.02, { autoSpawn: false });
  const miss = evs.find((e) => e.type === 'miss');
  assert.ok(miss);
  assert.equal(miss.offTrack, true);
  assert.equal(state.hits, 0);
});

test('TG-3', 'Locomotive weak spot mirrors with travel direction', () => {
  const s = createGameState();
  const trRight = spawnTrain(s, { track: 'near', dir: 1, speed: 0, startX: 200, carTypes: ['LOCOMOTIVE'] });
  const trLeft = spawnTrain(s, { track: 'near', dir: -1, speed: 0, startX: 200, carTypes: ['LOCOMOTIVE'] });
  const wsR = getCarWeakSpotBox(trRight.cars[0], trRight.trackY, 1);
  const wsL = getCarWeakSpotBox(trLeft.cars[0], trLeft.trackY, -1);
  assert.ok(wsR.x > trRight.cars[0].x + trRight.cars[0].w * 0.5, 'Right-moving locomotive weak spot on right');
  assert.ok(wsL.x < trLeft.cars[0].x + trLeft.cars[0].w * 0.3, 'Left-moving locomotive weak spot on left');
});

// =========================================================================
// TG-4: Combo Multiplier & Scoring
// =========================================================================
test('TG-4', 'getMultiplier ramps 1x..5x every 3 consecutive hits and caps at 5x', () => {
  assert.equal(getMultiplier(0), 1);
  assert.equal(getMultiplier(2), 1);
  assert.equal(getMultiplier(3), 2);
  assert.equal(getMultiplier(5), 2);
  assert.equal(getMultiplier(6), 3);
  assert.equal(getMultiplier(9), 4);
  assert.equal(getMultiplier(12), 5);
  assert.equal(getMultiplier(25), 5);
});

test('TG-4', 'Consecutive hits multiply score and a miss resets streak while preserving maxStreak', () => {
  const state = createGameState(500);
  state.phase = 'PLAYING';
  const tr = spawnTrain(state, { track: 'near', dir: 1, speed: 0, startX: 300, carTypes: ['BOXCAR'] });
  const car = tr.cars[0];

  for (let i = 0; i < 4; i++) {
    const res = throwRock(state, car.x + 5, tr.trackY - 5);
    assert.equal(res.accepted, true);
    stepForSeconds(state, 0.30, 0.02, { autoSpawn: false });
  }

  assert.equal(state.hits, 4);
  assert.equal(state.streak, 4);
  assert.equal(state.maxStreak, 4);
  assert.equal(state.score, 600);
  assert.equal(state.highScore, 600);
  assert.equal(state.newBest, true);

  throwRock(state, 50, 100);
  stepForSeconds(state, 0.36, 0.02, { autoSpawn: false });
  assert.equal(state.streak, 0);
  assert.equal(getMultiplier(state.streak), 1);
  assert.equal(state.maxStreak, 4);
});

// =========================================================================
// TG-5: Round Lifecycle, Ranks, Pause/Clamp/Zero-Throws & Clean Reset
// =========================================================================
test('TG-5', 'getRank returns all 5 holiday ranks at exact thresholds', () => {
  assert.equal(getRank(0), 'Snowbank Tosser');
  assert.equal(getRank(2499), 'Snowbank Tosser');
  assert.equal(getRank(2500), 'Trackside Amateur');
  assert.equal(getRank(5999), 'Trackside Amateur');
  assert.equal(getRank(6000), 'South Philly Slugger');
  assert.equal(getRank(10999), 'South Philly Slugger');
  assert.equal(getRank(11000), 'Holiday Freight Menace');
  assert.equal(getRank(17999), 'Holiday Freight Menace');
  assert.equal(getRank(18000), 'Christmas Morning Legend');
});

test('TG-5', 'stepSimulation is a strict no-op while PAUSED and clamps oversized rawDt to MAX_DT', () => {
  const state = createGameState();
  state.phase = 'PLAYING';
  const tr = spawnTrain(state, { track: 'near', dir: 1, speed: 200, startX: 100, carTypes: ['BOXCAR'] });
  throwRock(state, 400, 340);

  // Pause: nothing should advance
  state.phase = 'PAUSED';
  const prevX = tr.cars[0].x;
  const prevRockElapsed = state.rocks[0].elapsed;
  const prevTimeLeft = state.timeLeft;
  const prevCooldown = state.cooldown;

  const pausedEvents = stepSimulation(state, 0.05, { autoSpawn: true });
  assert.equal(pausedEvents.length, 0);
  assert.equal(tr.cars[0].x, prevX, 'Train must not move while PAUSED');
  assert.equal(state.rocks[0].elapsed, prevRockElapsed, 'Rock must not advance while PAUSED');
  assert.equal(state.timeLeft, prevTimeLeft, 'timeLeft must not change while PAUSED');
  assert.equal(state.cooldown, prevCooldown, 'cooldown must not change while PAUSED');

  // Resume & pass oversized rawDt = 2.5s -> clamped to CONSTANTS.MAX_DT (0.05s)
  state.phase = 'PLAYING';
  stepSimulation(state, 2.5, { autoSpawn: false });
  assert.ok(Math.abs(state.elapsed - CONSTANTS.MAX_DT) < 1e-9, 'elapsed must clamp oversized rawDt to MAX_DT');
  assert.ok(Math.abs(state.timeLeft - (CONSTANTS.ROUND_DURATION - CONSTANTS.MAX_DT)) < 1e-9, 'timeLeft must decrement by MAX_DT');
  assert.ok(Math.abs(tr.cars[0].x - (prevX + 200 * CONSTANTS.MAX_DT)) < 1e-9, 'Train movement must clamp to MAX_DT');
});

test('TG-5', '75s round with 0 throws yields accuracy=0 (no NaN), GAMEOVER, emoji scorecard, and clean reset', () => {
  const state = createGameState(1000);
  state.phase = 'PLAYING';
  const rng = makeSeededRng(2026);
  const events = stepForSeconds(state, 75.5, 0.05, { rng, autoSpawn: true });

  assert.equal(state.phase, 'GAMEOVER');
  assert.equal(state.timeLeft, 0);
  assert.equal(state.elapsed, 75);
  assert.equal(state.throws, 0);
  const go = events.find((e) => e.type === 'game_over');
  assert.ok(go, 'Must emit game_over event when timer hits 0');
  assert.equal(go.accuracy, 0, 'accuracy must be 0 when throws === 0');
  assert.equal(Number.isNaN(go.accuracy), false, 'accuracy must never be NaN');
  assert.equal(go.rank, getRank(state.score));

  const card = formatScoreCard(state);
  assert.ok(card.includes('ROCKS @ TRAINS'));
  assert.ok(card.includes('🚂'));
  assert.ok(card.includes('Accuracy: 0%'));

  const fresh = createGameState(state.highScore);
  assert.equal(fresh.phase, 'TITLE');
  assert.equal(fresh.score, 0);
  assert.equal(fresh.streak, 0);
  assert.equal(fresh.throws, 0);
  assert.equal(fresh.hits, 0);
  assert.equal(fresh.trains.length, 0);
  assert.equal(fresh.rocks.length, 0);
  assert.equal(fresh.timeLeft, 75);
  assert.equal(fresh.highScore, state.highScore);
});

// =========================================================================
// TG-6: Static HTML & Red-Team Hygiene
// =========================================================================
test('TG-6', 'Zero external http:// or https:// URLs in index.html', () => {
  assert.equal(/https?:\/\//i.test(html), false, 'index.html must not contain any http:// or https:// URLs');
});

test('TG-6', 'Zero innerHTML, outerHTML, or document.write sinks', () => {
  assert.equal(/\.innerHTML\b/i.test(html), false, 'index.html must not use .innerHTML');
  assert.equal(/\.outerHTML\b/i.test(html), false, 'index.html must not use .outerHTML');
  assert.equal(/document\.write\s*\(/i.test(html), false, 'index.html must not use document.write');
});

test('TG-6', 'Full inline <script> compiles with valid JavaScript syntax', () => {
  const scriptMatch = html.match(/<script>([\s\S]*?)<\/script>/i);
  assert.ok(scriptMatch && scriptMatch[1], 'index.html must contain an inline <script>');
  assert.doesNotThrow(() => {
    new Function(scriptMatch[1]);
  });
});

test('TG-6', 'Safe localStorage wrapper, touch-action: none, visibility auto-pause, and clean IP/path hygiene', () => {
  assert.ok(html.includes('rocks_at_trains_highscore_v1'), 'Must use rocks_at_trains_highscore_v1 storage key');
  assert.ok(/try\s*\{[\s\S]*?localStorage\.getItem/.test(html), 'localStorage.getItem must be inside try/catch');
  assert.ok(/try\s*\{[\s\S]*?localStorage\.setItem/.test(html), 'localStorage.setItem must be inside try/catch');
  assert.ok(html.includes('touch-action: none'), 'Canvas must set touch-action: none');
  assert.ok(html.includes('document.hidden'), 'Must auto-pause on document.hidden');
  assert.ok(html.includes('playing-cursor-none'), 'Canvas must hide native cursor during PLAYING');
  assert.equal(/\/home\/|C:\\Users\\|C:\/Users\//i.test(html), false, 'Must not contain personal local paths');
  assert.equal(/\b(SEPTA|Amtrak|CSX|Conrail|Always Sunny|Mac|Charlie)\b/i.test(html), false, 'Must not contain third-party show/character/rail trademarks');
});

console.log(`\nSummary: ${passed} passed, ${failed} failed.`);
if (failed > 0) {
  await exitWithCode(1);
}
