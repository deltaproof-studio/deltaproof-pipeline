import React from 'react';
import { AbsoluteFill, interpolate, spring, useCurrentFrame, useVideoConfig } from 'remotion';
import { DELTA_THEME } from '../theme';

export const DeltaProofLogo: React.FC<{ size?: number }> = ({ size = 44 }) => (
  <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 800" width={size} height={size}>
    <defs>
      <linearGradient id="dpDeltaGrad" x1="0%" y1="100%" x2="100%" y2="0%">
        <stop offset="0%" stopColor="#2563EB" />
        <stop offset="55%" stopColor="#3B82F6" />
        <stop offset="100%" stopColor="#38BDF8" />
      </linearGradient>
      <linearGradient id="dpProofGrad" x1="0%" y1="100%" x2="100%" y2="0%">
        <stop offset="0%" stopColor="#059669" />
        <stop offset="100%" stopColor="#34D399" />
      </linearGradient>
    </defs>
    <line x1="400" y1="190" x2="400" y2="574" stroke="#94A3B8" strokeOpacity="0.24" strokeWidth="3.5" strokeDasharray="14 12" />
    <line x1="270" y1="446" x2="530" y2="446" stroke="#94A3B8" strokeOpacity="0.18" strokeWidth="2.5" />
    <polygon points="400,168 618,582 182,582" fill="rgba(37,99,235,0.10)" stroke="url(#dpDeltaGrad)" strokeWidth="34" strokeLinejoin="round" />
    <path d="M 254,536 C 356,526 410,405 514,296" fill="none" stroke="url(#dpProofGrad)" strokeWidth="28" strokeLinecap="round" />
    <circle cx="514" cy="296" r="23" fill="#34D399" />
    <circle cx="514" cy="296" r="10.5" fill="#070D19" />
    <circle cx="400" cy="168" r="11" fill="#7DD3FC" />
    <circle cx="254" cy="536" r="10" fill="#10B981" />
  </svg>
);

export const ParallaxGrid: React.FC<{ accentColor?: string; gridSize?: number }> = ({
  accentColor = DELTA_THEME.primaryCobalt,
  gridSize = 64,
}) => {
  const frame = useCurrentFrame();
  const offsetX = (frame * 0.45) % gridSize;
  const offsetY = (frame * 0.25) % gridSize;
  const pulse = 0.14 + 0.04 * Math.sin(frame * 0.04);

  return (
    <AbsoluteFill style={{ backgroundColor: DELTA_THEME.bgObsidian, overflow: 'hidden' }}>
      <div
        style={{
          position: 'absolute',
          inset: -gridSize,
          backgroundImage: `linear-gradient(${DELTA_THEME.gridLine} 1px, transparent 1px), linear-gradient(90deg, ${DELTA_THEME.gridLine} 1px, transparent 1px)`,
          backgroundSize: `${gridSize}px ${gridSize}px`,
          transform: `translate(${offsetX}px, ${offsetY}px)`,
          opacity: 0.72,
        }}
      />
      <div
        style={{
          position: 'absolute',
          width: 1100,
          height: 1100,
          borderRadius: '50%',
          top: -320,
          right: -240,
          background: `radial-gradient(circle, ${accentColor} 0%, transparent 68%)`,
          opacity: pulse,
          filter: 'blur(40px)',
        }}
      />
      <div
        style={{
          position: 'absolute',
          width: 900,
          height: 900,
          borderRadius: '50%',
          bottom: -360,
          left: -200,
          background: `radial-gradient(circle, ${DELTA_THEME.primaryCobalt} 0%, transparent 70%)`,
          opacity: 0.1,
          filter: 'blur(45px)',
        }}
      />
    </AbsoluteFill>
  );
};

