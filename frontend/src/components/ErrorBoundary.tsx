"use client";

import React, { Component, ErrorInfo, ReactNode } from "react";
import { AlertTriangle, RefreshCw, Home } from "lucide-react";

interface Props {
  children: ReactNode;
}

interface State {
  hasError: boolean;
  error: Error | null;
}

export class ErrorBoundary extends Component<Props, State> {
  constructor(props: Props) {
    super(props);
    this.state = { hasError: false, error: null };
  }

  static getDerivedStateFromError(error: Error): Partial<State> {
    return { hasError: true, error };
  }

  componentDidCatch(error: Error, errorInfo: ErrorInfo) {
    console.error("ErrorBoundary caught:", error, errorInfo);
  }

  render() {
    if (this.state.hasError) {
      return (
        <div className="flex flex-col items-center justify-center w-full h-full min-h-[400px] p-8 text-center bg-[#090A0F] text-[#E2E8F0] rounded-3xl border border-white/10 shadow-2xl">
          <div className="p-4 bg-red-500/10 rounded-full mb-6">
            <AlertTriangle size={48} className="text-red-500" />
          </div>
          <h2 className="text-2xl font-black mb-4 uppercase tracking-widest text-white">System Error</h2>
          <p className="text-sm font-medium text-gray-400 max-w-md mb-8">
            {this.state.error?.message || "A critical error occurred while rendering this module."}
          </p>
          <div className="flex gap-4">
            <button
              onClick={() => window.location.reload()}
              className="flex items-center gap-3 px-8 py-4 bg-white/5 border border-white/10 hover:bg-white/10 rounded-2xl text-sm font-black uppercase tracking-widest transition-all text-white shadow-[0_0_20px_rgba(255,255,255,0.05)] hover:shadow-[0_0_30px_rgba(255,255,255,0.1)]"
            >
              <RefreshCw size={16} />
              Reboot
            </button>
            <button
              onClick={() => { this.setState({ hasError: false, error: null }); window.location.assign("/"); }}
              className="flex items-center gap-3 px-8 py-4 border border-white/10 text-gray-400 hover:text-white rounded-2xl text-sm font-black uppercase tracking-widest transition-all"
            >
              <Home size={16} />
              Home
            </button>
          </div>
        </div>
      );
    }

    return this.props.children;
  }
}
