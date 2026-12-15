# Market Research Brief: Rocks @ Trains

**Product:** Rocks @ Trains (Single-file HTML5 Canvas + Web Audio holiday arcade gallery shooter)  
**Target Distribution:** GitHub Pages (zero-CDN, instant-play desktop/mobile browser)

---

## 1. Comparable Games & Mechanics Benchmarks

| Benchmark | Core Mechanic | Why the 60–90s Loop Works |
|---|---|---|
| **Point Blank / Carnival Shooting Galleries** | High-tempo target prioritization (high-value small targets vs. low-value big targets, plus "don't hit" penalties). | Instant readability + escalating tempo creates a "just one more round" score-chasing loop. |
| **Duck Hunt / Classic Light-Gun Galleries** | Leading moving horizontal targets with immediate audio-visual hit confirmation. | Crisp telegraphing, unmistakable hit feedback (sound + spark/splat), and zero tutorial friction. |
| **Snowcraft / Snowfight! (Browser / itch.io)** | Depth-projected snowball throwing with flight time (lead the target, don't just click-on-pixel). | Projectile travel time turns simple clicking into a tactile skill shot; landing a long-arc hit feels earned. |
| **Elf Bowling / Holiday Gag Web Games** | Cheeky, irreverent seasonal humor wrapped in a 1-minute arcade loop. | High organic shareability during December; players send the link to friends for the joke *and* stay to beat the high score. |

**Key Takeaway for a 60–90s Loop:** Addictive micro-arcade games pair **0-second onboarding** (click/tap to throw) with **3 layers of skill expression**: (1) leading a moving target with projectile flight time, (2) target prioritization (bonus windows/bells/wreaths vs. plain boxcars vs. penalty targets), and (3) streak multipliers + an escalating final-15-second rush.

---

## 2. White Space & Differentiation

Market scan across itch.io, Poki, and Steam confirms **clear white space**:
- **No dedicated browser game exists** for the "Christmas morning throwing rocks at trains" holiday-tradition gag—only scattered fan jam homages and generic Christmas train-delivery or horror titles.
- **Holiday gallery shooters skew overly cutesy** (Santa sleighs, snowmen, candy canes) or overly dark (indie horror).

**"Rocks @ Trains" Differentiation:**
- **Distinctive Setting & Tone:** Crisp, snowy **mid-morning Philadelphia rail yard**—pale winter sky, industrial catenary/overpass silhouettes, frosted ballast, festive graffiti/wreaths on freight cars—balancing cozy winter atmosphere with deadpan, cheeky holiday-tradition humor.
- **Tactile Depth-Arc Physics:** Unlike flat hitscan clickers, rocks shrink along a parabolic 2.5D arc from foreground to track plane. Players must **lead fast trains** and time throws for crisp metallic *CLANG!*, glass *SHATTER!*, or festive bell *DING!* Web Audio payoffs.
- **Zero-Friction Portability:** Single-file, offline-capable HTML5 Canvas + procedural Web Audio loads instantaneously on GitHub Pages with zero downloads, accounts, or CDN dependencies.

---

## 3. Recommended v1 Scope: Must-Haves vs. Cut-for-v1

### v1 Must-Haves (Ship to Maximize Fun & Shareability)
- **Core 75s Timed Rush** with 3 escalating waves (slow freight → mixed commuter/wreath cars → fast Holiday Express finale).
- **2.5D Parabolic Rock Physics** with lead-aiming, subtle reticle, and depth-scaled shadow/impact sparks.
- **Distinct Target Hierarchy** on train cars:
  - Standard Boxcar, Coal Car, Passenger Window, Festive Wreath Car, Locomotive Bell/Headlamp, Golden Caboose.
- **Combo Multiplier & Juice:** Consecutive hits ramp multiplier (`1×` → `5×`) with floating score popups, micro screen-shake, and rising-pitch Web Audio chimes.
- **Procedural Web Audio Soundscape:** Distant horn on wave entry, rock whoosh, distinct impact SFX, and mute toggle.
- **Instant Replay & Shareability:** `localStorage` Personal Best, 1-click "Play Again", and a "Copy Score Card" button (compact emoji rail-yard summary for group chats).
- **Mouse + Touch Support:** Responsive Canvas scaling so mobile link-shares play cleanly.

### Cut-for-v1 (Defer to Blue Team / v2)
- Global backend leaderboards, user accounts, or analytics SDKs (breaks zero-CDN / offline simplicity).
- Multiple selectable characters, dialogue cutscenes, or voice-acted quips.
- Shop/upgrade meta-progression (rock types, slingshots, power-up trees).
- Multi-track 3-lane depth switching (keep v1 to 2 readable track depths max so lead-aiming stays intuitive).
- Complex weather simulation or day/night cycles (lock in the iconic crisp snowy mid-morning look).

---

## 4. IP & Copyright Safety Note

- **Parodic Spirit Only — Zero Third-Party IP:** Keep the premise strictly as an **original, generic holiday rail-yard comedy** inspired by the *concept* of a quirky winter neighborhood tradition.
- **Hard Guardrails:**
  - **No show titles, episode names, or character names** in code, UI copy, metadata, or promotional text.
  - **No copyrighted assets:** Zero third-party logos, sprites, fonts, or sampled audio clips. All visuals are procedural Canvas geometry and all SFX are synthesized via Web Audio API.
  - **No real rail trademarks:** Use fictionalized freight livery (e.g., *PHL WINTER LINE*, *KEYSTONE FREIGHT*, *HOLIDAY EXPRESS*) rather than real transit/freight carrier logos.