export const WatermarkChrome: React.FC<{
  sceneIndex: number;
  totalScenes: number;
  sceneTitle: string;
  accentColor: string;
  globalProgress: number;
}> = ({ sceneIndex, totalScenes, sceneTitle, accentColor, globalProgress }) => {
  return (
    <div style={{ position: 'absolute', inset: 0, zIndex: 5, pointerEvents: 'none' }}>
      <div
        style={{
          position: 'absolute',
          top: 34,
          left: 60,
          display: 'flex',
          alignItems: 'center',
          gap: 14,
          padding: '8px 18px',
          borderRadius: 999,
          backgroundColor: 'rgba(15, 23, 42, 0.78)',
          border: `1px solid ${DELTA_THEME.gridLine}`,
          fontFamily: DELTA_THEME.fontMono,
          fontSize: 17,
          letterSpacing: 1.5,
          textTransform: 'uppercase',
          color: DELTA_THEME.textSecondary,
        }}
      >
        <span style={{ width: 9, height: 9, borderRadius: '50%', backgroundColor: accentColor }} />
        <span style={{ color: accentColor, fontWeight: 700 }}>
          {String(sceneIndex + 1).padStart(2, '0')} / {String(totalScenes).padStart(2, '0')}
        </span>
        <span style={{ color: DELTA_THEME.textMuted }}>•</span>
        <span>{sceneTitle}</span>
      </div>

      <div
        style={{
          position: 'absolute',
          top: 30,
          right: 60,
          display: 'flex',
          alignItems: 'center',
          gap: 10,
          padding: '6px 16px 6px 10px',
          borderRadius: 999,
          backgroundColor: 'rgba(15, 23, 42, 0.78)',
          border: `1px solid ${DELTA_THEME.gridLine}`,
          fontFamily: DELTA_THEME.fontDisplay,
          fontSize: 18,
          fontWeight: 700,
          color: DELTA_THEME.textPrimary,
          letterSpacing: 0.5,
        }}
      >
        <DeltaProofLogo size={32} />
        <span>DeltaProof</span>
      </div>

      <div
        style={{
          position: 'absolute',
          bottom: 0,
          left: 0,
          right: 0,
          height: 6,
          backgroundColor: 'rgba(30, 41, 59, 0.9)',
        }}
      >
        <div
          style={{
            height: '100%',
            width: `${Math.min(100, Math.max(0, globalProgress * 100))}%`,
            background: `linear-gradient(90deg, ${DELTA_THEME.primaryCobalt}, ${accentColor})`,
          }}
        />
      </div>
    </div>
  );
};

export const IntroCard: React.FC<{ title: string }> = ({ title }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const logoSpring = spring({ frame, fps, config: { damping: 14, stiffness: 130 } });
  const textOpacity = interpolate(frame, [14, 30, 48, 60], [0, 1, 1, 0], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  });
  const cardOpacity = interpolate(frame, [48, 60], [1, 0], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  });
  const scale = interpolate(logoSpring, [0, 1], [0.7, 1]);

  return (
    <AbsoluteFill style={{ opacity: cardOpacity }}>
      <ParallaxGrid accentColor={DELTA_THEME.primarySky} />
      <AbsoluteFill
        style={{
          justifyContent: 'center',
          alignItems: 'center',
          flexDirection: 'column',
          padding: '0 140px',
          textAlign: 'center',
        }}
      >
        <div style={{ transform: `scale(${scale})`, marginBottom: 22 }}>
          <DeltaProofLogo size={140} />
        </div>
        <div
          style={{
            opacity: textOpacity,
            fontFamily: DELTA_THEME.fontDisplay,
            fontSize: 64,
            fontWeight: 700,
            letterSpacing: 6,
            color: DELTA_THEME.textPrimary,
            textTransform: 'uppercase',
            marginBottom: 14,
          }}
        >
          DELTA<span style={{ color: DELTA_THEME.primarySky }}>PROOF</span>
        </div>
        <div
          style={{
            opacity: textOpacity,
            fontFamily: DELTA_THEME.fontBody,
            fontSize: 28,
            color: DELTA_THEME.textSecondary,
            maxWidth: 980,
          }}
        >
          {title}
        </div>
      </AbsoluteFill>
    </AbsoluteFill>
  );
};

export const OutroCard: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const pop = spring({ frame, fps, config: { damping: 16, stiffness: 120 } });
  const scale = interpolate(pop, [0, 1], [0.85, 1]);

  return (
    <AbsoluteFill>
      <ParallaxGrid accentColor={DELTA_THEME.accentEmerald} />
      <AbsoluteFill
        style={{
          justifyContent: 'center',
          alignItems: 'center',
          flexDirection: 'column',
          transform: `scale(${scale})`,
        }}
      >
        <DeltaProofLogo size={120} />
        <div
          style={{
            marginTop: 20,
            fontFamily: DELTA_THEME.fontDisplay,
            fontSize: 54,
            fontWeight: 700,
            color: DELTA_THEME.textPrimary,
            letterSpacing: 4,
          }}
        >
          @DeltaProof
        </div>
        <div
          style={{
            marginTop: 12,
            fontFamily: DELTA_THEME.fontMono,
            fontSize: 22,
            color: DELTA_THEME.accentMint,
            letterSpacing: 2,
          }}
        >
          VISUAL SYSTEMS • MATH • MONEY MECHANICS
        </div>
      </AbsoluteFill>
    </AbsoluteFill>
  );
};
