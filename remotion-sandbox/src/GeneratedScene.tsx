import React from 'react';
import { AbsoluteFill, Sequence, interpolate, useCurrentFrame } from 'remotion';

const clamp = { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' } as const;

export const GeneratedScene: React.FC = () => {
  const frame = useCurrentFrame();

  const headerOpacity = interpolate(frame, [0, 20], [0, 1], clamp);
  const footerOpacity = interpolate(frame, [20, 45], [0, 1], clamp);

  const steps = ['持续迭代', '社交支付服务', '数字生活底座'];
  const timeline = [
    { year: '2011', label: '微信诞生' },
    { year: '2013', label: '微信支付' },
    { year: '2017', label: '小程序' },
    { year: '2020', label: '视频号' },
  ];

  return (
    <AbsoluteFill
      style={{
        backgroundColor: '#0b1220',
        fontFamily: "'Microsoft YaHei', sans-serif",
        color: '#e6edf7',
        display: 'flex',
        flexDirection: 'column',
      }}
    >
      {/* Header */}
      <div
        style={{
          height: 80,
          padding: '0 48px',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          borderBottom: '1px solid #1e2a3d',
          opacity: headerOpacity,
        }}
      >
        <div style={{ fontSize: 26, fontWeight: 700 }}>微信是怎样练成的</div>
        <div
          style={{
            fontSize: 16,
            padding: '6px 14px',
            borderRadius: 999,
            backgroundColor: '#1b2a44',
            color: '#7fb3ff',
            border: '1px solid #2c4266',
          }}
        >
          18 / 18
        </div>
      </div>

      {/* Stage */}
      <div
        style={{
          flex: 1,
          overflow: 'hidden',
          display: 'flex',
          padding: '28px 48px',
          gap: 32,
        }}
      >
        {/* Left: timeline */}
        <div
          style={{
            flex: 1,
            backgroundColor: '#111c2e',
            borderRadius: 16,
            border: '1px solid #1e2a3d',
            padding: 24,
            display: 'flex',
            flexDirection: 'column',
            justifyContent: 'center',
          }}
        >
          <div style={{ fontSize: 18, color: '#7fb3ff', marginBottom: 18 }}>
            关键节点
          </div>
          {timeline.map((item, i) => {
            const start = 30 + i * 22;
            const opacity = interpolate(frame, [start, start + 18], [0, 1], clamp);
            const translateX = interpolate(frame, [start, start + 18], [-24, 0], clamp);
            return (
              <div
                key={item.year}
                style={{
                  display: 'flex',
                  alignItems: 'center',
                  gap: 16,
                  marginBottom: 18,
                  opacity,
                  transform: `translateX(${translateX}px)`,
                }}
              >
                <div
                  style={{
                    width: 10,
                    height: 10,
                    borderRadius: '50%',
                    backgroundColor: '#4f9dff',
                    boxShadow: '0 0 12px #4f9dff',
                  }}
                />
                <div style={{ fontSize: 20, fontWeight: 700, width: 70 }}>
                  {item.year}
                </div>
                <div style={{ fontSize: 18, color: '#b9c7db' }}>{item.label}</div>
              </div>
            );
          })}
        </div>

        {/* Right: stacked layers */}
        <div
          style={{
            flex: 1,
            backgroundColor: '#111c2e',
            borderRadius: 16,
            border: '1px solid #1e2a3d',
            padding: 24,
            display: 'flex',
            flexDirection: 'column',
            alignItems: 'center',
            justifyContent: 'center',
          }}
        >
          <div style={{ fontSize: 18, color: '#7fb3ff', marginBottom: 20 }}>
            练成的秘密
          </div>
          <Sequence layout="none">
            {steps.map((step, i) => {
              const start = 60 + i * 28;
              const opacity = interpolate(frame, [start, start + 20], [0, 1], clamp);
              const translateY = interpolate(frame, [start, start + 20], [30, 0], clamp);
              const width = 360 - i * 40;
              return (
                <div
                  key={step}
                  style={{
                    width,
                    padding: '16px 20px',
                    marginBottom: 14,
                    borderRadius: 12,
                    backgroundColor: i === 2 ? '#1f3a63' : '#18263d',
                    border: `1px solid ${i === 2 ? '#4f9dff' : '#2c4266'}`,
                    textAlign: 'center',
                    fontSize: 20,
                    fontWeight: i === 2 ? 700 : 500,
                    color: i === 2 ? '#cfe3ff' : '#b9c7db',
                    opacity,
                    transform: `translateY(${translateY}px)`,
                  }}
                >
                  {step}
                </div>
              );
            })}
          </Sequence>
        </div>
      </div>

      {/* Footer */}
      <div
        style={{
          height: 96,
          padding: '0 48px',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          borderTop: '1px solid #1e2a3d',
          opacity: footerOpacity,
        }}
      >
        <div style={{ fontSize: 18, color: '#8fa3bd' }}>
          从一行代码到十亿人的数字生活操作系统
        </div>
        <div
          style={{
            fontSize: 18,
            fontWeight: 700,
            color: '#7fb3ff',
          }}
        >
          十几年迭代
        </div>
      </div>
    </AbsoluteFill>
  );
};