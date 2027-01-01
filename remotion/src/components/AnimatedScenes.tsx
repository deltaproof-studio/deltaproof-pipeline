import React from 'react';
import { AbsoluteFill, Easing, interpolate, spring, useCurrentFrame, useVideoConfig } from 'remotion';
import { DELTA_THEME } from '../theme';
import type { SceneSpec } from '../compositions/DeltaProofEpisode';

const kellyGrowth = (f: number, p = 0.6) => {
  const q = 1 - p;
  if (f <= 0) return 0;
  if (f >= 1) return -1;
  return p * Math.log(1 + f) + q * Math.log(1 - f);
};

// Deterministic PRNG (Mulberry32) so every cloud render produces identical curves
const mulberry32 = (seed: number) => {
  let a = seed;
  return () => {
    a |= 0;
    a = (a + 0x6d2b79f5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
};

const simulatePaths = (betFrac: number, count: number, flips: number, seedBase: number, p = 0.6) => {
  const paths: number[][] = [];
  for (let i = 0; i < count; i++) {
    const rng = mulberry32(seedBase + i * 7919);
    const pts = [1];
    let w = 1;
    for (let step = 0; step < flips; step++) {
      w = rng() < p ? w * (1 + betFrac) : w * (1 - betFrac);
      pts.push(w);
    }
    paths.push(pts);
  }
  return paths;
};

// 25 multiplicative paths for Scene 2 (12 emerald Kelly 20%, 13 red overbet 50%)
const KEL_PATHS_20 = simulatePaths(0.2, 12, 100, 104729);
const KEL_PATHS_50 = simulatePaths(0.5, 13, 100, 224737);

// Single subtle camera zoom wrapper (1.0 -> 1.055) so no visual feels static
const CameraFrame: React.FC<{ durationInFrames: number; children: React.ReactNode }> = ({
  durationInFrames,
  children,
}) => {
  const frame = useCurrentFrame();
  const zoom = interpolate(frame, [0, Math.max(1, durationInFrames)], [1.0, 1.055], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
    easing: Easing.inOut(Easing.sin),
  });
  return (
    <AbsoluteFill style={{ zIndex: 1, overflow: 'hidden' }}>
      <div
        style={{
          width: '100%',
          height: '100%',
          transform: `scale(${zoom})`,
          transformOrigin: 'center center',
        }}
      >
        {children}
      </div>
    </AbsoluteFill>
  );
};

// SCENE 1: Hero metric left + animated 100-flip bankroll decay curve right (1.00x -> 0.03x)
export const HeroMetricScene: React.FC<{ scene: SceneSpec; durationInFrames: number; compact?: boolean }> = ({
  scene,
  durationInFrames,
  compact = false,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const progress = Math.min(1, frame / Math.max(1, durationInFrames));
  const enter = spring({ frame, fps, config: { damping: 16, stiffness: 120 } });
  const simStep = Math.min(
    100,
    Math.max(1, Math.floor(interpolate(progress, [0.04, 0.85], [1, 100], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' }))),
  );

  // If this is Scene 6 (variance fan / half-kelly), render VarianceFanScene
  if (scene.id.startsWith('s6')) {
    return <VarianceFanScene scene={scene} durationInFrames={durationInFrames} compact={compact} />;
  }

  const W = compact ? 920 : 840;
  const H = compact ? 480 : 480;
  const padL = 78;
  const padR = 38;
  const padT = 36;
  const padB = 58;
  const plotW = W - padL - padR;
  const plotH = H - padT - padB;

  const xOf = (s: number) => padL + (s / 100) * plotW;
  const yOf = (v: number) => padT + ((1.15 - Math.min(1.15, Math.max(0, v))) / 1.15) * plotH;

  const decayPts = Array.from({ length: simStep + 1 }, (_, i) => {
    const val = Math.exp(i * kellyGrowth(0.5, 0.6));
    return `${xOf(i).toFixed(1)},${yOf(val).toFixed(1)}`;
  }).join(' ');
  const curVal = Math.exp(simStep * kellyGrowth(0.5, 0.6));
  const curPctLost = (1 - curVal) * 100;
  const areaPts = `${xOf(0).toFixed(1)},${yOf(0).toFixed(1)} ${decayPts} ${xOf(simStep).toFixed(1)},${yOf(0).toFixed(1)}`;

  return (
    <CameraFrame durationInFrames={durationInFrames}>
      <div
        style={{
          display: 'flex',
          flexDirection: compact ? 'column' : 'row',
          alignItems: 'center',
          justifyContent: 'space-between',
          width: '100%',
          height: '100%',
          padding: compact ? '330px 56px 510px' : '108px 82px 136px',
          gap: compact ? 36 : 54,
          boxSizing: 'border-box',
        }}
      >
        <div style={{ flex: '0 0 auto', width: compact ? '100%' : 760, transform: `translateY(${interpolate(enter, [0, 1], [28, 0])}px)` }}>
          <div style={{ fontFamily: DELTA_THEME.fontMono, fontSize: 19, color: scene.accent_color, letterSpacing: 2, marginBottom: 14 }}>
            {scene.title.toUpperCase()}
          </div>
          <div style={{ fontFamily: DELTA_THEME.fontDisplay, fontSize: compact ? 104 : 138, fontWeight: 800, color: '#F87171', lineHeight: 0.98, letterSpacing: -4, marginBottom: 20 }}>
            −{Math.round(curPctLost)}%
          </div>
          <div style={{ fontFamily: DELTA_THEME.fontBody, fontSize: compact ? 28 : 30, lineHeight: 1.38, color: DELTA_THEME.textSecondary, maxWidth: 720 }}>
            {scene.on_screen_subtext}
          </div>
          <div style={{ marginTop: 22, display: 'flex', gap: 18, flexWrap: 'wrap' }}>
            <div style={{ padding: '10px 18px', borderRadius: 12, backgroundColor: 'rgba(245, 158, 11, 0.14)', border: '1px solid rgba(245, 158, 11, 0.45)', fontFamily: DELTA_THEME.fontMono, fontSize: 18, color: DELTA_THEME.alertAmber }}>
              60% WIN COIN (+20% EV)
            </div>
            <div style={{ padding: '10px 18px', borderRadius: 12, backgroundColor: 'rgba(239, 68, 68, 0.14)', border: '1px solid rgba(239, 68, 68, 0.45)', fontFamily: DELTA_THEME.fontMono, fontSize: 18, color: '#FCA5A5' }}>
              BETTING 50% / FLIP
            </div>
          </div>
          {scene.source_citation && (
            <div style={{ marginTop: 24, fontFamily: DELTA_THEME.fontMono, fontSize: 16, color: DELTA_THEME.textMuted }}>
              Source: {scene.source_citation}
            </div>
          )}
        </div>

        {/* Pure Declarative SVG Bankroll Decay Curve */}
        <div
          style={{
            backgroundColor: 'rgba(15, 23, 42, 0.88)',
            border: `1px solid ${DELTA_THEME.gridLine}`,
            borderRadius: 22,
            padding: 18,
            boxShadow: '0 24px 60px rgba(0,0,0,0.45)',
          }}
        >
          <svg width={W} height={H} viewBox={`0 0 ${W} ${H}`}>
            <defs>
              <linearGradient id="decayFill" x1="0" y1="0" x2="0" y2="1">
                <stop offset="0%" stopColor="#EF4444" stopOpacity="0.42" />
                <stop offset="100%" stopColor="#EF4444" stopOpacity="0.03" />
              </linearGradient>
              <linearGradient id="decayLine" x1="0" y1="0" x2="1" y2="0">
                <stop offset="0%" stopColor="#F59E0B" />
                <stop offset="100%" stopColor="#EF4444" />
              </linearGradient>
            </defs>

            {/* Gridlines */}
            {[0, 0.25, 0.5, 0.75, 1.0].map((v) => (
              <g key={v}>
                <line
                  x1={padL}
                  y1={yOf(v)}
                  x2={W - padR}
                  y2={yOf(v)}
                  stroke={v === 1 ? '#64748B' : '#1E293B'}
                  strokeWidth={v === 1 ? 2 : 1}
                  strokeDasharray={v === 1 ? '8 6' : undefined}
                />
                <text x={padL - 12} y={yOf(v) + 5} textAnchor="end" fill={DELTA_THEME.textMuted} fontSize={16} fontFamily={DELTA_THEME.fontMono}>
                  {v.toFixed(2)}×
                </text>
              </g>
            ))}
            {[0, 25, 50, 75, 100].map((s) => (
              <text key={s} x={xOf(s)} y={H - padB + 26} textAnchor="middle" fill={DELTA_THEME.textMuted} fontSize={15} fontFamily={DELTA_THEME.fontMono}>
                {s}
              </text>
            ))}

            {/* Shaded decay area */}
            <polygon points={areaPts} fill="url(#decayFill)" />

            {/* Decay curve */}
            <polyline fill="none" stroke="url(#decayLine)" strokeWidth={6} strokeLinecap="round" strokeLinejoin="round" points={decayPts} />

            {/* Live moving tip */}
            <circle cx={xOf(simStep)} cy={yOf(curVal)} r={16} fill="#EF4444" opacity={0.28} />
            <circle cx={xOf(simStep)} cy={yOf(curVal)} r={8} fill="#FFFFFF" stroke="#EF4444" strokeWidth={4} />

            {/* End / Live annotation */}
            <rect x={Math.min(W - 220, Math.max(padL + 10, xOf(simStep) - 90))} y={Math.max(padT + 8, yOf(curVal) - 64)} width={182} height={46} rx={10} fill="rgba(7,13,25,0.92)" stroke="#EF4444" strokeWidth={1.5} />
            <text
              x={Math.min(W - 129, Math.max(padL + 101, xOf(simStep) + 1))}
              y={Math.max(padT + 37, yOf(curVal) - 35)}
              textAnchor="middle"
              fill="#FCA5A5"
              fontSize={19}
              fontWeight={700}
              fontFamily={DELTA_THEME.fontMono}
            >
              {curVal.toFixed(2)}× ({curPctLost.toFixed(0)}% down)
            </text>

            <text x={padL + plotW / 2} y={H - 12} textAnchor="middle" fill={DELTA_THEME.textSecondary} fontSize={15} fontFamily={DELTA_THEME.fontMono}>
              FLIP #{simStep} OF 100 — MEDIAN BANKROLL DECAY
            </text>
          </svg>
        </div>
      </div>
    </CameraFrame>
  );
};

// SCENE 2: 25 Multiplicative Monte Carlo Paths (Ensemble Mean rising vs. Median crashing)
export const MonteCarloPathsScene: React.FC<{ scene: SceneSpec; durationInFrames: number; compact?: boolean }> = ({
  scene,
  durationInFrames,
  compact = false,
}) => {
  const frame = useCurrentFrame();
  const progress = Math.min(1, frame / Math.max(1, durationInFrames));
  const simStep = Math.min(
    100,
    Math.max(1, Math.floor(interpolate(progress, [0.03, 0.88], [1, 100], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' }))),
  );

  const W = compact ? 920 : 1080;
  const H = compact ? 520 : 520;
  const padL = 84;
  const padR = 44;
  const padT = 36;
  const padB = 64;
  const plotW = W - padL - padR;
  const plotH = H - padT - padB;

  const logMin = -2.1; // ~0.008x
  const logMax = 2.0;  // ~100x
  const xOf = (s: number) => padL + (s / 100) * plotW;
  const yOf = (val: number) => {
    const lv = Math.max(logMin, Math.min(logMax, Math.log10(Math.max(0.004, val))));
    return padT + ((logMax - lv) / (logMax - logMin)) * plotH;
  };

  const toPolyline = (pts: number[]) =>
    pts
      .slice(0, simStep + 1)
      .map((v, idx) => `${xOf(idx).toFixed(1)},${yOf(v).toFixed(1)}`)
      .join(' ');

  const med20Pts = Array.from({ length: 101 }, (_, i) => Math.exp(i * kellyGrowth(0.2, 0.6)));
  const med50Pts = Array.from({ length: 101 }, (_, i) => Math.exp(i * kellyGrowth(0.5, 0.6)));
  // Ensemble arithmetic mean at f=20% = (1 + 0.2*0.2)^n = 1.04^n (capped for visual plot)
  const ensPts = Array.from({ length: 101 }, (_, i) => Math.pow(1.04, i));

  return (
    <CameraFrame durationInFrames={durationInFrames}>
      <div
        style={{
          display: 'flex',
          flexDirection: compact ? 'column' : 'row',
          alignItems: 'center',
          justifyContent: 'space-between',
          width: '100%',
          height: '100%',
          padding: compact ? '330px 56px 510px' : '106px 76px 136px',
          gap: compact ? 28 : 48,
          boxSizing: 'border-box',
        }}
      >
        <div style={{ flex: '0 0 auto', width: compact ? '100%' : 520 }}>
          <div style={{ fontFamily: DELTA_THEME.fontMono, fontSize: 18, color: scene.accent_color, letterSpacing: 2, marginBottom: 12 }}>
            MONTE CARLO • 25 PATHS
          </div>
          <div style={{ fontFamily: DELTA_THEME.fontDisplay, fontSize: compact ? 58 : 66, fontWeight: 700, color: DELTA_THEME.textPrimary, lineHeight: 1.04, marginBottom: 16 }}>
            Average vs. Time
          </div>
          <div style={{ fontFamily: DELTA_THEME.fontBody, fontSize: 23, lineHeight: 1.38, color: DELTA_THEME.textSecondary, marginBottom: 24 }}>
            {scene.on_screen_subtext}
          </div>

          <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
            <div style={{ padding: '12px 18px', borderRadius: 14, backgroundColor: 'rgba(56, 189, 248, 0.14)', border: '1px solid rgba(56, 189, 248, 0.45)' }}>
              <div style={{ fontFamily: DELTA_THEME.fontMono, fontSize: 13, color: DELTA_THEME.primarySky }}>ENSEMBLE MEAN (+4%/FLIP ARITH.)</div>
              <div style={{ fontFamily: DELTA_THEME.fontDisplay, fontSize: 34, fontWeight: 700, color: DELTA_THEME.textPrimary }}>
                {ensPts[simStep].toFixed(2)}×
              </div>
            </div>
            <div style={{ padding: '12px 18px', borderRadius: 14, backgroundColor: 'rgba(16, 185, 129, 0.14)', border: '1px solid rgba(16, 185, 129, 0.45)' }}>
              <div style={{ fontFamily: DELTA_THEME.fontMono, fontSize: 13, color: DELTA_THEME.accentMint }}>20% KELLY MEDIAN (12 PATHS)</div>
              <div style={{ fontFamily: DELTA_THEME.fontDisplay, fontSize: 34, fontWeight: 700, color: DELTA_THEME.accentMint }}>
                {med20Pts[simStep].toFixed(2)}×
              </div>
            </div>
            <div style={{ padding: '12px 18px', borderRadius: 14, backgroundColor: 'rgba(239, 68, 68, 0.14)', border: '1px solid rgba(239, 68, 68, 0.45)' }}>
              <div style={{ fontFamily: DELTA_THEME.fontMono, fontSize: 13, color: '#F87171' }}>50% OVERBET MEDIAN (13 PATHS)</div>
              <div style={{ fontFamily: DELTA_THEME.fontDisplay, fontSize: 34, fontWeight: 700, color: '#FCA5A5' }}>
                {med50Pts[simStep].toFixed(2)}×
              </div>
            </div>
          </div>
        </div>

        <div style={{ backgroundColor: 'rgba(15, 23, 42, 0.88)', border: `1px solid ${DELTA_THEME.gridLine}`, borderRadius: 22, padding: 16 }}>
          <svg width={W} height={H} viewBox={`0 0 ${W} ${H}`}>
            <rect x={padL} y={yOf(1)} width={plotW} height={yOf(0.008) - yOf(1)} fill="rgba(239, 68, 68, 0.09)" />
            {[0.01, 0.1, 1, 10, 100].map((v) => (
              <g key={v}>
                <line x1={padL} y1={yOf(v)} x2={W - padR} y2={yOf(v)} stroke={v === 1 ? '#64748B' : '#1E293B'} strokeWidth={v === 1 ? 2 : 1} strokeDasharray={v === 1 ? '8 6' : undefined} />
                <text x={padL - 12} y={yOf(v) + 5} textAnchor="end" fill={DELTA_THEME.textMuted} fontSize={15} fontFamily={DELTA_THEME.fontMono}>
                  {v}×
                </text>
              </g>
            ))}

            {KEL_PATHS_50.map((p, idx) => (
              <polyline key={`r-${idx}`} fill="none" stroke="#EF4444" strokeWidth={1.7} opacity={0.34} points={toPolyline(p)} />
            ))}
            {KEL_PATHS_20.map((p, idx) => (
              <polyline key={`g-${idx}`} fill="none" stroke={DELTA_THEME.accentEmerald} strokeWidth={1.9} opacity={0.42} points={toPolyline(p)} />
            ))}

            <polyline fill="none" stroke={DELTA_THEME.primarySky} strokeWidth={4} strokeDasharray="10 6" points={toPolyline(ensPts)} />
            <polyline fill="none" stroke={DELTA_THEME.accentMint} strokeWidth={5.5} points={toPolyline(med20Pts)} />
            <polyline fill="none" stroke="#F87171" strokeWidth={5.5} points={toPolyline(med50Pts)} />

            <circle cx={xOf(simStep)} cy={yOf(ensPts[simStep])} r={7} fill={DELTA_THEME.primarySky} />
            <circle cx={xOf(simStep)} cy={yOf(med20Pts[simStep])} r={8} fill={DELTA_THEME.accentMint} />
            <circle cx={xOf(simStep)} cy={yOf(med50Pts[simStep])} r={8} fill="#F87171" />

            <text x={padL + plotW / 2} y={H - 16} textAnchor="middle" fill={DELTA_THEME.textSecondary} fontSize={16} fontFamily={DELTA_THEME.fontMono}>
              FLIP #{simStep} / 100 — 25 SIMULATED MULTIPLICATIVE PATHS (LOG SCALE)
            </text>
          </svg>
        </div>
      </div>
    </CameraFrame>
  );
};

// SCENE 3: Step-by-step animated math equation & bar gauges ($100 -> $150 -> $75)
export const StepMathScene: React.FC<{ scene: SceneSpec; durationInFrames: number; compact?: boolean }> = ({
  scene,
  durationInFrames,
  compact = false,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const points =
    scene.data_points && scene.data_points.length > 0
      ? scene.data_points
      : [
          { label: 'Start Balance', value: 100, unit: '$' },
          { label: 'After 1 Win (+50%)', value: 150, unit: '$' },
          { label: 'After 1 Loss (−50%)', value: 75, unit: '$' },
        ];
  const maxVal = Math.max(...points.map((p) => Math.abs(p.value)), 1);
  const punchDelay = Math.floor(durationInFrames * 0.68);
  const punchAnim = spring({ frame: Math.max(0, frame - punchDelay), fps, config: { damping: 14, stiffness: 110 } });

  return (
    <CameraFrame durationInFrames={durationInFrames}>
      <div
        style={{
          display: 'flex',
          flexDirection: 'column',
          justifyContent: 'center',
          width: '100%',
          height: '100%',
          padding: compact ? '330px 64px 510px' : '106px 120px 140px',
          boxSizing: 'border-box',
        }}
      >
        <div style={{ fontFamily: DELTA_THEME.fontMono, fontSize: 18, color: scene.accent_color, letterSpacing: 2, marginBottom: 10 }}>
          {scene.title.toUpperCase()}
        </div>
        <div style={{ fontFamily: DELTA_THEME.fontDisplay, fontSize: compact ? 58 : 74, fontWeight: 700, color: DELTA_THEME.textPrimary, marginBottom: 34 }}>
          {scene.on_screen_metric}
        </div>

        <div style={{ display: 'flex', flexDirection: 'column', gap: 26, maxWidth: compact ? '100%' : 1380 }}>
          {points.map((pt, idx) => {
            const delay = Math.floor((idx * durationInFrames * 0.6) / points.length);
            const anim = spring({ frame: Math.max(0, frame - delay), fps, config: { damping: 16, stiffness: 110 } });
            const shown = interpolate(anim, [0, 1], [0, pt.value]);
            const widthPct = Math.min(100, (Math.abs(shown) / maxVal) * 100);
            const color = idx === 0 ? DELTA_THEME.primaryCobalt : pt.value >= points[0].value ? DELTA_THEME.accentEmerald : '#EF4444';
            const badge = idx === 1 ? '× 1.50 WIN' : idx === 2 ? '× 0.50 LOSS' : 'START';

            return (
              <div key={pt.label} style={{ opacity: frame >= delay ? 1 : 0.14, transform: `translateX(${interpolate(anim, [0, 1], [-28, 0])}px)` }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 8, alignItems: 'center' }}>
                  <div style={{ display: 'flex', alignItems: 'center', gap: 14 }}>
                    <span style={{ padding: '4px 12px', borderRadius: 8, backgroundColor: `${color}22`, border: `1px solid ${color}`, color, fontFamily: DELTA_THEME.fontMono, fontSize: 16, fontWeight: 700 }}>
                      {badge}
                    </span>
                    <span style={{ fontFamily: DELTA_THEME.fontMono, fontSize: 22, color: DELTA_THEME.textSecondary }}>{pt.label}</span>
                  </div>
                  <span style={{ fontFamily: DELTA_THEME.fontDisplay, fontSize: 44, fontWeight: 800, color }}>
                    {pt.unit === '$' ? `$${shown.toFixed(0)}` : `${shown.toFixed(2)}${pt.unit || ''}`}
                  </span>
                </div>
                <div style={{ height: 46, borderRadius: 12, backgroundColor: 'rgba(15, 23, 42, 0.92)', border: `1px solid ${DELTA_THEME.gridLine}`, overflow: 'hidden' }}>
                  <div style={{ height: '100%', width: `${widthPct}%`, borderRadius: 12, background: `linear-gradient(90deg, ${color}BB, ${color})` }} />
                </div>
              </div>
            );
          })}
        </div>

        <div
          style={{
            marginTop: 36,
            opacity: frame >= punchDelay ? 1 : 0,
            transform: `scale(${interpolate(punchAnim, [0, 1], [0.92, 1])})`,
            padding: '16px 26px',
            borderRadius: 14,
            backgroundColor: 'rgba(239, 68, 68, 0.14)',
            border: '1px solid rgba(239, 68, 68, 0.5)',
            fontFamily: DELTA_THEME.fontMono,
            fontSize: 24,
            color: '#FCA5A5',
            alignSelf: 'flex-start',
          }}
        >
          1 WIN + 1 LOSS AT 50% BET = −25% NET PENALTY
        </div>
      </div>
    </CameraFrame>
  );
};

// SCENE 4: Live Kelly Curve g(f) synced EXACTLY with left telemetry readout (0% -> 52%)
export const AnimatedCurveScene: React.FC<{ scene: SceneSpec; durationInFrames: number; compact?: boolean }> = ({
  scene,
  durationInFrames,
  compact = false,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const progress = Math.min(1, frame / Math.max(1, durationInFrames));
  const sweepProg = interpolate(progress, [0.05, 0.85], [0, 1], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
    easing: Easing.out(Easing.cubic),
  });

  const W = compact ? 920 : 1040;
  const H = compact ? 520 : 520;
  const padL = 86;
  const padR = 44;
  const padT = 44;
  const padB = 70;
  const plotW = W - padL - padR;
  const plotH = H - padT - padB;

  const fMin = 0;
  const fMax = 0.55;
  const gMin = -0.055;
  const gMax = 0.028;

  const xOf = (f: number) => padL + ((f - fMin) / (fMax - fMin)) * plotW;
  const yOf = (g: number) => padT + ((gMax - g) / (gMax - gMin)) * plotH;

  // Exact synchronized f value (0% -> 52%)
  const dotF = interpolate(sweepProg, [0, 1], [0.0, 0.52]);
  const dotG = kellyGrowth(dotF, 0.6);
  const dotPct = (Math.exp(dotG) - 1) * 100;
  const dotMedian100 = Math.exp(100 * dotG);

  // Pure declarative SVG curve drawn point-by-point up to dotF (ZERO strokeDashoffset!)
  const samples = 110;
  const curvePts: string[] = [];
  for (let i = 0; i <= samples; i++) {
    const f = (i / samples) * dotF;
    const g = Math.max(gMin, kellyGrowth(f, 0.6));
    curvePts.push(`${xOf(f).toFixed(1)},${yOf(g).toFixed(1)}`);
  }

  // Faint ghost reference curve for full range
  const ghostPts: string[] = [];
  for (let i = 0; i <= samples; i++) {
    const f = (i / samples) * fMax;
    const g = Math.max(gMin, kellyGrowth(f, 0.6));
    ghostPts.push(`${xOf(f).toFixed(1)},${yOf(g).toFixed(1)}`);
  }

  const dotColor = dotF >= 0.39 ? '#EF4444' : dotF >= 0.16 && dotF <= 0.25 ? DELTA_THEME.accentMint : DELTA_THEME.primarySky;
  const headerEnter = spring({ frame, fps, config: { damping: 18, stiffness: 120 } });

  const annotations = [
    { f: 0.1, label: 'Half Kelly (10%)', sub: '+1.52%/flip', color: DELTA_THEME.accentEmerald, showF: 0.1 },
    { f: 0.2, label: 'Peak (20%)', sub: '+2.03%/flip', color: DELTA_THEME.accentMint, showF: 0.2 },
    { f: 0.4, label: '2× Kelly Cliff (40%)', sub: '−0.24%/flip', color: '#F87171', showF: 0.4 },
    { f: 0.5, label: 'Ruin Trap (50%)', sub: '−3.34%/flip', color: '#EF4444', showF: 0.5 },
  ];

  return (
    <CameraFrame durationInFrames={durationInFrames}>
      <div
        style={{
          display: 'flex',
          flexDirection: compact ? 'column' : 'row',
          alignItems: 'center',
          justifyContent: 'space-between',
          width: '100%',
          height: '100%',
          padding: compact ? '330px 56px 510px' : '106px 76px 136px',
          gap: compact ? 28 : 48,
          boxSizing: 'border-box',
        }}
      >
        <div style={{ flex: '0 0 auto', width: compact ? '100%' : 520, transform: `translateY(${interpolate(headerEnter, [0, 1], [24, 0])}px)` }}>
          <div style={{ fontFamily: DELTA_THEME.fontMono, fontSize: 18, color: scene.accent_color, letterSpacing: 2, marginBottom: 12 }}>
            {scene.title.toUpperCase()}
          </div>
          <div style={{ fontFamily: DELTA_THEME.fontDisplay, fontSize: compact ? 58 : 66, fontWeight: 700, color: DELTA_THEME.textPrimary, lineHeight: 1.05, marginBottom: 16 }}>
            {scene.on_screen_metric || 'f* = 2p − 1 = 20%'}
          </div>
          <div style={{ fontFamily: DELTA_THEME.fontBody, fontSize: 22, lineHeight: 1.4, color: DELTA_THEME.textSecondary, marginBottom: 24 }}>
            {scene.on_screen_subtext}
          </div>

          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 14, padding: 18, borderRadius: 16, backgroundColor: 'rgba(15, 23, 42, 0.88)', border: `1px solid ${dotColor}66` }}>
            <div>
              <div style={{ fontFamily: DELTA_THEME.fontMono, fontSize: 13, color: DELTA_THEME.textMuted }}>BET FRACTION f</div>
              <div style={{ fontFamily: DELTA_THEME.fontDisplay, fontSize: 42, fontWeight: 800, color: dotColor }}>{(dotF * 100).toFixed(0)}%</div>
            </div>
            <div>
              <div style={{ fontFamily: DELTA_THEME.fontMono, fontSize: 13, color: DELTA_THEME.textMuted }}>GROWTH / FLIP</div>
              <div style={{ fontFamily: DELTA_THEME.fontDisplay, fontSize: 42, fontWeight: 800, color: dotPct >= 0 ? DELTA_THEME.accentMint : '#F87171' }}>
                {dotPct >= 0 ? '+' : ''}
                {dotPct.toFixed(2)}%
              </div>
            </div>
            <div style={{ gridColumn: '1 / -1', borderTop: `1px solid ${DELTA_THEME.gridLine}`, paddingTop: 10 }}>
              <div style={{ fontFamily: DELTA_THEME.fontMono, fontSize: 13, color: DELTA_THEME.textMuted }}>MEDIAN AFTER 100 FLIPS</div>
              <div style={{ fontFamily: DELTA_THEME.fontDisplay, fontSize: 36, fontWeight: 800, color: dotMedian100 >= 1 ? DELTA_THEME.textPrimary : '#F87171' }}>
                {dotMedian100.toFixed(2)}×
              </div>
            </div>
          </div>
        </div>

        <div style={{ backgroundColor: 'rgba(15, 23, 42, 0.88)', border: `1px solid ${DELTA_THEME.gridLine}`, borderRadius: 22, padding: 16, boxShadow: '0 24px 60px rgba(0,0,0,0.45)' }}>
          <svg width={W} height={H} viewBox={`0 0 ${W} ${H}`}>
            <rect x={padL} y={yOf(0)} width={plotW} height={yOf(gMin) - yOf(0)} fill="rgba(239, 68, 68, 0.09)" />
            <rect x={xOf(0.1)} y={padT} width={xOf(0.2) - xOf(0.1)} height={plotH} fill="rgba(16, 185, 129, 0.1)" />

            {[-0.04, -0.02, 0, 0.02].map((gv) => (
              <g key={gv}>
                <line x1={padL} y1={yOf(gv)} x2={W - padR} y2={yOf(gv)} stroke={gv === 0 ? '#64748B' : '#1E293B'} strokeWidth={gv === 0 ? 2 : 1} strokeDasharray={gv === 0 ? '8 6' : undefined} />
                <text x={padL - 12} y={yOf(gv) + 5} textAnchor="end" fill={DELTA_THEME.textMuted} fontSize={15} fontFamily={DELTA_THEME.fontMono}>
                  {(gv * 100).toFixed(0)}%
                </text>
              </g>
            ))}
            {[0, 0.1, 0.2, 0.3, 0.4, 0.5].map((fv) => (
              <g key={fv}>
                <line x1={xOf(fv)} y1={padT} x2={xOf(fv)} y2={H - padB} stroke="#1E293B" strokeWidth={1} />
                <text x={xOf(fv)} y={H - padB + 26} textAnchor="middle" fill={DELTA_THEME.textMuted} fontSize={15} fontFamily={DELTA_THEME.fontMono}>
                  {(fv * 100).toFixed(0)}%
                </text>
              </g>
            ))}

            {/* Ghost full curve */}
            <polyline fill="none" stroke="#334155" strokeWidth={2.5} strokeDasharray="6 6" points={ghostPts.join(' ')} />

            {/* Live animated Kelly curve */}
            <polyline fill="none" stroke={dotColor} strokeWidth={5.5} strokeLinecap="round" strokeLinejoin="round" points={curvePts.join(' ')} />

            {annotations.map((a) => {
              if (dotF < a.showF) return null;
              const cx = xOf(a.f);
              const cy = yOf(kellyGrowth(a.f, 0.6));
              const labelY = a.f >= 0.4 ? cy - 38 : cy - 36;
              return (
                <g key={a.f}>
                  <line x1={cx} y1={yOf(0)} x2={cx} y2={cy} stroke={a.color} strokeWidth={1.5} strokeDasharray="4 4" opacity={0.75} />
                  <circle cx={cx} cy={cy} r={7.5} fill={a.color} />
                  <text x={cx} y={labelY} textAnchor="middle" fill={a.color} fontSize={14} fontWeight={700} fontFamily={DELTA_THEME.fontMono}>
                    {a.label}
                  </text>
                  <text x={cx} y={labelY + 18} textAnchor="middle" fill={DELTA_THEME.textPrimary} fontSize={13} fontFamily={DELTA_THEME.fontMono}>
                    {a.sub}
                  </text>
                </g>
              );
            })}

            <circle cx={xOf(dotF)} cy={yOf(Math.max(gMin, dotG))} r={18} fill={dotColor} opacity={0.28} />
            <circle cx={xOf(dotF)} cy={yOf(Math.max(gMin, dotG))} r={8.5} fill="#FFFFFF" stroke={dotColor} strokeWidth={4} />
            <text x={padL + plotW / 2} y={H - 18} textAnchor="middle" fill={DELTA_THEME.textSecondary} fontSize={16} fontFamily={DELTA_THEME.fontMono}>
              BET FRACTION OF BANKROLL (f) — g(f) = 0.6·ln(1+f) + 0.4·ln(1−f)
            </text>
          </svg>
        </div>
      </div>
    </CameraFrame>
  );
};

// SCENE 5: Full Kelly (20% -> 7.49x) vs. Double Kelly (40% -> 0.78x) divergence chart + cliff callout
export const ComparisonChartScene: React.FC<{ scene: SceneSpec; durationInFrames: number; compact?: boolean }> = ({
  scene,
  durationInFrames,
  compact = false,
}) => {
  const frame = useCurrentFrame();
  const progress = Math.min(1, frame / Math.max(1, durationInFrames));
  const simStep = Math.min(
    100,
    Math.max(1, Math.floor(interpolate(progress, [0.04, 0.85], [1, 100], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' }))),
  );

  const W = compact ? 920 : 1080;
  const H = compact ? 500 : 500;
  const padL = 82;
  const padR = 54;
  const padT = 36;
  const padB = 64;
  const plotW = W - padL - padR;
  const plotH = H - padT - padB;

  const xOf = (s: number) => padL + (s / 100) * plotW;
  const yOf = (v: number) => padT + ((8.5 - Math.min(8.5, Math.max(0, v))) / 8.5) * plotH;

  const fkPts = Array.from({ length: simStep + 1 }, (_, i) => Math.exp(i * kellyGrowth(0.2, 0.6)));
  const hkPts = Array.from({ length: simStep + 1 }, (_, i) => Math.exp(i * kellyGrowth(0.1, 0.6)));
  const dkPts = Array.from({ length: simStep + 1 }, (_, i) => Math.exp(i * kellyGrowth(0.4, 0.6)));
  const toLine = (arr: number[]) => arr.map((v, i) => `${xOf(i).toFixed(1)},${yOf(v).toFixed(1)}`).join(' ');

  return (
    <CameraFrame durationInFrames={durationInFrames}>
      <div
        style={{
          display: 'flex',
          flexDirection: compact ? 'column' : 'row',
          alignItems: 'center',
          justifyContent: 'space-between',
          width: '100%',
          height: '100%',
          padding: compact ? '330px 56px 510px' : '106px 76px 136px',
          gap: compact ? 28 : 48,
          boxSizing: 'border-box',
        }}
      >
        <div style={{ flex: '0 0 auto', width: compact ? '100%' : 520 }}>
          <div style={{ fontFamily: DELTA_THEME.fontMono, fontSize: 18, color: DELTA_THEME.alertAmber, letterSpacing: 2, marginBottom: 12 }}>
            THE OVERBETTING CLIFF
          </div>
          <div style={{ fontFamily: DELTA_THEME.fontDisplay, fontSize: compact ? 54 : 68, fontWeight: 800, color: DELTA_THEME.textPrimary, lineHeight: 1.05, marginBottom: 16 }}>
            7.49× vs 0.78×
          </div>
          <div style={{ fontFamily: DELTA_THEME.fontBody, fontSize: 22, lineHeight: 1.4, color: DELTA_THEME.textSecondary, marginBottom: 24 }}>
            Betting twice the optimal size flips a winning edge into a shrinking balance.
          </div>

          <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
            <div style={{ padding: '12px 18px', borderRadius: 12, backgroundColor: 'rgba(16, 185, 129, 0.14)', border: '1px solid rgba(16, 185, 129, 0.5)', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
              <span style={{ fontFamily: DELTA_THEME.fontMono, fontSize: 16, color: DELTA_THEME.accentMint }}>20% FULL KELLY</span>
              <span style={{ fontFamily: DELTA_THEME.fontDisplay, fontSize: 32, fontWeight: 800, color: DELTA_THEME.accentMint }}>{fkPts[simStep].toFixed(2)}×</span>
            </div>
            <div style={{ padding: '12px 18px', borderRadius: 12, backgroundColor: 'rgba(56, 189, 248, 0.14)', border: '1px solid rgba(56, 189, 248, 0.4)', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
              <span style={{ fontFamily: DELTA_THEME.fontMono, fontSize: 16, color: DELTA_THEME.primarySky }}>10% HALF KELLY</span>
              <span style={{ fontFamily: DELTA_THEME.fontDisplay, fontSize: 32, fontWeight: 800, color: DELTA_THEME.primarySky }}>{hkPts[simStep].toFixed(2)}×</span>
            </div>
            <div style={{ padding: '12px 18px', borderRadius: 12, backgroundColor: 'rgba(239, 68, 68, 0.16)', border: '1px solid rgba(239, 68, 68, 0.55)', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
              <span style={{ fontFamily: DELTA_THEME.fontMono, fontSize: 16, color: '#FCA5A5' }}>40% DOUBLE KELLY</span>
              <span style={{ fontFamily: DELTA_THEME.fontDisplay, fontSize: 32, fontWeight: 800, color: '#F87171' }}>{dkPts[simStep].toFixed(2)}×</span>
            </div>
          </div>
        </div>

        <div style={{ backgroundColor: 'rgba(15, 23, 42, 0.88)', border: `1px solid ${DELTA_THEME.gridLine}`, borderRadius: 22, padding: 16 }}>
          <svg width={W} height={H} viewBox={`0 0 ${W} ${H}`}>
            <rect x={padL} y={yOf(1)} width={plotW} height={yOf(0) - yOf(1)} fill="rgba(239, 68, 68, 0.1)" />
            {[0, 1, 2, 4, 6, 8].map((v) => (
              <g key={v}>
                <line x1={padL} y1={yOf(v)} x2={W - padR} y2={yOf(v)} stroke={v === 1 ? '#64748B' : '#1E293B'} strokeWidth={v === 1 ? 2 : 1} strokeDasharray={v === 1 ? '8 6' : undefined} />
                <text x={padL - 12} y={yOf(v) + 5} textAnchor="end" fill={DELTA_THEME.textMuted} fontSize={15} fontFamily={DELTA_THEME.fontMono}>
                  {v}×
                </text>
              </g>
            ))}

            {/* Vertical divergence arrow near current step */}
            {simStep > 25 && (
              <g>
                <line x1={xOf(simStep)} y1={yOf(fkPts[simStep])} x2={xOf(simStep)} y2={yOf(dkPts[simStep])} stroke="#F59E0B" strokeWidth={2.5} strokeDasharray="5 5" />
                <rect x={xOf(simStep) - 82} y={(yOf(fkPts[simStep]) + yOf(dkPts[simStep])) / 2 - 20} width={164} height={40} rx={10} fill="rgba(7,13,25,0.92)" stroke="#F59E0B" strokeWidth={1.5} />
                <text x={xOf(simStep)} y={(yOf(fkPts[simStep]) + yOf(dkPts[simStep])) / 2 + 6} textAnchor="middle" fill="#FDE68A" fontSize={16} fontWeight={700} fontFamily={DELTA_THEME.fontMono}>
                  −90% CLIFF
                </text>
              </g>
            )}

            <polyline fill="none" stroke={DELTA_THEME.accentMint} strokeWidth={5.5} points={toLine(fkPts)} />
            <polyline fill="none" stroke={DELTA_THEME.primarySky} strokeWidth={4} points={toLine(hkPts)} />
            <polyline fill="none" stroke="#EF4444" strokeWidth={5.5} points={toLine(dkPts)} />

            <circle cx={xOf(simStep)} cy={yOf(fkPts[simStep])} r={8} fill={DELTA_THEME.accentMint} />
            <circle cx={xOf(simStep)} cy={yOf(hkPts[simStep])} r={6.5} fill={DELTA_THEME.primarySky} />
            <circle cx={xOf(simStep)} cy={yOf(dkPts[simStep])} r={8} fill="#EF4444" />

            <text x={padL + plotW / 2} y={H - 16} textAnchor="middle" fill={DELTA_THEME.textSecondary} fontSize={16} fontFamily={DELTA_THEME.fontMono}>
              FLIP #{simStep} / 100 — MEDIAN DIVERGENCE: FULL vs. HALF vs. DOUBLE KELLY
            </text>
          </svg>
        </div>
      </div>
    </CameraFrame>
  );
};

// SCENE 6: Full Kelly vs. Half Kelly Variance Fan / Band Comparison SVG
export const VarianceFanScene: React.FC<{ scene: SceneSpec; durationInFrames: number; compact?: boolean }> = ({
  scene,
  durationInFrames,
  compact = false,
}) => {
  const frame = useCurrentFrame();
  const progress = Math.min(1, frame / Math.max(1, durationInFrames));
  const simStep = Math.min(
    100,
    Math.max(2, Math.floor(interpolate(progress, [0.04, 0.85], [2, 100], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' }))),
  );

  const W = compact ? 920 : 940;
  const H = compact ? 500 : 500;
  const padL = 78;
  const padR = 40;
  const padT = 36;
  const padB = 62;
  const plotW = W - padL - padR;
  const plotH = H - padT - padB;

  const logMin = -0.5;
  const logMax = 1.65;
  const xOf = (s: number) => padL + (s / 100) * plotW;
  const yOf = (val: number) => {
    const lv = Math.max(logMin, Math.min(logMax, Math.log10(Math.max(0.25, val))));
    return padT + ((logMax - lv) / (logMax - logMin)) * plotH;
  };

  // ±1 std dev log-band around median for Full Kelly (20%) vs Half Kelly (10%)
  const sigmaLog = (f: number, n: number) => Math.sqrt(n * 0.6 * 0.4) * Math.log((1 + f) / (1 - f)) * 0.5;

  const buildBand = (f: number) => {
    const upper: string[] = [];
    const lower: string[] = [];
    const med: string[] = [];
    for (let i = 0; i <= simStep; i++) {
      const m = i * kellyGrowth(f, 0.6);
      const sd = sigmaLog(f, i);
      upper.push(`${xOf(i).toFixed(1)},${yOf(Math.exp(m + sd)).toFixed(1)}`);
      lower.unshift(`${xOf(i).toFixed(1)},${yOf(Math.exp(m - sd)).toFixed(1)}`);
      med.push(`${xOf(i).toFixed(1)},${yOf(Math.exp(m)).toFixed(1)}`);
    }
    return { poly: [...upper, ...lower].join(' '), med: med.join(' ') };
  };

  const fullBand = buildBand(0.2);
  const halfBand = buildBand(0.1);

  return (
    <CameraFrame durationInFrames={durationInFrames}>
      <div
        style={{
          display: 'flex',
          flexDirection: compact ? 'column' : 'row',
          alignItems: 'center',
          justifyContent: 'space-between',
          width: '100%',
          height: '100%',
          padding: compact ? '330px 56px 510px' : '106px 76px 136px',
          gap: compact ? 28 : 52,
          boxSizing: 'border-box',
        }}
      >
        <div style={{ flex: '0 0 auto', width: compact ? '100%' : 620 }}>
          <div style={{ fontFamily: DELTA_THEME.fontMono, fontSize: 18, color: DELTA_THEME.accentEmerald, letterSpacing: 2, marginBottom: 14 }}>
            {scene.title.toUpperCase()}
          </div>
          <div style={{ fontFamily: DELTA_THEME.fontDisplay, fontSize: compact ? 58 : 68, fontWeight: 800, color: DELTA_THEME.textPrimary, lineHeight: 1.04, marginBottom: 18 }}>
            75% Growth · 25% Variance
          </div>
          <div style={{ fontFamily: DELTA_THEME.fontBody, fontSize: 24, lineHeight: 1.4, color: DELTA_THEME.textSecondary, marginBottom: 26 }}>
            Half Kelly (10%) captures three-quarters of Full Kelly&apos;s growth rate with a fraction of the drawdown swings.
          </div>

          <div style={{ display: 'flex', gap: 14, flexWrap: 'wrap' }}>
            <div style={{ padding: '10px 16px', borderRadius: 10, backgroundColor: 'rgba(245, 158, 11, 0.14)', border: '1px solid rgba(245, 158, 11, 0.5)', fontFamily: DELTA_THEME.fontMono, fontSize: 16, color: '#FDE68A' }}>
              ■ 20% FULL KELLY (±1σ BAND)
            </div>
            <div style={{ padding: '10px 16px', borderRadius: 10, backgroundColor: 'rgba(16, 185, 129, 0.14)', border: '1px solid rgba(16, 185, 129, 0.5)', fontFamily: DELTA_THEME.fontMono, fontSize: 16, color: DELTA_THEME.accentMint }}>
              ■ 10% HALF KELLY (±1σ BAND)
            </div>
          </div>

          {scene.source_citation && (
            <div style={{ marginTop: 22, fontFamily: DELTA_THEME.fontMono, fontSize: 16, color: DELTA_THEME.textMuted }}>
              Source: {scene.source_citation}
            </div>
          )}
        </div>

        <div style={{ backgroundColor: 'rgba(15, 23, 42, 0.88)', border: `1px solid ${DELTA_THEME.gridLine}`, borderRadius: 22, padding: 16 }}>
          <svg width={W} height={H} viewBox={`0 0 ${W} ${H}`}>
            {[0.5, 1, 2, 5, 10, 25].map((v) => (
              <g key={v}>
                <line x1={padL} y1={yOf(v)} x2={W - padR} y2={yOf(v)} stroke={v === 1 ? '#64748B' : '#1E293B'} strokeWidth={v === 1 ? 2 : 1} strokeDasharray={v === 1 ? '8 6' : undefined} />
                <text x={padL - 12} y={yOf(v) + 5} textAnchor="end" fill={DELTA_THEME.textMuted} fontSize={15} fontFamily={DELTA_THEME.fontMono}>
                  {v}×
                </text>
              </g>
            ))}

            {/* Wide Full Kelly Variance Band */}
            <polygon points={fullBand.poly} fill="rgba(245, 158, 11, 0.18)" stroke="rgba(245, 158, 11, 0.45)" strokeWidth={1.5} />
            {/* Tight Half Kelly Variance Band */}
            <polygon points={halfBand.poly} fill="rgba(16, 185, 129, 0.28)" stroke="rgba(16, 185, 129, 0.7)" strokeWidth={1.5} />

            {/* Medians */}
            <polyline fill="none" stroke={DELTA_THEME.alertAmber} strokeWidth={4} strokeDasharray="8 5" points={fullBand.med} />
            <polyline fill="none" stroke={DELTA_THEME.accentMint} strokeWidth={5} points={halfBand.med} />

            <text x={padL + plotW / 2} y={H - 16} textAnchor="middle" fill={DELTA_THEME.textSecondary} fontSize={16} fontFamily={DELTA_THEME.fontMono}>
              FLIP #{simStep} / 100 — FULL KELLY vs. HALF KELLY VARIANCE FAN (LOG)
            </text>
          </svg>
        </div>
      </div>
    </CameraFrame>
  );
};
