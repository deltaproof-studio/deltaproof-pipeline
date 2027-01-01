import React from 'react';
import { Easing, interpolate, spring, useCurrentFrame, useVideoConfig } from 'remotion';
import { DELTA_THEME } from '../theme';
import type { SceneSpec } from '../compositions/DeltaProofEpisode';

const kellyGrowth = (f: number, p = 0.6) => {
  const q = 1 - p;
  if (f <= 0) return 0;
  if (f >= 1) return -1;
  return p * Math.log(1 + f) + q * Math.log(1 - f);
};

// Deterministic PRNG (Mulberry32) so every cloud render produces identical paths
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

const KEL_PATHS_20 = simulatePaths(0.2, 12, 100, 104729);
const KEL_PATHS_50 = simulatePaths(0.5, 12, 100, 224737);

export const AnimatedCurveScene: React.FC<{ scene: SceneSpec; durationInFrames: number; compact?: boolean }> = ({
  scene,
  durationInFrames,
  compact = false,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const progress = Math.min(1, frame / Math.max(1, durationInFrames));
  const drawProg = interpolate(progress, [0.06, 0.72], [0, 1], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
    easing: Easing.out(Easing.cubic),
  });

  const W = compact ? 920 : 1080;
  const H = compact ? 560 : 540;
  const padL = 88;
  const padR = 44;
  const padT = 44;
  const padB = 72;
  const plotW = W - padL - padR;
  const plotH = H - padT - padB;

  const fMin = 0;
  const fMax = 0.56;
  const gMin = -0.055;
  const gMax = 0.028;

  const xOf = (f: number) => padL + ((f - fMin) / (fMax - fMin)) * plotW;
  const yOf = (g: number) => padT + ((gMax - g) / (gMax - gMin)) * plotH;

  const steps = 112;
  const points: string[] = [];
  for (let i = 0; i <= steps; i++) {
    const f = fMin + (i / steps) * fMax;
    const g = Math.max(gMin, kellyGrowth(f, 0.6));
    points.push(`${i === 0 ? 'M' : 'L'} ${xOf(f).toFixed(1)} ${yOf(g).toFixed(1)}`);
  }
  const fullPath = points.join(' ');
  const totalLen = 1900;

  const dotF = interpolate(drawProg, [0, 1], [0.0, 0.52]);
  const dotG = kellyGrowth(dotF, 0.6);
  const dotPct = (Math.exp(dotG) - 1) * 100;
  const dotMedian100 = Math.exp(100 * dotG);

  const annotations = [
    { f: 0.1, label: 'Half Kelly (10%)', sub: '+1.52%/flip', color: DELTA_THEME.accentEmerald, showAt: 0.22 },
    { f: 0.2, label: 'Full Kelly Peak (20%)', sub: '+2.03%/flip', color: DELTA_THEME.primarySky, showAt: 0.36 },
    { f: 0.4, label: '2× Kelly Cliff (40%)', sub: '−0.24%/flip', color: DELTA_THEME.alertAmber, showAt: 0.56 },
    { f: 0.5, label: 'Ruin Trap (50%)', sub: '−3.34%/flip', color: '#EF4444', showAt: 0.72 },
  ];

  const headerEnter = spring({ frame, fps, config: { damping: 18, stiffness: 120 } });

  return (
    <div
      style={{
        display: 'flex',
        flexDirection: compact ? 'column' : 'row',
        alignItems: 'center',
        justifyContent: 'space-between',
        width: '100%',
        height: '100%',
        padding: compact ? '160px 60px 210px' : '110px 80px 130px',
        gap: compact ? 34 : 56,
        boxSizing: 'border-box',
      }}
    >
      <div style={{ width: compact ? '100%' : 500, transform: `translateY(${interpolate(headerEnter, [0, 1], [28, 0])}px)` }}>
        <div style={{ fontFamily: DELTA_THEME.fontMono, fontSize: 18, color: scene.accent_color, letterSpacing: 2, marginBottom: 14 }}>
          {scene.title.toUpperCase()}
        </div>
        <div style={{ fontFamily: DELTA_THEME.fontDisplay, fontSize: compact ? 64 : 68, fontWeight: 700, color: DELTA_THEME.textPrimary, lineHeight: 1.05, marginBottom: 18 }}>
          {scene.on_screen_metric || 'f* = 2p − 1'}
        </div>
        <div style={{ fontFamily: DELTA_THEME.fontBody, fontSize: compact ? 24 : 24, lineHeight: 1.4, color: DELTA_THEME.textSecondary, marginBottom: 28 }}>
          {scene.on_screen_subtext}
        </div>

        {/* Live Telemetry Readout */}
        <div
          style={{
            display: 'grid',
            gridTemplateColumns: '1fr 1fr',
            gap: 14,
            padding: 18,
            borderRadius: 16,
            backgroundColor: 'rgba(15, 23, 42, 0.85)',
            border: `1px solid ${DELTA_THEME.gridLine}`,
          }}
        >
          <div>
            <div style={{ fontFamily: DELTA_THEME.fontMono, fontSize: 13, color: DELTA_THEME.textMuted }}>BET FRACTION f</div>
            <div style={{ fontFamily: DELTA_THEME.fontDisplay, fontSize: 38, fontWeight: 700, color: DELTA_THEME.primarySky }}>
              {(dotF * 100).toFixed(0)}%
            </div>
          </div>
          <div>
            <div style={{ fontFamily: DELTA_THEME.fontMono, fontSize: 13, color: DELTA_THEME.textMuted }}>GROWTH / FLIP</div>
            <div
              style={{
                fontFamily: DELTA_THEME.fontDisplay,
                fontSize: 38,
                fontWeight: 700,
                color: dotPct >= 0 ? DELTA_THEME.accentMint : '#F87171',
              }}
            >
              {dotPct >= 0 ? '+' : ''}
              {dotPct.toFixed(2)}%
            </div>
          </div>
          <div style={{ gridColumn: '1 / -1', borderTop: `1px solid ${DELTA_THEME.gridLine}`, paddingTop: 10 }}>
            <div style={{ fontFamily: DELTA_THEME.fontMono, fontSize: 13, color: DELTA_THEME.textMuted }}>MEDIAN AFTER 100 FLIPS</div>
            <div style={{ fontFamily: DELTA_THEME.fontDisplay, fontSize: 34, fontWeight: 700, color: dotMedian100 >= 1 ? DELTA_THEME.textPrimary : '#F87171' }}>
              {dotMedian100.toFixed(2)}×
            </div>
          </div>
        </div>
      </div>

      {/* SVG Curve Plotter */}
      <div
        style={{
          backgroundColor: 'rgba(15, 23, 42, 0.82)',
          border: `1px solid ${DELTA_THEME.gridLine}`,
          borderRadius: 22,
          padding: 16,
          boxShadow: '0 24px 60px rgba(0, 0, 0, 0.45)',
        }}
      >
        <svg width={W} height={H} viewBox={`0 0 ${W} ${H}`}>
          {/* Negative growth cliff zone */}
          <rect x={padL} y={yOf(0)} width={plotW} height={yOf(gMin) - yOf(0)} fill="rgba(239, 68, 68, 0.08)" />
          {/* Half-to-Full Kelly optimal band */}
          <rect x={xOf(0.1)} y={padT} width={xOf(0.2) - xOf(0.1)} height={plotH} fill="rgba(16, 185, 129, 0.09)" />

          {/* Gridlines */}
          {[-0.04, -0.02, 0, 0.02].map((gv) => (
            <g key={gv}>
              <line
                x1={padL}
                y1={yOf(gv)}
                x2={W - padR}
                y2={yOf(gv)}
                stroke={gv === 0 ? '#64748B' : '#1E293B'}
                strokeWidth={gv === 0 ? 2 : 1}
                strokeDasharray={gv === 0 ? '8 6' : undefined}
              />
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

          {/* Axis label */}
          <text x={padL + plotW / 2} y={H - 18} textAnchor="middle" fill={DELTA_THEME.textSecondary} fontSize={16} fontFamily={DELTA_THEME.fontMono}>
            BET FRACTION OF BANKROLL (f)
          </text>

          {/* Animated Kelly Curve */}
          <path
            d={fullPath}
            fill="none"
            stroke={DELTA_THEME.primarySky}
            strokeWidth={5}
            strokeLinecap="round"
            strokeDasharray={totalLen}
            strokeDashoffset={totalLen * (1 - drawProg)}
          />

          {/* Annotations */}
          {annotations.map((a) => {
            const local = interpolate(progress, [a.showAt, a.showAt + 0.08], [0, 1], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' });
            if (local <= 0) return null;
            const cx = xOf(a.f);
            const cy = yOf(kellyGrowth(a.f, 0.6));
            const labelY = a.f >= 0.4 ? cy - 42 : cy - 38;
            return (
              <g key={a.f} opacity={local}>
                <line x1={cx} y1={yOf(0)} x2={cx} y2={cy} stroke={a.color} strokeWidth={1.5} strokeDasharray="4 4" opacity={0.7} />
                <circle cx={cx} cy={cy} r={8} fill={a.color} />
                <text x={cx} y={labelY} textAnchor="middle" fill={a.color} fontSize={15} fontWeight={700} fontFamily={DELTA_THEME.fontMono}>
                  {a.label}
                </text>
                <text x={cx} y={labelY + 18} textAnchor="middle" fill={DELTA_THEME.textPrimary} fontSize={14} fontFamily={DELTA_THEME.fontMono}>
                  {a.sub}
                </text>
              </g>
            );
          })}

          {/* Moving Dot Tracker */}
          <circle cx={xOf(dotF)} cy={yOf(Math.max(gMin, dotG))} r={16} fill={dotG >= 0 ? DELTA_THEME.primarySky : '#EF4444'} opacity={0.25} />
          <circle cx={xOf(dotF)} cy={yOf(Math.max(gMin, dotG))} r={8} fill="#FFFFFF" stroke={dotG >= 0 ? DELTA_THEME.primarySky : '#EF4444'} strokeWidth={4} />
        </svg>
      </div>
    </div>
  );
};

export const MonteCarloPathsScene: React.FC<{ scene: SceneSpec; durationInFrames: number; compact?: boolean }> = ({
  scene,
  durationInFrames,
  compact = false,
}) => {
  const frame = useCurrentFrame();
  const progress = Math.min(1, frame / Math.max(1, durationInFrames));
  const simStep = Math.min(100, Math.floor(interpolate(progress, [0.05, 0.85], [0, 100], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' })));

  const W = compact ? 920 : 1080;
  const H = compact ? 540 : 540;
  const padL = 82;
  const padR = 40;
  const padT = 36;
  const padB = 64;
  const plotW = W - padL - padR;
  const plotH = H - padT - padB;

  const logMin = -2.2; // ~0.006x
  const logMax = 1.6;  // ~40x
  const xOf = (s: number) => padL + (s / 100) * plotW;
  const yOf = (val: number) => {
    const lv = Math.max(logMin, Math.min(logMax, Math.log10(Math.max(0.001, val))));
    return padT + ((logMax - lv) / (logMax - logMin)) * plotH;
  };

  const toPolyline = (pts: number[]) =>
    pts
      .slice(0, simStep + 1)
      .map((v, idx) => `${xOf(idx).toFixed(1)},${yOf(v).toFixed(1)}`)
      .join(' ');

  const med20Pts = Array.from({ length: 101 }, (_, i) => Math.exp(i * kellyGrowth(0.2, 0.6)));
  const med50Pts = Array.from({ length: 101 }, (_, i) => Math.exp(i * kellyGrowth(0.5, 0.6)));

  return (
    <div
      style={{
        display: 'flex',
        flexDirection: compact ? 'column' : 'row',
        alignItems: 'center',
        justifyContent: 'space-between',
        width: '100%',
        height: '100%',
        padding: compact ? '160px 60px 210px' : '110px 80px 130px',
        gap: compact ? 30 : 56,
        boxSizing: 'border-box',
      }}
    >
      <div style={{ width: compact ? '100%' : 480 }}>
        <div style={{ fontFamily: DELTA_THEME.fontMono, fontSize: 18, color: scene.accent_color, letterSpacing: 2, marginBottom: 14 }}>
          MONTE CARLO • 100 FLIPS
        </div>
        <div style={{ fontFamily: DELTA_THEME.fontDisplay, fontSize: compact ? 58 : 66, fontWeight: 700, color: DELTA_THEME.textPrimary, lineHeight: 1.04, marginBottom: 18 }}>
          {scene.on_screen_metric || '24 Paths Diverge'}
        </div>
        <div style={{ fontFamily: DELTA_THEME.fontBody, fontSize: 24, lineHeight: 1.4, color: DELTA_THEME.textSecondary, marginBottom: 26 }}>
          {scene.on_screen_subtext}
        </div>

        <div style={{ display: 'flex', flexDirection: 'column', gap: 14 }}>
          <div style={{ padding: '14px 20px', borderRadius: 14, backgroundColor: 'rgba(16, 185, 129, 0.14)', border: '1px solid rgba(16, 185, 129, 0.4)' }}>
            <div style={{ fontFamily: DELTA_THEME.fontMono, fontSize: 14, color: DELTA_THEME.accentMint }}>20% FULL KELLY MEDIAN (FLIP {simStep})</div>
            <div style={{ fontFamily: DELTA_THEME.fontDisplay, fontSize: 40, fontWeight: 700, color: DELTA_THEME.textPrimary }}>
              {med20Pts[simStep].toFixed(2)}×
            </div>
          </div>
          <div style={{ padding: '14px 20px', borderRadius: 14, backgroundColor: 'rgba(239, 68, 68, 0.14)', border: '1px solid rgba(239, 68, 68, 0.4)' }}>
            <div style={{ fontFamily: DELTA_THEME.fontMono, fontSize: 14, color: '#F87171' }}>50% OVERBET MEDIAN (FLIP {simStep})</div>
            <div style={{ fontFamily: DELTA_THEME.fontDisplay, fontSize: 40, fontWeight: 700, color: '#FCA5A5' }}>
              {med50Pts[simStep].toFixed(2)}×
            </div>
          </div>
        </div>
      </div>

      <div style={{ backgroundColor: 'rgba(15, 23, 42, 0.84)', border: `1px solid ${DELTA_THEME.gridLine}`, borderRadius: 22, padding: 16 }}>
        <svg width={W} height={H} viewBox={`0 0 ${W} ${H}`}>
          <rect x={padL} y={yOf(1)} width={plotW} height={yOf(0.006) - yOf(1)} fill="rgba(239, 68, 68, 0.08)" />
          {[0.01, 0.1, 1, 10].map((v) => (
            <g key={v}>
              <line x1={padL} y1={yOf(v)} x2={W - padR} y2={yOf(v)} stroke={v === 1 ? '#64748B' : '#1E293B'} strokeWidth={v === 1 ? 2 : 1} strokeDasharray={v === 1 ? '8 6' : undefined} />
              <text x={padL - 12} y={yOf(v) + 5} textAnchor="end" fill={DELTA_THEME.textMuted} fontSize={15} fontFamily={DELTA_THEME.fontMono}>
                {v}×
              </text>
            </g>
          ))}

          {KEL_PATHS_50.map((p, idx) => (
            <polyline key={`r-${idx}`} fill="none" stroke="#EF4444" strokeWidth={1.6} opacity={0.28} points={toPolyline(p)} />
          ))}
          {KEL_PATHS_20.map((p, idx) => (
            <polyline key={`g-${idx}`} fill="none" stroke={DELTA_THEME.accentEmerald} strokeWidth={1.8} opacity={0.34} points={toPolyline(p)} />
          ))}

          <polyline fill="none" stroke={DELTA_THEME.accentMint} strokeWidth={5} points={toPolyline(med20Pts)} />
          <polyline fill="none" stroke="#F87171" strokeWidth={5} points={toPolyline(med50Pts)} />

          <circle cx={xOf(simStep)} cy={yOf(med20Pts[simStep])} r={8} fill={DELTA_THEME.accentMint} />
          <circle cx={xOf(simStep)} cy={yOf(med50Pts[simStep])} r={8} fill="#F87171" />

          <text x={padL + plotW / 2} y={H - 16} textAnchor="middle" fill={DELTA_THEME.textSecondary} fontSize={16} fontFamily={DELTA_THEME.fontMono}>
            COIN FLIP #{simStep} / 100 (LOG SCALE)
          </text>
        </svg>
      </div>
    </div>
  );
};

export const StepMathScene: React.FC<{ scene: SceneSpec; durationInFrames: number; compact?: boolean }> = ({
  scene,
  durationInFrames,
  compact = false,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const points = scene.data_points && scene.data_points.length > 0
    ? scene.data_points
    : [
        { label: 'Start Balance', value: 100, unit: '$' },
        { label: 'After 1 Win (+50%)', value: 150, unit: '$' },
        { label: 'After 1 Loss (−50%)', value: 75, unit: '$' },
      ];
  const maxVal = Math.max(...points.map((p) => Math.abs(p.value)), 1);

  return (
    <div
      style={{
        display: 'flex',
        flexDirection: 'column',
        justifyContent: 'center',
        width: '100%',
        height: '100%',
        padding: compact ? '180px 64px 210px' : '110px 120px 140px',
        boxSizing: 'border-box',
      }}
    >
      <div style={{ fontFamily: DELTA_THEME.fontMono, fontSize: 18, color: scene.accent_color, letterSpacing: 2, marginBottom: 12 }}>
        {scene.title.toUpperCase()}
      </div>
      <div style={{ fontFamily: DELTA_THEME.fontDisplay, fontSize: compact ? 58 : 74, fontWeight: 700, color: DELTA_THEME.textPrimary, marginBottom: 38 }}>
        {scene.on_screen_metric}
      </div>

      <div style={{ display: 'flex', flexDirection: 'column', gap: 26, maxWidth: compact ? '100%' : 1280 }}>
        {points.map((pt, idx) => {
          const delay = Math.floor((idx * durationInFrames) / (points.length + 1));
          const anim = spring({ frame: Math.max(0, frame - delay), fps, config: { damping: 16, stiffness: 110 } });
          const shown = interpolate(anim, [0, 1], [0, pt.value]);
          const widthPct = Math.min(100, (Math.abs(shown) / maxVal) * 100);
          const color =
            idx === 0 ? DELTA_THEME.primaryCobalt : pt.value >= points[0].value ? DELTA_THEME.accentEmerald : '#EF4444';

          return (
            <div key={pt.label} style={{ opacity: frame >= delay ? 1 : 0.15, transform: `translateX(${interpolate(anim, [0, 1], [-30, 0])}px)` }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 8, alignItems: 'baseline' }}>
                <span style={{ fontFamily: DELTA_THEME.fontMono, fontSize: 22, color: DELTA_THEME.textSecondary }}>{pt.label}</span>
                <span style={{ fontFamily: DELTA_THEME.fontDisplay, fontSize: 38, fontWeight: 700, color }}>
                  {pt.unit === '$' ? `$${shown.toFixed(0)}` : `${shown.toFixed(2)}${pt.unit || ''}`}
                </span>
              </div>
              <div style={{ height: 42, borderRadius: 12, backgroundColor: 'rgba(15, 23, 42, 0.9)', border: `1px solid ${DELTA_THEME.gridLine}`, overflow: 'hidden' }}>
                <div style={{ height: '100%', width: `${widthPct}%`, borderRadius: 12, background: `linear-gradient(90deg, ${color}BB, ${color})` }} />
              </div>
            </div>
          );
        })}
      </div>

      <div style={{ marginTop: 34, fontFamily: DELTA_THEME.fontBody, fontSize: 26, color: DELTA_THEME.textSecondary }}>
        {scene.on_screen_subtext}
      </div>
    </div>
  );
};

export const ComparisonChartScene: React.FC<{ scene: SceneSpec; durationInFrames: number; compact?: boolean }> = ({
  scene,
  durationInFrames,
  compact = false,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const points = scene.data_points || [];
  const maxAbs = Math.max(...points.map((p) => Math.abs(p.value)), 1);
  const peakVal = Math.max(...points.map((p) => p.value));

  return (
    <div
      style={{
        display: 'flex',
        flexDirection: 'column',
        justifyContent: 'center',
        width: '100%',
        height: '100%',
        padding: compact ? '170px 64px 210px' : '110px 110px 140px',
        boxSizing: 'border-box',
      }}
    >
      <div style={{ fontFamily: DELTA_THEME.fontMono, fontSize: 18, color: scene.accent_color, letterSpacing: 2, marginBottom: 10 }}>
        {scene.title.toUpperCase()}
      </div>
      <div style={{ fontFamily: DELTA_THEME.fontDisplay, fontSize: compact ? 54 : 68, fontWeight: 700, color: DELTA_THEME.textPrimary, marginBottom: 12 }}>
        {scene.on_screen_metric}
      </div>
      <div style={{ fontFamily: DELTA_THEME.fontBody, fontSize: 24, color: DELTA_THEME.textSecondary, marginBottom: 38 }}>
        {scene.on_screen_subtext}
      </div>

      <div style={{ display: 'flex', alignItems: 'flex-end', justifyContent: 'space-between', gap: 22, height: compact ? 420 : 380, paddingTop: 20 }}>
        {points.map((pt, idx) => {
          const delay = Math.floor((idx * Math.min(durationInFrames * 0.55, 180)) / Math.max(1, points.length));
          const grow = spring({ frame: Math.max(0, frame - delay), fps, config: { damping: 15, stiffness: 110 } });
          const shownVal = interpolate(grow, [0, 1], [0, pt.value]);
          const hPct = Math.max(4, (Math.abs(shownVal) / maxAbs) * 100);
          const isPeak = pt.value === peakVal;
          const color = pt.value < 1 ? '#EF4444' : isPeak ? DELTA_THEME.accentEmerald : DELTA_THEME.primaryCobalt;

          return (
            <div key={pt.label} style={{ flex: 1, display: 'flex', flexDirection: 'column', alignItems: 'center', height: '100%', justifyContent: 'flex-end' }}>
              <div style={{ fontFamily: DELTA_THEME.fontDisplay, fontSize: compact ? 28 : 34, fontWeight: 700, color, marginBottom: 10 }}>
                {shownVal.toFixed(pt.value < 1 && pt.value > 0 ? 2 : 1)}
                {pt.unit || ''}
              </div>
              <div
                style={{
                  width: '100%',
                  maxWidth: 160,
                  height: `${hPct * 0.78}%`,
                  borderRadius: '14px 14px 6px 6px',
                  background: `linear-gradient(180deg, ${color}, ${color}55)`,
                  border: `1px solid ${color}`,
                  boxShadow: isPeak ? `0 0 32px ${color}55` : 'none',
                }}
              />
              <div style={{ marginTop: 14, fontFamily: DELTA_THEME.fontMono, fontSize: compact ? 15 : 17, color: DELTA_THEME.textSecondary, textAlign: 'center' }}>
                {pt.label}
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
};

export const HeroMetricScene: React.FC<{ scene: SceneSpec; durationInFrames: number; compact?: boolean }> = ({
  scene,
  durationInFrames,
  compact = false,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const enter = spring({ frame, fps, config: { damping: 16, stiffness: 120 } });
  const ringProg = interpolate(frame, [0, Math.max(30, durationInFrames * 0.55)], [0, 1], {
    extrapolateRight: 'clamp',
    easing: Easing.out(Easing.cubic),
  });
  const radius = compact ? 160 : 185;
  const circ = 2 * Math.PI * radius;

  return (
    <div
      style={{
        display: 'flex',
        flexDirection: compact ? 'column' : 'row',
        alignItems: 'center',
        justifyContent: 'space-between',
        width: '100%',
        height: '100%',
        padding: compact ? '180px 64px 210px' : '120px 110px 140px',
        gap: compact ? 44 : 80,
        boxSizing: 'border-box',
      }}
    >
      <div style={{ flex: 1, transform: `translateY(${interpolate(enter, [0, 1], [32, 0])}px)` }}>
        <div style={{ fontFamily: DELTA_THEME.fontMono, fontSize: 20, color: scene.accent_color, letterSpacing: 2, marginBottom: 16 }}>
          {scene.title.toUpperCase()}
        </div>
        <div style={{ fontFamily: DELTA_THEME.fontDisplay, fontSize: compact ? 96 : 126, fontWeight: 700, color: DELTA_THEME.textPrimary, lineHeight: 1.0, letterSpacing: -3, marginBottom: 24 }}>
          {scene.on_screen_metric}
        </div>
        <div style={{ fontFamily: DELTA_THEME.fontBody, fontSize: compact ? 30 : 32, lineHeight: 1.38, color: DELTA_THEME.textSecondary, maxWidth: 780 }}>
          {scene.on_screen_subtext}
        </div>
        {scene.source_citation && (
          <div style={{ marginTop: 28, fontFamily: DELTA_THEME.fontMono, fontSize: 17, color: DELTA_THEME.textMuted }}>
            Source: {scene.source_citation}
          </div>
        )}
      </div>

      {/* Animated Radial Gauge Visual */}
      <svg width={radius * 2 + 44} height={radius * 2 + 44} viewBox={`0 0 ${radius * 2 + 44} ${radius * 2 + 44}`}>
        <circle cx={radius + 22} cy={radius + 22} r={radius} fill="none" stroke="rgba(30, 41, 59, 0.9)" strokeWidth={24} />
        <circle
          cx={radius + 22}
          cy={radius + 22}
          r={radius}
          fill="none"
          stroke={scene.accent_color}
          strokeWidth={24}
          strokeLinecap="round"
          strokeDasharray={circ}
          strokeDashoffset={circ * (1 - 0.75 * ringProg)}
          transform={`rotate(-90 ${radius + 22} ${radius + 22})`}
        />
        <text x={radius + 22} y={radius + 16} textAnchor="middle" fill={DELTA_THEME.textPrimary} fontSize={44} fontWeight={700} fontFamily={DELTA_THEME.fontDisplay}>
          {scene.id.startsWith('s1') ? 'p = 60%' : 'f* = 20%'}
        </text>
        <text x={radius + 22} y={radius + 54} textAnchor="middle" fill={scene.accent_color} fontSize={18} fontFamily={DELTA_THEME.fontMono}>
          {scene.id.startsWith('s1') ? '+20% EV / FLIP' : 'HALF = 10%'}
        </text>
      </svg>
    </div>
  );
};
