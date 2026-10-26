import { cn } from "@/lib/utils";

export function Progress({ value, className }: { value: number; className?: string }) {
  const pct = Math.max(0, Math.min(100, value));
  return (
    <div className={cn("h-2 w-full overflow-hidden rounded-full bg-secondary", className)}>
      <div
        className="h-full rounded-full bg-gradient-to-r from-violet-500 to-fuchsia-400 transition-all"
        style={{ width: `${pct}%` }}
      />
    </div>
  );
}

export function ScoreRing({ score, size = 64 }: { score: number; size?: number }) {
  const pct = Math.max(0, Math.min(100, score));
  const stroke = 6;
  const radius = (size - stroke) / 2;
  const center = size / 2;
  const circumference = 2 * Math.PI * radius;
  const offset = circumference - (pct / 100) * circumference;
  return (
    <svg width={size} height={size}>
      <g transform={`rotate(-90 ${center} ${center})`}>
        <circle cx={center} cy={center} r={radius} strokeWidth={stroke} className="stroke-secondary" fill="none" />
        <circle
          cx={center}
          cy={center}
          r={radius}
          strokeWidth={stroke}
          strokeLinecap="round"
          fill="none"
          className="stroke-violet-400 transition-all"
          strokeDasharray={circumference}
          strokeDashoffset={offset}
        />
      </g>
      <text x={center} y={center} dy="0.35em" textAnchor="middle" className="fill-foreground text-sm font-semibold">
        {Math.round(pct)}
      </text>
    </svg>
  );
}
