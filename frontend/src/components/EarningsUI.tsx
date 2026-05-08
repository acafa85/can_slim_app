"use client";

import React from "react";
import { Calendar, TrendingUp, BarChart3 } from "lucide-react";

interface EarningsSkeletonProps {
  viewMode?: "Diario" | "Semanal" | "Mensual" | "Trimestral";
  count?: number;
}

export function EarningsSkeleton({ viewMode = "Semanal", count = 10 }: EarningsSkeletonProps) {
  if (viewMode === "Diario") {
    return (
      <div className="space-y-6">
        {/* BMO Section Skeleton */}
        <div className="space-y-4">
          <div className="flex items-center gap-4 bg-amber-500/10 px-8 py-4 rounded-t-3xl animate-pulse">
            <div className="w-6 h-6 bg-amber-500/20 rounded-full" />
            <div className="h-4 w-32 bg-amber-500/20 rounded" />
          </div>
          <div className="bg-[#090A0F] rounded-b-3xl border-x border-b border-white/5 divide-y divide-white/5">
            {Array.from({ length: Math.min(count, 5) }).map((_, i) => (
              <div key={i} className="flex items-center gap-6 p-5 animate-pulse">
                <div className="flex gap-4 items-center w-64">
                  <div className="w-16 h-16 bg-white/5 rounded-2xl" />
                  <div className="space-y-2">
                    <div className="h-4 w-16 bg-white/5 rounded" />
                    <div className="h-3 w-32 bg-white/5 rounded" />
                  </div>
                </div>
                <div className="flex-1 grid grid-cols-5 gap-4">
                  {Array.from({ length: 5 }).map((_, j) => (
                    <div key={j} className="space-y-2">
                      <div className="h-4 w-20 bg-white/5 rounded" />
                      <div className="h-3 w-16 bg-white/5 rounded" />
                    </div>
                  ))}
                </div>
              </div>
            ))}
          </div>
        </div>

        {/* AMC Section Skeleton */}
        <div className="space-y-4">
          <div className="flex items-center gap-4 bg-indigo-500/10 px-8 py-4 rounded-t-3xl animate-pulse">
            <div className="w-6 h-6 bg-indigo-500/20 rounded-full" />
            <div className="h-4 w-32 bg-indigo-500/20 rounded" />
          </div>
          <div className="bg-[#090A0F] rounded-b-3xl border-x border-b border-white/5 divide-y divide-white/5">
            {Array.from({ length: Math.min(count, 3) }).map((_, i) => (
              <div key={i} className="flex items-center gap-6 p-5 animate-pulse">
                <div className="flex gap-4 items-center w-64">
                  <div className="w-16 h-16 bg-white/5 rounded-2xl" />
                  <div className="space-y-2">
                    <div className="h-4 w-16 bg-white/5 rounded" />
                    <div className="h-3 w-32 bg-white/5 rounded" />
                  </div>
                </div>
                <div className="flex-1 grid grid-cols-5 gap-4">
                  {Array.from({ length: 5 }).map((_, j) => (
                    <div key={j} className="space-y-2">
                      <div className="h-4 w-20 bg-white/5 rounded" />
                      <div className="h-3 w-16 bg-white/5 rounded" />
                    </div>
                  ))}
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>
    );
  }

  if (viewMode === "Semanal") {
    return (
      <div className="grid grid-cols-5 gap-4 h-full animate-pulse">
        {Array.from({ length: 5 }).map((_, dayIndex) => (
          <div key={dayIndex} className="flex flex-col rounded-xl overflow-hidden border border-gray-200 bg-white">
            <div className="text-center py-4 border-b border-gray-100">
              <div className="h-4 w-16 bg-gray-200 rounded mx-auto" />
            </div>
            
            <div className="p-2 flex flex-col gap-4 flex-1">
              {/* BMO Section */}
              <div className="flex flex-col rounded-lg overflow-hidden border border-gray-100">
                <div className="bg-orange-100 py-1.5 flex justify-center">
                  <div className="h-3 w-20 bg-orange-200 rounded" />
                </div>
                <div className="p-2 min-h-[100px] grid grid-cols-3 gap-2">
                  {Array.from({ length: 3 }).map((_, i) => (
                    <div key={i} className="bg-gray-50 h-16 rounded-xl border border-gray-100" />
                  ))}
                </div>
              </div>
              
              {/* AMC Section */}
              <div className="flex flex-col rounded-lg overflow-hidden border border-gray-100">
                <div className="bg-blue-100 py-1.5 flex justify-center">
                  <div className="h-3 w-20 bg-blue-200 rounded" />
                </div>
                <div className="p-2 min-h-[100px] grid grid-cols-3 gap-2">
                  {Array.from({ length: 2 }).map((_, i) => (
                    <div key={i} className="bg-gray-50 h-16 rounded-xl border border-gray-100" />
                  ))}
                </div>
              </div>
            </div>
          </div>
        ))}
      </div>
    );
  }

  // Monthly/Quarterly skeleton
  return (
    <div className="grid grid-cols-5 gap-px bg-white/5 border border-white/5 rounded-2xl overflow-hidden animate-pulse">
      {['MON', 'TUE', 'WED', 'THU', 'FRI'].map(d => (
        <div key={d} className="bg-[#090A0F] py-3 text-center">
          <div className="h-2 w-8 bg-white/10 rounded mx-auto" />
        </div>
      ))}
      {Array.from({ length: 20 }).map((_, i) => (
        <div key={i} className="bg-[#090A0F] p-3 space-y-2">
          <div className="h-3 w-6 bg-white/5 rounded" />
          <div className="flex flex-wrap gap-1">
            {Array.from({ length: 2 }).map((_, j) => (
              <div key={j} className="w-8 h-8 bg-white/5 rounded-lg" />
            ))}
          </div>
        </div>
      ))}
    </div>
  );
}

// eslint-disable-next-line @typescript-eslint/no-empty-object-type
interface DetailPanelSkeletonProps {}

export function DetailPanelSkeleton({}: DetailPanelSkeletonProps) {
  return (
    <div className="w-[480px] bg-white rounded-3xl border border-gray-200 shadow-xl flex flex-col overflow-hidden animate-pulse sticky top-4 h-[calc(100vh-80px)]">
      {/* Header */}
      <div className="p-8 bg-gradient-to-br from-gray-900 to-gray-800 text-[#2D1B06]">
        <div className="flex justify-between items-start">
          <div className="flex gap-5 items-center">
            <div className="w-20 h-20 bg-[#FF8C00]/8 rounded-2xl" />
            <div className="space-y-3">
              <div className="h-8 w-24 bg-[#FF8C00]/8 rounded" />
              <div className="h-4 w-32 bg-[#FF8C00]/8 rounded" />
            </div>
          </div>
        </div>
        
        <div className="mt-8 flex justify-between items-end">
          <div className="space-y-2">
            <div className="h-3 w-20 bg-[#FF8C00]/8 rounded" />
            <div className="h-8 w-24 bg-[#FF8C00]/8 rounded" />
          </div>
          <div className="space-y-2 text-right">
            <div className="h-3 w-16 bg-[#FF8C00]/8 rounded ml-auto" />
            <div className="h-8 w-20 bg-[#FF8C00]/8 rounded ml-auto" />
          </div>
        </div>
      </div>

      {/* Content */}
      <div className="flex-1 p-8 space-y-8">
        {/* Quick Stats */}
        <div className="grid grid-cols-2 gap-4">
          {Array.from({ length: 4 }).map((_, i) => (
            <div key={i} className="bg-gray-50 p-4 rounded-2xl space-y-2">
              <div className="h-3 w-16 bg-gray-200 rounded" />
              <div className="h-6 w-12 bg-gray-200 rounded" />
            </div>
          ))}
        </div>

        {/* Estimates */}
        <div className="space-y-4">
          <div className="h-4 w-40 bg-gray-200 rounded" />
          <div className="grid grid-cols-2 gap-4">
            {Array.from({ length: 2 }).map((_, i) => (
              <div key={i} className="bg-white p-5 rounded-2xl border-2 border-gray-100 space-y-4">
                <div className="w-12 h-12 bg-[#FFF3E0] rounded-xl mx-auto" />
                <div className="h-3 w-20 bg-[#FFF3E0] rounded mx-auto" />
                <div className="h-6 w-16 bg-[#FFF3E0] rounded mx-auto" />
              </div>
            ))}
          </div>
        </div>

        {/* Chart */}
        <div className="space-y-4">
          <div className="h-4 w-32 bg-gray-200 rounded" />
          <div className="h-48 bg-gray-50 rounded-2xl border border-gray-100" />
        </div>

        {/* More sections... */}
        <div className="space-y-4">
          {Array.from({ length: 3 }).map((_, i) => (
            <div key={i} className="bg-gray-50 p-4 rounded-2xl space-y-2">
              <div className="h-3 w-24 bg-gray-200 rounded" />
              <div className="h-4 w-full bg-gray-200 rounded" />
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}

interface EmptyStateProps {
  type?: "no-data" | "no-results" | "error";
  message?: string;
}

export function EmptyState({ type = "no-data", message }: EmptyStateProps) {
  const content = {
    "no-data": {
      icon: <Calendar className="text-gray-300" size={48} />,
      title: "No Earnings Scheduled",
      description: "There are no earnings reports scheduled for this period. Try selecting a different date range."
    },
    "no-results": {
      icon: <TrendingUp className="text-gray-300" size={48} />,
      title: "No Results Found",
      description: "No earnings match your current filters. Try adjusting your search criteria."
    },
    "error": {
      icon: <BarChart3 className="text-red-300" size={48} />,
      title: "Unable to Load Data",
      description: "We couldn't fetch the earnings data. Please try again later."
    }
  };

  const { icon, title, description } = content[type];

  return (
    <div className="flex flex-col items-center justify-center py-20 px-8 bg-[#090A0F] rounded-[3rem] border border-white/5 shadow-[0_20px_50px_rgba(0,0,0,0.5)] m-10">
      <div className="mb-6">{icon}</div>
      <h3 className="text-xl font-black text-white uppercase tracking-widest mb-2 drop-shadow-[0_0_8px_rgba(255,255,255,0.2)]">{title}</h3>
      <p className="text-[10px] font-black uppercase tracking-[0.2em] text-gray-500 text-center max-w-md">{message || description}</p>
    </div>
  );
}

interface LoadingOverlayProps {
  message?: string;
}

export function LoadingOverlay({ message = "Loading..." }: LoadingOverlayProps) {
  return (
    <div className="absolute inset-0 bg-[#090A0F]/80 backdrop-blur-md z-50 flex items-center justify-center rounded-[3rem]">
      <div className="flex flex-col items-center gap-6">
        <div className="relative">
          <div className="w-16 h-16 border-4 border-white/10 rounded-full animate-spin border-t-mango-accent shadow-[0_0_20px_rgba(255,140,0,0.5)]" />
          <div className="absolute inset-0 flex items-center justify-center">
            <Calendar className="text-mango-accent" size={24} />
          </div>
        </div>
        <p className="text-[10px] font-black uppercase tracking-[0.3em] text-white animate-pulse">{message}</p>
      </div>
    </div>
  );
}

interface ErrorBoundaryProps {
  children: React.ReactNode;
  fallback?: React.ReactNode;
}

interface ErrorBoundaryState {
  hasError: boolean;
  error?: Error;
}

export class EarningsErrorBoundary extends React.Component<ErrorBoundaryProps, ErrorBoundaryState> {
  constructor(props: ErrorBoundaryProps) {
    super(props);
    this.state = { hasError: false };
  }

  static getDerivedStateFromError(error: Error): ErrorBoundaryState {
    return { hasError: true, error };
  }

  componentDidCatch(error: Error, errorInfo: React.ErrorInfo) {
    console.error("Earnings Calendar Error:", error, errorInfo);
  }

  render() {
    if (this.state.hasError) {
      return this.props.fallback || (
        <div className="flex flex-col items-center justify-center py-20 px-8 bg-[#090A0F] rounded-[3rem] border border-white/5 m-10">
          <div className="w-16 h-16 bg-red-500/10 rounded-full flex items-center justify-center mb-6 border border-red-500/20 shadow-[0_0_20px_rgba(239,68,68,0.2)]">
            <BarChart3 className="text-red-500" size={32} />
          </div>
          <h3 className="text-xl font-black text-white uppercase tracking-widest mb-3">Something went wrong</h3>
          <p className="text-[10px] font-black uppercase tracking-[0.2em] text-gray-500 text-center max-w-md mb-8">
            We encountered an error while loading the earnings calendar. Please try refreshing the page.
          </p>
          <button 
            onClick={() => window.location.reload()}
            className="px-8 py-4 bg-mango-accent text-[#090A0F] rounded-2xl font-black text-[10px] uppercase tracking-widest shadow-[0_0_20px_rgba(255,140,0,0.4)] hover:shadow-[0_0_30px_rgba(255,140,0,0.6)] transition-all"
          >
            Refresh Page
          </button>
        </div>
      );
    }

    return this.props.children;
  }
}
