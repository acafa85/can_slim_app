"use client";

import React from "react";
import type { StatsBarData } from "@/types/earnings";
import { useLanguage } from "@/context/LanguageContext";
import { Activity, Clock, Zap, Target, TrendingUp } from "lucide-react";
import { motion } from "framer-motion";

interface StatsBarProps {
  stats: StatsBarData;
}

function StatCard({ label, value, icon: Icon, color, delay }: { label: string; value: number; icon: any; color: string; delay: number }) {
  return (
    <motion.div 
      initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} transition={{ delay }}
      className="flex flex-col gap-1 px-6 border-r border-white/5 last:border-0"
    >
      <div className="flex items-center gap-2">
        <Icon size={12} className={color} />
        <span className="text-[9px] font-black uppercase tracking-[0.2em] text-gray-500">
          {label}
        </span>
      </div>
      <span className={`text-2xl font-black tabular-nums tracking-tighter ${color || "text-white"} drop-shadow-[0_0_8px_currentColor]`}>
        {value}
      </span>
    </motion.div>
  );
}

export function StatsBar({ stats }: StatsBarProps) {
  const { t } = useLanguage();

  return (
    <div className="bg-[#16181D]/60 backdrop-blur-3xl border border-white/5 rounded-3xl p-6 flex items-center shadow-[0_20px_50px_rgba(0,0,0,0.5)]">
      <StatCard label={t("cal_stats_events" as any)} value={stats.totalEvents} icon={Activity} color="text-mango-accent" delay={0.1} />
      <StatCard label={t("cal_stats_bmo" as any)} value={stats.bmoCount} icon={Clock} color="text-amber-500" delay={0.2} />
      <StatCard label={t("cal_stats_amc" as any)} value={stats.amcCount} icon={Zap} color="text-indigo-500" delay={0.3} />
      <StatCard label={t("cal_stats_beats" as any)} value={stats.beatsCount} icon={TrendingUp} color="text-green-500" delay={0.4} />
      <StatCard label={t("cal_stats_misses" as any)} value={stats.missesCount} icon={Target} color="text-red-500" delay={0.5} />
    </div>
  );
}
