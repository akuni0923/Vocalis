import React, { useEffect, useRef } from "react";

export function Wave({
  level,
  active,
}: {
  level: { current: number };
  active: boolean;
}) {
  const ref = useRef<HTMLCanvasElement>(null);
  useEffect(() => {
    const c = ref.current!,
      g = c.getContext("2d")!;
    let id = 0,
      a = 0;
    function frame(now: number) {
      id = requestAnimationFrame(frame);
      const w = c.clientWidth,
        h = c.clientHeight,
        d = Math.min(2, devicePixelRatio);
      if (c.width !== Math.round(w * d) || c.height !== Math.round(h * d)) {
        c.width = w * d;
        c.height = h * d;
      }
      g.setTransform(d, 0, 0, d, 0, 0);
      g.clearRect(0, 0, w, h);
      a += (Math.min(1, level.current * 9) - a) * 0.24;
      const t = now * 0.00065;
      g.globalCompositeOperation = "lighter";
      for (let k = 0; k < 3; k++) {
        const grad = g.createLinearGradient(0, 0, w, 0);
        const col =
          k === 0 ? "78,100,255" : k === 1 ? "40,159,255" : "137,103,255";
        for (const [x, o] of [
          [0, 0],
          [0.16, 0.18],
          [0.45, 1],
          [0.65, 0.85],
          [0.9, 0.12],
          [1, 0],
        ])
          grad.addColorStop(x, "rgba(" + col + "," + o + ")");
        g.strokeStyle = grad;
        for (let i = 0; i < 38; i++) {
          const f = i / 37;
          g.globalAlpha = i === 0 || i === 37 ? 0.68 : 0.088;
          g.lineWidth = i === 0 ? 1.4 : 0.78;
          g.beginPath();
          for (let j = 0; j <= 320; j++) {
            const x = j / 320,
              z = x - 0.5;
            const env = Math.exp(-z * z * 15);
            const angle = x * 13 + k * 1.65 + f * 2.4 + Math.sin(t + k) * 1.5;
            const y =
              Math.sin(angle) * (0.58 + 0.38 * Math.cos(x * 10 + f * 3 + t)) +
              0.26 * Math.sin(x * 29 - t * 1.7 + k + f * 1.2) +
              a * 0.22 * Math.sin(55 * x + 5 * t);
            g.lineTo(
              x * w,
              h * (0.5 + env * y * (0.29 + (active ? 0.04 : 0) + a * 0.13)),
            );
          }
          g.stroke();
        }
      }
    }
    id = requestAnimationFrame(frame);
    return () => cancelAnimationFrame(id);
  }, [active]);
  return <canvas ref={ref} className="wave" aria-hidden />;
}
