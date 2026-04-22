"use client";

import { useEffect, useState } from "react";
import { cn } from "@/lib/utils";

interface Orb {
  id: number;
  x: number;
  y: number;
  size: number;
  duration: number;
  delay: number;
  color: string;
}

interface FloatingOrbsProps {
  className?: string;
  count?: number;
}

export function FloatingOrbs({ className, count = 5 }: FloatingOrbsProps) {
  const [orbs, setOrbs] = useState<Orb[]>([]);

  useEffect(() => {
    const colors = [
      "bg-blue-500/20",
      "bg-purple-500/20",
      "bg-cyan-500/20",
      "bg-emerald-500/20",
      "bg-rose-500/20",
    ];

    const newOrbs: Orb[] = Array.from({ length: count }, (_, i) => ({
      id: i,
      x: Math.random() * 100,
      y: Math.random() * 100,
      size: Math.random() * 100 + 50,
      duration: Math.random() * 10 + 10,
      delay: Math.random() * 5,
      color: colors[Math.floor(Math.random() * colors.length)],
    }));

    setOrbs(newOrbs);
  }, [count]);

  return (
    <div
      className={cn(
        "fixed inset-0 overflow-hidden pointer-events-none -z-10",
        className
      )}
    >
      {orbs.map((orb) => (
        <div
          key={orb.id}
          className={cn(
            "absolute rounded-full blur-3xl animate-pulse",
            orb.color
          )}
          style={{
            left: `${orb.x}%`,
            top: `${orb.y}%`,
            width: orb.size,
            height: orb.size,
            animationDuration: `${orb.duration}s`,
            animationDelay: `${orb.delay}s`,
          }}
        />
      ))}
    </div>
  );
}

export default FloatingOrbs;
